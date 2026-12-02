#!/usr/bin/env python3
"""read4 trim: cut a method 4 page down to its date lines, for the lean weekly reader (test, Dec 1).

usage: python3 read4_trim.py ID "PAGE"
Writes READ4_DIR/ID.txt (the line(s) each upcoming date sits on, dates found in the whole text,
plus 3 lines either side, links kept as 'words [address]') and READ4_DIR/ID_full.txt (the whole text with links, cut at 60,000 characters).
Prints UNCHANGED when READ4_DIR/last.txt holds 'ID fingerprint' for the same trimmed text,
CHANGED otherwise, FALSE when the page cannot be read or shows no upcoming date.
Appends 'ID | word | full chars | trimmed chars | dates found | fingerprint' to READ4_DIR/trim.txt.
"""
import bisect, hashlib, os, sys
from common import read_page, visible_text
from method4_pagetext import date_spans

DIR = os.environ.get("READ4_DIR", "/home/user/read4")
AROUND = 3              # lines kept before and after each date line
FULL_CAP = 60000        # the old reader's cut


def trim(text):
    """(trimmed text, set of dates found). Dates are found in the whole text, as method 4 finds them,
    so a date split over two lines counts; every line the date sits on is kept, plus 3 lines either side.
    Overlapping windows merge; blocks split by a blank line."""
    lines = text.split("\n")
    starts, pos = [], 0
    for line in lines:                          # where each line starts in the text
        starts.append(pos)
        pos += len(line) + 1
    spans = sorted(date_spans(text))
    keep, dates = [], set()
    for start, end, dt in spans:
        dates.add(dt)
        first = bisect.bisect_right(starts, start) - 1
        last = bisect.bisect_right(starts, max(start, end - 1)) - 1
        lo, hi = max(0, first - AROUND), min(len(lines), last + AROUND + 1)
        if keep and lo <= keep[-1][1]:
            keep[-1][1] = max(keep[-1][1], hi)
        else:
            keep.append([lo, hi])
    return "\n\n".join("\n".join(lines[lo:hi]) for lo, hi in keep), dates


def save(name, text):
    with open(os.path.join(DIR, name), "w") as f:
        f.write(text)


def main():
    gid, page = sys.argv[1], sys.argv[2]
    os.makedirs(DIR, exist_ok=True)
    final, code = read_page(page)
    if final is None:
        line, word = [gid, "FALSE", "0", "0", "0", "page not read: " + code], "FALSE"
    else:
        full = visible_text(code, links=True, base=final)[:FULL_CAP]
        short, dates = trim(full)
        save(gid + "_full.txt", full)
        save(gid + ".txt", short)
        if not dates:
            word, fp = "FALSE", "no upcoming dates"
        else:
            fp = hashlib.sha1(short.encode()).hexdigest()
            last = os.path.join(DIR, "last.txt")
            seen = open(last).read().split("\n") if os.path.exists(last) else []
            word = "UNCHANGED" if "%s %s" % (gid, fp) in (l.strip() for l in seen) else "CHANGED"
        line = [gid, word, str(len(full)), str(len(short)), str(len(dates)), fp]
    with open(os.path.join(DIR, "trim.txt"), "a") as f:
        f.write(" | ".join(line) + "\n")
    print(word)


if __name__ == "__main__":
    main()
