#!/usr/bin/env python3
"""build_regulars.py: recurring series Eric could commit to (PREFERENCES.md point 1). Nov 28.

  python build_regulars.py candidates   -> regulars_candidates.csv (every series found, before tagging)
  python build_regulars.py final        -> regulars.csv + regulars_dropped.csv (needs regulars_tags.json)

Series come from three places, never invented:
  1. method "recurring" rows in sources_methods.csv / elite_methods.csv (rule in feed_url);
  2. recurring rules scouts recorded on Nov 28 (SCOUT_RULES below; the text is in the notes column of
     sources_methods.csv for each row, "RECURRING ...");
  3. series detected in feed_test.csv / feed_test_elite.csv: same source + normalised title on 2+ dates
     with a regular weekday pattern (weekly, every other week, monthly by nth weekday).
regulars_tags.json comes from a cheap model (invoke_llm in the Composio workbench), keyed by candidate id.
Banned patterns come only from preferences.json via prefs.py; check.py re-checks regulars.csv."""
import csv, datetime as dt, html, json, re, sys
from collections import defaultdict
import prefs

TODAY = dt.date(2026, 11, 29)   # "next date" is on or after this
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ABBR = {d[:3].lower(): i for i, d in enumerate(DAYS)}
ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}

# (sheet row, group, series, freq, weekday, nth, time, where, link). freq: weekly / biweekly / monthly.
# Copied from the scouts' Nov 28 RECURRING notes (v75 blocks); rows whose note gives no day or rule are left out
# (Foodies + New Friends: "day not in files"; Salsa With Silvia, meTumbao, Mambo Fridays: non-tango dance).
SCOUT_RULES = [
    (132, "Bodhi Path DC Meditation", "Weekly Meditation Practices and Dharma Study", "weekly", "sat", 0, "10:30", "", "https://www.meetup.com/bodhi-path-dc-meditation/"),
    (135, "DC Language Exchange Group", "Saturday Language Exchange", "weekly", "sat", 0, "14:00", "", "https://www.meetup.com/dclanguageexchangegroup/"),
    (139, "Insight Meditation of Northern Virginia", "Sunday meditation sit", "weekly", "sun", 0, "09:00", "", "https://www.meetup.com/insight-meditation-of-northern-virginia/events/"),
    (143, "Olli DC", "Friday lecture, then social hour at Pizzeria Paradiso", "weekly", "fri", 0, "13:30", "", "https://www.olli-dc.org/events"),
    (155, "Adas Israel Congregation", "Evening Minyan (Sun-Wed)", "weekly", "sun", 0, "18:00", "Adas Israel, Cleveland Park", "https://calendar.adasisrael.org/events/"),
    (155, "Adas Israel Congregation", "Senior Lunch (Mon-Wed)", "weekly", "mon", 0, "10:00", "Adas Israel, Cleveland Park", "https://calendar.adasisrael.org/events/"),
    (156, "Kesher Israel", "Beginner Hebrew", "weekly", "sun", 0, "17:30", "Kesher Israel, Georgetown", "https://www.kesher.org/cal.php"),
    (156, "Kesher Israel", "Iyun from the Parsha Chabura", "weekly", "wed", 0, "19:10", "Kesher Israel, Georgetown", "https://www.kesher.org/cal.php"),
    (164, "Opening Heart Mindfulness Community", "Monday in-person meditation and topic", "biweekly", "mon", 0, "19:00", "", "https://www.openingheartmindfulness.org/calendar"),
    (169, "Black Studies Book Club (MLK Library)", "Black Studies Book Club", "monthly", "sat", 1, "14:00", "MLK Library", "https://dclibrary.libnet.info/event/15624110"),   # feed_test.csv: 2026-12-05 14:00, MLK Library (a first Saturday)
    (170, "Hadar DC", "Women's Parashah", "biweekly", "fri", 0, "09:30", "", "https://www.hadar.org/learn/classes-events"),
    (174, "Washington Studio School", "First Friday ArtWalk", "monthly", "fri", 1, "18:00", "Washington Studio School", "https://www.washingtonstudioschool.org/pubilc-programming-events"),
    (174, "Washington Studio School", "Third Thursday Artist Talk", "monthly", "thu", 3, "", "Washington Studio School", "https://www.washingtonstudioschool.org/pubilc-programming-events"),
    (186, "Washington Hebrew Congregation", "Caregiver and Me Group", "weekly", "wed", 0, "09:30", "", "https://shalomdc.org/organizer/washington-hebrew-congregation"),
    (192, "Hill Havurah", "Yoga Kabbalat Shabbat", "monthly", "fri", 1, "", "", "https://www.hillhavurah.org/get-involved/calendar-of-events/"),
    (194, "Tifereth Israel Congregation", "Parashat HaShavua Class", "weekly", "mon", 0, "11:00", "Tifereth Israel", "https://www.tifereth-israel.org/event/parashat-hashavua-class9.html"),
    (196, "U.S. Chess Center", "Saturday Afternoon Chess: Open Play", "weekly", "sat", 0, "13:00", "U.S. Chess Center", "https://chessctr.org/calendar"),
    (200, "Lioudmilla Dance Studio", "Argentine Tango 1 (beginners)", "weekly", "tue", 0, "19:00", "Lioudmilla Dance Studio", "https://dancestudiolioudmila.com/calendar"),
    (200, "Lioudmilla Dance Studio", "Argentine Tango 2 (int/adv)", "weekly", "tue", 0, "19:45", "Lioudmilla Dance Studio", "https://dancestudiolioudmila.com/calendar"),
]


def ampm(t):
    m = re.match(r"(\d\d?):(\d\d)", t or "")
    if not m:
        return ""
    h = int(m[1])
    return f"{h % 12 or 12}:{m[2]} {'AM' if h < 12 else 'PM'}"


def nth_of(d):
    return (d.day - 1) // 7 + 1


def next_date(freq, wd, nth, anchor=None):
    d = TODAY
    for _ in range(80):
        if d.weekday() == wd and (freq != "monthly" or nth_of(d) == nth) and \
                (freq != "biweekly" or anchor is None or (d - anchor).days % 14 == 0):
            return d
        d += dt.timedelta(days=1)
    return None


def rule_words(freq, wds, nth, time):
    t = (" " + ampm(time)) if time else ""
    ns = [DAYS[w] + "s" for w in sorted(wds)]
    names = ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1]
    if freq == "weekly":
        return (names if len(wds) < 5 else "Most days") + t
    if freq == "biweekly":
        return f"Every other {DAYS[min(wds)]}" + t
    return f"{ORD.get(nth, str(nth))} {DAYS[min(wds)]} monthly" + t


NORM_DROP = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*\d{0,2}(st|nd|rd|th)?\b|"
                       r"\b(week|session|part|class|day|no\.?)\s*#?\d+\b|\b\d+(st|nd|rd|th)?\b|"
                       r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*day\b", re.I)


def norm(t):
    t = html.unescape(t).lower()
    t = NORM_DROP.sub(" ", t)
    return re.sub(r"[^a-z]+", " ", t).strip()


def from_feeds():
    desc = {}
    for f in ("feed_desc.csv", "feed_desc_elite.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            desc.setdefault((r["title"], r["source"]), r.get("desc", ""))
    groups = defaultdict(list)
    for f in ("feed_test.csv", "feed_test_elite.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if not re.match(r"20\d\d-\d\d-\d\d$", r["Date"]) or re.search(r"no classes|closed|break \(|holiday hours|daily admission", r["Title"], re.I):
                continue
            k = norm(r["Title"])
            if len(k) < 4:
                continue
            groups[(r["Source"], k)].append(dict(r, _f=f))
    out = []
    for (src, k), rs in groups.items():
        by = defaultdict(dict)   # (weekday, time) -> date -> row
        for r in rs:
            d = dt.date.fromisoformat(r["Date"])
            by[(d.weekday(), (r["Time"] or "")[:5])].setdefault(d, r)
        pats = []
        for (wd, tm), dd in by.items():
            ds = sorted(dd)
            if len(ds) < 2:
                continue
            gaps = {(b - a).days for a, b in zip(ds, ds[1:])}
            if gaps == {7}:
                freq = "weekly"
            elif gaps == {14}:
                freq = "biweekly"
            elif all(g in (28, 35) for g in gaps) and len({nth_of(x) for x in ds}) == 1:
                freq = "monthly"
            elif min(gaps) == 7 and all(g % 7 == 0 and g <= 14 for g in gaps):
                freq = "weekly"   # one week skipped (holiday)
            else:
                continue
            pats.append((freq, wd, tm, ds, dd))
        if not pats:
            continue
        # one series per source+title+time+frequency; weekdays with the same time and cadence merge
        merged = defaultdict(list)
        for p in pats:
            merged[(p[0], p[2])].append(p)
        for (freq, tm), ps in merged.items():
            wds = {p[1] for p in ps}
            allrows = {d: r for p in ps for d, r in p[4].items()}
            ds = sorted(allrows)
            fut = [d for d in ds if d >= TODAY]
            nd = fut[0] if fut else next_date(freq, min(wds), nth_of(ds[0]), ds[0])
            r0 = allrows[fut[0]] if fut else allrows[ds[-1]]
            venues = [allrows[d]["Venue"] for d in ds if allrows[d]["Venue"]]
            out.append(dict(group=src, series=html.unescape(r0["Title"]), freq=freq, wds=wds,
                            when=rule_words(freq, wds, nth_of(ds[0]), tm), where=max(set(venues), key=venues.count) if venues else "",
                            next=nd.isoformat() if nd else "", time=ampm(tm), link=r0["Link"],
                            desc=desc.get((r0["Title"], src), "")[:300],
                            sources=f"{r0['_f']}: {len(ds)} dates " + ", ".join(d.isoformat() for d in ds[:6]) + (" ..." if len(ds) > 6 else "")))
    return out


def from_rules():
    out = []
    names = {}
    for f in ("sources_methods.csv", "elite_methods.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            names[(f, r["row"])] = r
            if r["method"] != "recurring":
                continue
            p = [x.strip() for x in r["feed_url"].split(";")]
            freq, spec, tm = p[0], p[1], p[2][:5]
            venue = p[3] if len(p) > 3 else ""
            title = p[4] if len(p) > 4 else r["name"]
            m = re.match(r"([\d,]+)\s+(\w+)", spec)
            nths = [int(x) for x in m[1].split(",")] if m else [0]
            wds = {ABBR[x[:3]] for x in (m[2] if m else spec).split(",")}
            for nth in nths:
                nds = [next_date(freq, w, nth) for w in wds]
                nd = min(x for x in nds if x)
                when = rule_words(freq, wds, nth, tm) if freq != "monthly" or len(nths) == 1 else \
                    f"{' and '.join(ORD[n] for n in nths)} {DAYS[min(wds)]} monthly {ampm(tm)}".strip()
                out.append(dict(group=r["name"], series=title, freq=freq, wds=wds, when=when, where=venue, next=nd.isoformat(),
                                time=ampm(tm), link=r["url"], desc="",
                                sources=f"{f} row {r['row']} method recurring: {r['feed_url']}"))
                if freq == "monthly" and len(nths) > 1:
                    break
    for row, grp, title, freq, wd, nth, tm, where, link in SCOUT_RULES:
        w = ABBR[wd]
        note = names.get(("sources_methods.csv", str(row)), {}).get("notes", "")
        m = re.search(r"RECURRING ([^;]{0,160})", note)
        out.append(dict(group=grp, series=title, freq=freq, wds={w}, when=rule_words(freq, {w}, nth, tm), where=where,
                        next=(next_date(freq, w, nth) or "").__str__(), time=ampm(tm), link=link, desc="",
                        sources=f"scout note, sources_methods.csv row {row}: " + (m[1] if m else "")))
    return out


def candidates():
    rules, feeds = from_rules(), from_feeds()
    seen, allc, pre = set(), [], []
    slot = {(c["group"], min(c["wds"]), c["time"]): c for c in rules}
    for c in rules + feeds:   # a rule and a detected series for the same group+title (or same day+time): keep the rule, add the dates
        k = (c["group"], norm(c["series"])[:30]) + (() if c in rules else (min(c["wds"]), c["time"]))   # same title on another day = own series
        r = slot.get((c["group"], min(c["wds"]), c["time"]))
        if "feed_test" in c["sources"] and r is not None and r is not c:
            r["sources"] += " | " + c["sources"]; r["desc"] = r["desc"] or c["desc"]
            continue
        if k in seen:
            for a in allc:
                if (a["group"], norm(a["series"])[:30]) == k[:2] and "feed_test" in c["sources"]:
                    a["sources"] += " | " + c["sources"]; a["desc"] = a["desc"] or c["desc"]
            continue
        seen.add(k)
        m = prefs.match(" | ".join([c["series"], c["group"]]))
        if m:
            pre.append((c, m)); continue
        allc.append(c)
    with open("regulars_candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "series", "when", "where", "next", "link", "desc", "sources", "wd"])
        for i, c in enumerate(allc, 1):
            w.writerow([i, c["group"], c["series"], c["when"], c["where"], c["next"], c["link"], re.sub(r"\s+", " ", html.unescape(c["desc"])),
                        c["sources"], (min(c["wds"]) + 1) % 7])   # wd: 0 = Sunday
    with open("regulars_prefiltered.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Time", "Title", "Source", "Link", "Reason", "Rule"])
        for c, (why, rule, hit) in pre:
            w.writerow([c["next"], c["time"], c["series"], c["group"], c["link"], why, f'{rule} (matched "{hit}"); recurring {c["when"]}'])
    print(f"regulars_candidates.csv {len(allc)} series ({len(rules)} from rules, {len(feeds)} detected in feeds); "
          f"{len(pre)} dropped by preferences.json before tagging")


BAD_AUD = re.compile(r"kid|child|teen|famil|tot|parent|members only|online|virtual|women only|men only|senior|students only|enrolled", re.I)


def final():
    tags = {str(k): v for k, v in json.load(open("regulars_tags.json"))["tags"].items()}
    keep, drop = [], []
    for c in csv.DictReader(open("regulars_candidates.csv", encoding="utf-8")):
        t = tags.get(c["id"], {})
        if t and t.get("series") != c["series"]:
            sys.exit(f"regulars_tags.json is for another candidates file (id {c['id']}: {t.get('series')!r} vs {c['series']!r}); re-tag")
        fit = int(t.get("fit", 0) or 0)
        why = ""
        lf = prefs.low_fit(c["series"])   # preferences.json "low_fit": game-store play nights -> fit 1
        m = prefs.match(" | ".join([c["series"], c["group"], t.get("format", "")]))
        if m:
            why = f"{m[0]}: {m[1]}"
        elif t.get("format") in ("dance", "show") and not re.search(r"tango|milonga|practica", c["series"], re.I):
            why = f"format {t.get('format')}"
        elif BAD_AUD.search(t.get("audience_note", "") or ""):
            why = f"audience: {t['audience_note']}"
        elif lf:
            fit = lf[0]
            why = f"fit {fit}: {lf[1]}"
        elif fit < 2:
            why = f"fit {fit}: {t.get('reason', '')}"
        if why:
            drop.append((c, t, why)); continue
        keep.append((c, t, fit))
    fp, cp, kp = prefs.P["format_priority"], prefs.P["chat_priority"], prefs.P["cost_priority"]
    rank = lambda lst, v, dflt: lst.index(v) if v in lst else dflt
    # Fit desc, format priority (unlisted formats just before the last, i.e. before games), chat after, cost, weekday from Sunday
    keep.sort(key=lambda x: (-x[2], rank(fp, x[1].get("format"), len(fp) - 1.5), rank(cp, x[1].get("chat_after"), len(cp)),
                             rank(kp, x[1].get("cost"), 1), int(x[0]["wd"]), x[0]["next"]))
    with open("regulars.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Commit", "Fit", "Group", "Series", "When", "Where", "Cost", "Format", "Chat after", "Next date", "Link", "Why", "Source list"])
        for c, t, fit in keep:
            w.writerow([False, fit, c["group"], c["series"], c["when"], c["where"], t.get("cost", "unknown"), t.get("format", ""),
                        t.get("chat_after", ""), c["next"], c["link"], t.get("reason", ""), c["sources"]])
    rows = list(csv.reader(open("regulars_prefiltered.csv", encoding="utf-8")))[1:]
    with open("regulars_dropped.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Time", "Title", "Source", "Link", "Reason", "Rule"])
        w.writerows(rows)
        for c, t, why in drop:
            w.writerow([c["next"], "", c["series"], c["group"], c["link"], why.split(": ", 1)[1] if why.startswith("fit 1: game-store") else why.split(":")[0], f"Regulars: {why}; recurring {c['when']}"])
    print(f"regulars.csv {len(keep)} kept (fit 3: {sum(1 for x in keep if x[2] == 3)}, fit 2: {sum(1 for x in keep if x[2] == 2)}); "
          f"regulars_dropped.csv {len(rows) + len(drop)}")


if __name__ == "__main__":
    {"candidates": candidates, "final": final}[sys.argv[1]]()
