#!/usr/bin/env python3
"""usage: weekly_run_page.py ID URL  (used for the Dec 10 weekly run; LIMIT is the last day of the window)
Plain honest read; if no upcoming date, one render with the honest browser. A 401/403/429 is a refusal: not retried.
Trimmed text goes to READ4_DIR/ID.txt for the reader agents."""
import sys, os
from datetime import date
sys.path.insert(0, "/home/user/tools")
from common import read_page, visible_text
import read4_trim as T
LIMIT = date(2026, 12, 20)
_orig = T.date_spans
T.date_spans = lambda t: [s for s in _orig(t) if s[2] <= LIMIT]
gid, url = sys.argv[1], sys.argv[2]
os.makedirs(T.DIR, exist_ok=True)
src, full, note = "plain", "", ""
final, code = read_page(url)
if final:
    full = visible_text(code, links=True, base=final)[:T.FULL_CAP]
else:
    note = code
short, dates = T.trim(full) if full else ("", set())
REFUSED = note in ("HTTP 401", "HTTP 403", "HTTP 429")
if REFUSED:
    note = "refused (%s), not retried" % note
if not dates and "keep out" not in note and not REFUSED:
    import browser
    st, text, n = browser.render(url)
    if browser.refused(st, text):
        note = "refused (%s)" % st
    elif text:
        s2, d2 = T.trim(text[:T.FULL_CAP])
        if d2:
            full, short, dates, src = text[:T.FULL_CAP], s2, d2, "browser"
        note = (note + " " + (n or "")).strip() or ("opened, no dates in window" if not d2 else "")
    else:
        note = (note + " " + (n or "browser got no text")).strip()
T.save(gid + ".txt", short); T.save(gid + "_full.txt", full)
print("%s | %s | %d dates | %d chars | %s" % (gid, src, len(dates), len(short), note))
