#!/usr/bin/env python3
"""read4 check: keep only the reader's events that the text file backs up (test, Dec 1).

usage: python3 read4_check.py ID [SUFFIX]
SUFFIX "" checks READ4_DIR/ID_events.txt against ID.txt; "_full" checks ID_events_full.txt against ID_full.txt.
An event line is 'YYYY-MM-DD | HH:MM or blank | title | venue | link'. It is kept when its date is today
or later, is a date upcoming_dates finds in the text, and at least half of the title's words of 4+ letters
are in the text (case ignored). Kept lines go to ID_events_ok.txt (ID_events_full_ok.txt); dropped ones
go to READ4_DIR/log.txt with the reason. Prints 'kept N dropped M'.
"""
import os, re, sys
from datetime import date
from common import today
from method4_pagetext import upcoming_dates

DIR = os.environ.get("READ4_DIR", "/home/user/read4")


def why_not(line, text, dates):
    """None when the event is backed by the text, else the reason it is dropped."""
    parts = [p.strip() for p in line.split("|")]
    if len(parts) < 3:
        return "not an event line"
    try:
        day = date.fromisoformat(parts[0])
    except ValueError:
        return "bad date"
    if day < today():
        return "past date"
    if day not in dates:
        return "date not in text"
    words = [w.lower() for w in re.findall(r'[^\W\d_]{4,}', parts[2])]
    low = text.lower()
    if words and sum(w in low for w in words) * 2 < len(words):
        return "title not in text"
    if not words and parts[2].lower() not in low:
        return "title not in text"
    return None


def main():
    gid, suffix = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    text = open(os.path.join(DIR, gid + suffix + ".txt")).read()
    dates = upcoming_dates(text)
    kept, dropped = [], []
    for line in open(os.path.join(DIR, gid + "_events" + suffix + ".txt")).read().split("\n"):
        if not line.strip():
            continue
        reason = why_not(line, text, dates)
        (dropped.append((reason, line)) if reason else kept.append(line))
    with open(os.path.join(DIR, gid + "_events" + suffix + "_ok.txt"), "w") as f:
        f.write("".join(l + "\n" for l in kept))
    with open(os.path.join(DIR, "log.txt"), "a") as f:
        for reason, line in dropped:
            f.write(" | ".join([gid + suffix, reason, line]) + "\n")
    print("kept %d dropped %d" % (len(kept), len(dropped)))


if __name__ == "__main__":
    main()
