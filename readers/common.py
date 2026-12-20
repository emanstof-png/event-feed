import re, json, threading, time, requests
from datetime import date, datetime, timedelta
from urllib import robotparser
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/New_York")
USER_AGENT = "event-feed/1.0 (public events calendar reader)"   # our own name, on every request (SPEC W3)
ROBOTS_TOKEN = "event-feed"                                       # the name robots.txt rules are matched against
UA = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
REFUSED_STATUSES = (401, 403, 429)   # SPEC "Refused": one request, no retry, no other route
PAUSE_SECONDS = 1.0                  # minimum gap between two requests to the same host (tests set it to 0)
RETRY_BACKOFF = 2.0                  # wait before the one retry after a 5xx or a timeout (tests set it to 0)


class Refused(Exception):
    """The site said keep out without a request being made: robots.txt disallows the page.
    (A refusing HTTP answer, 401 / 403 / 429, raises requests.HTTPError as before; see is_refused.)"""
    def __init__(self, url, reason="robots.txt keep-out"):
        super().__init__(f"{reason}: {url}")
        self.url, self.reason, self.status = url, reason, None


def is_refused(exc):
    """True for a refusal: robots.txt keep-out, or an HTTP 401, 403 or 429 answer."""
    if isinstance(exc, Refused):
        return True
    return getattr(getattr(exc, "response", None), "status_code", None) in REFUSED_STATUSES


def today():
    return datetime.now(TZ).date()

def window(days=21):
    t = today()
    return t, t + timedelta(days=days)


# ---- one honest request: robots.txt first, a pause per host, one retry for outages ----

_lock = threading.Lock()
_next_slot = {}      # host -> earliest time (time.monotonic) the next request to it may start
_ROBOTS = {}         # host -> RobotFileParser, or None when the site has no usable robots.txt (everything allowed)
_robots_locks = {}   # host -> lock, so one thread reads a host's robots.txt while other hosts go on


def _honest(headers):
    """Caller's headers on top of ours, but the User-Agent is always our own."""
    h = {**UA, **{k: v for k, v in (headers or {}).items() if k.lower() != "user-agent"}}
    h["User-Agent"] = USER_AGENT
    return h


def _pause(host):
    """Space requests to one host at least PAUSE_SECONDS apart. Slots are handed out under the lock,
    the waiting happens outside it, so other hosts are never held up."""
    with _lock:
        now = time.monotonic()
        slot = max(now, _next_slot.get(host, 0.0))
        _next_slot[host] = slot + PAUSE_SECONDS
    if slot > now:
        time.sleep(slot - now)


def _load_robots(scheme, netloc, timeout):
    """The host's robots.txt as a parser, or None (missing, 4xx, 5xx, unreadable: everything allowed)."""
    _pause(netloc)
    try:
        r = requests.get(f"{scheme}://{netloc}/robots.txt", headers=_honest(None), timeout=min(timeout, 15))
        if r.status_code != 200:
            return None
        rp = robotparser.RobotFileParser()
        rp.parse((r.text or "")[:500000].splitlines())
        rp.modified()
        return rp
    except Exception:
        return None


def robots_allows(url, timeout=30):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc or p.path == "/robots.txt":
        return True
    host = p.netloc.lower()
    with _lock:
        hl = _robots_locks.setdefault(host, threading.Lock())
    with hl:
        if host not in _ROBOTS:
            _ROBOTS[host] = _load_robots(p.scheme, host, timeout)
        rp = _ROBOTS[host]
    return True if rp is None else rp.can_fetch(ROBOTS_TOKEN, url)


def _send(url, headers, timeout, post=False, **kw):
    """The one place a request leaves this code. A disallowed page is not requested at all (Refused).
    A 401, 403 or 429 answer gets exactly one request: no retry, no other route. A 5xx, a timeout or a
    connection error gets one retry, then is raised as an error (never as a refusal)."""
    if not robots_allows(url, timeout):
        raise Refused(url)
    host, h = urlparse(url).netloc.lower(), _honest(headers)
    send = requests.post if post else requests.get
    for attempt in (1, 2):
        _pause(host)
        try:
            r = send(url, headers=h, timeout=timeout, **kw)
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise
        else:
            if not (500 <= r.status_code <= 599) or attempt == 2:
                r.raise_for_status()
                return r
        if RETRY_BACKOFF > 0:
            time.sleep(RETRY_BACKOFF)


def get(url, **kw):
    """GET under our own name (readers.common.USER_AGENT), plain requests. See _send for the rules."""
    timeout = kw.pop("timeout", 30)
    headers = kw.pop("headers", None)
    return _send(url, headers, timeout, **kw)

def request(url, method="GET", data=None, multipart=None, headers=None, timeout=30):
    """POST / multipart replay of a widget's data call (SPEC_SPEED Phase 1). GET goes through get()."""
    headers = headers or {}
    if isinstance(data, str):   # a captured form string: send it as a form (sets the form Content-Type)
        from urllib.parse import parse_qsl
        data = dict(parse_qsl(data, keep_blank_values=True))
    if method == "GET" and not multipart:
        return get(url, headers=headers, timeout=timeout)
    if multipart is not None:   # requests builds the boundary
        return _send(url, headers, timeout, post=True, files={k: (None, v) for k, v in multipart.items()})
    return _send(url, headers, timeout, post=True, data=data)


def event(date_s, title, source, time_s="", venue="", link="", desc=""):
    return {"date": date_s, "time": time_s, "title": re.sub(r"\s+", " ", title or "").strip()[:200], "venue": venue.strip()[:120],
            "link": link, "source": source, "desc": clean_text(desc)[:600]}

def clean_text(x):
    import html as _h
    x = re.sub(r"<[^>]+>", " ", str(x or ""))
    return re.sub(r"\s+", " ", _h.unescape(x)).strip()

def in_window(ev, days=21):
    lo, hi = window(days)
    try:
        d = date.fromisoformat(ev["date"])
    except Exception:
        return False
    return lo <= d <= hi

def dedupe(events):
    seen, out = set(), []
    for e in events:
        k = (e["date"], re.sub(r"\W+", "", e["title"].lower())[:40])
        if k not in seen:
            seen.add(k); out.append(e)
    return out
