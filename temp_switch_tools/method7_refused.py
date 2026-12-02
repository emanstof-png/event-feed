#!/usr/bin/env python3
"""Method 7: refused pages.

usage: python3 method7_refused.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
The honest version of the old "stealth" tag: a page that refuses a plain request gets one try with
the same honest browser (browser.py). No retries, no waiting out a challenge, no captcha.
POSITIVE = the browser loaded the page and its text shows at least one upcoming date.
FALSE "refused" = the page goes to Eric's Sunday Chrome list.
"""
import sys
from common import allowed, get, visible_text, finish
from method4_pagetext import upcoming_dates
import browser

METHOD = "refused"


def main():
    gid, page = sys.argv[1], sys.argv[2]
    if not allowed(page):
        return finish(gid, METHOD, "FALSE", "keep out (robots.txt)")
    r = get(page)
    if r is None:
        return finish(gid, METHOD, "FALSE", "no answer")
    if r.status_code in (404, 410):
        return finish(gid, METHOD, "FALSE", "gone (HTTP %d)" % r.status_code)
    if not browser.refused(r.status_code, visible_text(r.text)):
        return finish(gid, METHOD, "FALSE", "not refused (HTTP %d)" % r.status_code)
    status, text, note = browser.render(page)
    if status is None and not text:
        return finish(gid, METHOD, "FALSE", "refused (HTTP %d plain; browser: %s)" % (r.status_code, note))
    if browser.refused(status, text):
        return finish(gid, METHOD, "FALSE", "refused (HTTP %d plain, HTTP %s in browser)" % (r.status_code, status))
    n = len(upcoming_dates(text))
    if n:
        return finish(gid, METHOD, "POSITIVE", "honest browser: %d upcoming (HTTP %d plain)" % (n, r.status_code))
    finish(gid, METHOD, "FALSE", "loaded in browser, no dates (HTTP %s)" % status)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        finish(sys.argv[1] if len(sys.argv) > 1 else "?", METHOD, "FALSE", "tool error: %s" % e)
