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
from common import read_page, visible_text, finish, today
from method4_pagetext import upcoming_dates, MONTHS, make
import browser

METHOD = "browser"
WIDGETS = ("mindbody", "healcode", "wix", "bookmanager", "galaxydigital", "keepandshare", "wellnessliving",
           "calendly", "sawyer", "marianatek", "timely", "squarespace", "tockify", "elfsight")
NOT_EVENTS = re.compile(r'youtube|youtu\.be|vimeo|maps\.|/maps|googletagmanager|doubleclick|googlesyndication|'
                        r'adservice|facebook|twitter|instagram|linkedin|tiktok|recaptcha|hcaptcha|turnstile|'
                        r'challenges\.cloudflare|spotify|soundcloud', re.I)
MAX_FRAMES = 5
MONTH_NAMES = {k.lower(): v for k, v in MONTHS.items()}
DAY_NAME = re.compile(r'(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?', re.I)


def frames(code, base):
    """Frame addresses written in the page code, absolute."""
    out = []
    for src in re.findall(r'<iframe\b[^>]*?\bsrc\s*=\s*["\']([^"\']+)', code, re.I):
        try:
            out.append(urljoin(base, html.unescape(src).strip()))
        except ValueError:
            continue
    return list(dict.fromkeys(out))


def grid_dates(text):
    """Month grid: a line "December 2026" (any letter case), then day numbers alone on their lines, 1, 2, 3 ...
    in order (other bare numbers, such as last month's 29 and 30, are skipped). A day counts when at least one
    line of text (not a day name) sits under it before the next day number, and it is today or later.
    A yes/no signal only: which days it picks is not to be trusted."""
    now, found = today(), set()
    month, cur, has, nxt = None, None, False, 1
    for line in (l.strip() for l in text.splitlines()):
        if not line:
            continue
        head = re.fullmatch(r'([A-Za-z]+)\.?,?\s+(\d{4})', line)
        if head and head.group(1).lower() in MONTH_NAMES:
            if cur and has:
                found.add(cur)
            month, cur, has, nxt = (int(head.group(2)), MONTH_NAMES[head.group(1).lower()]), None, False, 1
        elif month and re.fullmatch(r'\d{1,2}', line):
            if int(line) == nxt:
                if cur and has:
                    found.add(cur)
                cur, has, nxt = make(month[0], month[1], nxt), False, nxt + 1
        elif cur and not DAY_NAME.fullmatch(line):
            has = True
    if cur and has:
        found.add(cur)
    return {d for d in found if d >= now}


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
    n = len(grid_dates(text))
    if n:
        return finish(gid, METHOD, "POSITIVE", "rendered grid: %d upcoming | %s" % (n, signs))
    finish(gid, METHOD, "FALSE", "rendered, no dates%s | %s" % (" (%s)" % note if note else "", signs))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        finish(sys.argv[1] if len(sys.argv) > 1 else "?", METHOD, "FALSE", "tool error: %s" % e)
