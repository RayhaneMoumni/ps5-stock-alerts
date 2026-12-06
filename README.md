# Surveillance du stock PS5 (France) → Telegram

Vérifie le stock des PS5 neuves en France (Standard, Digital, et packs qui incluent vraiment la console) et envoie une alerte Telegram quand une offre **revient** en stock à un prix raisonnable.

Chaque passage est une seule exécution de `python monitor.py --once`, lancée par GitHub Actions. Il n’y a plus de programme qui tourne en permanence.

## Rythme

Le workflow [`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) part sur le cron `*/5 * * * *`, et peut aussi être lancé à la main : onglet **Actions** → **Surveillance PS5** → **Run workflow**.

GitHub vise un passage toutes les 5 minutes, mais le cron peut être **retardé de quelques minutes** quand les runners sont chargés. Ce n’est pas une horloge exacte.

Une passe ne chevauche jamais la suivante. Si la précédente n’est pas finie, la nouvelle attend. Chaque passe s’arrête d’elle-même au bout de 10 minutes ; les fiches restantes sont reprises au passage suivant. Le job Actions est limité à 12 minutes.

## Alertes

Le jeton du bot est lu **uniquement** dans la variable d’environnement `TELEGRAM_BOT_TOKEN` (secret du dépôt, déjà créé sous ce nom). Il n’est pas écrit dans les fichiers, ni affiché, ni copié dans les journaux.

Le `chat_id` est dans `config.json`.

Règles :

- Au **premier** passage, sans état précédent, le stock déjà en rayon est enregistré sans alerte (y compris les offres au-dessus des plafonds ou les annonces de revendeurs trop chères). Un seul message est envoyé : `✅ Surveillance PS5 active sur GitHub (toutes les ~5 min).`
- Ensuite, une alerte part quand une offre passe de hors stock à en stock, après une **relecture de confirmation**. La confirmation est la passe suivante, au moins 15 secondes plus tard (en pratique quelques minutes, le temps du cron). Le message indique le modèle, le site, le prix et le lien. Pour une offre Amazon officielle dont la destination France n’est pas confirmée (souvent les Pays-Bas ou la Belgique), une note précise : « Vérifiez la livraison en France ».
- La même offre ne déclenche pas une nouvelle alerte dans les 30 minutes.
- « Plus disponible » est envoyé seulement si une alerte de stock avait été envoyée, et après **deux lectures hors stock d’affilée**.
- Après **40 échecs de lecture d’affilée** sur une fiche, un seul avertissement est envoyé. Les autres sites continuent.

## Prix et modèles

| Article | Plafond |
| --- | --- |
| PS5 Standard (Slim, avec lecteur) | 750 € |
| PS5 Digital (Slim) | 700 € |
| Pack qui inclut la console | 900 € |

Un prix sous 300 € est ignoré (accessoire, ou annonce qui ne correspond pas à une console). La PS5 Pro n’est pas surveillée. Les coques, housses, façades et accessoires seuls sont exclus. Le retrait Drive Carrefour est ignoré : le site le marque souvent disponible alors que ça dépend du magasin.

## Mettre en pause

1. Ouvrir l’onglet **Actions** du dépôt.
2. Cliquer sur **Surveillance PS5** dans la colonne de gauche.
3. Ouvrir le menu **⋯** (en haut à droite) puis **Disable workflow**.

Pour reprendre : **Enable workflow** au même endroit. Tant que le workflow est désactivé, ni le cron ni un lancement manuel ne partent.

## État entre les passes

`state.json` (stock vu, compteurs d’échecs, fiches découvertes) n’est pas sur `main`. Au début de chaque passe, le workflow le récupère depuis la branche orpheline `state`. En fin de passe, il le renvoie sur cette branche **seulement si le fichier a changé**, avec l’identité `github-actions[bot]`. En cas de conflit de push, la passe recommence sur la dernière version distante.

Ces commits gardent aussi le dépôt actif : GitHub désactive les workflows planifiés d’un dépôt public après 60 jours sans commit.

La branche `state` reste à part. On ne la fusionne pas dans `main`.

## Lancement local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install --with-deps chromium
python monitor.py --once
```

Sans `TELEGRAM_BOT_TOKEN`, la passe lit quand même les sites. Le journal indique que le jeton manque et qu’aucun message n’est envoyé.

## Sites

Fiches suivies : Amazon.fr, Amazon Allemagne, Amazon Italie, Amazon Espagne, Amazon Pays-Bas, Amazon Belgique (offres en euros livrables en France ; pas amazon.co.uk), PlayStation Direct, Carrefour, Boulanger, Fnac, Darty, LDLC, Rue du Commerce, Cdiscount (via navigateur), Joybuy. Les listes (Boulanger, PlayStation Direct, Fnac, Darty, Carrefour, LDLC, Rue du Commerce, Cdiscount, Electro Dépôt, Joybuy, Amazon Allemagne/Italie/Espagne/Pays-Bas/Belgique) servent à repérer une nouvelle fiche console ou un nouveau pack. La recherche Amazon.fr est bloquée : seules les fiches déjà repérées y sont suivies.

Les boutiques Amazon EUR sont lues en HTTP, avec un cookie qui demande une livraison en France. Une offre marketplace sans destination France confirmée ne compte pas comme disponible. Les deux packs EA Sports FC 26 sont absents du catalogue belge (`B0FS1ZYDRW` et `B0FS1ZJYXL` répondent en 404) : ils restent suivis sur les autres boutiques EUR.

Les runners GitHub utilisent des adresses de centre de données. Certains sites les refusent. Ces sites restent dans la liste : une page illisible ne devient pas une fausse alerte de stock.

Non surveillés, parce que la page est bloquée ou que le stock n’est pas fiable : Micromania, E.Leclerc, Cultura, Auchan, Rakuten.fr, Ubaldi, Intermarché, Smartoys, Gamecash, TopAchat. amazon.co.uk est exclu (prix en livres, douane).

## Fichiers

- `monitor.py` — une passe (`--once`) et les règles d’alerte
- `sites.py` — fiches, listes, sites laissés de côté
- `parsers.py` — lecture des pages et filtres console / pack
- `browser.py` — Playwright, pour Cdiscount
- `config.json` — plafonds, délais, `chat_id`
