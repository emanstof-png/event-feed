#!/usr/bin/env python3
"""check.py: the mechanical half of RULES.md. Run before every commit; CI runs it on every push.
Exit 1 with a list of violations, or 0 and "OK".

    python check.py            # checks sources_methods.csv, PLAYBOOK.md, readers/, fetch.py
    python check.py --sheet    # also compares the live sheet to the snapshot (needs GOOGLE_SERVICE_ACCOUNT_JSON)
"""
import csv, importlib, os, py_compile, subprocess, sys
from lists import LISTS

ALLOWED = {"ical", "api", "xhr", "rss", "html", "jsonld", "reader", "browser", "stealth", "recurring", "none", "human"}
NEEDS_FEED = {"ical", "api", "xhr", "rss", "recurring"}
MODULE = {"ical": "ical", "api": "api", "xhr": "api", "rss": "rss", "html": "html", "jsonld": "html", "reader": "html",
          "browser": "browser", "stealth": "browser", "recurring": "recurring"}
STATUS_PREFIX = ("PROVEN", "LIVE", "RECURRING", "NEEDS BROWSER", "NEEDS HUMAN", "EMPTY", "UNTESTED", "PAUSED")
problems = []

def bad(row, msg):
    problems.append(f"row {row['row']} {row['name'][:40]}: {msg}")

def load(path="sources_methods.csv"):
    return list(csv.DictReader(open(path, newline="", encoding="utf-8")))

def check_rows(rows):
    seen = set()
    for r in rows:
        m, feed, url, status = r["method"].strip(), r["feed_url"].strip(), r["url"].strip(), r["status"].strip()
        if r["name"] in seen: bad(r, "duplicate name")
        seen.add(r["name"])
        if m != m.lower() or m not in ALLOWED: bad(r, f"method '{m}' not in {sorted(ALLOWED)}")
        if not url.startswith("http"): bad(r, "URL (column B) is not http")
        if m in NEEDS_FEED and not feed: bad(r, f"method {m} needs a Feed URL / rule in J")
        if m in ("ical", "api", "xhr", "rss") and not feed.startswith("http"): bad(r, "feed must be an http URL")
        if m == "recurring":
            try:
                sys.path.insert(0, "."); from readers.recurring import read
                read({"name": r["name"], "url": url, "feed_url": feed}, 60)
            except Exception as e:
                bad(r, f"recurring rule does not parse: {e}")
        if m in ("browser", "stealth") and feed and not feed.startswith("http"): bad(r, "browser J must be a URL or blank")
        if m != "none" and not status.startswith(STATUS_PREFIX): bad(r, f"status must start with one of {STATUS_PREFIX}")
        if m == "none" and not status.startswith(("EMPTY", "NEEDS", "UNTESTED", "BLOCKED")): bad(r, "method none needs an EMPTY/NEEDS/UNTESTED/BLOCKED status saying why")
        if status.startswith("NEEDS REVIEW") and m != "none": bad(r, "NEEDS REVIEW rows carry no method until the review is applied")
        if status.startswith("EMPTY") and len(status) < 12: bad(r, "EMPTY must say what was checked")
        if m in MODULE and f"readers/{MODULE[m]}.py" not in r["how"] and m != "recurring": bad(r, f"How to read (N) does not name readers/{MODULE[m]}.py")
        if m == "recurring" and "recurring" not in r["how"]: bad(r, "How to read (N) should say recurring")
        if m in ("browser", "stealth"):
            want = "J" if feed else "B"
            if f"renders {want}" not in r["how"]: bad(r, f"How to read (N) must say 'renders {want}' (browser reads J when J is a URL)")

def check_receipts(rows, list_name):
    """Nov 29 (Onboarding): a PROVEN row's method, feed and page must equal its receipt from onboard.py
    (or the Haiku-approved candidate in the review file). Nobody types a tag by hand."""
    import json, re as _re
    for r in rows:
        st = r["status"].strip()
        if not st.startswith("PROVEN"):
            continue
        m = _re.search(r"receipt (onboard/\S+\.json)", st)
        if not m or not os.path.exists(m.group(1)):
            bad(r, "PROVEN needs 'receipt onboard/<list>/<slug>.json' in the status, and that file committed"); continue
        rec = json.load(open(m.group(1), encoding="utf-8"))
        want = (rec.get("method"), rec.get("feed_url", ""))
        if rec.get("verdict") == "UNSURE":
            vp = m.group(1)[:-5] + ".review.json"
            rv = json.load(open(vp, encoding="utf-8")) if os.path.exists(vp) else {}
            if rv.get("decision") != "approve" or not rec.get("candidates"):
                bad(r, "PROVEN from an UNSURE receipt needs an approving review file"); continue
            c = rec["candidates"][int(rv.get("candidate", 0))]
            want = (c["method"], c.get("feed_url", ""))
        elif rec.get("verdict") != "PROVEN":
            bad(r, f"status PROVEN but the receipt says {rec.get('verdict')}"); continue
        if (r["method"], r["feed_url"].strip()) != want:
            bad(r, f"method/feed {(r['method'], r['feed_url'][:40])} differ from the receipt {(want[0], (want[1] or '')[:40])}")
        if rec.get("event_page") and r["url"].strip() != rec["event_page"]:
            bad(r, "URL (B) differs from the receipt's event page")
        if rec.get("list") and rec["list"] != list_name:
            bad(r, f"receipt belongs to list {rec['list']}")


def check_playbook(rows, pb="PLAYBOOK.md"):
    if not os.path.exists(pb):
        problems.append(f"{pb} missing"); return
    text = open(pb, encoding="utf-8").read()
    if "Generated by `sync_playbook.py`" not in text:
        problems.append(f"{pb} was not generated by sync_playbook.py")
    body = [l for l in text.splitlines() if l.startswith("| ") and l[2].isdigit()]
    if len(body) != len(rows):
        problems.append(f"{pb} has {len(body)} rows, its csv has {len(rows)}; run python sync_playbook.py (FEED_LIST=... for other lists)")
    for r, line in zip(rows, body):
        if f"| {r['method']} |" not in line:
            problems.append(f"{pb} row {r['row']} method differs from csv; run python sync_playbook.py"); break

def check_do_not_scrape():
    """Every DO_NOT_SCRAPE.csv row names a real source and that source is paused (Nov 28)."""
    import lists as _lists
    try:
        dns = list(csv.DictReader(open("DO_NOT_SCRAPE.csv", newline="", encoding="utf-8")))
    except FileNotFoundError:
        return
    for d in dns:
        rows = {r["name"]: r for r in csv.DictReader(open(_lists.LISTS[d["list"]]["csv"], newline="", encoding="utf-8"))}
        r = rows.get(d["name"])
        if r is None:
            problems.append(f"DO_NOT_SCRAPE: {d['name']!r} is not in the {d['list']} list")
        elif (r.get("paused") or "").strip().upper() != "TRUE":
            problems.append(f"DO_NOT_SCRAPE: {d['name']!r} must have paused=TRUE in {d['list']}")


def check_feed():
    """The last committed feed: every row has a date, a title and an http link."""
    if not os.path.exists("feed_test.csv"):
        return
    for i, r in enumerate(csv.DictReader(open("feed_test.csv", newline="", encoding="utf-8")), start=2):
        if not r.get("Link", "").startswith("http"): problems.append(f"feed_test.csv row {i} ({r.get('Source','')[:30]}): empty Link"); break
        if not r.get("Date") or not r.get("Title"): problems.append(f"feed_test.csv row {i}: missing Date or Title"); break


def check_preferences():
    """Nov 28, Eric's hard preferences (preferences.json via prefs.py): no banned row may reach a feed or Regulars,
    and build_weekend.py must not load an excluded list (nightlife). This stops a later agent quietly reverting."""
    import re as _re
    sys.path.insert(0, ".")
    try:
        import prefs
    except Exception as e:
        problems.append(f"prefs.py / preferences.json do not load: {e}"); return
    for f, cols in (("weekend_feed.csv", ("Title", "Source")), ("weekend_feed_elite.csv", ("Title", "Source")), ("census_feed.csv", ("Title", "Source")),
                    ("regulars.csv", ("Series", "Group", "Format"))):
        if not os.path.exists(f):
            continue
        hits = []
        for i, r in enumerate(csv.DictReader(open(f, newline="", encoding="utf-8")), start=2):
            m = prefs.match(" | ".join(r.get(c, "") for c in cols))
            if m: hits.append(f"row {i} {r.get(cols[0], '')[:40]!r}: {m[0]} (matched {m[2]!r})")
        if hits: problems.append(f"PREFERENCES: {len(hits)} banned row(s) in {f}; run python build_weekend.py --refilter: " + "; ".join(hits[:5]))
    if os.path.exists("census_feed.csv"):   # Nov 29: census rows also need Date, Title, Source, http Link and no census_drop hit
        for i, r in enumerate(csv.DictReader(open("census_feed.csv", newline="", encoding="utf-8")), start=2):
            if not (r.get("Date") and r.get("Title") and r.get("Source") and r.get("Link", "").startswith("http")):
                problems.append(f"census_feed.csv row {i}: needs Date, Title, Source and http Link"); break
            m = prefs.census_match(r)
            if m: problems.append(f"PREFERENCES: census_feed.csv row {i} {r['Title'][:40]!r} hits census_drop {m[0]}; run python build_census.py"); break
    for f in ("build_weekend.py", "build_regulars.py", "build_census.py"):
        if not os.path.exists(f):
            continue
        src = open(f, encoding="utf-8").read()
        for k in prefs.EXCLUDED_LISTS:
            if _re.search(rf"{k}_methods\.csv|feed_test_{k}|feed_desc_{k}", src):
                problems.append(f"PREFERENCES: {f} loads the excluded {k} list")
        if "import prefs" not in src:
            problems.append(f"PREFERENCES: {f} must read preferences.json through prefs.py")


def check_code():
    for f in ["fetch.py", "sync_playbook.py", "check.py", "onboard.py", "onboard_apply.py", "move_groups.py", "find_site.py", "needs_eric.py", "sort_site.py", "sort_check.py", "add_groups.py"] + [f"readers/{m}.py" for m in set(MODULE.values())] + ["readers/common.py", "readers/haiku.py"]:
        try: py_compile.compile(f, doraise=True)
        except Exception as e: problems.append(f"{f} does not compile: {e}")
    sys.path.insert(0, ".")
    for m in set(MODULE.values()):
        try: importlib.import_module(f"readers.{m}")
        except Exception as e: problems.append(f"readers/{m}.py does not import: {type(e).__name__}: {e}")
    for f in ["CLAUDE.md", "RULES.md", "readers/README.md", "requirements.txt", "briefs/SCOUT_VERIFY.md",
              "briefs/SCOUT_RENDER.md", "briefs/BLURB.md", "render_test.py", ".github/workflows/render.yml",
              ".github/workflows/weekly.yml", ".github/workflows/feedtest.yml", ".github/workflows/check.yml",
              "onboard.py", "onboard_apply.py", ".github/workflows/onboard.yml", "briefs/ONBOARD_REVIEW.md", "move_groups.py"]:
        if not os.path.exists(f): problems.append(f"{f} missing")
    import glob, re as _re
    for f in glob.glob("briefs/*.md"):   # RULES 12: scouts read committed files, never fetch live
        for n, line in enumerate(open(f, encoding="utf-8"), 1):
            if _re.search(r"\b(WebFetch|WebSearch)\b", line) and not _re.search(r"(?i)\b(do not|never|no live)\b", line):
                problems.append(f"{f}:{n} tells a scout to fetch live (RULES 12)")
    try:
        out = subprocess.run(["git", "grep", "-nE", r"(sk-ant-|\"private_key\")", "--", ".", ":!check.py"], capture_output=True, text=True)
        if out.stdout.strip(): problems.append("a secret-looking string is committed:\n" + out.stdout[:500])
    except Exception:
        pass

def check_sheet(rows):
    import json
    import gspread
    from google.oauth2.service_account import Credentials
    creds = Credentials.from_service_account_info(json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]),
                                                  scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    sh = gspread.authorize(creds).open_by_key(os.environ.get("SHEET_ID", "1vDMP4n3bOBGGvwZ9PerbctPr4uGhiRvxu1cPv_QROYg"))
    vals = sh.worksheet("Sources").get_all_values()[1:]
    live = {r[0]: (r[8].lower(), r[9]) for r in vals if r and r[0].strip()}
    for r in rows:
        if r["name"] not in live: problems.append(f"{r['name']} in csv but not in sheet")
        elif live[r["name"]] != (r["method"], r["feed_url"]):
            problems.append(f"{r['name']}: sheet says {live[r['name']]}, csv says {(r['method'], r['feed_url'])}; run python sync_playbook.py --from-sheet")
    for n in live:
        if n not in {r["name"] for r in rows}: problems.append(f"{n} in sheet but not in csv")

def check_sorting():
    """Nov 29 (Eric): each group lives in exactly one list, and each category belongs to one list.
    A Jewish group in main or an embassy outside elite shows up here as a category used by two lists.
    Sorting rules: the events-onboarding skill, "Intake"."""
    names, cats = {}, {}
    for key, L in LISTS.items():
        if not os.path.exists(L["csv"]):
            continue
        for r in csv.DictReader(open(L["csv"], newline="", encoding="utf-8")):
            n = r["name"].strip().lower()
            if n in names and names[n] != key:
                problems.append(f"SORTING: {r['name']!r} is in both {names[n]} and {key}; keep one copy (python move_groups.py)")
            names.setdefault(n, key)
            c = (r.get("category") or "").strip()
            if c:
                cats.setdefault(c, {}).setdefault(key, []).append(r["name"])
    for c, where in cats.items():
        if len(where) > 1:
            small = min(where, key=lambda k: len(where[k]))
            problems.append(f"SORTING: category {c!r} is used by {sorted(where)}; it belongs to one list "
                            f"(e.g. {small}: {', '.join(where[small][:3])})")


if __name__ == "__main__":
    rows = load()
    check_rows(rows); check_receipts(rows, "main"); check_playbook(rows); check_code(); check_feed(); check_do_not_scrape(); check_preferences(); check_sorting()
    for key, L in LISTS.items():   # every other list: same rules (Elite Sources, Oct 24)
        if key != "main" and os.path.exists(L["csv"]):
            n0 = len(problems); other = load(L["csv"]); check_rows(other); check_receipts(other, key); check_playbook(other, L["playbook"])
            problems[n0:] = [f"[{key}] {p}" for p in problems[n0:]]
    if "--sheet" in sys.argv:
        if os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"): check_sheet(rows)
        else: print("(--sheet skipped: no GOOGLE_SERVICE_ACCOUNT_JSON)")
    if problems:
        print(f"{len(problems)} problem(s):"); print("\n".join(" - " + p for p in problems)); sys.exit(1)
    extra = "".join(f", {len(load(L['csv']))} {k}" for k, L in LISTS.items() if k != "main" and os.path.exists(L["csv"]))
    print(f"OK: {len(rows)} sources{extra}, playbooks in sync, readers import")
