"""Cibles surveillées. kind = nom du parseur dans parsers.py"""
MODELS = {
    "standard": "PS5 Standard (Slim, lecteur)",
    "digital": "PS5 Digital (Slim)",
}

def T(site, model, kind, url, bundle=False, includes="", name=""):
    d = dict(site=site, model=model, kind=kind, url=url)
    if bundle:
        d["bundle"] = True
        d["includes"] = includes
        d["name"] = name
    return d

TARGETS = [
    # --- Consoles seules ---
    T("Amazon.fr", "standard", "amazon", "https://www.amazon.fr/dp/B0FP2S1MNB"),
    T("Amazon.fr", "digital",  "amazon", "https://www.amazon.fr/dp/B0FN7ZG39D"),
    T("PlayStation Direct", "standard", "playstation", "https://www.playstation.com/fr-fr/ps5/1-tb-disc/"),
    T("PlayStation Direct", "digital",  "playstation", "https://www.playstation.com/fr-fr/ps5/digital-edition-825-gb/"),
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/console-ps5-slim-sony-0711719021247"),
    T("Carrefour", "digital",  "carrefour", "https://www.carrefour.fr/p/console-ps5-slim-edition-digital-sony-0711719577294"),
    T("Boulanger", "standard", "boulanger", "https://www.boulanger.com/ref/1231149"),
    T("Fnac", "standard", "fnac", "https://www.fnac.com/Console-Sony-PS5-Slim-Edition-Standard-Blanc-et-Noir/a22038413/w-4"),
    T("Fnac", "digital",  "fnac", "https://www.fnac.com/Console-Sony-PS5-Slim-Edition-Digital-Blanc/a21985466/w-4"),
    T("Darty", "standard", "darty", "https://www.darty.com/nav/achat/console_jeux/univers_ps5/console_ps5/sony_ps5_standard_e.html"),
    T("Darty", "digital",  "darty", "https://www.darty.com/nav/achat/console_jeux/univers_ps5/console_ps5/sony_ps5_digital_e.html"),

    # --- Packs Amazon.fr ---
    T("Amazon.fr", "standard", "amazon", "https://www.amazon.fr/dp/B0DXL6Z2X1", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Amazon.fr", "digital",  "amazon", "https://www.amazon.fr/dp/B0DXL5TWWR", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Amazon.fr", "standard", "amazon", "https://www.amazon.fr/dp/B0FS1ZYDRW", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Amazon.fr", "digital",  "amazon", "https://www.amazon.fr/dp/B0FS1ZJYXL", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("Amazon.fr", "standard", "amazon", "https://www.amazon.fr/dp/B0FX2VBNMF", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Amazon.fr", "digital",  "amazon", "https://www.amazon.fr/dp/B0FX33LHHD", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Amazon.fr", "standard", "amazon", "https://www.amazon.fr/dp/B0DK9RQ6RK", True, "contenu Fortnite Cobalt Star, 2e manette DualSense", "Pack Standard Fortnite Cobalt Star + 2 manettes"),


    # --- Amazon EUR (livraison possible vers la France ; pas amazon.co.uk / GBP / douane) ---
    T("Amazon Allemagne", "standard", "amazon", "https://www.amazon.de/dp/B0FP2S1MNB"),
    T("Amazon Allemagne", "digital",  "amazon", "https://www.amazon.de/dp/B0FN7ZG39D"),
    T("Amazon Allemagne", "standard", "amazon", "https://www.amazon.de/dp/B0DXL6Z2X1", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Amazon Allemagne", "digital",  "amazon", "https://www.amazon.de/dp/B0DXL5TWWR", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Amazon Allemagne", "standard", "amazon", "https://www.amazon.de/dp/B0FS1ZYDRW", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Amazon Allemagne", "digital",  "amazon", "https://www.amazon.de/dp/B0FS1ZJYXL", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("Amazon Allemagne", "standard", "amazon", "https://www.amazon.de/dp/B0FX2VBNMF", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Amazon Allemagne", "digital",  "amazon", "https://www.amazon.de/dp/B0FX33LHHD", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Amazon Allemagne", "standard", "amazon", "https://www.amazon.de/dp/B0DK9RQ6RK", True, "contenu Fortnite Cobalt Star, 2e manette DualSense", "Pack Standard Fortnite Cobalt Star + 2 manettes"),
    T("Amazon Allemagne", "standard", "amazon", "https://www.amazon.de/dp/B0FX5ZLTB3", True, "2e manette DualSense", "Pack Standard + 2e manette DualSense"),

    T("Amazon Italie", "standard", "amazon", "https://www.amazon.it/dp/B0FP2S1MNB"),
    T("Amazon Italie", "digital",  "amazon", "https://www.amazon.it/dp/B0FN7ZG39D"),
    T("Amazon Italie", "standard", "amazon", "https://www.amazon.it/dp/B0DXL6Z2X1", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Amazon Italie", "digital",  "amazon", "https://www.amazon.it/dp/B0DXL5TWWR", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Amazon Italie", "standard", "amazon", "https://www.amazon.it/dp/B0FS1ZYDRW", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Amazon Italie", "digital",  "amazon", "https://www.amazon.it/dp/B0FS1ZJYXL", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("Amazon Italie", "standard", "amazon", "https://www.amazon.it/dp/B0FX2VBNMF", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Amazon Italie", "digital",  "amazon", "https://www.amazon.it/dp/B0FX33LHHD", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Amazon Italie", "standard", "amazon", "https://www.amazon.it/dp/B0DK9RQ6RK", True, "contenu Fortnite Cobalt Star, 2e manette DualSense", "Pack Standard Fortnite Cobalt Star + 2 manettes"),
    T("Amazon Italie", "standard", "amazon", "https://www.amazon.it/dp/B0FX5ZLTB3", True, "2e manette DualSense", "Pack Standard + 2e manette DualSense"),

    T("Amazon Espagne", "standard", "amazon", "https://www.amazon.es/dp/B0FP2S1MNB"),
    T("Amazon Espagne", "digital",  "amazon", "https://www.amazon.es/dp/B0FN7ZG39D"),
    T("Amazon Espagne", "standard", "amazon", "https://www.amazon.es/dp/B0DXL6Z2X1", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Amazon Espagne", "digital",  "amazon", "https://www.amazon.es/dp/B0DXL5TWWR", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Amazon Espagne", "standard", "amazon", "https://www.amazon.es/dp/B0FS1ZYDRW", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Amazon Espagne", "digital",  "amazon", "https://www.amazon.es/dp/B0FS1ZJYXL", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("Amazon Espagne", "standard", "amazon", "https://www.amazon.es/dp/B0FX2VBNMF", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Amazon Espagne", "digital",  "amazon", "https://www.amazon.es/dp/B0FX33LHHD", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Amazon Espagne", "standard", "amazon", "https://www.amazon.es/dp/B0DK9RQ6RK", True, "contenu Fortnite Cobalt Star, 2e manette DualSense", "Pack Standard Fortnite Cobalt Star + 2 manettes"),
    T("Amazon Espagne", "standard", "amazon", "https://www.amazon.es/dp/B0FX5ZLTB3", True, "2e manette DualSense", "Pack Standard + 2e manette DualSense"),

    T("Amazon Pays-Bas", "standard", "amazon", "https://www.amazon.nl/dp/B0FP2S1MNB"),
    T("Amazon Pays-Bas", "digital",  "amazon", "https://www.amazon.nl/dp/B0FN7ZG39D"),
    T("Amazon Pays-Bas", "standard", "amazon", "https://www.amazon.nl/dp/B0DXL6Z2X1", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Amazon Pays-Bas", "digital",  "amazon", "https://www.amazon.nl/dp/B0DXL5TWWR", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Amazon Pays-Bas", "standard", "amazon", "https://www.amazon.nl/dp/B0FS1ZYDRW", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Amazon Pays-Bas", "digital",  "amazon", "https://www.amazon.nl/dp/B0FS1ZJYXL", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("Amazon Pays-Bas", "standard", "amazon", "https://www.amazon.nl/dp/B0FX2VBNMF", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Amazon Pays-Bas", "digital",  "amazon", "https://www.amazon.nl/dp/B0FX33LHHD", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Amazon Pays-Bas", "standard", "amazon", "https://www.amazon.nl/dp/B0DK9RQ6RK", True, "contenu Fortnite Cobalt Star, 2e manette DualSense", "Pack Standard Fortnite Cobalt Star + 2 manettes"),
    T("Amazon Pays-Bas", "standard", "amazon", "https://www.amazon.nl/dp/B0FX5ZLTB3", True, "2e manette DualSense", "Pack Standard + 2e manette DualSense"),

    T("Amazon Belgique", "standard", "amazon", "https://www.amazon.com.be/dp/B0FP2S1MNB"),
    T("Amazon Belgique", "digital",  "amazon", "https://www.amazon.com.be/dp/B0FN7ZG39D"),
    T("Amazon Belgique", "standard", "amazon", "https://www.amazon.com.be/dp/B0DXL6Z2X1", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Amazon Belgique", "digital",  "amazon", "https://www.amazon.com.be/dp/B0DXL5TWWR", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Amazon Belgique", "standard", "amazon", "https://www.amazon.com.be/dp/B0FX2VBNMF", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Amazon Belgique", "digital",  "amazon", "https://www.amazon.com.be/dp/B0FX33LHHD", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Amazon Belgique", "standard", "amazon", "https://www.amazon.com.be/dp/B0DK9RQ6RK", True, "contenu Fortnite Cobalt Star, 2e manette DualSense", "Pack Standard Fortnite Cobalt Star + 2 manettes"),
    T("Amazon Belgique", "standard", "amazon", "https://www.amazon.com.be/dp/B0FX5ZLTB3", True, "2e manette DualSense", "Pack Standard + 2e manette DualSense"),

    # --- Packs PlayStation Direct ---
    T("PlayStation Direct", "standard", "playstation", "https://www.playstation.com/fr-fr/ps5/1-tb-disc/product/ea-sports-fc-26-bundle/", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("PlayStation Direct", "standard", "playstation", "https://www.playstation.com/fr-fr/ps5/1-tb-disc/product/fortnite-flowering-chaos-bundle/", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("PlayStation Direct", "standard", "playstation", "https://www.playstation.com/fr-fr/ps5/ghost-of-yotei-limited-edition-bundle-black/product/astro-bot-bundle/", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("PlayStation Direct", "standard", "playstation", "https://www.playstation.com/fr-fr/ps5/ghost-of-yotei-limited-edition-bundle-black/product/call-of-duty-black-ops-6-bundle/", True, "jeu Call of Duty Black Ops 6", "Pack Standard + Black Ops 6"),
    T("PlayStation Direct", "digital", "playstation", "https://www.playstation.com/fr-fr/ps5/digital-edition-825-gb/product/ea-sports-fc-26-bundle/", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("PlayStation Direct", "digital", "playstation", "https://www.playstation.com/fr-fr/ps5/digital-edition-825-gb/product/fortnite-flowering-chaos-bundle/", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("PlayStation Direct", "digital", "playstation", "https://www.playstation.com/fr-fr/ps5/playstation-digital-edition-console-model-group-slim/product/astro-bot-bundle/", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("PlayStation Direct", "digital", "playstation", "https://www.playstation.com/fr-fr/ps5/playstation-digital-edition-console-model-group-slim/product/fortnite-cobalt-star-bundle/", True, "contenu Fortnite Cobalt Star", "Pack Digital + Fortnite Cobalt Star"),
    T("PlayStation Direct", "digital", "playstation", "https://www.playstation.com/fr-fr/ps5/playstation-digital-edition-console-model-group-slim/product/call-of-duty-black-ops-6-bundle/", True, "jeu Call of Duty Black Ops 6", "Pack Digital + Black Ops 6"),
    T("PlayStation Direct", "digital", "playstation", "https://www.playstation.com/fr-fr/ps5/digital-edition-825-gb/product/marvels-wolverine-battle-yellow-limited-edition-bundle/", True, "jeu Marvel's Wolverine, manette DualSense édition limitée", "Pack Digital édition limitée Wolverine"),

    # --- Packs Carrefour ---
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-ghost-of-yotei-sony-0711719599463", True, "jeu Ghost of Yōtei", "Pack Standard + Ghost of Yōtei"),
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-astro-bot-sony-0711719589037", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-fortnite-cobalt-star-sony-0711719593423", True, "contenu Fortnite Cobalt Star", "Pack Standard + Fortnite Cobalt Star"),
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-fortnite-flowering-chaos-sony-0711719021711", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-ea-sports-fc-26-sony-0711719021780", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Carrefour", "standard", "carrefour", "https://www.carrefour.fr/p/console-ps5-slim-2eme-manette-dualsense-sony-0711719581116", True, "2e manette DualSense", "Pack Standard + 2e manette DualSense"),
    T("Carrefour", "digital", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-edition-digital-astro-bot-sony-0711719589259", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Carrefour", "digital", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-edition-digital-fortnite-flowering-chaos-sony-0711719021735", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Carrefour", "digital", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-edition-digital-fortnite-cobalt-star-sony-0711719593560", True, "contenu Fortnite Cobalt Star", "Pack Digital + Fortnite Cobalt Star"),
    T("Carrefour", "digital", "carrefour", "https://www.carrefour.fr/p/pack-console-ps5-slim-edition-digital-ea-sports-fc-26-sony-0711719021872", True, "jeu EA Sports FC 26", "Pack Digital + EA Sports FC 26"),
    T("Carrefour", "digital", "carrefour", "https://www.carrefour.fr/p/console-ps5-slim-edition-digitale-2eme-manette-dualsense-sony-0711719581574", True, "2e manette DualSense", "Pack Digital + 2e manette DualSense"),

    # --- Packs Fnac ---
    T("Fnac", "standard", "fnac", "https://www.fnac.com/Pack-Console-Sony-edition-standard-PlayStation-5-modele-Slim-Astro-Bot/a21358989/w-4", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Fnac", "standard", "fnac", "https://www.fnac.com/Pack-Console-Sony-PS5-Slim-Standard-Fortnite-Flowering-Chaos-Edition-limitee-Blanc/a22217730/w-4", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Fnac", "digital", "fnac", "https://www.fnac.com/Console-Sony-PS5-Slim-Edition-Digitale-2eme-manette-DualSense-Blanc/a19325509/w-4", True, "2e manette DualSense", "Pack Digital + 2e manette DualSense"),
    T("Fnac", "digital", "fnac", "https://www.fnac.com/Pack-Console-Sony-PS5-Slim-Digital-Fortnite-Flowering-Chaos-Edition-limitee-Blanc/a22217729/w-4", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Fnac", "digital", "fnac", "https://www.fnac.com/Pack-Console-Sony-PS5-Slim-Edition-numerique-Jaune-combat-Edition-limitee-Marvel-s-Wolverine-Manette-sans-fil-Sony-DualSense-Jaune-combat-Edition-limitee-Marvel-s-Wolverine/a23525705/w-4", True, "jeu Marvel's Wolverine, manette DualSense édition limitée", "Pack Digital édition limitée Wolverine"),

    # --- Packs Darty ---
    T("Darty", "standard", "darty", "https://www.darty.com/nav/achat/console_jeux/univers_ps5/console_ps5/sony_ps5_std_astro.html", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Darty", "standard", "darty", "https://www.darty.com/nav/achat/console_jeux/univers_ps5/console_ps5/sony_ps5_std_e_fort.html", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Darty", "digital", "darty", "https://www.darty.com/nav/achat/console_jeux/univers_ps5/console_ps5/sony_ps5_dig_e_fort.html", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),

    # --- LDLC (consoles officielles, pas de pack console actuellement) ---
    T("LDLC", "standard", "ldlc", "https://www.ldlc.com/fiche/PB00583324.html"),
    T("LDLC", "digital",  "ldlc", "https://www.ldlc.com/fiche/PB00583327.html"),

    # --- Rue du Commerce ---
    T("Rue du Commerce", "standard", "rueducommerce", "https://www.rueducommerce.fr/p/r24060018688.html"),
    T("Rue du Commerce", "digital",  "rueducommerce", "https://www.rueducommerce.fr/p/r24085881416.html"),
    T("Rue du Commerce", "digital", "rueducommerce", "https://www.rueducommerce.fr/p/r25119247902.html", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),

    # --- Cdiscount (via navigateur ; packs qui incluent clairement la console) ---
    T("Cdiscount", "standard", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/console-playstation-5-edition-standard-modele-s/f-1035001-ps5stdchassise.html"),
    T("Cdiscount", "digital",  "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/console-playstation-5-edition-digitale-modele-s/f-1035001-ps5digchassise.html"),
    T("Cdiscount", "standard", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-standard-avec-lecteur-cd-console-play/f-1035001-hbps5stdastro.html", True, "jeu Astro Bot", "Pack Standard + Astro Bot"),
    T("Cdiscount", "standard", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-standard-avec-lecteur-cd-console-play/f-1035001-hbps5stdfc26.html", True, "jeu EA Sports FC 26", "Pack Standard + EA Sports FC 26"),
    T("Cdiscount", "standard", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-standard-avec-lecteur-cd-console-play/f-1035001-ps5stdfortnitev2.html", True, "contenu Fortnite Flowering Chaos", "Pack Standard + Fortnite Flowering Chaos"),
    T("Cdiscount", "standard", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-standard-avec-lecteur-cd-console-ps5/f-1035001-ps5stdgoy.html", True, "jeu Ghost of Yōtei", "Pack Standard + Ghost of Yōtei"),
    T("Cdiscount", "digital", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-digitale-sans-lecteur-cd-console-play/f-1035001-hbps5digastro.html", True, "jeu Astro Bot", "Pack Digital + Astro Bot"),
    T("Cdiscount", "digital", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-digitale-sans-lecteur-cd-console-play/f-1035001-hbps5digfc26.html", True, "jeu EA Sports FC 26", "Pack Digital + FC 26"),
    T("Cdiscount", "digital", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-digitale-sans-lecteur-cd-console-play/f-1035001-ps5digfortnitev2.html", True, "contenu Fortnite Flowering Chaos", "Pack Digital + Fortnite Flowering Chaos"),
    T("Cdiscount", "digital", "cdiscount", "https://www.cdiscount.com/jeux-pc-video-console/ps5/pack-ps5-digitale-sans-lecteur-cd-console-play/f-1035001-hbps5digslim2ds.html", True, "2e manette DualSense", "Pack Digital + 2e manette DualSense"),

    # --- Joybuy.fr (consoles + packs incluant la console ; Digital seule absente du catalogue actuel) ---
    T("Joybuy", "standard", "joybuy", "https://www.joybuy.fr/dp/x/10444396"),
    T("Joybuy", "standard", "joybuy", "https://www.joybuy.fr/dp/x/100039985558845", True, "2e manette DualSense Hyperpop", "Pack Standard + 2e manette DualSense Hyperpop"),
    T("Joybuy", "standard", "joybuy", "https://www.joybuy.fr/dp/x/100038880155973", True, "2e manette DualSense Edge, jeu God of War Ragnarök", "Pack Standard + DualSense Edge + God of War Ragnarök"),
    T("Joybuy", "standard", "joybuy", "https://www.joybuy.fr/dp/x/100040015177676", True, "2e manette DualSense Edge, jeu Death Stranding 2", "Pack Standard + DualSense Edge + Death Stranding 2"),
    T("Joybuy", "standard", "joybuy", "https://www.joybuy.fr/dp/x/100040035167659", True, "2e manette DualSense Edge, jeu Demon's Souls", "Pack Standard + DualSense Edge + Demon's Souls"),

    # --- Listes (détection de nouvelles fiches / packs, hors Pro) ---
    dict(site="Boulanger", model="*", kind="boulanger_list", url="https://www.boulanger.com/c/console-playstation-5"),
    dict(site="PlayStation Direct", model="*", kind="playstation_list", url="https://www.playstation.com/fr-fr/consoles/ps5/shop-all/"),
    dict(site="Fnac", model="*", kind="fnac_list", url="https://www.fnac.com/SearchResult/ResultList.aspx?SCat=0&Search=pack%20console%20PS5%20Slim"),
    dict(site="Darty", model="*", kind="darty_list", url="https://www.darty.com/nav/recherche?text=pack+ps5+slim"),
    dict(site="Carrefour", model="*", kind="carrefour_list", url="https://www.carrefour.fr/evenements/soldes/ps5"),
    dict(site="LDLC", model="*", kind="ldlc_list", url="https://www.ldlc.com/recherche/playstation%205%20slim/"),
    dict(site="Rue du Commerce", model="*", kind="rdc_list", url="https://www.rueducommerce.fr/r/70361/ps5/"),
    dict(site="Cdiscount", model="*", kind="cdiscount_list", url="https://www.cdiscount.com/search/10/ps5+slim+console.html"),
    dict(site="Electro Dépôt", model="*", kind="electrodepot_list", url="https://www.electrodepot.fr/catalogsearch/result/?q=console+playstation+5+slim"),
    dict(site="Joybuy", model="*", kind="joybuy_list", url="https://www.joybuy.fr/s?k=playstation+5+slim"),
    dict(site="Joybuy", model="*", kind="joybuy_list", url="https://www.joybuy.fr/s?k=playstation+5+digitale"),
    dict(site="Amazon Allemagne", model="*", kind="amazon_list", url="https://www.amazon.de/s?k=playstation+5+slim+konsole"),
    dict(site="Amazon Italie", model="*", kind="amazon_list", url="https://www.amazon.it/s?k=playstation+5+slim+console"),
    dict(site="Amazon Espagne", model="*", kind="amazon_list", url="https://www.amazon.es/s?k=playstation+5+slim+consola"),
    dict(site="Amazon Pays-Bas", model="*", kind="amazon_list", url="https://www.amazon.nl/s?k=playstation+5+slim+console"),
    dict(site="Amazon Belgique", model="*", kind="amazon_list", url="https://www.amazon.com.be/s?k=playstation+5+slim+console"),
]

UNSUPPORTED = {
    "Micromania": "bloqué par Incapsula/Imperva, même avec un navigateur réel",
    "E.Leclerc": "403 systématique, même avec un navigateur réel",
    "Cultura": "challenge Cloudflare (« Un instant… »), page produit illisible",
    "Auchan": "le prix et le stock n'apparaissent qu'après le choix d'un magasin (« Afficher le prix »)",
    "Rakuten.fr": "connexion refusée / erreur TLS, y compris avec un navigateur réel",
    "Ubaldi": "page captcha, aucun signal de stock fiable",
    "Intermarché": "page captcha (offres souvent en magasin seulement)",
    "Smartoys": "connexion refusée, y compris avec un navigateur réel",
    "Gamecash": "uniquement de l'occasion / reconditionné, pas de PS5 neuve",
    "TopAchat": "la recherche redirige vers l'accueil ; pas de fiche console stable trouvée",
}

# Recherche Amazon.fr des packs : les pages /s renvoient un défi 202, donc pas de scan de liste.
# Les boutiques DE/IT/ES/NL/BE ont un scan de liste (amazon_list). amazon.co.uk est volontairement exclu (GBP / douane).
UNSUPPORTED_LISTING = {
    "Amazon.fr": "la recherche /s est bloquée (HTTP 202) ; seules les fiches packs déjà repérées sont suivies",
}
