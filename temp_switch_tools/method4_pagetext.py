#!/usr/bin/env python3
"""Method 4: page text.

usage: python3 method4_pagetext.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
POSITIVE = the page's visible text shows at least one upcoming date. No ping: the page itself
is what the weekly reader (readers/html.py, Haiku) reads.
The tool counts dates only. Whether they are events is shown by the first weekly read.
"""
import re, sys
from datetime import date, timedelta
from common import read_page, visible_text, today, finish

METHOD = "method 4 page text"
MONTHS = {m: i for i, names in enumerate(
    ["Jan January", "Feb February", "Mar March", "Apr April", "May", "Jun June", "Jul July",
     "Aug August", "Sep Sept September", "Oct October", "Nov November", "Dec December"], 1) for m in names.split()}
MON = "|".join(sorted(MONTHS, key=len, reverse=True))
NO_YEAR_DAYS = 120          # a date written without a year counts when it falls in the next 120 days


def make(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def upcoming_dates(text):
    """Set of upcoming dates written in the text."""
    now, found = today(), set()

    def add(y, m, d):
        if y:
            y = int(y) + (2000 if int(y) < 100 else 0)
            dt = make(y, m, d)
            if dt and dt >= now:
                found.add(dt)
        else:                                   # no year: this year or next, if within the window
            for yy in (now.year, now.year + 1):
                dt = make(yy, m, d)
                if dt and now <= dt <= now + timedelta(NO_YEAR_DAYS):
                    found.add(dt)

    for mon, d, y in re.findall(r'\b(%s)\b\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?!:)(?:,?\s+(\d{4})\b)?' % MON, text):
        add(y, MONTHS[mon], d)                                                   # December 5, 2026 / Dec 5
    for d, mon, y in re.findall(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+(%s)\b\.?(?:,?\s+(\d{4})\b)?' % MON, text):
        add(y, MONTHS[mon], d)                                                   # 5 December 2026
    for m, d, y in re.findall(r'(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})(?![\d/])', text):
        add(y, m, d)                                                             # 12/5/2026
    for y, m, d in re.findall(r'(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)', text):
        add(y, m, d)                                                             # 2026-12-05
    return found


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    found = upcoming_dates(visible_text(code))
    if found:
        return finish(gid, METHOD, "POSITIVE", "%s | %d upcoming dates, first %s" % (final, len(found), min(found)))
    finish(gid, METHOD, "FALSE", "no upcoming dates in the page text")


if __name__ == "__main__":
    main()
