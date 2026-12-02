"""common.py: shared by every method tool. Plain honest requests only, never a browser disguise."""
import html, os, re
from urllib.parse import urljoin, urlsplit
import requests

AGENT = "event-feed-switch"
UA = AGENT + "/1.0 (checks for a public calendar feed)"
RESULTS = os.environ.get("SWITCH_RESULTS", "/home/user/switch_test/results.txt")
_robots = {}


def get(url):
    """One plain request. None if the site does not answer in 8 seconds."""
    try:
        return requests.get(url, headers={"User-Agent": UA}, timeout=8)
    except requests.RequestException:
        return None


def _rules(text):
    """(allow, pattern) rules for us: the group naming our crawler if there is one, else the * group."""
    groups, agents, rules, in_rules = [], [], [], False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        field, value = (x.strip() for x in line.split(":", 1))
        field = field.lower()
        if field == "user-agent":
            if in_rules:
                groups.append((agents, rules))
                agents, rules, in_rules = [], [], False
            agents.append(value.lower())
        elif field in ("allow", "disallow"):
            in_rules = True
            if value:
                rules.append((field == "allow", value))
    groups.append((agents, rules))
    mine = [r for a, r in groups if AGENT in a] or [r for a, r in groups if "*" in a]
    return [rule for r in mine for rule in r]


def _matches(pattern, target):
    """robots.txt pattern match: * is any text, $ at the end means the address ends there."""
    end = pattern.endswith("$")
    body = pattern[:-1] if end else pattern
    return re.match("".join(".*" if c == "*" else re.escape(c) for c in body) + ("$" if end else ""), target)


def allowed(url):
    """False when the site's robots.txt says keep out. Longest matching rule wins; Allow wins a tie."""
    p = urlsplit(url)
    host = "%s://%s" % (p.scheme, p.netloc)
    if host not in _robots:
        r = get(host + "/robots.txt")
        _robots[host] = _rules(r.text) if r is not None and r.status_code == 200 else []
    target = (p.path or "/") + ("?" + p.query if p.query else "")
    best = max(((len(pat), allow) for allow, pat in _robots[host] if _matches(pat, target)), default=None)
    return True if best is None else best[1]


def read_page(url):
    """(final address, page code). Or (None, reason) when the page cannot be read."""
    if not allowed(url):
        return None, "keep out (robots.txt)"
    r = get(url)
    if r is None:
        return None, "no answer"
    if r.status_code != 200:
        return None, "HTTP %d" % r.status_code
    return r.url, r.text


def addresses(code, base):
    """Every address written in the page code."""
    found = re.findall(r'(?:href|src)\s*=\s*["\']([^"\']+)', code, re.I)
    found += re.findall(r'(?:https?|webcal):\\?/\\?/[^\s"\'<>\\)]+', code)
    out = []
    for u in found:
        try:
            out.append(urljoin(base, html.unescape(u).replace("\\/", "/")))
        except ValueError:          # a badly written address in the page code: skip it
            continue
    return list(dict.fromkeys(out))


def header_links(code, base, kind):
    """Feed links the page declares in its header. kind: 'calendar' or 'rss|atom'."""
    out = []
    for tag in re.findall(r'<link\b[^>]*>', code, re.I):
        href = re.search(r'href\s*=\s*["\']([^"\']+)', tag, re.I)
        if href and re.search(r'type\s*=\s*["\'][^"\']*(%s)' % kind, tag, re.I):
            out.append(urljoin(base, html.unescape(href.group(1))))
    return out


def key(url):
    """Address without scheme, www or query. Used to tell whether one address sits under another."""
    p = urlsplit(url)
    return (p.netloc.lower().removeprefix("www.") + p.path).rstrip("/").lower()


def finish(gid, method, word, detail=""):
    """Save one result line, then print the one word the agent reads: POSITIVE or FALSE."""
    os.makedirs(os.path.dirname(RESULTS), exist_ok=True)
    with open(RESULTS, "a") as f:
        f.write(" | ".join([gid, method, word, detail]) + "\n")
    print(word)


def today():
    """Today's date in Washington DC (the sandbox clock runs on UTC)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/New_York")).date()


def _link(m, base):
    """<a href="X">words</a> -> 'words [absolute X]'. javascript: and bare # links keep only their words."""
    href, words = html.unescape(m.group(1)).strip(), m.group(2)
    if not href or href.startswith("#") or href.lower().startswith("javascript:"):
        return words
    try:
        return "%s [%s]" % (words, urljoin(base, href))
    except ValueError:
        return words


def visible_text(code, links=False, base=""):
    """The text a visitor sees: scripts, styles and hidden code removed, one line per block.
    links=True writes each link as 'words [absolute address]' (base = the page's address). Default off."""
    code = re.sub(r'(?is)<(script|style|noscript|svg|template)\b.*?</\1\s*>', ' ', code)
    code = re.sub(r'(?s)<!--.*?-->', ' ', code)
    if links:
        code = re.sub(r'(?is)<a\b[^>]*?\bhref\s*=\s*["\']([^"\']*)["\'][^>]*>(.*?)</a\s*>',
                      lambda m: _link(m, base), code)
    code = re.sub(r'(?i)<(br|/p|/div|/li|/h[1-6]|/tr|/td|/section|/article)\b[^>]*>', '\n', code)
    text = html.unescape(re.sub(r'<[^>]+>', ' ', code)).replace('\xa0', ' ')
    return "\n".join(line for line in (re.sub(r'[ \t\r\f\v]+', ' ', l).strip() for l in text.split("\n")) if line)
