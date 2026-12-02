#!/usr/bin/env python3
"""Method 1: iCal feed.

usage: python3 method1_ical.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
POSITIVE = the calendar page points at a calendar file and the file comes back.
A calendar file with no upcoming events still counts (dormant calendar).
"""
import base64, re, sys
from datetime import date
from urllib.parse import urlsplit, unquote, quote
from common import get, allowed, read_page, addresses, header_links, finish

METHOD = "method 1 ical"


def signals(page, code):
    """Addresses to ping, in order, as (address, whole). whole is False for a link merely found in the page."""
    p = urlsplit(page)
    host = p.netloc.lower().removeprefix("www.")
    addrs = addresses(code, page)
    out = [(u, True) for u in header_links(code, page, "calendar")]            # 1 link in the page header
    for a in addrs:                                                             # 2 Google Calendar ID
        if "calendar.google.com/calendar" in a:
            for cid in re.findall(r'[?&](?:src|cid)=([^&\s#]+)', a):
                cid = unquote(cid)
                if "@" not in cid:                                              # encoded ID
                    try: cid = base64.b64decode(cid + "=" * (-len(cid) % 4)).decode()
                    except Exception: continue
                out.append(("https://calendar.google.com/calendar/ical/%s/public/basic.ics" % quote(cid), True))
    if host == "meetup.com" and p.path.strip("/"):                              # 3 the page is a Meetup page
        out.append(("https://www.meetup.com/%s/events/ical/" % p.path.strip("/").split("/")[0], True))
    if host in ("lu.ma", "luma.com"):                                           # 4 the page is a Luma page
        m = re.search(r'\bcal-[A-Za-z0-9]{8,}', code)
        if m:
            out.append(("https://api.luma.com/ics/get?entity=calendar&id=" + m.group(0), True))
    out += [(a, False) for a in addrs if re.search(r'\.ics\b|^webcal:|[?&]ical=1', a, re.I)]   # 5 feed link in the page
    out.append((page + ("&" if "?" in page else "?") + "ical=1", True))         # 6 the one standard try
    seen, clean = set(), []
    for u, whole in out:
        u = re.sub(r'^webcal://', 'https://', u)
        if u not in seen:
            seen.add(u); clean.append((u, whole))
    return clean[:6]


def ping(url):
    """None = no calendar file came back. Otherwise (events in the file, upcoming events)."""
    if not allowed(url):
        return None
    r = get(url)
    if r is None or r.status_code != 200 or not r.text.lstrip("﻿ \r\n").startswith("BEGIN:VCALENDAR"):
        return None
    today, events, upcoming = date.today().strftime("%Y%m%d"), 0, 0
    for ev in r.text.replace("\r\n ", "").split("BEGIN:VEVENT")[1:]:
        events += 1
        start = re.search(r'DTSTART[^:\n]*:(\d{8})', ev)
        rule = re.search(r'RRULE:([^\r\n]+)', ev)
        until = re.search(r'UNTIL=(\d{8})', rule.group(1)) if rule else None
        still_repeats = rule and "COUNT=" not in rule.group(1) and (not until or until.group(1) >= today)
        if still_repeats or (start and start.group(1) >= today):
            upcoming += 1
    return events, upcoming


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    dormant = None
    for url, whole in signals(final, code):
        got = ping(url)
        if got is None:
            continue
        events, upcoming = got
        if not whole and events == 1:            # one event's own "add to calendar" file, not the calendar
            continue
        if upcoming:
            return finish(gid, METHOD, "POSITIVE", "%s | %d upcoming" % (url, upcoming))
        dormant = dormant or url                 # works but quiet: keep it unless a later address has events
    if dormant:
        return finish(gid, METHOD, "POSITIVE", "%s | no upcoming events" % dormant)
    finish(gid, METHOD, "FALSE", "no calendar file")


if __name__ == "__main__":
    main()
