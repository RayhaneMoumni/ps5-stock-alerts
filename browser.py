"""Accès Playwright, surtout pour Cdiscount.

L'API sync de Playwright est liée au thread qui l'a démarrée : tout (démarrage,
pages, fermeture) tourne donc dans UN thread dédié et durable. fetch_browser()
lui envoie les requêtes par une file et attend avec un plafond global ; si le
thread bloque, on tue Chromium/node et on repart avec un nouveau thread.
"""
import os, threading, time, logging, subprocess, queue

log = logging.getLogger("ps5")
MIN_GAP_S = 3.0
LAUNCH_TIMEOUT_S = 40
CLOSE_TIMEOUT_S = 5

_mgr_lock = threading.Lock()   # protège _worker (court, jamais tenu pendant une page)
_call_lock = threading.Lock()  # une page à la fois
_worker = None


class BrowserResponse:
    def __init__(self, url, status_code, text):
        self.url = url
        self.status_code = status_code
        self.text = text or ""


def _child_pids(root=None):
    found = set()

    def walk(pid):
        try:
            out = subprocess.check_output(["pgrep", "-P", str(pid)], text=True, timeout=2)
        except Exception:
            return
        for line in out.split():
            try:
                c = int(line)
            except ValueError:
                continue
            if c not in found:
                found.add(c)
                walk(c)

    walk(root or os.getpid())
    return found


def _kill_pids(pids, sig):
    for pid in list(pids):
        try:
            os.kill(pid, sig)
        except OSError:
            pass


def _kill_all_children():
    pids = _child_pids()
    _kill_pids(pids, 15)
    time.sleep(0.3)
    _kill_pids(pids, 9)


class _Worker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="playwright")
        self.q = queue.Queue()
        self.dead = False
        self.pw = self.browser = self.ctx = None
        self.last = 0.0

    # --- tout ce qui suit tourne dans le thread du worker ---
    def _ensure(self):
        if self.ctx is not None:
            return
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
            timeout=LAUNCH_TIMEOUT_S * 1000,
        )
        self.ctx = self.browser.new_context(
            locale="fr-FR", timezone_id="Europe/Paris",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1366, "height": 768},
        )
        log.info("Navigateur Playwright démarré")

    def _close(self):
        for obj, meth in ((self.ctx, "close"), (self.browser, "close"), (self.pw, "stop")):
            if obj is None:
                continue
            try:
                getattr(obj, meth)()
            except Exception:
                pass
        self.pw = self.browser = self.ctx = None

    def _fetch(self, url, timeout, wait_ms):
        self._ensure()
        gap = MIN_GAP_S - (time.time() - self.last)
        if gap > 0:
            time.sleep(min(gap, MIN_GAP_S))
        page = self.ctx.new_page()
        timeout_ms = int(timeout * 1000)
        page.set_default_timeout(timeout_ms)
        page.set_default_navigation_timeout(timeout_ms)
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(wait_ms)
            text = page.evaluate("() => document.documentElement ? document.documentElement.outerHTML : ''")
            status = resp.status if resp is not None else 0
            self.last = time.time()
            return BrowserResponse(page.url, status, text)
        finally:
            try:
                page.close()
            except Exception:
                pass

    def run(self):
        while True:
            job = self.q.get()
            if job is None:
                self._close()
                return
            url, timeout, wait_ms, box, done = job
            try:
                box["out"] = self._fetch(url, timeout, wait_ms)
            except Exception as e:
                box["err"] = e
                if not self.dead:
                    log.warning("Playwright: échec sur une page, navigateur relancé")
                self._close()
            done.set()
            if self.dead:
                self._close()
                return


def _get_worker():
    global _worker
    with _mgr_lock:
        if _worker is None or _worker.dead or not _worker.is_alive():
            _worker = _Worker()
            _worker.start()
        return _worker


def _abandon(w):
    """Le worker est bloqué : on le marque mort et on tue Chromium/node."""
    global _worker
    with _mgr_lock:
        w.dead = True
        if _worker is w:
            _worker = None
    _kill_all_children()


def close_browser():
    global _worker
    with _mgr_lock:
        w, _worker = _worker, None
    if w is None or not w.is_alive():
        return
    w.q.put(None)
    w.join(CLOSE_TIMEOUT_S)
    if w.is_alive():
        w.dead = True
        _kill_all_children()


def fetch_browser(url, timeout=35, wait_ms=2500, budget=None):
    """Charge une page avec un plafond global ; relance Chromium si ça dépasse ou plante."""
    budget = budget if budget is not None else max(int(timeout) + 15, 50)
    t0 = time.time()
    if not _call_lock.acquire(timeout=budget):
        raise TimeoutError("verrou Playwright indisponible")
    try:
        w = _get_worker()
        box, done = {}, threading.Event()
        w.q.put((url, timeout, wait_ms, box, done))
        remaining = budget - (time.time() - t0)
        if not done.wait(max(remaining, 1)):
            log.warning("Playwright bloqué au-delà de %ss, relance forcée", budget)
            _abandon(w)
            raise TimeoutError(f"délai Playwright dépassé ({budget}s)")
        if "err" in box:
            raise box["err"]
        if "out" not in box:
            raise RuntimeError("Playwright sans réponse")
        return box["out"]
    finally:
        _call_lock.release()
