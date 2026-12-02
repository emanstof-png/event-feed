"""common.py: shared by every method tool. Plain honest requests only, never a browser disguise."""
import html, os, re
from urllib.parse import urljoin, urlsplit
from urllib import robotparser
import requests

UA = "event-feed-switch/1.0 (checks for a public calendar feed)"
RESULTS = os.environ.get("SWITCH_RESULTS", "/home/user/switch_test/results.txt")
_robots = {}


def get(url):
    """One plain request. None if the site does not answer in 8 seconds."""
    try:
        return requests.get(url, headers={"User-Agent": UA}, timeout=8)
    except requests.RequestException:
        return None


def allowed(url):
    """False when the site's robots.txt says keep out."""
    p = urlsplit(url)
    host = "%s://%s" % (p.scheme, p.netloc)
    if host not in _robots:
        rp, r = robotparser.RobotFileParser(), get(host + "/robots.txt")
        rp.parse(r.text.splitlines() if r is not None and r.status_code == 200 else [])
        _robots[host] = rp
    return _robots[host].can_fetch(UA, url)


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
    return list(dict.fromkeys(urljoin(base, html.unescape(u).replace("\\/", "/")) for u in found))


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
