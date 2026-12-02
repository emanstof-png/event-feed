#!/usr/bin/env python3
"""Method 2: RSS feed.

usage: python3 method2_rss.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
POSITIVE = the calendar page has its own feed and the feed comes back with at least one item.
An empty feed is FALSE: WordPress gives every page an empty comments feed.
"""
import re, sys
from urllib.parse import urlsplit
from common import get, allowed, read_page, addresses, header_links, key, finish

METHOD = "method 2 rss"


def signals(page, code):
    """Feed addresses to ping, in order. Only feeds that sit under the calendar page's own address."""
    c = header_links(code, page, "rss|atom")                                               # 1 link in the page header
    c += [a for a in addresses(code, page)
          if re.search(r'/(feed|rss)$', a.split("?")[0].rstrip("/"), re.I)]                # 2 /feed or /RSS link in the page
    c = [a for a in c if key(a).startswith(key(page))]
    c.append(page.split("?")[0].rstrip("/") + "/feed/")                                    # 3 the one standard try
    return list(dict.fromkeys(c))[:4]


def ping(url):
    """Number of items in the feed. None when no feed comes back."""
    if not allowed(url):
        return None
    r = get(url)
    if r is None or r.status_code != 200 or not re.search(r'<(rss|feed)\b', r.text[:3000], re.I):
        return None
    return len(re.findall(r'<(?:item|entry)\b', r.text, re.I))


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    if key(final) == urlsplit(final).netloc.lower().removeprefix("www."):
        return finish(gid, METHOD, "FALSE", "page is a homepage; its feed is the site news feed")
    for url in signals(final, code):
        items = ping(url)
        if items:
            return finish(gid, METHOD, "POSITIVE", "%s | %d items" % (url, items))
    finish(gid, METHOD, "FALSE", "no feed with items")


if __name__ == "__main__":
    main()
