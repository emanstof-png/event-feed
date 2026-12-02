"""browser.py: one honest headless Chromium page, shared by methods 6 and 7.

render(url) -> (status, text, note). Never raises.
The browser says what it is: user agent common.UA, no stealth, no faked headers, no cookies carried in.
A page robots.txt keeps out is never opened. A refusal is never retried or waited out.
"""
import time
from common import UA, allowed

LOAD_MS = 20000       # page load limit
SETTLE = 30           # seconds after load to wait for the text to stop growing
CAP = 45              # whole call, seconds
SAME = 3              # text length the same this many seconds in a row = done
SKIP = ("image", "media", "font")
REFUSED_CODES = (401, 403, 429, 503)
CHALLENGE = ("just a moment", "checking your browser", "access denied", "attention required",
             "verify you are human")
SHORT = 3000          # a refusal page is short


def refused(status, text):
    """True when the site said no: a refusal code, or a short challenge page."""
    if status in REFUSED_CODES:
        return True
    low = text.lower()
    return len(text) < SHORT and any(c in low for c in CHALLENGE)


def _route(route):
    """Skip images, media and fonts; never load a page or frame robots.txt keeps out."""
    req = route.request
    if req.resource_type in SKIP:
        return route.abort()
    if req.resource_type == "document" and req.url.startswith("http") and not allowed(req.url):
        return route.abort()
    route.continue_()


def _text(page):
    """Visible text of the page and of every frame in it, one block per frame."""
    blocks = []
    for frame in page.frames:
        try:
            t = frame.evaluate("document.body ? document.body.innerText : ''")
        except Exception:
            continue
        if t and t.strip():
            blocks.append(t.strip())
    return "\n\n".join(blocks)


def render(url):
    if not allowed(url):
        return None, "", "keep out (robots.txt)"
    start = time.time()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None, "", "browser missing (run setup_browser.sh)"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                context = browser.new_context(user_agent=UA)
                context.route("**/*", _route)
                page = context.new_page()
                page.set_default_timeout(5000)
                response = page.goto(url, wait_until="domcontentloaded", timeout=LOAD_MS)
                status = response.status if response else None
                stop, last, same = min(time.time() + SETTLE, start + CAP), -1, 0
                text = _text(page)
                scrolled = False
                while time.time() < stop and same < SAME:
                    page.wait_for_timeout(1000)     # the page keeps loading while we wait (time.sleep froze it)
                    if not scrolled:                # once, after the first second: frames that load when seen
                        scrolled = True
                        try:
                            page.evaluate("window.scrollTo(0, document.body ? document.body.scrollHeight : 0)")
                        except Exception:
                            pass
                    text = _text(page)
                    same = same + 1 if len(text) == last else 0
                    last = len(text)
                return status, text, ""
            finally:
                browser.close()
    except Exception as e:
        reason = (str(e).strip().splitlines() or [type(e).__name__])[0][:120]
        return None, "", "browser error: " + reason
