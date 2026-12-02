#!/usr/bin/env python3
"""Method 6: browser.

usage: python3 method6_browser.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
For pages that load but show nothing because a script or a frame fills them in.
First a cheap try: each frame's own address, read plainly. Then one honest browser render (browser.py).
POSITIVE = at least one upcoming date in a frame's text or in the rendered text (method 4's date reader).
The signals in the detail (widget names, frames, visible characters) explain the result; they do not decide it.
"""
import html, re, sys
from urllib.parse import urljoin
from common import read_page, visible_text, finish
from method4_pagetext import upcoming_dates
import browser

METHOD = "browser"
WIDGETS = ("mindbody", "healcode", "wix", "bookmanager", "galaxydigital", "keepandshare", "wellnessliving",
           "calendly", "sawyer", "marianatek", "timely", "squarespace", "tockify", "elfsight")
NOT_EVENTS = re.compile(r'youtube|youtu\.be|vimeo|maps\.|/maps|googletagmanager|doubleclick|googlesyndication|'
                        r'adservice|facebook|twitter|instagram|linkedin|tiktok|recaptcha|hcaptcha|turnstile|'
                        r'challenges\.cloudflare|spotify|soundcloud', re.I)
MAX_FRAMES = 5


def frames(code, base):
    """Frame addresses written in the page code, absolute."""
    out = []
    for src in re.findall(r'<iframe\b[^>]*?\bsrc\s*=\s*["\']([^"\']+)', code, re.I):
        try:
            out.append(urljoin(base, html.unescape(src).strip()))
        except ValueError:
            continue
    return list(dict.fromkeys(out))


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    low = code.lower()
    found = frames(code, final)
    signs = "widgets: %s; frames: %d; visible chars: %d" % (
        ",".join(w for w in WIDGETS if w in low) or "none", len(found), len(visible_text(code)))
    for f in [f for f in found if f.startswith("http") and not NOT_EVENTS.search(f)][:MAX_FRAMES]:
        got, fcode = read_page(f)
        if got is None:
            continue
        n = len(upcoming_dates(visible_text(fcode)))
        if n:
            return finish(gid, METHOD, "POSITIVE", "frame %s: %d upcoming | %s" % (f, n, signs))
    status, text, note = browser.render(final)
    if browser.refused(status, text):
        return finish(gid, METHOD, "FALSE", "refused in browser (HTTP %s) | %s" % (status, signs))
    n = len(upcoming_dates(text))
    if n:
        return finish(gid, METHOD, "POSITIVE", "rendered: %d upcoming | %s" % (n, signs))
    finish(gid, METHOD, "FALSE", "rendered, no dates%s | %s" % (" (%s)" % note if note else "", signs))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        finish(sys.argv[1] if len(sys.argv) > 1 else "?", METHOD, "FALSE", "tool error: %s" % e)
