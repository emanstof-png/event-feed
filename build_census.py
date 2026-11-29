#!/usr/bin/env python3
"""build_census.py [START END]: census_feed.csv (Feed-tab columns) from feed_test_<list>.csv for jewish, meditation,
thinktanks. Same preferences.json filter as build_weekend.py (prefs.match), plus preferences.json "census_drop" rules
(prefs.census_match). Removed rows go to census_filtered_out.csv with Reason. Also loads census_extract/out_*.tsv (scout-extracted events from saved pages; feed wins on a duplicate) and writes census_coverage.csv. Default window 2026-11-29..2026-12-13;
today's events that started before 12:30 are dropped (NOT_BEFORE env overrides)."""
import csv, glob, html, os, re, sys
import prefs

START, END = (sys.argv[1:3] + ["2026-11-29", "2026-12-13"][len(sys.argv[1:3]):])[:2]
NOW = os.environ.get("NOT_BEFORE", "2026-11-29 12:30")
CAT = {"jewish": "Jewish", "meditation": "Meditation", "thinktanks": "Think tank"}

def ampm(t):   # same as build_weekend.py (that file runs on import, so it cannot be imported)
    m = re.match(r"(\d\d):(\d\d)", t or "")
    if not m:
        return t or ""
    h, mi = int(m[1]), m[2]
    return f"{h % 12 or 12}:{mi} {'AM' if h < 12 else 'PM'}"

def words(t, n=12):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(t or ""))).strip()
    if not t or re.search(r"zoom|https?://|meeting id|passcode", t, re.I):
        return ""
    w = t.split()
    return " ".join(w[:n]).rstrip(",.;:") + ("..." if len(w) > n else "")

kept, dropped = [], []
seen = set()
METH = {}   # name -> (list, row)
for lst in CAT:
    for r in csv.DictReader(open(f"{lst}_methods.csv", encoding="utf-8")):
        METH[r["name"]] = (lst, r)
URL = {n: v[1]["url"] for n, v in METH.items()}
DESC = {}
for lst in CAT:
    for r in csv.DictReader(open(f"feed_desc_{lst}.csv", encoding="utf-8")):
        DESC[(r["title"], r["source"])] = r["desc"]


def add(lst, date, time, title, venue, source, link, desc, origin):
    """one candidate event -> kept or dropped (same filters for feed and extracted rows)."""
    if not (START <= date <= END):
        return
    if time == "00:00":   # midnight start = all-day row from the page, not a real time
        time = ""
    if time and f"{date} {time}" < NOW:
        return
    title, venue = html.unescape(title).strip(), html.unescape(venue).strip()
    row = {"Title": title, "Venue": venue, "Source": source, "Time": time}
    m = prefs.match(title + " | " + source) or prefs.census_match(row)
    if not m and time and not re.match(r"\d\d:\d\d", time):
        m = ("bad time", "scraped junk in Time", time)
    k = (date, time, re.sub(r"\W+", "", title.lower()), source)
    if not m and k in seen:
        m = ("duplicate", "same date+time+title+source", title)
    seen.add(k)
    link = link if link.startswith("http") else URL.get(source, "")
    if not m and not (date and title and source and link.startswith("http")):
        m = ("incomplete", "needs Date, Title, Source and http Link", "")
    if m:
        dropped.append([date, ampm(time), title, source, link, lst, m[0], f'{m[1]} (matched "{m[2]}")', origin])
    else:
        kept.append([False, date, ampm(time), title, "" if venue.startswith("http") else venue, source, link,
                     CAT[lst], words(desc), time or "99:99", origin])


feed_src, ext_src, none_src, ext_lines = set(), set(), {}, 0
for lst in CAT:      # feed first, so a feed event beats an extracted twin
    for r in csv.DictReader(open(f"feed_test_{lst}.csv", encoding="utf-8")):
        feed_src.add(r["Source"])
        add(lst, r["Date"], r["Time"], r["Title"], r["Venue"], r["Source"], r["Link"], DESC.get((r["Title"], r["Source"]), ""), "feed")
for fn in sorted(glob.glob("census_extract/out_*.tsv")):
    for ln in open(fn, encoding="utf-8"):
        p = ln.rstrip("\n").split("\t") + [""] * 7
        if p[0] == "NONE":
            none_src[p[5]] = p[1]
            continue
        date, time, title, venue, link, source = p[:6]
        if source not in METH or not date:
            continue
        ext_src.add(source); ext_lines += 1
        add(METH[source][0], date, time, title, venue, source, link, "", "extract")
kept.sort(key=lambda x: (x[1], x[9], x[5]))
with open("census_feed.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Pick", "Date", "Time", "Title", "Venue", "Source", "Link", "Category", "Description"])
    for k in kept: w.writerow(k[:9])
with open("census_filtered_out.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Date", "Time", "Title", "Source", "Link", "List", "Reason", "Rule"])
    dropped.sort(key=lambda x: (x[6], x[0], x[1])); w.writerows([d[:8] for d in dropped])

# coverage: one row per group in the three lists
def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")[:60]
runlog = {}
for lst in CAT:
    for r in csv.DictReader(open(f"run_log_{lst}.csv", encoding="utf-8")):
        runlog[r["Source"]] = r
kept_n = {}
for k in kept: kept_n[k[5]] = kept_n.get(k[5], 0) + 1
cov = []
for name, (lst, r) in METH.items():
    sl, meth, st = slug(name), r["method"], r["status"]
    files = [p for d in ("browser_samples", "raw_samples") for p in (f"{d}/{sl}.txt",) if os.path.exists(p)]
    if name in feed_src: state = "FEED_EVENTS"
    elif name in ext_src: state = "EXTRACTED"
    elif name in runlog and str(runlog[name]["Events"]) == "0": state = "FEED_EMPTY"
    elif name in none_src: state = "PAGE_NO_EVENTS"
    elif files and all(os.path.getsize(p) < 400 for p in files): state = "PAGE_BLANK"
    elif meth in ("html", "jsonld", "browser", "stealth") and r["paused"].upper() != "TRUE" and not files: state = "NO_PAGE"
    elif r["paused"].upper() == "TRUE" and re.search(r"wrong or dead address|needs (an )?address|no address", st, re.I): state = "NEEDS_ADDRESS"
    elif r["paused"].upper() == "TRUE": state = "NO_CALENDAR"
    else: state = "OTHER"
    cov.append([lst, name, meth, state, kept_n.get(name, 0)])
with open("census_coverage.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["list", "name", "method", "state", "events_kept"]); w.writerows(cov)
import collections
print("coverage", dict(collections.Counter(c[3] for c in cov)))
print("kept", len(kept), "from", len({k[5] for k in kept}), "sources; dropped", len(dropped), dict(collections.Counter(d[6] for d in dropped)))
