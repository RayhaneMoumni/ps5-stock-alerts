import re, json, random, time, os, threading
from curl_cffi import requests
from bs4 import BeautifulSoup

HDRS = {"Accept-Language": "fr-FR,fr;q=0.9,en;q=0.5",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
IMPS = {
    "default": ["chrome", "safari", "firefox"],
    "fnac": ["safari", "firefox", "safari_ios", "chrome_android"],
    "darty": ["safari_ios", "edge", "chrome_android", "firefox"],
}

class FetchError(Exception):
    pass

def joybuy_blocked(r):
    """Page challenge JD/Joybuy (risk605) : inexploitable, à ne pas prendre pour du stock."""
    u = getattr(r, "url", "") or ""
    if "/user/risk/pic" in u or "redirectReason=risk" in u:
        return True
    head = (r.text or "")[:8000]
    return "Joybuy Risk Control" in head or "redirectReason=risk" in head

def _cfg_timeouts():
    try:
        c = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")))
        return (int(c.get("request_timeout_s", 20)),
                int(c.get("playwright_timeout_s", 35)),
                int(c.get("playwright_site_budget_s", 50)))
    except Exception:
        return 20, 35, 50

def _call_timeout(fn, seconds, label="requête"):
    """Exécute fn avec un plafond horloge, même si le client HTTP se bloque."""
    box = {}

    def work():
        try:
            box["r"] = fn()
        except Exception as e:
            box["e"] = e

    th = threading.Thread(target=work, daemon=True)
    th.start()
    th.join(seconds)
    if th.is_alive():
        raise FetchError(f"délai {label} dépassé ({int(seconds)}s)")
    if "e" in box:
        raise box["e"]
    return box.get("r")

def fetch(url, kind="default", timeout=None, tries=None):
    req_t, pw_t, pw_budget = _cfg_timeouts()
    if timeout is None:
        timeout = req_t
    if kind == "cdiscount":
        from browser import fetch_browser
        try:
            r = _call_timeout(
                lambda: fetch_browser(url, timeout=pw_t, budget=pw_budget),
                pw_budget + 5,
                "Playwright",
            )
        except Exception as e:
            raise FetchError(f"navigateur: {type(e).__name__}" + (f": {e}" if str(e) else ""))
        if r.status_code == 200 and len(r.text) > 20000 and "cdiscount.com" in (r.url or ""):
            return r
        raise FetchError(f"HTTP {r.status_code} (navigateur, {len(r.text)}o)")
    imps = list(IMPS.get(kind, IMPS["default"]))
    if kind in ("fnac", "darty"):
        random.shuffle(imps)
    if tries:
        imps = imps[:tries]
    last = None
    for imp in imps:
        try:
            def _get(imp=imp):
                kw = dict(impersonate=imp, timeout=timeout, headers=HDRS, allow_redirects=True)
                if kind == "amazon" or "amazon." in (url or ""):
                    # Demande une livraison en France (cookie glow sp-cdn), fiable sur DE/IT/ES.
                    kw["cookies"] = {"i18n-prefs": "EUR", "sp-cdn": '"L5Z9:FR"'}
                return requests.get(url, **kw)
            r = _call_timeout(_get, timeout + 5, f"HTTP {imp}")
        except Exception as e:
            last = str(e) if isinstance(e, FetchError) else type(e).__name__
            continue
        if r.status_code == 200 and len(r.text) > 5000:
            if kind == "playstation" and "ld+json" not in (r.text or ""):
                # PlayStation Direct renvoie parfois une page allégée sans données produit : on réessaie.
                last = "page PlayStation sans JSON-LD (réessai)"
                time.sleep(1)
                continue
            if kind.startswith("joybuy") and joybuy_blocked(r):
                last = "challenge anti-bot Joybuy (risk)"
                time.sleep(1)
                continue
            return r
        last = f"HTTP {r.status_code} ({imp}, {len(r.text)}o)"
        time.sleep(1)
    raise FetchError(last or "échec")

def price_from(txt):
    """'1 349,99 €' / '1.299,00 €' / '€1,094.99' / '649.99' -> float"""
    if txt is None:
        return None
    if isinstance(txt, (int, float)):
        return float(txt)
    t = re.sub(r"[\s\u00a0\u202f]", "", str(txt))
    t = t.replace("EUR", "").replace("€", "").replace("$", "")
    m = re.search(r"(\d{1,3}(?:[.,]\d{3})+[.,]\d{2}|\d+[.,]\d{2}|\d+)", t)
    if not m:
        return None
    raw = m.group(1)
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{2})", raw):
        return float(raw.replace(",", ""))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{2})", raw):
        return float(raw.replace(".", "").replace(",", "."))
    if "," in raw and "." not in raw:
        return float(raw.replace(",", "."))
    return float(raw)

def ld_products(soup):
    out = []
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(sc.string or "")
        except Exception:
            continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get("@type") == "Product":
                out.append(x)
    return out

def avail(a):
    return str(a or "").rsplit("/", 1)[-1]

# Chaque parseur renvoie une liste d'offres:
#   dict(key=str, in_stock=bool, price=float|None, seller=str|None, note=str|None)
# ou lève FetchError / ValueError si la page est inexploitable.

_AMAZON_CAPTCHA = re.compile(
    r"api-services-support@amazon|validateCaptcha|Saisissez les caractères|"
    r"Geben Sie die Zeichen|Inserisci i caratteri|Escribe los caracteres|"
    r"Typ de tekens|Enter the characters you see", re.I)

_AMAZON_UNAVAIL = re.compile(
    r"actuellement indisponible|derzeit nicht verf(?:ü|u)gbar|aktuell nicht verf(?:ü|u)gbar|"
    r"attualmente non disponibile|actualmente no disponible|"
    r"momenteel niet (?:verkrijgbaar|beschikbaar)|currently unavailable|"
    r"temporarily out of stock|vor(?:ü|u)bergehend nicht verf(?:ü|u)gbar", re.I)

_AMAZON_NOT_SHIP_FR = re.compile(
    r"ne peut pas (?:être |etre )?(?:expédié|expedie|livré|livre) en france|"
    r"n'est pas (?:livrable|disponible) en france|"
    r"kann nicht nach frankreich|"
    r"nicht nach frankreich (?:versendet|geliefert)|"
    r"nicht in das ausgew(?:ä|a)hlte land|"
    r"non pu(?:ò|o) essere spedito|"
    r"impossibile (?:spedire|consegnare) in francia|"
    r"no se puede enviar a francia|"
    r"no (?:está|esta) disponible para env[ií]o|"
    r"kan niet worden (?:verzonden|geleverd) naar frankrijk|"
    r"cannot be shipped to(?: your selected)?(?: location| france)?|"
    r"can'?t be shipped to|"
    r"does not ship to france|"
    r"not (?:available|eligible) (?:for delivery|in your (?:country|region|selected location)(?: or region)?)",
    re.I)

_AMAZON_FR_LOC = re.compile(r"\b(france|frankreich|francia|frankrijk)\b", re.I)
_AMAZON_SELLER = re.compile(
    r"amazon(\s|\.|$)|amazon eu|amazon\.fr|amazon\.de|amazon\.it|"
    r"amazon\.es|amazon\.nl|amazon\.com\.be", re.I)

AMAZON_HOSTS = {
    "www.amazon.de": ("Amazon Allemagne", "https://www.amazon.de"),
    "www.amazon.it": ("Amazon Italie", "https://www.amazon.it"),
    "www.amazon.es": ("Amazon Espagne", "https://www.amazon.es"),
    "www.amazon.nl": ("Amazon Pays-Bas", "https://www.amazon.nl"),
    "www.amazon.com.be": ("Amazon Belgique", "https://www.amazon.com.be"),
    "www.amazon.fr": ("Amazon.fr", "https://www.amazon.fr"),
}

def _amazon_host(url):
    m = re.search(r"https?://([^/]+)", url or "")
    return (m.group(1).lower() if m else "")

def _amazon_glow_text(s):
    bits = []
    for sel in ["#glow-ingress-block", "#nav-global-location-slot", "#glow-ingress-line1",
                "#glow-ingress-line2", "#deliveryBlockMessage", "#ddmDeliveryMessage",
                "#contextualIngressPt", "#unqualifiedBuyBox", "#qualifiedBuybox",
                "#deliveryBlock_feature_div"]:
        e = s.select_one(sel)
        if e:
            bits.append(e.get_text(" ", strip=True))
    return re.sub(r"\s+", " ", " ".join(bits))

def _amazon_official_seller(name):
    return bool(name and _AMAZON_SELLER.search(name.strip()))

def parse_amazon(r, cap):
    """Fiche Amazon.fr / boutiques EUR. N'alerte que si l'offre semble livrable en France."""
    t = r.text
    s = BeautifulSoup(t, "html.parser")
    if _AMAZON_CAPTCHA.search(t) or not s.select_one("#productTitle"):
        raise ValueError("page Amazon sans fiche produit (captcha/robot check ?)")
    cart = bool(s.select_one("#add-to-cart-button")) or bool(s.select_one("#buy-now-button"))
    avail_el = s.select_one("#availability") or s.select_one("#availabilityInsideBuyBox_feature_div")
    avail_txt = avail_el.get_text(" ", strip=True) if avail_el else ""
    unavailable = bool(s.select_one("#outOfStock")) or bool(_AMAZON_UNAVAIL.search(avail_txt))
    price = None
    # Uniquement le buy box réellement achetable, jamais les modules annexes (39 €, etc.).
    buybox = s.select_one("#qualifiedBuybox") or s.select_one("#desktop_buybox") or s.select_one("#buybox")
    if buybox and not (s.select_one("#unqualifiedBuyBox") or s.select_one("#unqualifiedBuyBox_feature_div")):
        for sel in ["#corePrice_feature_div .a-offscreen", "#corePriceDisplay_desktop_feature_div .a-offscreen",
                    "#apex_desktop .a-offscreen", ".a-price .a-offscreen"]:
            e = buybox.select_one(sel)
            if e and price_from(e.get_text()):
                price = price_from(e.get_text())
                break
    seller = None
    sp = s.select_one("#sellerProfileTriggerId")
    if sp and sp.get_text(strip=True):
        seller = sp.get_text(strip=True)[:60]
    if not seller:
        mi = s.select_one("#merchantInfoFeature_feature_div") or s.select_one("#shipsFromSoldBy_feature_div")
        if mi:
            txt = re.sub(r"\s+", " ", mi.get_text(" ", strip=True))
            seller = "Amazon" if _amazon_official_seller(txt) or re.search(r"(Vendeur|Verkauf durch|Sold by|Venduto da|Vendido por|Verkocht door)\s+Amazon", txt, re.I) else txt[-60:]
    for sel in ["#sellerProfileTriggerId", "#merchant-info",
                "#tabular-buybox .tabular-buybox-text[tabular-attribute-name] span"]:
        e = s.select_one(sel)
        if not seller and e and e.get_text(strip=True):
            seller = re.sub(r"\s+", " ", e.get_text(" ", strip=True))[:60]
            break
    glow = _amazon_glow_text(s)
    ships_blocked = bool(_AMAZON_NOT_SHIP_FR.search(t) or _AMAZON_NOT_SHIP_FR.search(glow))
    loc_fr = bool(_AMAZON_FR_LOC.search(glow))
    unqualified = bool(s.select_one("#unqualifiedBuyBox") or s.select_one("#unqualifiedBuyBox_feature_div"))
    official = _amazon_official_seller(seller or "")
    note = None
    if ships_blocked:
        in_stock = False
    elif unavailable:
        in_stock = False
    elif cart and not unavailable:
        if loc_fr:
            in_stock = True
        elif official:
            # NL/BE ignorent parfois le cookie de destination : Amazon EU livre en général en France.
            in_stock = True
            note = "Vérifiez la livraison en France"
        else:
            # Marketplace sans destination FR confirmée : trop risqué (livraison locale).
            in_stock = False
    else:
        in_stock = False
    if unqualified and not cart:
        in_stock = False
    return [dict(key="default", in_stock=in_stock, price=price,
                 seller=seller or ("Amazon ?" if in_stock else None), note=note)]

def parse_playstation(r, cap):
    t = r.text
    s = BeautifulSoup(t, "html.parser")
    prods = ld_products(s)
    if not prods:
        raise ValueError("fiche PlayStation sans JSON-LD")
    p = prods[0]
    offers = p.get("offers") if isinstance(p.get("offers"), dict) else {}
    price = price_from(offers.get("price"))
    # Le JSON-LD peut afficher InStock même en rupture: le texte "rupture" prime.
    # En revanche OutOfStock dans le JSON-LD (ou schema.org/OutOfStock) est fiable :
    # certains packs n'ont plus le bandeau "rupture de stock".
    out_markers = ("en rupture de stock", "actuellement indisponible", "prochaine sortie")
    text_out = any(m in t.lower() for m in out_markers)
    ld = avail(offers.get("availability"))
    if text_out or ld == "OutOfStock" or "schema.org/OutOfStock" in t:
        in_stock = False
    elif ld == "InStock":
        in_stock = True
    else:
        in_stock = False
    return [dict(key="default", in_stock=in_stock, price=price, seller="PlayStation Direct (Sony)")]

def parse_carrefour(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    prods = ld_products(s)
    if not prods:
        raise ValueError("fiche Carrefour sans JSON-LD")
    offs = (prods[0].get("offers") or {}).get("offers")
    if offs is None:
        o = prods[0].get("offers")
        offs = [o] if isinstance(o, dict) else []
    res = []
    for o in offs:
        seller = (o.get("seller") or {}).get("name") or "?"
        cond = avail(o.get("itemCondition"))
        res.append(dict(key=seller, in_stock=(avail(o.get("availability")) == "InStock" and cond in ("NewCondition", "")),
                        price=price_from(o.get("price")), seller=seller,
                        note="retrait Drive, stock selon magasin" if "Drive" in seller else None))
    if not res:
        # fiche encore en ligne mais sans offre (produit retiré des rayons)
        res = [dict(key="default", in_stock=False, price=None, seller=None)]
    return res

def parse_boulanger(r, cap):
    t = r.text
    s = BeautifulSoup(t, "html.parser")
    prods = [p for p in ld_products(s) if p.get("name")]
    if not prods:
        raise ValueError("fiche Boulanger sans JSON-LD produit")
    p = prods[0]
    name = p.get("name")
    offers = p.get("offers")
    price = None; in_stock = None
    if isinstance(offers, dict) and offers.get("@type") == "Offer":
        in_stock = avail(offers.get("availability")) == "InStock"
        price = price_from(offers.get("price"))
    else:
        # pas d'offre dans le JSON-LD: signaux visibles de la fiche
        rows = [e.get_text(strip=True) for e in s.select(".availabilities__row-subtitle")][:2]
        in_stock = bool(rows) and not all("indisponible" in x.lower() for x in rows)
        e = s.select_one(".price__current")
        price = price_from(e.get_text()) if e else None
    m = re.search(r"vendu et expédié par\s*(?:<[^>]+>)*\s*([^<]+)", t, re.I)
    mer = s.select_one(".merchant__name")
    seller = mer.get_text(strip=True) if mer else None
    return [dict(key="default", in_stock=bool(in_stock), price=price, seller=seller or "Boulanger ?")]

def parse_fnac(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    prods = ld_products(s)
    if not prods:
        raise ValueError("fiche Fnac sans JSON-LD")
    o = prods[0].get("offers")
    if isinstance(o, list):
        o = o[0] if o else None
    if not isinstance(o, dict):
        return [dict(key="default", in_stock=False, price=None, seller=None)]
    return [dict(key="default", in_stock=avail(o.get("availability")) == "InStock" and "New" in avail(o.get("itemCondition") or "NewCondition"),
                 price=price_from(o.get("price")), seller=(o.get("seller") or {}).get("name"))]

def _darty_microdata(s):
    """Bloc <div itemprop="offers"> de la buybox Darty : (disponibilité, prix, vendeur) ou None."""
    box = s.select_one('.product-price[itemprop="offers"]') or s.select_one('[itemtype$="schema.org/Offer"][itemprop="offers"]')
    if not box:
        return None
    def meta(name):
        e = box.find(attrs={"itemprop": name})
        if not e:
            return None
        return (e.get("content") or e.get("href") or e.get_text(strip=True) or "").strip() or None
    cond = avail(meta("itemCondition") or "NewCondition")
    return dict(avail=avail(meta("availability")), price=price_from(meta("price")),
                seller=meta("seller"), cond=cond)

def parse_darty(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    if not s.find(string=re.compile("Darty")) :
        raise ValueError("page Darty inattendue")
    md = _darty_microdata(s)  # lu avant de retirer les <script>/<style>
    cart = bool(s.select_one("[data-add-basket-item]"))
    for x in s(["script", "style"]):
        x.decompose()
    t = re.sub(r"\s+", " ", s.get_text(" ", strip=True))
    price = seller = None
    if md:
        price, seller = md["price"], md["seller"]
        if seller and seller.upper() == "DARTY":
            seller = "Darty"
        if md["avail"] in ("OutOfStock", "SoldOut", "Discontinued", "PreOrder", "BackOrder") or "Used" in md["cond"] or "Refurbished" in md["cond"]:
            return [dict(key="default", in_stock=False, price=price, seller=seller)]
    if price is None:
        m = re.search(r"([\d \u202f\u00a0]+(?:,\d{2})?)\s*€\s*État\s*Neuf\s*Vendu et expédié par\s*(.+?)\s+(?:\d[.,]\d+|Vendeur|Pays)", t)
        if m:
            price = price_from(m.group(1))
            seller = seller or m.group(2).strip()
    if seller is None:
        m2 = re.search(r"Vendu et expédié par\s*(Darty)\b", t)
        seller = "Darty" if m2 else None
    # Bouton panier mais prix/vendeur illisibles : on NE jette PAS, on alerte avec « prix non lu ».
    note = "Bouton panier présent mais prix illisible sur la page" if (cart and price is None) else None
    return [dict(key="default", in_stock=cart, price=price, seller=seller or "Darty ?", note=note)]

def parse_ldlc(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    prods = ld_products(s)
    if not prods:
        raise ValueError("fiche LDLC sans JSON-LD")
    o = prods[0].get("offers")
    if isinstance(o, list):
        o = o[0] if o else None
    if not isinstance(o, dict):
        raise ValueError("fiche LDLC sans offre")
    text = re.sub(r"\s+", " ", s.get_text(" ", strip=True))
    in_stock = avail(o.get("availability")) == "InStock" and "New" in avail(o.get("itemCondition") or "NewCondition")
    if re.search(r"\bRupture\b", text):
        in_stock = False
    return [dict(key="default", in_stock=in_stock, price=price_from(o.get("price")),
                 seller=(o.get("seller") or {}).get("name") or "LDLC")]

def parse_rueducommerce(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    prods = ld_products(s)
    if not prods:
        raise ValueError("fiche Rue du Commerce sans JSON-LD")
    offs = prods[0].get("offers")
    if isinstance(offs, dict) and offs.get("@type") == "AggregateOffer":
        offs = offs.get("offers") or []
    if isinstance(offs, dict):
        offs = [offs]
    res = []
    for o in offs or []:
        if not isinstance(o, dict):
            continue
        seller = (o.get("seller") or {}).get("name") or "Rue du Commerce"
        cond = avail(o.get("itemCondition"))
        res.append(dict(key=seller, in_stock=(avail(o.get("availability")) == "InStock" and cond in ("NewCondition", "")),
                        price=price_from(o.get("price")), seller=seller))
    if not res:
        res = [dict(key="default", in_stock=False, price=None, seller=None)]
    return res

def parse_cdiscount(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    title = (s.title.get_text(strip=True) if s.title else "")
    if "/l-1035001" in (r.url or "") or title.startswith("PS5 - Console Playstation 5"):
        raise ValueError("page Cdiscount catégorie, pas une fiche produit")
    short = title.split(" - Cdiscount")[0]
    if ACCESSORY_RE.search(short) or "reconditionn" in short.lower():
        raise ValueError("fiche Cdiscount accessoire ou reconditionnée")
    text = re.sub(r"\s+", " ", s.get_text(" ", strip=True))
    m = re.search(r"(\d[\d\s\u00a0]{0,6})\s*€\s*(\d{2})\s+Ajouter au panier", text)
    price = price_from(m.group(1).strip() + "," + m.group(2)) if m else None
    seller = None
    m2 = re.search(r"Vendu et expédié par\s+(.+?)(?:\s+Vendeur basé|\s+Retour|\s+Reprise|\s+Protection|\s+Produits similaires)", text)
    if m2:
        seller = m2.group(1).strip()[:60]
    out = bool(re.search(r"Actuellement indisponible|n'est plus disponible|Produit indisponible", text, re.I))
    in_stock = (not out) and price is not None
    return [dict(key=seller or "default", in_stock=in_stock, price=price, seller=seller)]

def parse_electrodepot(r, cap):
    s = BeautifulSoup(r.text, "html.parser")
    title = (s.title.get_text(strip=True) if s.title else "")
    if not looks_like_console_or_pack(title.split(" - Electro")[0]) and not looks_like_console_or_pack(title):
        # certains titres de fiche commencent par le nom produit
        h = s.select_one("h1")
        name = h.get_text(" ", strip=True) if h else title
        if not looks_like_console_or_pack(name):
            raise ValueError("fiche Electro Dépôt qui n'est pas une console/pack")
    prods = ld_products(s)
    if prods and isinstance(prods[0].get("offers"), dict):
        o = prods[0]["offers"]
        in_stock = avail(o.get("availability")) == "InStock" and "New" in avail(o.get("itemCondition") or "NewCondition")
        return [dict(key="default", in_stock=in_stock, price=price_from(o.get("price")), seller="Electro Dépôt")]
    text = re.sub(r"\s+", " ", s.get_text(" ", strip=True))
    price = None
    m = re.search(r"(\d[\d\s]{0,6}(?:,\d{2})?)\s*€", text)
    if m:
        price = price_from(m.group(1))
    in_stock = "ajouter au panier" in text.lower() and "indisponible" not in text.lower()
    return [dict(key="default", in_stock=in_stock, price=price, seller="Electro Dépôt")]

def _joybuy_offer_price(o):
    if not isinstance(o, dict):
        return None
    p = price_from(o.get("price"))
    if p is not None:
        return p
    spec = o.get("priceSpecification")
    if isinstance(spec, list) and spec:
        return price_from(spec[0].get("price") if isinstance(spec[0], dict) else None)
    if isinstance(spec, dict):
        return price_from(spec.get("price"))
    return None

def parse_joybuy(r, cap):
    """Fiche Joybuy.fr : stock et prix uniquement via le JSON-LD du produit principal."""
    if joybuy_blocked(r):
        raise FetchError("challenge anti-bot Joybuy (risk)")
    s = BeautifulSoup(r.text, "html.parser")
    title = (s.title.get_text(strip=True) if s.title else "")
    if re.search(r"introuvable|n'existe pas|/dp/undefined", r.text or "", re.I) and not ld_products(s):
        raise ValueError("fiche Joybuy introuvable")
    prods = ld_products(s)
    if not prods:
        raise ValueError("fiche Joybuy sans JSON-LD")
    name = prods[0].get("name") or title
    # Ne pas alerter sur une fiche Pro / accessoire qui aurait été ajoutée par erreur
    if classify_model(name) is None:
        raise ValueError("fiche Joybuy hors modèles (Pro ou hors sujet)")
    if not looks_like_console_or_pack(name) and not looks_like_console_or_pack(title.split("|")[0].strip()):
        raise ValueError("fiche Joybuy qui n'est pas une console/pack")
    o = prods[0].get("offers")
    if isinstance(o, list):
        o = o[0] if o else None
    if not isinstance(o, dict):
        raise ValueError("fiche Joybuy sans offre")
    status = avail(o.get("availability"))
    in_stock = status == "InStock"
    price = _joybuy_offer_price(o)
    seller = (o.get("seller") or {}).get("name") if isinstance(o.get("seller"), dict) else None
    return [dict(key=seller or "Joybuy", in_stock=in_stock, price=price, seller=seller or "Joybuy")]

def _joybuy_unescape(raw):
    try:
        return json.loads(f'"{raw}"')
    except Exception:
        return raw.replace('\\"', '"')

def joybuy_discover(r, known_urls):
    """Recherche Joybuy : titres + skuId dans le payload RSC, hors Pro / accessoires."""
    if joybuy_blocked(r):
        raise ValueError("challenge anti-bot Joybuy (risk)")
    text = (r.text or "").replace("\\" + '"', '"')
    known_skus = set()
    for u in known_urls:
        m = re.search(r"/dp/[^/]+/(\d+)", u)
        if m:
            known_skus.add(m.group(1))
    found = {}
    for m in re.finditer(
            r'"skuId":"(\d+)"([\s\S]{0,8000}?)itemTitleView":\{"title":"((?:[^"\\]|\\.)+)"',
            text):
        sku, mid, raw = m.group(1), m.group(2), m.group(3)
        if re.search(r'"skuId":"\d+"', mid):
            continue
        title = re.sub(r"\s+", " ", _joybuy_unescape(raw).strip())
        if not looks_like_console_or_pack(title):
            continue
        model = classify_model(title)
        if not model:
            continue
        if sku in known_skus:
            continue
        href = f"https://www.joybuy.fr/dp/x/{sku}"
        if href in known_urls:
            continue
        bundle = is_bundle_name(title)
        found[href] = dict(site="Joybuy", model=model, kind="joybuy", url=href, bundle=bundle,
                           includes=infer_includes(title) if bundle else "", name=title[:90])
        known_skus.add(sku)
    return found

PARSERS = {"amazon": parse_amazon, "playstation": parse_playstation, "carrefour": parse_carrefour,
           "boulanger": parse_boulanger, "fnac": parse_fnac, "darty": parse_darty,
           "ldlc": parse_ldlc, "rueducommerce": parse_rueducommerce, "cdiscount": parse_cdiscount,
           "electrodepot": parse_electrodepot, "joybuy": parse_joybuy}

def classify_model(text):
    """'standard', 'digital' ou None (Pro / hors sujet)."""
    t = text.lower()
    if re.search(r"\bps5\s*pro\b|\bplaystation\s*5\s*pro\b|\bédition pro\b|\bedition pro\b", t):
        return None
    tokens = re.findall(r"[a-zàâéèêëïîôùûüç]+", t)
    if "pro" in tokens and "ps5" in tokens:
        return None
    if "digit" in t or "numéri" in t or "numeri" in t:
        return "digital"
    return "standard"

# Termes d'accessoires / coques / packs sans console : à exclure des titres.
ACCESSORY_RE = re.compile(
    r"coque|cover|faceplate|face-?plate|skin|housse|sticker|autocollant|vinyle|"
    r"silicone|plaquette|film de protection|verre tremp|"
    r"support (console|vertical|horizontal)|stand vertical|\bstand\b|disc drive|lecteur de disque|socle vertical|"
    r"station de (re)?charge(?!.*console)|chargeur (?!.*console)|"
    r"casque|écouteur|ecouteur|volant|câble|cable|hub usb|"
    r"dissipateur|façade|facade|ventilo|ventilateur|"
    r"pochette|sacoche|sac de rangement|étui|etui|thumbstick|joystick|"
    r"accessoire|protection gaming|générique|generique|"
    r"lecteur (sony|détachable|detachable|amovible)|"
    r"manette only|pack manette(?!.*console)|"
    r"reconditionn|d'occasion|\boccasion\b|portable|portal|"
    r"triple pack|mettre?z? votre console|"
    r"ständer|staender|standfu(?:ss|ß)|wandhalter|halterung|kühler|kuehler|lüfter|luefter|"
    r"ladestation(?!.*konsole)|tasche|rucksack|disc-laufwerk|laufwerk für|"
    r"\bfunda\b|soporte vertical|base de carga|cargador (?!.*consola)|"
    r"supporto verticale|\bcustodia\b|ventilatore|"
    r"\bhouder\b|oplaadstation(?!.*console)|\bstandaard\b|"
    r"\bcase\b|\bbracket\b|cooling fan|\bfan\b|wandmontage",
    re.I,
)

# Un pack/console doit clairement désigner la machine, pas un accessoire « pour PS5 ».
CONSOLE_TITLE_RE = re.compile(
    r"^(pack console|pack playstation|pack ps5|pacchetto( console| ps5| playstation)?|"
    r"console (sony |playstation )?ps5|"
    r"console playstation 5|"
    r"console sony play.?station 5|"
    r"consola (est[aá]ndar |slim |playstation|ps5|standar )|"
    r"sony console play.?station 5|"
    r"sony (interactive entertainment )?play.?station 5|"
    r"sony ps5(\s|$)|"
    r"ps5([\s/]|$)|"
    r"playstation 5([\s\-]|$))",
    re.I,
)

def normalize_product_title(text):
    t = (text or "").replace("®", "").replace("™", "")
    t = re.sub(r"play\s*station\s*5", "playstation 5", t, flags=re.I)
    t = re.sub(r"playstation5", "playstation 5", t, flags=re.I)
    t = re.sub(r"playstation\s+consola\s+5", "playstation 5", t, flags=re.I)
    t = re.sub(r"playstation\s+ps5", "playstation 5", t, flags=re.I)
    t = re.sub(r"^playstation\s+sony\s+", "playstation 5 ", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip()
    # « Sony, Pack Console… » mais pas « Sony PS5 … »
    t = re.sub(r"^sony,\s+", "", t, flags=re.I)
    return t

def looks_like_console_or_pack(text):
    """Titre d'une fiche console PS5 neuve ou pack *incluant* la console."""
    raw = re.sub(r"\s+", " ", (text or "").strip())
    t = normalize_product_title(raw)
    if not re.search(r"ps5|playstation\s*5", t, re.I):
        return False
    if ACCESSORY_RE.search(t) or ACCESSORY_RE.search(raw):
        return False
    if not CONSOLE_TITLE_RE.match(t):
        return False
    # Evite « PlayStation 5 - manette DualSense » / accessoires au nom commençant par PS5 Slim …
    if not re.search(
            r"\b(konsole|console|consola|bundle|pack|pacchetto|chassis|édition|edition|"
            r"standardkonsole)\b|\b1\s*tb\b|\b825\b|digital[- ]edition",
            t, re.I):
        return False
    return True

def price_looks_like_console(price, bundle=False):
    """Écarte les accessoires mal typés : une PS5 neuve / un pack console est rarement sous 300 €."""
    if price is None:
        return True  # le plafond + règles vendeur s'appliquent ailleurs
    return price >= 300

def is_bundle_name(text):
    """Pack qui *inclut* la console PS5 + un extra (jeu, 2e manette, station…)."""
    if not looks_like_console_or_pack(text):
        return False
    t = text.lower()
    if re.search(r"\bpack\b|\bbundle\b|offre groupée", t):
        return True
    if re.search(r"\+\s*(astro|fortnite|fc\s*26|ghost|yotei|wolverine|call of duty|manette|jeu)", t):
        return True
    if re.search(r"2(\s*e|\s*ème)?\s*manette|2 manettes|deuxi[eè]me manette|station de (re)?charge", t):
        return True
    if re.search(r"2x\s*dualsense|2\s*dualsense|2 mandos|2 controller|inkl\.?\s*2x|\+\s*2\b", t):
        return True
    if re.search(r"astro bot|fortnite|fc\s*26|ea sports fc|ghost of y|wolverine|black ops", t):
        return True
    return False

_INCLUDES = [
    (r"2(\s*e|\s*ème)?\s*manette|2 manettes|deuxi[eè]me manette|2nd manette|2x\s*dualsense|2 mandos|2 controller", "2e manette DualSense"),
    (r"station de (re)?charge|station de rechargement", "station de charge"),
    (r"astro bot", "jeu Astro Bot"),
    (r"fortnite flowering", "contenu Fortnite Flowering Chaos"),
    (r"fortnite cobalt", "contenu Fortnite Cobalt Star"),
    (r"fortnite", "contenu Fortnite"),
    (r"ea sports fc\s*26|fc™?\s*26|\bfc 26\b", "jeu EA Sports FC 26"),
    (r"ghost of y[oōô]tei|yotei", "jeu Ghost of Yōtei"),
    (r"wolverine", "jeu Marvel's Wolverine"),
    (r"black ops 6|black ops® 6", "jeu Call of Duty Black Ops 6"),
    (r"modern warfare iii", "jeu Call of Duty Modern Warfare III"),
    (r"modern warfare ii", "jeu Call of Duty Modern Warfare II"),
    (r"spider-man 2|spiderman 2", "jeu Marvel's Spider-Man 2"),
    (r"god of war", "jeu God of War Ragnarök"),
    (r"death stranding", "jeu Death Stranding 2"),
    (r"demon'?s souls|demon’s souls", "jeu Demon's Souls"),
    (r"dualsense edge|hyperpop", "2e manette DualSense"),
    (r"playstation\s*plus|ps\s*plus", "abonnement PlayStation Plus"),
]

def infer_includes(text):
    t = (text or "").lower()
    bits = []
    for pat, lab in _INCLUDES:
        if re.search(pat, t) and lab not in bits:
            bits.append(lab)
    if re.search(r"\+\s*manette|et manette", t) and not any("manette" in b for b in bits):
        bits.append("manette DualSense édition limitée")
    return ", ".join(bits) or "contenu pack (voir la fiche)"

def _norm_url(site, href, base):
    if not href:
        return None
    href = href.split("#")[0]
    if href.startswith("//"):
        href = "https:" + href
    elif href.startswith("/"):
        href = base + href
    href = href.split("?")[0]
    return href

def boulanger_discover(r, known_urls):
    """Nouvelles fiches console / pack PS5 neuves (hors Pro) dans une liste Boulanger."""
    s = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in s.find_all("a", href=re.compile(r"/ref/\d+")):
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if not looks_like_console_or_pack(txt):
            continue
        model = classify_model(txt)
        if not model:
            continue
        ref = re.search(r"/ref/(\d+)", a["href"]).group(1)
        url = f"https://www.boulanger.com/ref/{ref}"
        if url in known_urls:
            continue
        found[url] = dict(site="Boulanger", model=model, kind="boulanger", url=url,
                          bundle=is_bundle_name(txt), includes=infer_includes(txt) if is_bundle_name(txt) else "",
                          name=txt[:90])
    return found

def playstation_discover(r, known_urls):
    s = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in s.find_all("a", href=True):
        href = a.get("href") or ""
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if "pdp-redirect" not in href and "/product/" not in href:
            continue
        label = txt or href
        if not looks_like_console_or_pack(label) and "bundle" not in href and "pack" not in label.lower():
            # liens image souvent sans texte : on les résoudra plus tard seulement s'ils ont pack/bundle dans l'URL ou un id pack
            if not re.search(r"bundle|fortnite|astro|fc-26|wolverine|cobalt|cod|yotei", href, re.I):
                continue
        if not txt:
            # pas de titre : on déduira au prochain cycle si on enregistre via redirect fetch ; on saute les ids console seules
            if re.search(r"PS5CONSOLEHB2OYE|PS5DIGITALKKBAEE|PS5PRO|PS5PROBASE|PS5PROCHAS", href):
                continue
        model = classify_model(txt or href)
        if model is None or re.search(r"PS5PRO", href, re.I):
            continue
        # On ne peut pas suivre /api/pdp-redirect de façon stable : on laisse de côté
        # les redirects sans chemin /product/ déjà connu. Les packs officiels sont en dur.
        url = href
        if href.startswith("/"):
            url = "https://www.playstation.com" + href.split("?")[0]
        if "/api/pdp-redirect/" in url:
            continue
        if url in known_urls:
            continue
        if not is_bundle_name(txt or url) and "/product/" not in url:
            continue
        if not is_bundle_name(txt or url):
            # page console seule déjà suivie par les URLs fixes
            continue
        found[url] = dict(site="PlayStation Direct", model=model, kind="playstation", url=url,
                          bundle=True, includes=infer_includes(txt or url), name=(txt or "Pack PlayStation")[:90])
    return found

def fnac_discover(r, known_urls):
    s = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in s.find_all("a", href=True):
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if not looks_like_console_or_pack(txt) and not is_bundle_name(txt):
            continue
        if not re.search(r"ps5|playstation", txt, re.I):
            continue
        model = classify_model(txt)
        if not model:
            continue
        href = _norm_url("Fnac", a["href"], "https://www.fnac.com")
        if not href or "/a" not in href or href in known_urls:
            continue
        if not re.search(r"/a\d+", href):
            continue
        bundle = is_bundle_name(txt)
        if not bundle and not re.search(r"console sony ps5", txt, re.I):
            continue
        found[href] = dict(site="Fnac", model=model, kind="fnac", url=href, bundle=bundle,
                           includes=infer_includes(txt) if bundle else "", name=txt[:90])
    return found

def darty_discover(r, known_urls):
    s = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in s.find_all("a", href=True):
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if not looks_like_console_or_pack(txt):
            continue
        model = classify_model(txt)
        if not model:
            continue
        href = _norm_url("Darty", a["href"], "https://www.darty.com")
        if not href or href in known_urls:
            continue
        if not re.search(r"/console_ps5/|/ref/MC", href):
            continue
        bundle = is_bundle_name(txt)
        found[href] = dict(site="Darty", model=model, kind="darty", url=href, bundle=bundle,
                           includes=infer_includes(txt) if bundle else "", name=txt[:90])
    return found

def carrefour_discover(r, known_urls):
    s = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in s.find_all("a", href=True):
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        href = _norm_url("Carrefour", a["href"], "https://www.carrefour.fr")
        if not href or "/p/" not in href or href in known_urls:
            continue
        if not looks_like_console_or_pack(txt):
            continue
        model = classify_model(txt)
        if not model:
            continue
        bundle = is_bundle_name(txt)
        found[href] = dict(site="Carrefour", model=model, kind="carrefour", url=href, bundle=bundle,
                           includes=infer_includes(txt) if bundle else "", name=txt[:90])
    return found

def _generic_discover(r, known_urls, site, kind, base, href_ok):
    s = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in s.find_all("a", href=True):
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if not looks_like_console_or_pack(txt):
            continue
        model = classify_model(txt)
        if not model:
            continue
        href = _norm_url(site, a["href"], base)
        if not href or href in known_urls or not href_ok(href):
            continue
        bundle = is_bundle_name(txt)
        found[href] = dict(site=site, model=model, kind=kind, url=href, bundle=bundle,
                           includes=infer_includes(txt) if bundle else "", name=txt[:90])
    return found

def ldlc_discover(r, known_urls):
    return _generic_discover(r, known_urls, "LDLC", "ldlc", "https://www.ldlc.com",
                             lambda h: "/fiche/PB" in h)

def rdc_discover(r, known_urls):
    return _generic_discover(r, known_urls, "Rue du Commerce", "rueducommerce", "https://www.rueducommerce.fr",
                             lambda h: "/p/" in h)

def cdiscount_discover(r, known_urls):
    return _generic_discover(r, known_urls, "Cdiscount", "cdiscount", "https://www.cdiscount.com",
                             lambda h: "/f-1035001-" in h and "recond" not in h.lower())

def electrodepot_discover(r, known_urls):
    return _generic_discover(r, known_urls, "Electro Dépôt", "electrodepot", "https://www.electrodepot.fr",
                             lambda h: h.startswith("https://www.electrodepot.fr/") and "/catalogsearch" not in h)

def amazon_discover(r, known_urls):
    """Recherche Amazon EUR : fiches console/packs, hors Pro et accessoires."""
    host = _amazon_host(getattr(r, "url", "") or "")
    meta = AMAZON_HOSTS.get(host)
    if not meta:
        return {}
    site, base = meta
    known_asins = set()
    for u in known_urls:
        if host in (u or "") or base.split("//")[1] in (u or ""):
            m = re.search(r"/dp/([A-Z0-9]{10})", u or "")
            if m:
                known_asins.add(m.group(1))
    found = {}
    html = r.text or ""
    items = list(re.finditer(r'role="listitem" data-asin="([A-Z0-9]{10})"', html))
    if not items:
        items = list(re.finditer(r'data-component-type="s-search-result"[^>]*data-asin="([A-Z0-9]{10})"|data-asin="([A-Z0-9]{10})"[^>]*data-component-type="s-search-result"', html))
    for i, m in enumerate(items):
        asin = next(g for g in m.groups() if g)
        if asin in known_asins:
            continue
        end = items[i + 1].start() if i + 1 < len(items) else min(len(html), m.end() + 12000)
        chunk = html[m.end():end]
        h2 = re.search(r"<h2[^>]*>([\s\S]*?)</h2>", chunk)
        title = re.sub(r"<[^>]+>", " ", h2.group(1) if h2 else "")
        title = re.sub(r"\s+", " ", title).strip()
        if not looks_like_console_or_pack(title):
            continue
        model = classify_model(title)
        if not model:
            continue
        href = f"{base}/dp/{asin}"
        if href in known_urls:
            continue
        bundle = is_bundle_name(title)
        found[href] = dict(site=site, model=model, kind="amazon", url=href, bundle=bundle,
                           includes=infer_includes(title) if bundle else "", name=title[:90])
        known_asins.add(asin)
    return found

DISCOVERERS = {
    "boulanger_list": ("boulanger", boulanger_discover),
    "playstation_list": ("playstation", playstation_discover),
    "fnac_list": ("fnac", fnac_discover),
    "darty_list": ("darty", darty_discover),
    "carrefour_list": ("carrefour", carrefour_discover),
    "ldlc_list": ("ldlc", ldlc_discover),
    "rdc_list": ("rueducommerce", rdc_discover),
    "cdiscount_list": ("cdiscount", cdiscount_discover),
    "electrodepot_list": ("electrodepot", electrodepot_discover),
    "joybuy_list": ("joybuy", joybuy_discover),
    "amazon_list": ("amazon", amazon_discover),
}
