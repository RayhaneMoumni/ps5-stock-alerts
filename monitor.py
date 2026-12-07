#!/usr/bin/env python3
"""Surveillance du stock PS5 (France) -> alertes Telegram.

Une invocation = une passe sur les sites, puis sortie. Prévu pour GitHub Actions
(toutes les ~5 min). Le jeton vient uniquement de $TELEGRAM_BOT_TOKEN : il n'est
ni affiché, ni journalisé.

L'état (state.json) survit d'une passe à l'autre :
- un retour en stock n'alerte qu'après une relecture confirmée, au moins
  confirm_delay_s plus tard (la passe suivante) ;
- « plus disponible » après une alerte et deux lectures hors stock d'affilée ;
- un seul avertissement après 40 échecs de lecture d'affilée pour une fiche ;
- pas de nouvelle alerte pour la même offre avant realert_cooldown_s (30 min).

La première fois (aucun état), le stock déjà là est seulement enregistré.
Aucun message de stock. Un seul message d'activation Telegram.
"""
import os, sys, json, time, random, re, logging, html, tempfile
import requests as plain_requests
from sites import TARGETS, MODELS
import parsers
from parsers import fetch, PARSERS

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "config.json"), encoding="utf-8") as _cfg_f:
    CFG = json.load(_cfg_f)
STATE_FILE = os.path.join(HERE, "state.json")
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
# Plafond dur d'une passe, quoi qu'indique la config (le job Actions est à 12 min).
HARD_CAP_S = 600
INIT_MSG = "✅ Surveillance PS5 active sur GitHub (toutes les ~5 min)."

log = logging.getLogger("ps5")
log.setLevel(logging.INFO)
log.propagate = False
if not log.handlers:
    _h = logging.StreamHandler(sys.stdout)
    _h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(_h)


def scrub(s):
    s = str(s)
    if TOKEN:
        s = s.replace(TOKEN, "***")
    return re.sub(r"bot\d+:[A-Za-z0-9_-]+", "bot***", s)


def eur(p):
    if p is None:
        return "prix non lu, vérifiez"
    return f"{p:,.2f}".replace(",", " ").replace(".", ",") + " €"


def tg_send(text, preview=False):
    if not TOKEN:
        log.error("TELEGRAM_BOT_TOKEN absent : message non envoyé")
        return False
    for attempt in range(3):
        try:
            r = plain_requests.post(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                timeout=20,
                data={
                    "chat_id": CFG["chat_id"],
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": "false" if preview else "true",
                },
            )
            if r.status_code == 200 and r.json().get("ok"):
                return True
            log.error("Telegram HTTP %s : %s", r.status_code, scrub(r.text[:200]))
            if r.status_code == 429:
                time.sleep(r.json().get("parameters", {}).get("retry_after", 5))
        except Exception as e:
            log.error("Telegram erreur : %s", scrub(e))
        time.sleep(3)
    return False


def load_state():
    if not os.path.exists(STATE_FILE):
        log.info("Aucun state.json : initialisation silencieuse (pas d'alerte de stock)")
        return {"offers": {}, "errors": {}, "discovered": {}}
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            st = json.load(f)
    except Exception as e:
        log.warning("state.json illisible (%s), réinitialisation silencieuse", scrub(e))
        return {"offers": {}, "errors": {}, "discovered": {}}
    if not isinstance(st, dict):
        log.warning("state.json inattendu, réinitialisation silencieuse")
        return {"offers": {}, "errors": {}, "discovered": {}}
    st.setdefault("offers", {})
    st.setdefault("errors", {})
    st.setdefault("discovered", {})
    return st


def save_state(st):
    fd, tmp = tempfile.mkstemp(dir=HERE, prefix=".state.", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, STATE_FILE)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def cap_for(t):
    if t.get("bundle"):
        return CFG["price_caps"]["bundle"]
    return CFG["price_caps"].get(t["model"])


def qualifies(t, o):
    if not o["in_stock"]:
        return False
    if t["model"] not in MODELS:
        return False
    if o.get("seller") and "drive" in o["seller"].lower():
        return False  # retrait Drive Carrefour : stock selon le magasin, pas fiable
    cap = cap_for(t)
    if o["price"] is None:
        # En stock (bouton panier / JSON-LD InStock) mais prix illisible : on alerte quand même
        # (« prix non lu, vérifiez ») plutôt que de rater un restock.
        return True
    if not parsers.price_looks_like_console(o["price"], t.get("bundle")):
        return False
    return cap is not None and o["price"] <= cap


def item_label(t):
    base = MODELS.get(t["model"], t["model"])
    if t.get("bundle"):
        inc = t.get("includes") or parsers.infer_includes(t.get("name") or "")
        return f"Pack {base}" + (f" — {inc}" if inc else "")
    return base


def target_id(t):
    return f'{t["site"]}|{t["model"]}|{t["url"]}'


def alert_in(t, o):
    lines = [f"🎮 <b>{html.escape(item_label(t))} en stock !</b>"]
    if t.get("bundle"):
        inc = t.get("includes") or parsers.infer_includes(t.get("name") or "")
        lines.append(f"📦 C'est un pack. Contenu : {html.escape(inc)}")
    lines += [f"🏬 {html.escape(t['site'])}", f"💶 {eur(o['price'])}"]
    if o.get("seller"):
        lines.append(f"🧾 Vendeur : {html.escape(o['seller'])}")
    if o.get("note"):
        lines.append(f"ℹ️ {html.escape(o['note'])}")
    lines.append(f"👉 <a href=\"{html.escape(t['url'], quote=True)}\">Ouvrir la page</a>")
    return "\n".join(lines)


def alert_out(t, rec):
    return f"⛔ {html.escape(item_label(t))} n'est plus disponible chez {html.escape(t['site'])}."


def consider(st, t, state_key, o, now):
    """Applique une lecture à une offre. Les compteurs restent dans st."""
    q = qualifies(t, o)
    rec = st["offers"].get(state_key)
    if rec is None:
        st["offers"][state_key] = dict(
            status="in" if q else "out",
            since=now,
            price=o["price"],
            seller=o.get("seller"),
            alerted=False,
            last_alert=0,
            out_streak=0,
            pending_since=0,
        )
        if q:
            log.info(
                "Référence initiale EN STOCK (pas d'alerte) : %s %s %s %s",
                t["site"], t["model"], eur(o["price"]), o.get("seller"),
            )
        return

    if q and rec.get("status") != "in":
        pending = rec.get("pending_since") or 0
        if pending and now - pending >= CFG["confirm_delay_s"]:
            last_alert = rec.get("last_alert") or 0
            # last_alert à 0 : aucune alerte encore envoyée pour cette offre.
            if last_alert == 0 or now - last_alert >= CFG["realert_cooldown_s"]:
                if tg_send(alert_in(t, o)):
                    rec.update(
                        status="in", since=now, price=o["price"], seller=o.get("seller"),
                        alerted=True, last_alert=now, out_streak=0, pending_since=0,
                    )
                    log.info(
                        "ALERTE envoyée : %s %s %s %s",
                        t["site"], t["model"], eur(o["price"]), o.get("seller"),
                    )
                else:
                    rec.update(price=o["price"], seller=o.get("seller"))
                    log.error(
                        "Alerte non envoyée, nouvel essai au prochain passage : %s %s",
                        t["site"], t["model"],
                    )
            else:
                rec.update(
                    status="in", since=now, price=o["price"], seller=o.get("seller"),
                    out_streak=0, pending_since=0,
                )
                log.info("En stock (délai anti-doublon 30 min, pas d'alerte) : %s %s", t["site"], t["model"])
        elif not pending:
            rec.update(pending_since=now, price=o["price"], seller=o.get("seller"))
            log.info(
                "Retour en stock, confirmation au prochain passage (≥ %d s) : %s %s %s",
                CFG["confirm_delay_s"], t["site"], t["model"], eur(o["price"]),
            )
        else:
            rec.update(price=o["price"], seller=o.get("seller"))
            log.info(
                "Confirmation encore trop tôt (%.0f s / %d s) : %s %s",
                now - pending, CFG["confirm_delay_s"], t["site"], t["model"],
            )
        return

    if rec.get("status") == "in" and not q:
        rec["out_streak"] = rec.get("out_streak", 0) + 1
        rec["pending_since"] = 0
        if rec["out_streak"] >= 2:
            if rec.get("alerted"):
                if tg_send(alert_out(t, rec)):
                    rec.update(status="out", since=now, alerted=False)
                    log.info("Plus disponible : %s %s", t["site"], t["model"])
                else:
                    log.error(
                        "Message « plus disponible » non envoyé, nouvel essai au prochain passage : %s %s",
                        t["site"], t["model"],
                    )
            else:
                rec.update(status="out", since=now)
                log.info("Hors stock (aucune alerte préalable, pas de message) : %s %s", t["site"], t["model"])
        else:
            log.info("Hors stock à confirmer (%d/2) : %s %s", rec["out_streak"], t["site"], t["model"])
        return

    if rec.get("status") == "in" and q:
        rec.update(out_streak=0, price=o["price"], seller=o.get("seller"), pending_since=0)
        return

    if rec.get("pending_since"):
        log.info("Faux positif écarté : %s", state_key)
    rec["pending_since"] = 0
    rec["status"] = "out"


def heartbeat(phase=""):
    """Pas de watchdog sur GitHub Actions : no-op (gardé pour partager le code avec le moniteur local)."""
    return None


# --- Priorité des sources -------------------------------------------------------------
# Niveau 0 : grandes enseignes françaises fiables -> vérifiées en premier et À CHAQUE cycle.
# Niveau 1 : Cdiscount (navigateur lent) et Amazon.fr -> budget de temps plafonné.
# Niveau 2 : sources capricieuses (SSL / anti-bot). Niveau 3 : Amazon Europe.
TIER_BY_SITE = {
    "Darty": 0, "Fnac": 0, "PlayStation Direct": 0, "Boulanger": 0, "Carrefour": 0,
    "Cdiscount": 1, "Amazon.fr": 1,
    "LDLC": 2, "Rue du Commerce": 2, "Electro Dépôt": 2, "Joybuy": 2,
}
SITE_BUDGET_S = {0: 240, 1: 90, 2: 40, 3: 30}       # temps max par site et par cycle (hors listes)
SITE_MAX_CONSEC_ERR = {0: 5, 1: 3, 2: 2, 3: 2}        # erreurs d'affilée avant d'abandonner le site pour ce cycle
BACKOFF_S = {1: 900, 2: 3600, 3: 3600}                # page en échec persistant (>=5 cycles) : un essai par 15 min / 1 h
FETCH_TRIES = {0: None, 1: None, 2: 2, 3: 1}          # nb d'imitations navigateur essayées (None = toutes)
FETCH_TIMEOUT = {0: None, 1: None, 2: 15, 3: 12}

def tier_of(t):
    return TIER_BY_SITE.get(t["site"], 3)

def evaluate(t, tries=None, timeout=None):
    """-> liste d'offres brutes (peut lever)"""
    tier = tier_of(t)
    r = fetch(t["url"], t["kind"], timeout=timeout if timeout is not None else FETCH_TIMEOUT[tier],
              tries=tries if tries is not None else FETCH_TRIES[tier])
    return PARSERS[t["kind"]](r, CFG["price_caps"].get(t["model"]))

def static_targets():
    return [t for t in TARGETS if not t["kind"].endswith("_list")]

def discovered_targets(st):
    out = []
    for key, d in list(st.get("discovered", {}).items()):
        if not isinstance(d, dict):
            continue
        if "url" not in d:
            # ancien format {name, model} (réf Boulanger)
            d = dict(site="Boulanger", model=d.get("model"), kind="boulanger",
                     url=f"https://www.boulanger.com/ref/{key}", name=d.get("name", ""),
                     bundle=False, includes="")
            st["discovered"][key] = d
        if d.get("model") not in MODELS:
            continue
        out.append(d)
    return out

def all_page_targets(st):
    seen, out = set(), []
    for t in static_targets() + discovered_targets(st):
        if t["url"] in seen:
            continue
        seen.add(t["url"])
        out.append(t)
    return out

def discover_lists(st, tier, deadline=None):
    """Parcourt les pages de liste des sites du niveau donné et enregistre les nouvelles fiches."""
    already = {x["url"].split("?")[0] for x in TARGETS if not x["kind"].endswith("_list")}
    already |= {k.split("?")[0] for k in st.get("discovered", {})}
    for t in TARGETS:
        if not t["kind"].endswith("_list") or tier_of(t) != tier:
            continue
        if deadline is not None and time.time() >= deadline:
            log.warning("Listes interrompues (plafond de cycle), %s non parcouru", t["site"])
            continue
        lk = "liste|" + t["url"]
        n = st["errors"].get(lk, 0)
        if tier >= 1 and n >= 5 and time.time() - st.setdefault("checked", {}).get(lk, 0) < BACKOFF_S.get(tier, 3600):
            continue
        log.info("BILAN_LISTE_START %s", t["site"])
        st.setdefault("checked", {})[lk] = time.time()
        disc_kind, fn = parsers.DISCOVERERS[t["kind"]]
        try:
            r = fetch(t["url"], disc_kind, timeout=FETCH_TIMEOUT[tier], tries=FETCH_TRIES[tier])
            found = fn(r, already)
            st["errors"][lk] = 0
            for url, d in found.items():
                if d["model"] not in MODELS:
                    continue
                if url not in st.setdefault("discovered", {}):
                    log.info("Nouvelle fiche découverte chez %s: %s (%s)", d["site"], d.get("name"), url)
                st["discovered"][url] = d
                already.add(url)
        except Exception as e:
            st["errors"][lk] = n + 1
            log.warning("Liste %s: %s (x%d)", t["site"], scrub(e), n + 1)

def run_cycle(st):
    started = time.time()
    budget = min(int(CFG.get("cycle_timeout_s", HARD_CAP_S)), HARD_CAP_S)
    deadline = started + budget
    st.setdefault("checked", {})
    stats = dict(ok=0, bad=0, skipped=0)
    done = set()
    site_spent, site_consec, site_dead = {}, {}, set()
    log.info("Passe : plafond %d s, niveaux 0 (Darty/Fnac/PlayStation Direct/Boulanger/Carrefour) puis 1, 2, 3", budget)

    def process(t):
        tier = tier_of(t)
        site = t["site"]
        tid = target_id(t)
        label = item_label(t) if t.get("model") in MODELS else t.get("model") or ""
        done.add(tid)
        if site in site_dead:
            stats["skipped"] += 1
            return
        if site_spent.get(site, 0) >= SITE_BUDGET_S[tier]:
            stats["skipped"] += 1
            site_dead.add(site)
            log.warning("Budget de temps %s atteint (%d s) : reste du site reporté au passage suivant", site, SITE_BUDGET_S[tier])
            return
        n_prev = st["errors"].get(tid, 0)
        if tier >= 1 and n_prev >= 5 and time.time() - st["checked"].get(tid, 0) < BACKOFF_S[tier]:
            stats["skipped"] += 1
            return
        t0 = time.time()
        st["checked"][tid] = t0
        try:
            offers = evaluate(t)
            st["errors"][tid] = 0
            stats["ok"] += 1
            site_consec[site] = 0
            detail = ", ".join(
                f"{'en stock' if o['in_stock'] else 'hors stock'} {eur(o['price'])}"
                + (f" ({o.get('seller')})" if o.get("seller") else "")
                for o in offers
            )
            log.info("OK %s %s : %s", site, label, detail or "aucune offre")
            log.info("BILAN_OK %s | %s | %s", site, t.get("model"), detail or "aucune offre")
        except Exception as e:
            stats["bad"] += 1
            n = n_prev + 1
            st["errors"][tid] = n
            site_consec[site] = site_consec.get(site, 0) + 1
            site_spent[site] = site_spent.get(site, 0) + (time.time() - t0)
            log.warning("ERREUR %s %s : %s (x%d)", site, t.get("model"), scrub(e), n)
            log.info("BILAN_ERR %s | %s | %s", site, t.get("model"), scrub(e))
            if n == 40:
                tg_send(
                    f"⚠️ Je n'arrive plus à lire {html.escape(site)} ({html.escape(label)}) "
                    "depuis un moment. Je continue sur les autres sites."
                )
            if site_consec[site] >= SITE_MAX_CONSEC_ERR[tier]:
                site_dead.add(site)
                log.warning("%s : %d erreurs d'affilée, site abandonné pour cette passe", site, site_consec[site])
            time.sleep(random.uniform(0.3, 1.0))
            return
        site_spent[site] = site_spent.get(site, 0) + (time.time() - t0)
        now = time.time()
        cur = {}
        for o in offers:
            cur[f"{tid}|{o['key']}"] = o
        # offres disparues -> considérées hors stock
        for k in [k for k in st["offers"] if k.startswith(tid + "|") and k not in cur]:
            cur[k] = dict(key=k, in_stock=False, price=None, seller=st["offers"][k].get("seller"))
        for k, o in cur.items():
            rec = st["offers"].get(k)
            if qualifies(t, o) and rec is not None and rec.get("status") != "in" and not rec.get("pending_since"):
                # Confirmation DANS la même passe (une passe GitHub peut être suivie d'un trou de plusieurs minutes,
                # voire d'heures : on n'attend plus la passe suivante pour alerter).
                time.sleep(CFG["confirm_delay_s"])
                try:
                    again = {f"{tid}|{x['key']}": x for x in evaluate(t)}.get(k)
                except Exception as e:
                    again = None
                    log.warning("Confirmation impossible %s : %s", k, scrub(e))
                if again is not None:
                    if not qualifies(t, again):
                        log.info("Faux positif écarté : %s", k)
                        continue
                    rec["pending_since"] = time.time() - CFG["confirm_delay_s"] - 1
                    o = again
                    now = time.time()
            consider(st, t, k, o, now)
        time.sleep(random.uniform(0.4, 1.2) if tier == 0 else random.uniform(0.8, 2.0))

    def run_tier(tier):
        pages = [t for t in all_page_targets(st) if tier_of(t) == tier and target_id(t) not in done]
        if tier == 0:
            random.shuffle(pages)
            pages.sort(key=lambda t: 1 if t.get("bundle") else 0)  # consoles seules d'abord, puis packs
        else:
            pages.sort(key=lambda t: st["checked"].get(target_id(t), 0))  # rotation : les plus anciennes d'abord
        for t in pages:
            if tier > 0 and time.time() >= deadline:
                stats["skipped"] += 1
                log.info("BILAN_SKIP %s | %s | %s", t["site"], t.get("model"), t.get("name") or t["url"])
                continue
            process(t)

    for tier in (0, 1, 2, 3):
        if tier > 0 and time.time() >= deadline:
            break
        run_tier(tier)
        if tier > 0 and time.time() >= deadline:
            break
        discover_lists(st, tier, deadline if tier > 0 else None)
        run_tier(tier)  # fiches nouvellement découvertes
    ok, bad = stats["ok"], stats["bad"]
    st["last_cycle"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["last_ok"] = ok
    st["last_bad"] = bad
    st["last_skipped"] = stats["skipped"]
    save_state(st)
    n_in = sum(1 for r in st["offers"].values() if isinstance(r, dict) and r.get("status") == "in")
    log.info(
        "Passe terminée : %d pages OK, %d erreurs, %d offres en stock, %d fiche(s) reportée(s), durée %.0f s",
        ok, bad, n_in, stats["skipped"], time.time() - started,
    )
    return ok, bad


def announce_if_needed(st):
    """Une seule fois, quand aucun état antérieur n'a encore été annoncé."""
    if st.get("github_announced"):
        return
    # Enregistré avant l'envoi : un plantage après un envoi réussi ne renvoie pas le message.
    st["github_announced"] = True
    save_state(st)
    if tg_send(INIT_MSG):
        log.info("Message d'activation envoyé")
        return
    st["github_announced"] = False
    save_state(st)
    log.error("Message d'activation non envoyé, nouvel essai au prochain passage")


def main():
    if "--once" not in sys.argv:
        print("Usage : python monitor.py --once", file=sys.stderr)
        return 2
    if not TOKEN:
        log.error("TELEGRAM_BOT_TOKEN absent : les messages ne seront pas envoyés, la vérification des sites continue")
    st = load_state()
    try:
        run_cycle(st)
        announce_if_needed(st)
    finally:
        try:
            from browser import close_browser
            close_browser()
        except Exception as e:
            log.warning("Fermeture du navigateur : %s", scrub(e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
