#!/usr/bin/env python3
"""Method 3: event data built into the page.

usage: python3 method3_pagedata.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
POSITIVE = the page code carries at least one Event item (schema.org, in an ld+json block)
with a name and a start date. No ping: the page itself is the source.
Events found but none upcoming still counts (dormant), the same as method 1.
"""
import json, re, sys
from datetime import date
from common import read_page, finish

METHOD = "method 3 page data"


def objects(node):
    """Every object in the data, including ones nested in lists, @graph and other objects."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from objects(v)
    elif isinstance(node, list):
        for v in node:
            yield from objects(v)


def is_event(obj):
    """Event or any kind of Event (EducationEvent, SocialEvent, ...)."""
    t = obj.get("@type", "")
    return any(isinstance(x, str) and x.endswith("Event") for x in (t if isinstance(t, list) else [t]))


def events(code):
    """Set of (name, start date) for every Event with a name and a start date."""
    found = set()
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', code, re.I | re.S):
        try:
            data = json.loads(block.strip(), strict=False)
        except ValueError:
            continue
        for obj in objects(data):
            if not is_event(obj):
                continue
            name, start = obj.get("name"), obj.get("startDate")
            day = re.match(r'\d{4}-\d{2}-\d{2}', start) if isinstance(start, str) else None
            if isinstance(name, str) and name.strip() and day:
                found.add((name.strip(), day.group(0)))
    return found


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    found = events(code)
    if not found:
        return finish(gid, METHOD, "FALSE", "no event data in the page")
    upcoming = sum(1 for _, day in found if day >= date.today().isoformat())
    if upcoming:
        return finish(gid, METHOD, "POSITIVE", "%s | %d upcoming" % (final, upcoming))
    finish(gid, METHOD, "POSITIVE", "%s | no upcoming events" % final)


if __name__ == "__main__":
    main()
