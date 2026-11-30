#!/usr/bin/env python3
"""add_groups.py: Intake stage 5, add new groups as rows (Eric, Nov 30). Nobody types a row by hand.

    python add_groups.py "Group A" "Group B"      # or no names: every sorted group not yet in a list

Takes each group's site receipt (onboard/sites/<slug>.json), which must be FOUND with a final sort
(sort_check.py: list and category agreed by code and Haiku). Then, per group:
  1 duplicate check again: same name or same website domain in ANY list, or on DO_NOT_SCRAPE -> skipped, reported
  2 append a row to that list's CSV at the next row: url = the found site, category = the sorted category,
    method none, status "UNTESTED: added <date> ...", notes = how the site and list were found
  3 drop the group from census_needs_address.csv if it was waiting there
Writes add_plan_sheet.json (tab, row, A:N values in the Sheet's column order) so the Sheet gets the same rows.
Afterwards: sync_playbook.py for each list, check.py, then the Sheet (events-onboarding skill, I-5)."""
import csv, glob, json, os, sys
from datetime import datetime
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lists
from onboard import slug, TZ

HOW_NONE = "skipped by fetch.py; see K for why."


def load(p):
    raw = open(p, "rb").read(4096)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8"))), ("\r\n" if b"\r\n" in raw else "\n")


def save(p, rows, eol, cols):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator=eol, extrasaction="ignore"); w.writeheader(); w.writerows(rows)


def dom(u):
    h = urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def main(names):
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    data = {}
    for L, cfg in lists.LISTS.items():
        rows, eol = load(cfg["csv"])
        data[L] = {"rows": rows, "eol": eol, "cols": list(rows[0].keys())}
    have_name = {r["name"].strip().lower(): L for L, d in data.items() for r in d["rows"]}
    have_dom = {dom(r["url"]): (L, r["name"]) for L, d in data.items() for r in d["rows"] if dom(r["url"])}
    dns = {r["name"].strip().lower() for r in csv.DictReader(open("DO_NOT_SCRAPE.csv", encoding="utf-8"))}
    receipts = sorted(glob.glob("onboard/sites/*.json"))
    receipts = [p for p in receipts if not p.endswith(".sort.json")]
    plan, report = [], []
    for p in receipts:
        rec = json.load(open(p, encoding="utf-8"))
        if names and rec["name"] not in names:
            continue
        fin = (rec.get("sort") or {}).get("final") or {}
        n = rec["name"].strip()
        if rec.get("verdict") != "FOUND" or not fin.get("list"):
            if names:
                report.append(f"{n}: not ready (website {rec.get('verdict')}, sort {fin.get('list') or fin.get('ask_eric') or 'not checked'})")
            continue
        if n.lower() in have_name:
            if names:
                report.append(f"{n}: already in {have_name[n.lower()]}, skipped")
            continue
        if n.lower() in dns:
            report.append(f"{n}: on Do Not Scrape, skipped"); continue
        d0 = dom(rec["url"])
        if d0 in have_dom and not urlparse(rec["url"]).path.strip("/"):
            L2, n2 = have_dom[d0]
            report.append(f"{n}: same website as {n2} ({L2}), skipped; tell Eric"); continue
        L = fin["list"]
        d = data[L]
        row = {c: "" for c in d["cols"]}
        row.update({
            "row": str(len(d["rows"]) + 2), "name": n, "url": rec["url"], "category": fin["category"],
            "paused": "FALSE", "method": "none", "feed_url": "", "verified": "", "how": HOW_NONE,
            "status": f"UNTESTED: added {today}; website via {rec.get('source')}, list by {fin.get('by')}",
            "notes": (f"{today} intake: site {rec['url']} found by {rec.get('source')}; sorted {L} / {fin['category']} "
                      f"(quote: \"{fin.get('quote', '')[:120]}\")")[:1500],
        })
        d["rows"].append(row)
        have_name[n.lower()] = L
        have_dom[d0] = (L, n)
        plan.append({"list": L, "tab": lists.LISTS[L]["sources"], "row": int(row["row"]), "name": n,
                     "values": [n, row["url"], row["category"], "", "FALSE", "", "", "", "none", "", row["status"], "",
                                row["notes"], HOW_NONE]})
        report.append(f"{n}: added to {L} row {row['row']} ({fin['category']})")
    for L, d in data.items():
        save(lists.LISTS[L]["csv"], d["rows"], d["eol"], d["cols"])
    added = {x["name"].lower() for x in plan}
    if added and os.path.exists("census_needs_address.csv"):
        rows, eol = load("census_needs_address.csv")
        keep = [r for r in rows if r["name"].strip().lower() not in added]
        save("census_needs_address.csv", keep, eol, list(rows[0].keys()))
    json.dump(plan, open("add_plan_sheet.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n".join(report) or "nothing to add")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
