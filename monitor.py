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
        return "prix non lu"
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
        return (o.get("seller") or "").lower().startswith(("amazon", "playstation direct"))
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


def evaluate(t):
    """-> liste d'offres brutes (peut lever)"""
    r = fetch(t["url"], t["kind"])
    return PARSERS[t["kind"]](r, CFG["price_caps"].get(t["model"]))


def expand_targets(st, deadline):
    out = []
    already = {x["url"].split("?")[0] for x in TARGETS if not x["kind"].endswith("_list")}
    for t in TARGETS:
        if not t["kind"].endswith("_list"):
            out.append(t)
            continue
        if time.time() >= deadline:
            log.warning("Listes interrompues (plafond de passe), %s non parcourue", t["site"])
            log.info("BILAN_LISTE_SKIP %s", t["site"])
            continue
        disc_kind, fn = parsers.DISCOVERERS[t["kind"]]
        try:
            r = fetch(t["url"], disc_kind)
            found = fn(r, already)
            log.info("BILAN_LISTE_OK %s (%d nouvelle(s))", t["site"], len(found))
            for url, d in found.items():
                if d["model"] not in MODELS:
                    continue
                if url not in st.setdefault("discovered", {}):
                    log.info("Nouvelle fiche découverte chez %s : %s (%s)", d["site"], d.get("name"), url)
                st["discovered"][url] = d
                already.add(url)
        except Exception as e:
            log.warning("Liste %s : %s", t["site"], scrub(e))
            log.info("BILAN_LISTE_ERR %s | %s", t["site"], scrub(e))
    for key, d in list(st.get("discovered", {}).items()):
        if not isinstance(d, dict):
            continue
        if "url" not in d:
            # ancien format {name, model} (réf Boulanger)
            d = dict(
                site="Boulanger", model=d.get("model"), kind="boulanger",
                url=f"https://www.boulanger.com/ref/{key}", name=d.get("name", ""),
                bundle=False, includes="",
            )
            st["discovered"][key] = d
        if d.get("model") not in MODELS:
            continue
        out.append(d)
    return out


def run_cycle(st):
    started = time.time()
    budget = min(int(CFG.get("cycle_timeout_s", HARD_CAP_S)), HARD_CAP_S)
    deadline = started + budget
    targets = expand_targets(st, deadline)
    random.shuffle(targets)
    ok, bad = 0, 0
    skipped = []
    log.info("Passe : %d fiche(s), plafond %d s", len(targets), budget)
    for idx, t in enumerate(targets):
        if time.time() >= deadline:
            skipped = targets[idx:]
            log.warning(
                "Passe interrompue : plafond de %d s atteint, %d fiche(s) reportée(s) au passage suivant (%s)",
                budget,
                len(skipped),
                ", ".join(sorted({x["site"] for x in skipped})),
            )
            for s in skipped:
                log.info("BILAN_SKIP %s | %s | %s", s["site"], s.get("model"), s.get("name") or s["url"])
            break
        tid = target_id(t)
        label = item_label(t) if t.get("model") in MODELS else t.get("model") or ""
        try:
            offers = evaluate(t)
            st["errors"][tid] = 0
            ok += 1
            detail = ", ".join(
                f"{'en stock' if o['in_stock'] else 'hors stock'} {eur(o['price'])}"
                + (f" ({o.get('seller')})" if o.get("seller") else "")
                for o in offers
            )
            log.info("OK %s %s : %s", t["site"], label, detail or "aucune offre")
            log.info("BILAN_OK %s | %s | %s", t["site"], t.get("model"), detail or "aucune offre")
        except Exception as e:
            bad += 1
            n = st["errors"].get(tid, 0) + 1
            st["errors"][tid] = n
            log.warning("ERREUR %s %s : %s (x%d)", t["site"], t.get("model"), scrub(e), n)
            log.info("BILAN_ERR %s | %s | %s", t["site"], t.get("model"), scrub(e))
            if n == 40:
                tg_send(
                    f"⚠️ Je n'arrive plus à lire {html.escape(t['site'])} ({html.escape(label)}) "
                    "depuis un moment. Je continue sur les autres sites."
                )
            time.sleep(random.uniform(1, 3))
            continue
        now = time.time()
        cur = {}
        for o in offers:
            cur[f"{tid}|{o['key']}"] = o
        # offres disparues -> considérées hors stock
        for k in [k for k in st["offers"] if k.startswith(tid + "|") and k not in cur]:
            cur[k] = dict(key=k, in_stock=False, price=None, seller=st["offers"][k].get("seller"))
        for k, o in cur.items():
            consider(st, t, k, o, now)
        time.sleep(random.uniform(1.5, 4))
    st["last_cycle"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["last_ok"] = ok
    st["last_bad"] = bad
    st["last_skipped"] = len(skipped)
    save_state(st)
    n_in = sum(1 for r in st["offers"].values() if isinstance(r, dict) and r.get("status") == "in")
    log.info(
        "Passe terminée : %d pages OK, %d erreurs, %d offres en stock, %d fiche(s) reportée(s), durée %.0f s",
        ok, bad, n_in, len(skipped), time.time() - started,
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
