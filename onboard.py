#!/usr/bin/env python3
"""onboard.py: Onboarding, one org at a time (design approved by Eric, Nov 29). No secrets, no AI.

The order lives in this code so no agent can skip or reorder it:
  Step 1  Find the event page: crawl from the org's homepage and its column-B address, up to 2 clicks,
          following events/calendar links. Pages are scored by UPCOMING events, never by date strings
          (the old finder picked archives: AcademyHealth's "best page" was its past-events archive).
  Step 2  Confirm it: own site, linked from the org, at least 1 upcoming event, a list (2+ entries).
  Step 3  Try every method on that page, cheapest first, and RUN each one once:
          1 ical, 2 api, 3 rss, 4 jsonld, 5 html (page text), 6 xhr (hidden data call),
          7 recurring (schedule only), 8 browser. The first that returns an upcoming event that
          matches the event page wins. A feed whose events are not on the page does not win.
Writes one receipt per org to onboard/<list>/<slug>.json: the page, the four checks, every method
tried and what it returned, and up to 3 sample events. Whole pages are never stored.
The tag in the Sheet is written by onboard_apply.py from these receipts, never typed by an agent.

Verdicts: PROVEN (1+ upcoming matching event, code-confident), UNSURE (a candidate exists but code
is not sure: a Haiku review in chat reads the receipt), BLOCKED (the site refused us), EMPTY (the
event page loads but has no upcoming events), NEEDS_ERIC (no event page of its own, or wrong address).

Modes:
  python onboard.py --list thinktanks --names "Org A" "Org B"   Steps 1-3 for those orgs (default: rows with method none)
  python onboard.py --list thinktanks --test                    Steps 6-7: run each PROVEN row's tagged method once, mark it
  python onboard.py --list thinktanks --diagnose                Step 8: re-run Steps 1-3 for every row the last test did not mark OK
  python onboard.py --queue                                     read onboard/queue.json (how the GitHub job is triggered)
"""
import argparse, csv, json, os, re, signal, sys, time, traceback
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse, quote, parse_qs, urlunparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lists
from readers.common import get, request, TZ, USER_AGENT, Refused, REFUSED_STATUSES, is_refused, robots_allows

OUT = "onboard"
HORIZON = 120          # days ahead that count as "upcoming"
FEED_WINDOW = 90       # window passed to the feed readers
ORG_CAP = 180          # seconds per org: soft deadline checked between steps
HARD_CAP = 300         # seconds per org: hard stop (SIGALRM); the receipt says it timed out
MAX_FETCH = 14         # plain fetches per org in Step 1
UA = USER_AGENT        # our own name on every request, plain and browser (SPEC W3)

EVENTISH = re.compile(r"event|calendar|whats-?on|what-s-on|upcoming|schedule|programs?\b|programming|classes|workshops|"
                      r"meetups?|happenings|gatherings|sits|services|study|learning|tickets|sessions|sangha|practice|"
                      r"offerings|weekly|join|groups|retreats|courses|lectures|talks|seminars|worship|shabbat|minyan|"
                      r"meditat|classes|forums?|salons?|discussions?", re.I)
PASTISH = re.compile(r"past|archive|previous|recap|recording|video|podcast|/news|/blog|/press|/media|/publications?", re.I)
SKIP_HOST = re.compile(r"facebook|instagram|linkedin|twitter|x\.com|youtube|tiktok|pinterest|yelp|wikipedia|google\.com/maps|mailto:", re.I)
SKIP_FILE = re.compile(r"\.(pdf|jpe?g|png|gif|svg|zip|docx?|xlsx?|mp3|mp4|webp)(\?|$)", re.I)
PLATFORM = re.compile(r"(^|\.)(meetup\.com|eventbrite\.[a-z.]+|lu\.ma|luma\.com|partiful\.com)$", re.I)
CHALLENGE = re.compile(r"Just a moment|Verify you are human|Checking your browser|cf-chl|Attention Required|"
                       r"Performing security verification|verifies you are not a bot|Access denied|Request unsuccessful", re.I)
TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d\d))?\s?(am|pm|a\.m\.|p\.m\.)", re.I)
ICAL_HINT = re.compile(r"\.ics(\?|$)|^webcal:|ical=1|format=ical|/ical/?(\?|$)|outlook-ical", re.I)
NOT_TITLE = re.compile(r"^(read more|learn more|more info|details|register|rsvp|tickets?|buy tickets|sign up|view event|"
                       r"view details|add to calendar|share|watch|listen|see more|more|event details|join us)$", re.I)

MONTHS = {m: i for i, ms in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1) for m in [ms]}
WD = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_MON = r"(?P<mon>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
_WD = r"(?:(?P<wd>Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\.?,?\s+)?"
DATE_RES = [
    re.compile(_WD + _MON + r"\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(?P<year>20\d\d))?", re.I),
    re.compile(_WD + r"(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + _MON + r"(?:,?\s+(?P<year>20\d\d))?", re.I),
    re.compile(r"\b(?P<year>20\d\d)-(?P<m>\d\d)-(?P<day>\d\d)\b"),
    re.compile(r"\b(?P<m>\d{1,2})/(?P<day>\d{1,2})/(?P<year>20\d\d)\b"),
]
REC_RE = re.compile(
    r"(?:\b(?:every|each)\s+(?:other\s+)?(?P<d1>mon|tue|wed|thu|fri|sat|sun)[a-z]*"
    r"|\b(?P<ord>first|second|third|fourth|last|1st|2nd|3rd|4th)(?:\s+and\s+(?P<ord2>first|second|third|fourth|1st|2nd|3rd|4th))?\s+(?P<d2>mon|tue|wed|thu|fri|sat|sun)[a-z]*(?:\s+of\s+(?:each|every|the)\s+month)?"
    r"|\b(?P<d3>mon|tue|wed|thu|fri|sat|sun)[a-z]*days\b"
    r"|\b(?P<d4>mon|tue|wed|thu|fri|sat|sun)[a-z]*day\s+(?:mornings?|evenings?|nights?|afternoons?|at\s+\d))"
    r"[^.\n]{0,70}", re.I)
ORD = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "last": 4}


def today():
    return datetime.now(TZ).date()


def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")[:60]


def regdom(url_or_host):
    h = (urlparse(url_or_host).netloc if "//" in url_or_host else url_or_host).lower().split(":")[0]
    h = h[4:] if h.startswith("www.") else h
    p = h.split(".")
    if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in ("co", "org", "ac", "gov", "com", "net"):
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def canon(u):
    """Same page, same string: decode %2E, drop /index.php, lower host, no trailing slash, no fragment."""
    from urllib.parse import unquote
    p = urlparse(u.split("#")[0])
    path = re.sub(r"%2e", ".", p.path, flags=re.I).replace("/index.php/", "/").replace("/index.php", "/")
    return urlunparse((p.scheme, p.netloc.lower(), path.rstrip("/") or "/", "", p.query, ""))


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


# ---------------------------------------------------------------- dates and events in a page

def parse_dates(text):
    """Every date in the text: (date, how_sure) with how_sure 'year' (year printed), 'weekday'
    (no year but the weekday matches), or 'inferred' (no year, no weekday)."""
    t0, out = today(), []
    for rx in DATE_RES:
        for m in rx.finditer(text):
            g = m.groupdict()
            try:
                mon = int(g["m"]) if g.get("m") else MONTHS[g["mon"][:3].lower()]
                day = int(g["day"])
                if g.get("year"):
                    out.append((date(int(g["year"]), mon, day), "year", m.start())); continue
                cands = [date(y, mon, day) for y in (t0.year, t0.year + 1) if _ok(y, mon, day)]
                if g.get("wd"):
                    w = WD[g["wd"][:3].lower()]
                    cands = [c for c in cands if c.weekday() == w]
                    if cands:
                        c = min(cands, key=lambda c: abs((c - t0).days))
                        out.append((c, "weekday", m.start()))
                    continue
                c = next((c for c in cands if c >= t0 - timedelta(days=7)), None)
                if c:
                    out.append((c, "inferred", m.start()))
            except (KeyError, ValueError, TypeError):
                pass
    out.sort(key=lambda x: x[2])
    return [(d, how) for d, how, _ in out]


def _ok(y, m, d):
    try:
        date(y, m, d); return True
    except ValueError:
        return False


def upcoming(d):
    t0 = today()
    return t0 <= d <= t0 + timedelta(days=HORIZON)


def _soup(html):
    from bs4 import BeautifulSoup
    return BeautifulSoup(html or "", "lxml")


def visible_text(html):
    s = _soup(html)
    for t in s(["script", "style", "noscript", "svg", "template"]):
        t.decompose()
    return re.sub(r"\n\s*\n+", "\n", s.get_text("\n")).strip()


def _hhmm(text):
    m = TIME_RE.search(text or "")
    if not m:
        return ""
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3).lower()[0]
    if h > 12 or mi > 59:
        return ""
    h = h % 12 + (12 if ap == "p" else 0)
    return f"{h:02d}:{mi:02d}"


def events_from_html(html, base):
    """Event cards on a page, in code: the smallest blocks that hold a date, widened until they also
    hold a title. Returns dicts with date, how_sure, time, title, link, confident, upcoming.
    confident = a printed year or a matching weekday (or a time on the card), a real title, and a
    link or a time. Unconfident cards go to a Haiku review; they never become a tag on their own."""
    s = _soup((html or "")[:1_500_000])
    for t in s(["script", "style", "noscript", "svg", "template", "header", "footer", "nav"]):
        t.decompose()
    tags = ["article", "li", "tr", "div", "section", "p", "a", "span", "time", "td", "dd", "h2", "h3", "h4"]
    holders = []
    for el in s.find_all(tags):
        txt = el.get_text(" ", strip=True)
        if 6 <= len(txt) <= 700 and any(rx.search(txt) for rx in DATE_RES):
            holders.append(el)
    has_child = set()
    for h in holders:
        for p in h.parents:
            has_child.add(id(p))
    minimal = [h for h in holders if id(h) not in has_child]
    cards, seen = [], set()
    for el in minimal:
        card = el
        for _ in range(5):
            txt = card.get_text(" ", strip=True)
            rest = txt
            for rx in DATE_RES:
                rest = rx.sub(" ", rest)
            rest = TIME_RE.sub(" ", rest)
            if len(re.sub(r"[^A-Za-z]", "", rest)) >= 8 or card.parent is None or len(card.parent.get_text(" ", strip=True)) > 900:
                break
            card = card.parent
        if id(card) in seen:
            continue
        seen.add(id(card))
        cards.append(card)
    out, keys = [], set()
    for card in cards:
        txt = card.get_text(" ", strip=True)
        ds = parse_dates(txt)
        if not ds:
            continue
        rank = {"year": 0, "weekday": 1, "inferred": 2}
        d, how = min(ds, key=lambda x: rank[x[1]])   # first date among the surest ones on the card
        title, link = "", ""
        h = card.find(["h1", "h2", "h3", "h4", "h5", "h6"])
        if h and len(h.get_text(" ", strip=True)) >= 4:
            title = h.get_text(" ", strip=True)
            a = h.find("a", href=True) or (h.find_parent("a", href=True))
            link = a["href"] if a else ""
        if not title:
            best = None
            for a in card.find_all("a", href=True):
                at = a.get_text(" ", strip=True)
                if len(at) >= 6 and not NOT_TITLE.match(at) and not any(rx.fullmatch(at) for rx in DATE_RES):
                    if best is None or len(at) > len(best[0]):
                        best = (at, a["href"])
            if best:
                title, link = best
        if not title:
            for b in card.find_all(["strong", "b"]):
                bt = b.get_text(" ", strip=True)
                if len(re.sub(r"[^A-Za-z]", "", _strip_dates(bt))) >= 6:
                    title = bt; break
        if not title:
            lines = [_strip_dates(l).strip(" ,|-–") for l in card.get_text("\n").split("\n") if l.strip()]
            lines = [l for l in lines if len(re.sub(r"[^A-Za-z]", "", l)) >= 6 and not NOT_TITLE.match(l)]
            title = max(lines, key=len) if lines else ""
        if not link:
            a = card.find("a", href=True) or (card if card.name == "a" and card.get("href") else None) or card.find_parent("a", href=True)
            link = a["href"] if a else ""
        if link:
            link = urljoin(base, link)
        title = re.sub(r"\s+", " ", title).strip()[:160]
        tm = _hhmm(txt)
        k = (d, norm(title)[:30])
        if k in keys or not title:
            continue
        keys.add(k)
        conf = (how in ("year", "weekday") or bool(tm)) and len(norm(title)) >= 6 and (bool(link) or bool(tm))
        out.append({"date": d.isoformat(), "how_sure": how, "time": tm, "title": title, "link": link,
                    "confident": conf, "upcoming": upcoming(d)})
    return out


def _strip_dates(t):
    for rx in DATE_RES:
        t = rx.sub(" ", t)
    return re.sub(r"\s+", " ", TIME_RE.sub(" ", t)).strip()


def jsonld_upcoming(html, base):
    from readers.html import jsonld_events
    evs = jsonld_events(_soup(html), "x")
    out = []
    for e in evs:
        try:
            d = date.fromisoformat(e["date"][:10])
        except Exception:
            continue
        out.append({"date": d.isoformat(), "how_sure": "year", "time": e.get("time", ""), "title": e["title"],
                    "link": urljoin(base, e.get("link") or ""), "confident": bool(e["title"]), "upcoming": upcoming(d)})
    return out


def schedule_sentences(text):
    """'Every Thursday at 6:45pm', 'first and third Sundays', 'Wednesdays 7:30 PM' -> (quote, rule)."""
    out = []
    text = re.sub(r"[\s\u200b]+", " ", text or "")      # a schedule often spans lines: "Wednesday morning, / 10:30am"
    for m in REC_RE.finditer(text):
        q = re.sub(r"\s+", " ", m.group(0)).strip()
        tm = _hhmm(q)
        if m.group("d1") or m.group("d3") or m.group("d4"):
            day = (m.group("d1") or m.group("d3") or m.group("d4"))[:3].lower()
            rule = f"weekly; {day}; {tm}"
        else:
            ords = [ORD[m.group("ord").lower()]] + ([ORD[m.group("ord2").lower()]] if m.group("ord2") else [])
            rule = f"monthly; {','.join(str(o) for o in ords)} {m.group('d2')[:3].lower()}; {tm}"
        if tm:   # a schedule with no time is not enough to generate dates
            out.append((q[:160], rule))
    return out


# ---------------------------------------------------------------- fetching

def fetch(url):
    """Plain fetch under our own name (readers/common.get: robots.txt first, one retry for a 5xx or a timeout).
    Never raises. "outcome" says how it ended: "refused" (HTTP 401, 403 or 429, a robots.txt keep-out, or a
    challenge page: "blocked" is True), "error" (a 5xx, a timeout or any other failure to get a page) or "ok"."""
    rec = {"url": url, "final": url, "status": None, "blocked": False, "html": "", "error": "", "outcome": "ok"}
    kept_out = False
    try:
        r = get(url, timeout=25)
        rec.update(status=r.status_code, final=str(getattr(r, "url", url)), html=r.text or "")
    except Refused as e:
        kept_out = True
        rec["error"] = f"{type(e).__name__}: {e.reason}"[:160]
    except Exception as e:
        resp = getattr(e, "response", None)
        rec["status"] = getattr(resp, "status_code", None)
        rec["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        if resp is not None:
            try:
                rec["html"] = resp.text or ""
            except Exception:
                pass
    vis = visible_text(rec["html"])[:3000] if rec["html"] else ""
    rec["blocked"] = kept_out or rec["status"] in REFUSED_STATUSES or (len(vis) < 2500 and bool(CHALLENGE.search(vis)))
    rec["outcome"] = "refused" if rec["blocked"] else ("error" if rec["error"] or not rec["status"] or rec["status"] >= 400 else "ok")
    return rec


def stealth_fetch(url):
    """REMOVED ROUTE, kept only as a no-op. It never makes a request. tests/spec/test_O3.py still patches
    this name (monkeypatch.setattr needs it to exist), and that test may not be edited here.
    Delete this function together with that one line in the test."""
    return {"status": None, "html": "", "error": "stealth fetch removed", "blocked": True, "outcome": "error"}


class Browser:
    """One Chromium for the whole run. render() also keeps every JSON / ics / XML response with
    dates in it, which is how Step 3 finds a hidden data call."""
    def __init__(self):
        self.pw = self.b = None

    def _start(self):
        if self.b is None:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.b = self.pw.chromium.launch(headless=True)   # plain Chromium: no flags that hide it

    def render(self, url):
        rec = {"url": url, "final": url, "status": None, "blocked": False, "html": "", "frames": [], "calls": [], "error": "",
               "outcome": "error"}
        if not robots_allows(url):                  # robots.txt says keep out: the page is not opened at all
            rec.update(blocked=True, outcome="refused", error="Refused: robots.txt keep-out")
            return rec
        try:
            self._start()
        except Exception as e:
            rec["error"] = f"no browser: {type(e).__name__}: {e}"[:200]; return rec
        ctx = self.b.new_context(user_agent=UA, locale="en-US", viewport={"width": 1366, "height": 900})   # our own name, not a browser's
        page = ctx.new_page()
        page.set_default_timeout(15000)
        done = []                                   # only finished requests: a streaming response never ends
        page.on("requestfinished", lambda q: done.append(q))
        try:
            r = page.goto(url, wait_until="domcontentloaded", timeout=30000)
            rec["status"] = r.status if r else None
            for _ in range(3):
                page.wait_for_timeout(2500)
                page.mouse.wheel(0, 2500)
            try:
                page.wait_for_load_state("networkidle", timeout=6000)
            except Exception:
                pass
            rec["final"] = page.url
            rec["html"] = page.content()
            rec["frame_urls"] = [fr.url for fr in page.frames[1:10]]
            for fr in page.frames[1:6]:
                try:
                    rec["frames"].append(fr.content())
                except Exception:
                    pass
            t_cap = time.time() + 12
            for req in done[:250]:
                if time.time() > t_cap:
                    break
                try:
                    resp = req.response()
                    if resp is None:
                        continue
                    u = resp.url
                    if req.resource_type in ("image", "font", "stylesheet", "media", "script") or SKIP_HOST.search(u):
                        continue
                    ct = (resp.headers.get("content-type") or "").lower()
                    body = resp.body().decode("utf-8", "replace")
                    b = body.lstrip()[:20]
                    if len(body) < 300 or not ("json" in ct or "calendar" in ct or "xml" in ct or b.startswith(("{", "[", "BEGIN:VCALENDAR", "<?xml"))):
                        continue
                    if len(parse_dates(body[:200000])) < 1 and not re.search(r"20\d\d-\d\d-\d\d|1[789]\d{8}", body):
                        continue
                    rec["calls"].append({"url": u, "method": req.method, "post": req.post_data,
                                         "headers": {k: v for k, v in req.headers.items() if k.lower() in ("accept", "content-type", "x-requested-with", "referer")},
                                         "body": body[:300000]})
                except Exception:
                    pass
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        finally:
            try:
                ctx.close()
            except Exception:
                pass
        vis = visible_text(rec["html"])[:3000]
        rec["blocked"] = rec["status"] in REFUSED_STATUSES or (len(vis) < 2500 and bool(CHALLENGE.search(vis)))
        rec["outcome"] = "refused" if rec["blocked"] else ("error" if rec["error"] or not rec["html"] or (rec["status"] or 0) >= 400 else "ok")
        return rec

    def close(self):
        try:
            if self.b: self.b.close()
            if self.pw: self.pw.stop()
        except Exception:
            pass


def rendered_events(rend, base):
    evs = events_from_html(rend["html"], base)
    for fh in rend["frames"]:
        evs += events_from_html(fh, base)
    seen, out = set(), []
    for e in evs:
        k = (e["date"], norm(e["title"])[:30])
        if k not in seen:
            seen.add(k); out.append(e)
    return out


# ---------------------------------------------------------------- Step 1 and 2

def links_of(html, base, org_dom):
    s = _soup(html)
    out = []
    for a in s.find_all("a", href=True):
        u = urljoin(base, a["href"].strip()).split("#")[0]
        if not u.startswith("http") or SKIP_HOST.search(u) or SKIP_FILE.search(u):
            continue
        u = canon(u)
        if not u:
            continue
        host = urlparse(u).netloc.lower()
        own = regdom(host) == org_dom
        plat = bool(PLATFORM.search(host)) and len(urlparse(u).path.strip("/")) > 1
        if not (own or plat):
            continue
        text = a.get_text(" ", strip=True)[:80]
        path = urlparse(u).path
        if EVENTISH.search(text) or EVENTISH.search(path) or plat:
            if PASTISH.search(path) or PASTISH.search(text):
                continue
            out.append((u, text, own, plat))
    seen, res = set(), []
    for u, t, own, plat in out:
        if u not in seen:
            seen.add(u); res.append((u, t, own, plat))
    res.sort(key=lambda x: (not EVENTISH.search(urlparse(x[0]).path), x[3]))
    return res


def score(c):
    up = [e for e in c["events"] if e["upcoming"]]
    return (sum(e["confident"] for e in up), len(up), c["from_home"], bool(EVENTISH.search(urlparse(c["url"]).path)),
            not PASTISH.search(c["url"]))


def pinned_page(row, url, br, deadline, log):
    """Step 1 when the site walk already chose the event page (Eric, Nov 30): use that page, search nothing else.
    The walk's click path is the proof that the org links to it. Returns the same shape as find_page."""
    via = list(row.get("walk_path") or ["walk"])
    f = fetch(url)
    evs = events_from_html(f["html"], f["final"]) + jsonld_upcoming(f["html"], f["final"]) if f["html"] and not f["blocked"] else []
    c = {"url": f["final"] or url, "asked": url, "via": via, "from_home": bool(row.get("walk_path")), "own": True,
         "platform": bool(PLATFORM.search(urlparse(url).netloc)), "status": f["status"], "blocked": f["blocked"],
         "error": f["error"], "html": f["html"], "events": evs, "rendered": None}
    log(f"    pinned {url[:90]} -> {f['status']} blocked={f['blocked']} upcoming={sum(e['upcoming'] for e in evs)} (walk: {' > '.join(via)})")
    if not any(e["upcoming"] for e in c["events"]) and page_outcome(c) == "ok" and time.time() < deadline:   # only a page that loaded is opened in the browser: a refusal gets no second try, an outage no browser
        rend = br.render(url)
        c["rendered"] = rend
        if rend["html"] and not rend["blocked"]:
            c["events"] = rendered_events(rend, rend["final"])
            c["blocked"] = False
            if not c["html"]:
                c["status"] = rend["status"]
        log(f"    render pinned page -> {rend['status']} blocked={rend['blocked']} upcoming={sum(e['upcoming'] for e in c['events'])}")
    if any(e["upcoming"] for e in c["events"]):
        return c, [c], "found"
    if (c["status"] or 0) >= 500 and not (c["rendered"] or {}).get("html"):
        return None, [c], "unreachable"             # a 5xx answer is an outage, not an empty events page
    txt = visible_text((c["rendered"] or {}).get("html") or c["html"])
    if txt and schedule_sentences(txt):
        c["schedule"] = schedule_sentences(txt)
        return c, [c], "schedule only"
    if c["blocked"]:
        return None, [c], "blocked"
    if not c["html"] and not (c["rendered"] or {}).get("html"):
        return None, [c], "unreachable"
    return c, [c], "no upcoming"


def find_page(row, br, deadline, log):
    """Step 1. Returns (best_candidate_or_None, all_candidates, reason).
    If the site walk chose the page (row["event_page"]), that page is used and nothing else is searched."""
    if (row.get("event_page") or "").strip():
        return pinned_page(row, row["event_page"].strip(), br, deadline, log)
    given = row["url"].strip()
    gp = urlparse(given)
    org_dom = regdom(given)
    platform_org = bool(PLATFORM.search(gp.netloc))
    root = f"{gp.scheme}://{gp.netloc}/"
    cands, fetched = [], {}
    refused = set()                                # registered domains that refused a page: nothing more is asked of them in this walk

    def known(url):
        k = canon(url)
        return next((c for c in cands if canon(c["asked"]) == k or canon(c["url"]) == k), None)

    def follow(links, via0, from_home, n):
        """Credit every link that points at a page already fetched; fetch up to n new ones."""
        new = []
        for u, t, own, plat in links:
            if known(u) is not None:
                visit(u, via0 + [t or urlparse(u).path], from_home, own, plat)
            elif len(new) < n:
                c = visit(u, via0 + [t or urlparse(u).path], from_home, own, plat)
                if c: new.append(c)
        return new

    def visit(url, via, from_home, own, plat):
        prev = known(url)
        if prev is not None:                       # already fetched: a link from the homepage still counts
            if from_home and not prev["from_home"]:
                prev["from_home"], prev["via"] = True, via
            return None
        if regdom(url) in refused:                 # a page on this site was refused: no second try, by any address
            return None
        if len(fetched) >= MAX_FETCH or time.time() > deadline:
            return None
        f = fetch(url)
        fetched[url] = f
        if f["blocked"]:                           # fetch's "refused": HTTP 401 / 403 / 429, a robots.txt keep-out or a challenge page
            refused.update({regdom(url), regdom(f["final"] or url)})
        evs = events_from_html(f["html"], f["final"]) + jsonld_upcoming(f["html"], f["final"]) if f["html"] and not f["blocked"] else []
        c = {"url": f["final"] or url, "asked": url, "via": via, "from_home": from_home, "own": own, "platform": plat,
             "status": f["status"], "blocked": f["blocked"], "error": f["error"], "html": f["html"], "events": evs,
             "rendered": None}
        cands.append(c)
        log(f"    fetch {url[:90]} -> {f['status']} blocked={f['blocked']} upcoming={sum(e['upcoming'] for e in evs)}")
        return c

    if platform_org:
        visit(given, ["given (organizer page)"], True, True, True)
    else:
        home = visit(root, ["homepage"], True, True, False)
        if given.rstrip("/") != root.rstrip("/"):
            visit(given, ["given address"], False, True, False)
        lvl1 = []
        home_links = links_of(home["html"], home["url"], org_dom) if home and home["html"] and not home["blocked"] else []
        if home and not home_links and page_outcome(home) == "ok" and regdom(root) not in refused and time.time() < deadline:
            rend = br.render(root)                 # menu built by JavaScript (only a page that loaded, on a site that has refused nothing)
            if rend["html"] and not rend["blocked"]:
                home["rendered"] = rend
                home["events"] = rendered_events(rend, rend["final"])
                home_links = links_of(rend["html"], rend["final"], org_dom)
                log(f"    render homepage for its menu -> {len(home_links)} events/calendar links")
        lvl1 += follow(home_links, ["homepage"], True, 6)
        g = next((c for c in cands if c["via"] == ["given address"]), None)
        if g and g["html"] and not g["blocked"]:
            lvl1 += follow(links_of(g["html"], g["url"], org_dom), ["given address"], False, 3)
        for c1 in lvl1:
            if c1["html"] and not c1["blocked"]:
                lvl2 = follow(links_of(c1["html"], c1["url"], org_dom), c1["via"], c1["from_home"],
                              0 if any(e["upcoming"] for e in c1["events"]) else 3)
                for c2 in lvl2:                    # a third click only credits pages already fetched (no new fetches)
                    if c2["html"] and not c2["blocked"]:
                        follow(links_of(c2["html"], c2["url"], org_dom), c2["via"], c2["from_home"], 0)

    # pages reached both ways count as linked from the org
    home_urls = {canon(c["url"]) for c in cands if c["from_home"]} | {canon(c["asked"]) for c in cands if c["from_home"]}
    for c in cands:
        if canon(c["url"]) in home_urls or canon(c["asked"]) in home_urls:
            c["from_home"] = True

    ok = [c for c in cands if c["status"] and c["status"] < 400 and not c["blocked"] and c["html"]]
    with_up = [c for c in ok if any(e["upcoming"] for e in c["events"])]
    if not with_up and time.time() < deadline:
        # render the likeliest pages: events-ish paths first, then the given address, then home
        order = sorted(ok,
                       key=lambda c: (not EVENTISH.search(urlparse(c["url"]).path), c["via"][0] != "given address", not c["from_home"]))
        for c in order[:3]:
            if time.time() > deadline:
                break
            if page_outcome(c) != "ok" or regdom(c["asked"]) in refused:   # only pages that loaded, on a site that has refused nothing
                continue
            rend = br.render(c["asked"])
            c["rendered"] = rend
            if rend["html"] and not rend["blocked"]:
                c["events"] = rendered_events(rend, rend["final"])
                c["blocked"] = False
                if not c["html"]:
                    c["status"] = rend["status"]
            log(f"    render {c['asked'][:90]} -> {rend['status']} blocked={rend['blocked']} upcoming={sum(e['upcoming'] for e in c['events'])} calls={len(rend['calls'])}")
            if any(e["upcoming"] for e in c["events"]):
                break
        ok = [c for c in cands if c["events"] or (c["status"] and c["status"] < 400 and not c["blocked"])]
        with_up = [c for c in ok if any(e["upcoming"] for e in c["events"])]
    if with_up:
        return max(with_up, key=score), cands, "found"
    # schedule only?
    for c in sorted(ok, key=lambda c: not EVENTISH.search(urlparse(c["url"]).path)):
        txt = visible_text((c["rendered"] or {}).get("html") or c["html"])
        if schedule_sentences(txt):
            c["schedule"] = schedule_sentences(txt)
            return c, cands, "schedule only"
    if cands and all(c["blocked"] or (c["status"] or 0) >= 400 or c["error"] for c in cands):
        return None, cands, "blocked" if any(c["blocked"] for c in cands) else "unreachable"
    eventish = [c for c in ok if EVENTISH.search(urlparse(c["url"]).path) and c["own"]]
    if eventish:
        return max(eventish, key=lambda c: (c["from_home"], len(c["events"]))), cands, "no upcoming"
    return None, cands, "no event page"


def confirm(page, row):
    """Step 2: the four checks."""
    up = [e for e in page["events"] if e["upcoming"]]
    host = urlparse(page["url"]).netloc
    checks = {
        "own_site": regdom(host) == regdom(row["url"]) or (bool(PLATFORM.search(host)) and (page["from_home"] or page["platform"])),
        "linked_from_org": bool(page["from_home"]),
        "future_dates": len(up) >= 1,
        "a_list": len(page["events"]) >= 2 or len({e["link"] for e in page["events"] if e["link"]}) >= 2,
    }
    return checks, up


# ---------------------------------------------------------------- Step 3: methods, cheapest first

def page_text_norm(page, br, cache):
    """Normalized text of the event page, raw and (if needed) rendered, for matching feed events."""
    if "raw" not in cache:
        cache["raw"] = norm(visible_text(page["html"]))
    return cache["raw"]


def rendered(page, br, cache):
    if page.get("rendered") is None:
        page["rendered"] = br.render(page["asked"])
    r = page["rendered"]
    if "rend" not in cache:
        cache["rend"] = norm(visible_text(r["html"]) + " ".join(visible_text(f) for f in r["frames"]))
    return r


def page_dates(page, br, cache, how):
    """ISO dates the event page shows in its visible text (parse_dates; all three kinds of sureness count).
    how is "raw" (the page as fetched) or "rend" (after a browser load)."""
    key = how + "_dates"
    if key not in cache:
        if how == "raw":
            txt = visible_text(page["html"])
        else:
            r = rendered(page, br, cache)
            txt = "\n".join([visible_text(r["html"])] + [visible_text(f) for f in r["frames"]])
        cache[key] = {d.isoformat() for d, _ in parse_dates(txt)}
    return cache[key]


NO_DATES_NOTE = "title only: the page shows no readable dates"


def matches(evs, page, br, cache, need=1):
    """Feed events that also appear on the event page: the title is in the page's text (SPEC, Proven) and the
    event's date is one of the dates the page shows. The page as fetched is read first; when it gives fewer
    than `need` events, the page after a browser load is read too and the longer list is returned (a calendar
    the page builds by script may show 1 event as fetched and 3 once loaded). When the page shows no readable
    date in either, the title alone decides and cache["match_basis"] says so (it is "" otherwise)."""
    cache["match_basis"] = ""
    def title_in(e, txt):
        return len(norm(e["title"])) >= 6 and norm(e["title"])[:24] in txt
    def hit(txt, dates):
        return [e for e in evs if title_in(e, txt) and e["date"] in dates]
    raw_txt = page_text_norm(page, br, cache)
    m = hit(raw_txt, page_dates(page, br, cache, "raw"))
    if m and len(m) >= need:
        return m
    rendered(page, br, cache)
    rend_txt = cache.get("rend", "")
    m_rend = hit(rend_txt, page_dates(page, br, cache, "rend"))
    m = m_rend if len(m_rend) > len(m) else m      # whichever shows more of the feed's events; a tie keeps the page as fetched
    if m:
        return m
    if page_dates(page, br, cache, "raw") or page_dates(page, br, cache, "rend"):
        return []                                  # the page shows dates and none of them is this feed's
    m = [e for e in evs if title_in(e, raw_txt)] or [e for e in evs if title_in(e, rend_txt)]
    if m:
        cache["match_basis"] = NO_DATES_NOTE
    return m


# Title check (Eric, Nov 30): a sample proves nothing if its "title" is a label, a category or a date line.
# Trial 3: Quincy passed with "Book Talk" / "In-Person Conversation" (category links), Global Taiwan with
# "Location:", Drikung with "SATURDAY & SUNDAY, 19 - 20 DECEMBER, 9AM - 12PM". Repeated titles are allowed:
# recurring events (Worship, Morning Minyan) repeat on purpose.
FIELD_LABEL = re.compile(r"^(location|venue|where|when|date|dates|time|times|address|cost|price|tickets?|register|"
                         r"registration|rsvp|details|more info|more information|read more|learn more|view|see more|"
                         r"event|events|upcoming|upcoming events|calendar|category|categories|type|format|speakers?|"
                         r"hosted by|organizer|online|in person|in-person|virtual|free)\s*:?$", re.I)
CATEGORY_PATH = re.compile(r"/(categor(y|ies)|event_categories|event-categories|event_tags|event-tags|tags?|type|types|format|topics?)/", re.I)
DATELINE_WORDS = re.compile(r"\b(mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)(day|nesday|sday|urday|rsday)?\b|"
                            r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\b|"
                            r"\b(am|pm|a\.m\.|p\.m\.|noon|midnight|et|est|edt|eastern|from|to|at|and|through|thru|until|"
                            r"daily|weekly|each|every|starting|begins?|ends?)\b|\d+(st|nd|rd|th)?", re.I)


def title_problem(e):
    """'' if the title can stand as an event title, else the reason it cannot."""
    t = (e.get("title") or "").strip()
    if len(norm(t)) < 4:
        return "title too short"
    if t.endswith(":") or FIELD_LABEL.match(t):
        return f'title is a field label ("{t[:40]}")'
    words = re.sub(r"[^A-Za-z ]+", " ", DATELINE_WORDS.sub(" ", t)).split()
    had_date = bool(re.search(r"\d", t)) and len(DATELINE_WORDS.findall(t)) >= 2
    if had_date and len(words) < 2:              # one-word titles are fine ("Worship"); a date line is not
        return f'title is a date or time line ("{t[:40]}")'
    link = e.get("link") or ""
    if link and CATEGORY_PATH.search(urlparse(link).path) and len(t.split()) <= 4:
        return f'title is a category label linking to a category page ("{t[:40]}")'
    return ""


def good_titles(evs):
    return [e for e in evs if not title_problem(e)]


def feed_fits_page(up, page, br, cache):
    """A feed proves a page only if it is that page's feed, not a shared or all-groups feed (Trial 3: Shalom DC's
    Federation Events page matched the whole community feed). Inside the date range the page itself shows, at least
    half of the feed's events must appear on the page. Skipped when the page shows fewer than 2 dated events or the
    range holds fewer than 3 feed events (not enough to judge)."""
    page_up = sorted({e["date"] for e in page.get("events", []) if e.get("upcoming")})
    if len(page_up) < 2:
        return True, ""
    end = page_up[-1]
    in_range = [e for e in up if e["date"] <= end and len(norm(e["title"])) >= 6]   # titles too short to look up are not judged
    if len(in_range) < 3:
        return True, ""
    def share_in(txt):
        return len([e for e in in_range if len(norm(e["title"])) >= 6 and norm(e["title"])[:24] in txt])
    hit = share_in(page_text_norm(page, br, cache))
    if hit / len(in_range) < 0.5:                  # the page may show its events only after a browser load (an iframe)
        rendered(page, br, cache)
        hit = share_in(page_text_norm(page, br, cache) + " " + cache.get("rend", ""))
    share = hit / len(in_range)
    if share >= 0.5:
        return True, ""
    hit = [None] * hit
    return False, (f"feed holds events not on the page: {len(hit)} of {len(in_range)} feed events up to {end} appear on it "
                   f"(a shared or all-groups feed?)")


def reader_events(method, feed, row):
    """Run the repo's own reader once (the same code Scan uses), wider window."""
    src = {"name": row["name"], "url": row["url"], "feed_url": feed, "method": method}
    if method == "ical":
        from readers.ical import read
    else:
        from readers.api import read
    out = []
    for e in read(src, FEED_WINDOW):
        try:
            d = date.fromisoformat(e["date"])
        except Exception:
            continue
        out.append({"date": d.isoformat(), "how_sure": "year", "time": e.get("time", ""), "title": e["title"],
                    "link": e.get("link", ""), "confident": bool(e["title"]), "upcoming": upcoming(d)})
    return out


TITLE_KEYS = ("title", "name", "summary", "eventName", "event_name", "subject", "label", "headline")
DATE_KEYS = ("startDate", "start_date", "start", "startTime", "start_time", "date", "dtstart", "begin", "eventDate",
             "event_date", "starts_at", "startsAt", "start_utc", "startDateTime", "date_start", "dateStart")


def json_events(data):
    """Generic: any object in the JSON with a title-like key and a start-like key."""
    out = []
    def to_date(v):
        if isinstance(v, dict):
            v = v.get("dateTime") or v.get("date") or v.get("local") or v.get("utc")
        if isinstance(v, (int, float)) and v > 1e9:
            v = v / 1000 if v > 1e11 else v
            return datetime.fromtimestamp(v, timezone.utc).astimezone(TZ).date()
        if isinstance(v, str):
            m = re.match(r"(20\d\d)-(\d\d)-(\d\d)", v)
            if m:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            ds = parse_dates(v)
            if ds and ds[0][1] == "year":
                return ds[0][0]
        return None
    def walk(n, depth=0):
        if depth > 8:
            return
        if isinstance(n, list):
            for x in n[:500]: walk(x, depth + 1)
        elif isinstance(n, dict):
            t = next((n[k] for k in TITLE_KEYS if isinstance(n.get(k), str) and n.get(k).strip()), None)
            if isinstance(n.get("title"), dict):
                t = n["title"].get("rendered") or t
            d = None
            for k in DATE_KEYS:
                if k in n:
                    try:
                        d = to_date(n[k])
                    except Exception:
                        d = None
                    if d: break
            if t and d:
                link = next((n[k] for k in ("url", "link", "permalink", "href", "event_url") if isinstance(n.get(k), str)), "")
                out.append({"date": d.isoformat(), "how_sure": "year", "time": "", "title": re.sub(r"<[^>]+>", "", t).strip()[:160],
                            "link": link, "confident": True, "upcoming": upcoming(d)})
            for v in n.values():
                if isinstance(v, (list, dict)): walk(v, depth + 1)
    walk(data)
    return out


def ladder(row, page, br, deadline, log, tried=None):
    """Step 3. Returns (winner or None, tried, unsure_candidates). Every step is appended to `tried` as it is
    recorded; pass the receipt's own list so a run that is stopped halfway still leaves its steps behind."""
    html, base = page["html"] or ((page.get("rendered") or {}).get("html") or ""), page["url"]
    soup = _soup(html)
    root = f"{urlparse(base).scheme}://{urlparse(base).netloc}"
    low = html.lower()
    tried = [] if tried is None else tried
    unsure, cache = [], {}

    def record(n, method, clue, url, evs=None, err="", matched=None, note="", res=None):
        up = [e for e in (evs or []) if e["upcoming"]]
        res = res or err or (f"{len(up)} upcoming of {len(evs or [])}" if evs is not None else "no clue on the page")
        t = {"step": n, "method": method, "clue": clue, "tried": url, "result": res, "note": note}
        if matched is not None:
            t["matched_page"] = len(matched)
        tried.append(t)
        log(f"    {n} {method}: {clue[:60]} -> {res}{'' if matched is None else f' matched={len(matched)}'}")
        return up

    def win(method, feed, evs, clue):
        conf = good_titles([e for e in evs if e["upcoming"] and e["confident"]])
        bad = [title_problem(e) for e in evs if e["upcoming"] and e["confident"] and title_problem(e)]
        return {"method": method, "feed_url": feed, "events": conf or [e for e in evs if e["upcoming"]], "clue": clue,
                "confident": bool(conf), "title_problems": bad[:3], "notes": []}

    def try_feed(n, method, clue, feed, fn):
        try:
            evs = fn()
        except Exception as e:
            kind = "refused" if is_refused(e) else "error"      # a 401 / 403 / 429 answer or a robots.txt keep-out is a refusal, never an error
            record(n, method, clue, feed, err=f"{kind}: {type(e).__name__}: {str(e)[:120]}")
            return None
        up = [e for e in evs if e["upcoming"]]
        if not up:
            record(n, method, clue, feed, evs)
            return None
        shown = len([e for e in page.get("events", []) if e["upcoming"]])
        m = matches(up, page, br, cache, need=2 if shown >= 2 else 1)
        record(n, method, clue, feed, evs, matched=m)
        if m:
            if len(m) < (2 if shown >= 2 else 1):      # SPEC, Proven: a page that shows 2+ upcoming events needs 2 matches
                why = f"only {len(m)} feed event{'' if len(m) == 1 else 's'} match the page by date and title; the page shows {shown} upcoming"
                tried[-1]["note"] = why
                log(f"      rejected: {why}")
                unsure.append({**win(method, feed, m, clue), "why": why})
                return None
            fits, why = feed_fits_page(up, page, br, cache)
            if not fits:
                tried[-1]["note"] = why
                log(f"      rejected: {why}")
                unsure.append({**win(method, feed, m, clue), "why": why})
                return None
            w = win(method, feed, m, clue)
            if cache.get("match_basis"):
                w["notes"].append(cache["match_basis"])
            if w["confident"]:
                return w
            unsure.append({**w, "why": "matching events, but no real titles: " + "; ".join(w["title_problems"])})
            return None
        unsure.append({**win(method, feed, up, clue), "why": "feed events not found on the event page by date and title"})
        return None

    # clues live in the raw page; if the page only showed events after a browser load, its
    # rendered code and iframes are read for the same clues (a Google Calendar added by script is still a feed)
    r0 = page.get("rendered") or {}
    if r0.get("html"):
        soup = _soup(html + r0["html"] + "".join(f'<iframe src="{u}"></iframe>' for u in r0.get("frame_urls", [])))
        low = (html + r0["html"] + " ".join(r0.get("frame_urls", []))).lower()

    # 1 calendar feed
    icals = []
    for el in soup.find_all(["a", "link"], href=True):
        h = el["href"].strip()
        if ICAL_HINT.search(h):
            u = urljoin(base, h)
            icals.append("https:" + u.split(":", 1)[1] if u.startswith("webcal:") else u)
    for fr in soup.find_all("iframe", src=True):
        if "calendar.google.com/calendar" in fr["src"] and "src=" in fr["src"]:
            for s_ in parse_qs(urlparse(urljoin(base, fr["src"])).query).get("src", []):
                icals.append(f"https://calendar.google.com/calendar/ical/{quote(s_)}/public/basic.ics")
    from urllib.parse import unquote
    blob = unquote(low + " " + " ".join(c["url"] for c in r0.get("calls", [])).lower())
    for gid in re.findall(r"calendar/v3/calendars/([^/?&\s\"']+)/events", blob) + re.findall(r"([a-z0-9._-]+@group\.calendar\.google\.com)", blob):
        icals.append(f"https://calendar.google.com/calendar/ical/{quote(gid)}/public/basic.ics")
    if "the-events-calendar" in low or "tribe-events" in low:
        icals.append(base.split("?")[0].rstrip("/") + "/?ical=1")
    if PLATFORM.search(urlparse(base).netloc) and "meetup.com" in base:
        icals.append(base.split("?")[0].rstrip("/") + "/events/ical/")
    icals = list(dict.fromkeys(icals))[:4]
    if not icals:
        record(1, "ical", "no .ics, webcal, Google Calendar embed or events-calendar plugin", "")
    for u in icals:
        w = try_feed(1, "ical", "calendar link on the page", u, lambda u=u: reader_events("ical", u, row))
        if w: return w, tried, unsure

    # 2 data call (known platforms)
    apis = []
    if "the-events-calendar" in low or "tribe-events" in low or "/wp-json/tribe" in low:
        apis.append(("WordPress Events Calendar", root + "/wp-json/tribe/events/v1/events?per_page=50&start_date={start}"))
    if "localist" in low:
        apis.append(("Localist", root + "/api/2/events?days=90&pp=100"))
    if "livewhale" in low:
        apis.append(("LiveWhale", root + "/live/json/events/"))
    if "squarespace" in low and ("eventlist" in low or "events" in base):
        apis.append(("Squarespace", base.split("?")[0] + "?format=json"))
    if not apis:
        record(2, "api", "no WordPress Events Calendar, Localist, LiveWhale or Squarespace signs", "")
    for clue, u in apis:
        w = try_feed(2, "api", clue, u, lambda u=u: reader_events("api", u, row))
        if w: return w, tried, unsure

    # 3 RSS (events feeds only)
    rss = []
    for el in soup.find_all("link", href=True):
        if "rss" in (el.get("type") or "") or "atom" in (el.get("type") or ""):
            u = urljoin(base, el["href"])
            if re.search(r"event|calendar", u + " " + (el.get("title") or ""), re.I):
                rss.append(u)
    rss = list(dict.fromkeys(rss))[:2]
    if not rss:
        record(3, "rss", "no events RSS feed in the page head", "")
    for u in rss:
        def rss_fn(u=u):
            import feedparser
            raw = get(u, timeout=25).content
            f = feedparser.parse(raw)
            out = []
            for it in f.entries[:80]:
                txt = f"{it.get('title', '')} {re.sub(r'<[^>]+>', ' ', it.get('summary', ''))}"
                ds = [d for d, how in parse_dates(txt) if how in ("year", "weekday")]
                if ds:
                    out.append({"date": ds[0].isoformat(), "how_sure": "year", "time": _hhmm(txt), "title": it.get("title", "")[:160],
                                "link": it.get("link", ""), "confident": True, "upcoming": upcoming(ds[0])})
            return out
        w = try_feed(3, "rss", "events feed in the page head", u, rss_fn)
        if w: return w, tried, unsure

    # 4 JSON-LD
    jl = jsonld_upcoming(page["html"], base) if page["html"] else []
    up = record(4, "jsonld", "schema.org Event blocks" if jl else "no Event JSON-LD", base if jl else "", jl if jl else None)
    if up:
        w = win("jsonld", "", jl, "schema.org Event blocks in the page code")
        if w["confident"]:
            return w, tried, unsure
        unsure.append({**w, "why": "schema.org events, but titles are not real titles: " + "; ".join(w["title_problems"])})

    # 5 page text (no JavaScript)
    raw_evs = events_from_html(page["html"], base) if page["html"] else []
    up = record(5, "html", "events in the page's own code" if raw_evs else "no dated events in the raw page", base, raw_evs)
    if up:
        w = win("html", "", raw_evs, "dated events in the raw page text")
        if w["confident"]:
            return w, tried, unsure
        unsure.append({**w, "why": ("page events found, but titles are not real titles: " + "; ".join(w["title_problems"]))
                       if w["title_problems"] else "page events found by code but not sure (no year/weekday, title or link)"})

    if time.time() > deadline:
        tried.append({"step": 6, "method": "-", "result": "stopped: per-org time cap"})
        return None, tried, unsure

    # 6 hidden data call (from a browser load), replayed without the browser
    rend = rendered(page, br, cache)
    calls = rend.get("calls", [])
    if rend.get("error") and not rend.get("html"):
        record(6, "xhr", "browser load failed", base, err=rend["error"])
    elif not calls:
        record(6, "xhr", "the page made no data request with dates", base, None)
    for c in calls[:6]:
        def xhr_fn(c=c):
            r = request(c["url"], c["method"], data=c["post"], headers=c["headers"])
            txt = r.text
            if txt.lstrip().startswith("BEGIN:VCALENDAR"):
                return reader_events("ical", c["url"], row)
            return json_events(json.loads(re.sub(r"^[^\[{]*\(|\)\s*;?\s*$", "", txt) if not txt.lstrip()[:1] in "[{" else txt))
        feed = c["url"]
        t0s = today()
        feed = feed.replace(t0s.isoformat(), "{start}").replace(t0s.strftime("%Y%m%d"), "{start8}")
        if c["method"] == "POST":
            feed += "#" + json.dumps({"post": (c["post"] or "").replace(t0s.isoformat(), "{start}"), "headers": c["headers"]})
        w = try_feed(6, "xhr", "data request the page makes", feed, xhr_fn)
        if w:
            w["note"] = "replayed without cookies"
            return w, tried, unsure

    # 7 recurring rule (schedule only)
    sched = page.get("schedule") or schedule_sentences(visible_text(page["html"] or rend.get("html", "")))
    if sched and not [e for e in raw_evs if e["upcoming"]]:
        q, rule = sched[0]
        record(7, "recurring", f'schedule sentence: "{q}"', rule, None, res=f"rule found: {rule}")
        unsure.append({"method": "recurring", "feed_url": rule, "events": [], "clue": f'"{q}"', "confident": False,
                       "why": "recurring rules always get a Haiku check that the quote is a real standing schedule"})
    else:
        record(7, "recurring", "no schedule sentence" if not sched else "page has dated events; schedule not needed", "")

    # 8 browser render
    if rend.get("blocked"):
        record(8, "browser", "rendered page", base, err="blocked in the browser too")
    else:
        bev = rendered_events(rend, rend.get("final") or base)
        up = record(8, "browser", "events after a browser load", base, bev)
        if up:
            w = win("browser", "", bev, "dated events after the page runs its JavaScript")
            if w["confident"]:
                return w, tried, unsure
            unsure.append({**w, "why": ("rendered events found, but titles are not real titles: " + "; ".join(w["title_problems"]))
                           if w["title_problems"] else "rendered events found by code but not sure"})
    return None, tried, unsure


# ---------------------------------------------------------------- one org, all steps

def sample(evs):
    evs = sorted([e for e in evs if e["upcoming"]], key=lambda e: e["date"])
    return [{k: e.get(k, "") for k in ("date", "time", "title", "link")} for e in evs[:3]]


def page_outcome(c):
    """How one page ended: "refused" (HTTP 401/403/429, robots.txt keep-out or a challenge page, and the
    browser did not get it either), "ok" (it loaded, plain or in the browser) or "error" (it did not load:
    a 5xx, a timeout or another failure). Never "refused" for an outage."""
    if c["blocked"]:
        return "refused"
    r = c.get("rendered") or {}
    if (c["html"] and 0 < (c["status"] or 0) < 400 and not c["error"]) or (r.get("html") and r.get("outcome") == "ok"):
        return "ok"
    return "error"


SOFT_CHECK_NOTE = {"linked_from_org": "the events page is not linked from the organization's homepage",
                   "a_list": "the events page does not show a list of events"}


def onboard_one(L, row, br, log, progress=None):
    """One group, Steps 1-3. If `progress` is a dict, the receipt under construction is put in progress["rec"]
    at once, so a caller that stops this run (a timeout) can still save the steps recorded so far."""
    t0 = time.time()
    deadline = t0 + ORG_CAP
    rec = {"list": L, "row": row["row"], "name": row["name"], "org_url": row["url"], "checked": datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
           "verdict": "", "method": "none", "feed_url": "", "event_page": "", "linked_via": [], "checks": {}, "tried": [],
           "samples": [], "upcoming": 0, "thin": False, "why": "", "candidates": [], "pages_checked": [], "notes": []}
    if isinstance(progress, dict):
        progress["rec"] = rec
    page, cands, reason = find_page(row, br, deadline, log)
    rec["pages_checked"] = [{"url": c["url"], "via": " > ".join(c["via"]), "status": c["status"], "blocked": c["blocked"],
                             "outcome": page_outcome(c),
                             "upcoming": sum(e["upcoming"] for e in c["events"]), "rendered": c["rendered"] is not None} for c in cands]
    if page is None:
        rec["verdict"] = "BLOCKED" if reason == "blocked" else "NEEDS_ERIC"
        rec["why"] = {"blocked": "the site refused every request, plain and browser",
                      "unreachable": "error: no page loaded (timeouts, 5xx or other errors on every address), not a refusal",
                      "no event page": "no events page of its own found within 2 clicks of the homepage"}[reason]
        return rec | {"seconds": round(time.time() - t0, 1)}
    rec["event_page"], rec["linked_via"] = page["url"], page["via"]
    checks, up = confirm(page, row)
    rec["checks"] = checks
    if reason == "no upcoming":
        rec["verdict"], rec["why"] = "EMPTY", "the events page loads but shows no upcoming events (plain and browser)"
        return rec | {"seconds": round(time.time() - t0, 1)}
    if not checks["own_site"]:
        rec["verdict"], rec["why"] = "NEEDS_ERIC", "the only events found are on another site, not the org's own"
        return rec | {"seconds": round(time.time() - t0, 1)}
    winner, tried, unsure = ladder(row, page, br, deadline, log, tried=rec["tried"])
    rec["tried"] = tried
    rec["candidates"] = [{"method": u["method"], "feed_url": u["feed_url"], "why": u["why"], "clue": u["clue"],
                          "samples": sample(u["events"])} for u in unsure][:3]
    soft = [k for k in ("linked_from_org", "a_list") if not checks[k]]
    if winner and winner["confident"]:
        evs = winner["events"]
        rec.update(method=winner["method"], feed_url=winner["feed_url"], samples=sample(evs),
                   upcoming=len([e for e in evs if e["upcoming"]]), clue=winner["clue"])
        rec["thin"] = rec["upcoming"] < 3
        rec["verdict"] = "PROVEN"                     # a method that works is kept; the soft checks are only notes
        rec["notes"] = [SOFT_CHECK_NOTE[k] for k in soft] + list(winner.get("notes", []))
    elif rec["candidates"]:
        rec["verdict"], rec["why"] = "UNSURE", rec["candidates"][0]["why"]
    elif not checks["future_dates"]:
        rec["verdict"], rec["why"] = "EMPTY", "no upcoming events on the event page or from any method"
    else:
        rec["verdict"], rec["why"] = "UNSURE", "the page shows upcoming dates but no method returned them"
    return rec | {"seconds": round(time.time() - t0, 1)}


# ---------------------------------------------------------------- Steps 6 to 8

def run_tagged(row, br):
    """Step 6: run the row's tagged method once. Returns (mark, events, detail)."""
    m, feed, url = row["method"], row["feed_url"], row["url"]
    try:
        if m in ("ical", "api"):
            evs = reader_events(m, feed, row)
        elif m == "xhr":
            from readers.api import parse_feed
            u, opts = parse_feed(feed)
            u = u.replace("{start}", today().isoformat()).replace("{start8}", today().strftime("%Y%m%d"))
            post = (opts.get("post") or None)
            post = post.replace("{start}", today().isoformat()) if post else None
            r = request(u, "POST" if post is not None else "GET", data=post, headers=opts.get("headers"))
            evs = reader_events("ical", u, row) if r.text.lstrip().startswith("BEGIN:VCALENDAR") else json_events(r.json())
        elif m == "rss":
            import feedparser
            f = feedparser.parse(get(feed, timeout=25).content)
            evs = []
            for it in f.entries[:80]:
                ds = [d for d, how in parse_dates(f"{it.get('title', '')} {it.get('summary', '')}") if how in ("year", "weekday")]
                if ds:
                    evs.append({"date": ds[0].isoformat(), "time": "", "title": it.get("title", ""), "link": it.get("link", ""),
                                "confident": True, "upcoming": upcoming(ds[0])})
        elif m in ("html", "jsonld"):
            f = fetch(url)
            if f["blocked"]:
                return "BLOCKED", [], f"HTTP {f['status']}" if f["status"] else f["error"]
            if f["outcome"] == "error" or not f["html"]:
                return "ERROR", [], f["error"] or f"HTTP {f['status']}"
            evs = jsonld_upcoming(f["html"], f["final"]) if m == "jsonld" else events_from_html(f["html"], f["final"])
        elif m in ("browser", "stealth"):         # a row still labelled stealth is read by the same honest browser
            r = br.render(feed if feed.startswith("http") else url)
            if r["blocked"]:
                return "BLOCKED", [], f"HTTP {r['status']}"
            if r["outcome"] == "error" or not r["html"]:
                return "ERROR", [], r["error"] or f"HTTP {r['status']}"
            evs = rendered_events(r, r["final"])
        elif m == "recurring":
            from readers.recurring import read
            evs = [{"date": e["date"], "time": e["time"], "title": e["title"], "link": e["link"], "confident": True,
                    "upcoming": True} for e in read({"name": row["name"], "url": url, "feed_url": feed}, 30)]
        else:
            return "ERROR", [], f"method {m!r} cannot be tested"
    except Exception as e:
        st = getattr(getattr(e, "response", None), "status_code", None)
        if is_refused(e):
            return "BLOCKED", [], f"HTTP {st}" if st else str(e)[:150]
        return "ERROR", [], f"{type(e).__name__}: {str(e)[:150]}"
    up = [e for e in evs if e.get("upcoming")]
    if up:
        return "OK", up, f"{len(up)} upcoming"
    if evs:
        return "NO UPCOMING", [], f"{len(evs)} events, none upcoming"
    return "BLANK", [], "the method ran and returned nothing"


def test_list(L, names, br, log):
    cfg = lists.LISTS[L]
    rows = lists.allowed(list(csv.DictReader(open(cfg["csv"], newline="", encoding="utf-8"))))
    rows = [r for r in rows if r["status"].startswith("PROVEN") and (not names or r["name"] in names)]
    marks, feed = [], []
    for r in rows:
        mark, evs, detail = run_tagged(r, br)
        log(f"  test {r['name'][:50]} [{r['method']}] -> {mark} ({detail})")
        marks.append({"row": r["row"], "name": r["name"], "method": r["method"], "mark": mark, "detail": detail,
                      "tested": datetime.now(TZ).strftime("%Y-%m-%d %H:%M")})
        for e in sorted(evs, key=lambda e: e["date"]):
            feed.append({"Pick": "FALSE", "Date": e["date"], "Time": e.get("time", ""), "Title": e["title"], "Venue": "",
                         "Source": r["name"], "Link": e.get("link") or r["url"], "Category": r.get("category", ""), "Description": ""})
    d = os.path.join(OUT, L); os.makedirs(d, exist_ok=True)
    _write(os.path.join(d, "_test_marks.csv"), marks, ["row", "name", "method", "mark", "detail", "tested"])
    _write(os.path.join(d, "_test_feed.csv"), feed, ["Pick", "Date", "Time", "Title", "Venue", "Source", "Link", "Category", "Description"])
    return marks


def _write(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)


def diagnose(old, new):
    """Step 8: compare the receipt from before the failed test with a fresh run of Steps 1-3."""
    if new["verdict"] == "BLOCKED":
        return "BLOCKED: the site now refuses us"
    if new["verdict"] == "EMPTY":
        return "EMPTY: the event page has no upcoming events right now"
    if not new["event_page"]:
        return "PAGE GONE: no event page found any more"
    if old and old.get("event_page") and norm(old["event_page"]) != norm(new["event_page"]):
        return f"PAGE MOVED: {old['event_page']} -> {new['event_page']}"
    if new["verdict"] == "PROVEN" and old and new["method"] != old.get("method"):
        return f"METHOD BROKE: was {old.get('method')}, now {new['method']} works"
    if new["verdict"] == "PROVEN":
        return "WORKS AGAIN: same page and method returned events on a fresh run"
    return f"{new['verdict']}: {new['why']}"


# ---------------------------------------------------------------- main

def receipts_dir(L):
    d = os.path.join(OUT, L); os.makedirs(d, exist_ok=True); return d


def run(L, names, mode, br, log):
    """One batch: Steps 1-3 (onboard), 6-7 (test) or 8 (diagnose) for one list. Returns a verdict count."""
    cfg = lists.LISTS[L]
    rows = list(csv.DictReader(open(cfg["csv"], newline="", encoding="utf-8")))
    if mode == "test":
        marks = test_list(L, set(names), br, log)
        return {m: sum(x["mark"] == m for x in marks) for m in ("OK", "BLANK", "BLOCKED", "NO UPCOMING", "ERROR")}
    if mode == "diagnose":
        mp = os.path.join(receipts_dir(L), "_test_marks.csv")
        bad = {r["name"] for r in csv.DictReader(open(mp, encoding="utf-8")) if r["mark"] != "OK"} if os.path.exists(mp) else set()
        targets = [r for r in rows if r["name"] in bad and (not names or r["name"] in names)]
    else:
        allowed = {r["name"] for r in _allowed(L, rows)}
        targets = [r for r in rows if r["name"] in allowed and ((r["name"] in names) if names else r["method"] == "none")]
        missing = [n for n in names if n not in {r["name"] for r in targets}]
        if missing:
            log(f"{L}: not found, paused or on DO_NOT_SCRAPE: {missing}")
    log(f"{L}: {len(targets)} org(s), {mode}, one at a time")
    summary = {}
    for r in targets:                     # Step 5: one org at a time; its receipt is written before the next starts
        log(f"== {r['name']}  ({r['url']})")
        path = os.path.join(receipts_dir(L), slug(r["name"]) + ".json")
        old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None
        def _alarm(*_):
            raise TimeoutError(f"org took over {HARD_CAP}s")
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(HARD_CAP)
        progress = {}                             # onboard_one puts its receipt here as soon as it exists
        try:
            rec = onboard_one(L, r, br, log, progress)
        except TimeoutError as e:
            got = progress.get("rec", {})
            rec = {"list": L, "row": r["row"], "name": r["name"], "org_url": r["url"], "verdict": "NEEDS_ERIC",
                   "method": "none", "feed_url": "", "why": f"timed out: {e}", "outcome": "error",   # a timeout is an error, never a refusal
                   "tried": got.get("tried", []), "pages_checked": got.get("pages_checked", []),
                   "checked": datetime.now(TZ).strftime("%Y-%m-%d %H:%M")}
            br.close(); br.__init__()             # a stuck browser is replaced, not reused
        except Exception as e:
            got = progress.get("rec", {})
            rec = {"list": L, "row": r["row"], "name": r["name"], "org_url": r["url"], "verdict": "NEEDS_ERIC",
                   "method": "none", "feed_url": "", "why": f"script error: {type(e).__name__}: {e}"[:300],
                   "tried": got.get("tried", []), "pages_checked": got.get("pages_checked", []),
                   "trace": traceback.format_exc()[-1500:], "checked": datetime.now(TZ).strftime("%Y-%m-%d %H:%M")}
        finally:
            signal.alarm(0)
        rec["previous_tag"] = {"method": r["method"], "feed_url": r["feed_url"], "status": r["status"][:160]}
        if mode == "diagnose":
            rec["diagnosis"] = diagnose(old, rec)
            rec["previous"] = {k: (old or {}).get(k) for k in ("verdict", "method", "feed_url", "event_page", "checked")}
        json.dump(rec, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        log(f"   -> {rec['verdict']} {rec.get('method', '')} | {rec.get('why', '')} {rec.get('diagnosis', '')}")
        summary[rec["verdict"]] = summary.get(rec["verdict"], 0) + 1
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", default=None)
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--queue", action="store_true")
    a = ap.parse_args(argv)
    mode = "test" if a.test else "diagnose" if a.diagnose else "onboard"
    batches = [{"list": a.list or lists.name(), "names": a.names}]
    q = {}
    if a.queue:
        q = json.load(open(os.path.join(OUT, "queue.json"), encoding="utf-8"))
        mode = q.get("mode", "onboard")
        batches = [] if mode == "find_site" else (q.get("batches") or [{"list": q["list"], "names": q.get("names", [])}])
    log_lines = []
    os.makedirs(OUT, exist_ok=True)
    lf = open(os.path.join(OUT, "_last_run.log"), "w", encoding="utf-8")
    def log(s):                                   # written as it goes, so a cancelled run still leaves a trail
        print(s, flush=True); log_lines.append(s); lf.write(s + "\n"); lf.flush()
    br = Browser()
    t0, summary = time.time(), {}
    try:
        if mode == "find_site":                    # intake: find each group's own website (find_site.py)
            import find_site
            summary["sites"] = find_site.run(q.get("groups", []), br, log)
            batches = []
        for b in batches:
            summary[b["list"]] = run(b["list"], b.get("names", []), mode, br, log)
    finally:
        br.close()
    done = {"id": q.get("id", ""), "mode": mode, "batches": batches,
            "finished": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "seconds": round(time.time() - t0), "summary": summary}
    os.makedirs(OUT, exist_ok=True)
    if a.queue:
        json.dump(done, open(os.path.join(OUT, "queue_done.json"), "w", encoding="utf-8"), indent=1)
    try:
        import needs_eric
        n = needs_eric.write()
        log(f"needs_eric.csv: {n} group(s) for Eric")
    except Exception as e:
        log(f"needs_eric.csv not written: {type(e).__name__}: {e}")
    log("DONE " + json.dumps(done)); lf.close()


def _allowed(L, rows):
    dns = lists.do_not_scrape(L)
    return [r for r in rows if r["name"] not in dns and (r.get("paused") or "").strip().upper() != "TRUE"]


if __name__ == "__main__":
    main()
