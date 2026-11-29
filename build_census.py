#!/usr/bin/env python3
"""build_census.py [START END]: census_feed.csv (Feed-tab columns) from feed_test_<list>.csv for jewish, meditation,
thinktanks. Same preferences.json filter as build_weekend.py (prefs.match), plus preferences.json "census_drop" rules
(prefs.census_match). Removed rows go to census_filtered_out.csv with Reason. Default window 2026-11-29..2026-12-06;
today's events that started before 12:30 are dropped (NOT_BEFORE env overrides)."""
import csv, html, os, re, sys
import prefs

START, END = (sys.argv[1:3] + ["2026-11-29", "2026-12-06"][len(sys.argv[1:3]):])[:2]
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
for lst in CAT:
    url = {r["name"]: r["url"] for r in csv.DictReader(open(f"{lst}_methods.csv", encoding="utf-8"))}
    desc = {}
    for r in csv.DictReader(open(f"feed_desc_{lst}.csv", encoding="utf-8")):
        desc[(r["title"], r["source"])] = r["desc"]
    seen = set()
    for r in csv.DictReader(open(f"feed_test_{lst}.csv", encoding="utf-8")):
        if not (START <= r["Date"] <= END):
            continue
        if r["Time"] and f"{r['Date']} {r['Time']}" < NOW:
            continue
        title, venue = html.unescape(r["Title"]).strip(), html.unescape(r["Venue"]).strip()
        row = {"Title": title, "Venue": venue, "Source": r["Source"]}
        m = prefs.match(title + " | " + r["Source"]) or prefs.census_match(row)
        if not m and r["Time"] and not re.match(r"\d\d:\d\d", r["Time"]):
            m = ("bad time", "scraped junk in Time", r["Time"])
        k = (r["Date"], r["Time"], re.sub(r"\W+", "", title.lower()), r["Source"])
        if not m and k in seen:
            m = ("duplicate", "same date+time+title+source", title)
        seen.add(k)
        link = r["Link"] if r["Link"].startswith("http") else url.get(r["Source"], "")
        if not m and not (r["Date"] and title and r["Source"] and link.startswith("http")):
            m = ("incomplete", "needs Date, Title, Source and http Link", "")
        if m:
            dropped.append([r["Date"], ampm(r["Time"]), title, r["Source"], r["Link"], lst, m[0], f'{m[1]} (matched "{m[2]}")'])
        else:
            kept.append([False, r["Date"], ampm(r["Time"]), title, "" if venue.startswith("http") else venue, r["Source"], link,
                         CAT[lst], words(desc.get((r["Title"], r["Source"]), "")), r["Time"] or "99:99"])
kept.sort(key=lambda x: (x[1], x[9], x[5]))
with open("census_feed.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Pick", "Date", "Time", "Title", "Venue", "Source", "Link", "Category", "Description"])
    for k in kept: w.writerow(k[:9])
with open("census_filtered_out.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Date", "Time", "Title", "Source", "Link", "List", "Reason", "Rule"])
    dropped.sort(key=lambda x: (x[6], x[0], x[1])); w.writerows(dropped)
print("kept", len(kept), "from", len({k[5] for k in kept}), "sources; dropped", len(dropped))
