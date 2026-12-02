#!/usr/bin/env python3
"""Method 4: page text.

usage: python3 method4_pagetext.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
POSITIVE = the page's visible text shows at least one upcoming date. No ping: the page itself
is what the weekly reader (readers/html.py, Haiku) reads.
A schedule page (it states a repeating rule, method 5's rules()) needs 3 or more upcoming dates;
with fewer it is FALSE and goes on to method 5.
The tool counts dates only. Whether they are events is shown by the first weekly read.
"""
import re, sys
from datetime import date, timedelta
from common import read_page, visible_text, today, finish
from method5_recurring import rules

METHOD = "method 4 page text"
MONTHS = {m: i for i, names in enumerate(
    ["Jan January", "Feb February", "Mar March", "Apr April", "May", "Jun June", "Jul July",
     "Aug August", "Sep Sept September", "Oct October", "Nov November", "Dec December"], 1)
    for n in names.split() for m in (n, n.upper())}          # Dec, December, DEC, DECEMBER; never "may"
MON = "|".join(sorted(MONTHS, key=len, reverse=True))
NO_YEAR_DAYS = 120          # a date written without a year counts when it falls in the next 120 days
DAY_NUM_DAYS = 400          # "Sat, 3/6": the day name picks the year; the date must fall in the next 400 days
WEEKDAY = r'(?i:(mon|tue|wed|thu|fri|sat|sun)(?:day|s|sday|nesday|r|rs|rsday|urday)?)'
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
SCHEDULE_DATES = 3          # a page that states a repeating rule needs this many dates to stay with method 4


def make(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def upcoming_dates(text):
    """Set of upcoming dates written in the text."""
    now, found = today(), set()

    def add(y, m, d, day=""):
        """day: the day name written right before a no-year date; the date counts only if it fits."""
        if y:
            y = int(y) + (2000 if int(y) < 100 else 0)
            dt = make(y, m, d)
            if dt and dt >= now:
                found.add(dt)
        else:                                   # no year: this year or next, if within the window
            for yy in (now.year, now.year + 1):
                dt = make(yy, m, d)
                if dt and now <= dt <= now + timedelta(NO_YEAR_DAYS) and (not day or fits(dt, day)):
                    found.add(dt)

    def fits(dt, day):
        return DAYS.index(day[:3].lower()) == dt.weekday()

    for day, mon, d, y in re.findall(r'(?:\b%s\b\.?,?\s+)?\b(%s)\b\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?!:)(?:,?\s+(\d{4})\b)?' % (WEEKDAY, MON), text):
        add(y, MONTHS[mon], d, day)                                              # December 5, 2026 / Sat Dec 5
    for day, d, mon, y in re.findall(r'(?:\b%s\b\.?,?\s+)?\b(\d{1,2})(?:st|nd|rd|th)?\s+(%s)\b\.?(?:,?\s+(\d{4})\b)?' % (WEEKDAY, MON), text):
        add(y, MONTHS[mon], d, day)                                              # 5 December 2026 / Sat 5 Dec
    for m, d, y in re.findall(r'(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})(?![\d/])', text):
        add(y, m, d)                                                             # 12/5/2026
    for y, m, d in re.findall(r'(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)', text):
        add(y, m, d)                                                             # 2026-12-05
    for day, m, d in re.findall(r'\b%s\b\.?,?\s+(\d{1,2})/(\d{1,2})(?![\d/])' % WEEKDAY, text):
        for yy in (now.year, now.year + 1):                                      # Sat, 3/6: the day name picks the year
            dt = make(yy, m, d)
            if dt and now <= dt <= now + timedelta(DAY_NUM_DAYS) and fits(dt, day):
                found.add(dt)
    return found


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    text = visible_text(code)
    found = upcoming_dates(text)
    if found and len(found) < SCHEDULE_DATES and rules(text):
        return finish(gid, METHOD, "FALSE", "schedule page: %d dates, repeating rule stated" % len(found))
    if found:
        return finish(gid, METHOD, "POSITIVE", "%s | %d upcoming dates, first %s" % (final, len(found), min(found)))
    finish(gid, METHOD, "FALSE", "no upcoming dates in the page text")


if __name__ == "__main__":
    main()
