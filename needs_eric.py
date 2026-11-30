#!/usr/bin/env python3
"""needs_eric.py: one CSV of every group the system could not fix on its own (Eric, Nov 29).

Written at the end of every onboarding job: onboard/needs_eric.csv. Always current at
https://raw.githubusercontent.com/emanstof-png/event-feed/main/onboard/needs_eric.csv
Eric pastes the prompt column into Perplexity himself, puts the answer in correct_url, and hands the
file back; the skill then runs those URLs as step 1 (Eric's URL) of find_site / onboarding.

Rows: websites not found after every step of find_site.py (NOT_FOUND with next_step "eric"), and
onboarded groups whose receipt says NEEDS_ERIC (no events page of its own, wrong address, review rejected)."""
import csv, glob, json, os

OUT = "onboard/needs_eric.csv"
COLS = ["list", "name", "problem", "tried", "perplexity_prompt", "correct_url"]


def prompt(name, typ, want_events):
    kind = typ or "community group"
    ask = "its own website and its events or calendar page" if want_events else "its own website"
    return (f"What is the official website of \"{name}\", a {kind} in the Washington, DC area? I need {ask}, "
            f"not Eventbrite, Facebook, Yelp, a listing site or a news article. Reply with the URLs only.")


def write():
    rows, keep = [], {}
    if os.path.exists(OUT):      # keep any correct_url Eric already filled in
        for r in csv.DictReader(open(OUT, encoding="utf-8")):
            if r.get("correct_url"):
                keep[(r["list"], r["name"])] = r["correct_url"]
    for p in sorted(glob.glob("onboard/sites/*.json")):
        s = json.load(open(p, encoding="utf-8"))
        if s.get("verdict") == "NOT_FOUND" and s.get("next_step") == "eric":
            tried = "; ".join(f"{t['source']}: {t['url'][:60]} ({t['reason'][:50]})" for t in s.get("tried", [])[-4:]) or "no candidates from any search"
            rows.append({"list": s.get("list", ""), "name": s["name"], "problem": "website not found",
                         "tried": tried[:400], "perplexity_prompt": prompt(s["name"], s.get("type", ""), False)})
    for p in sorted(glob.glob("onboard/*/*.json")):
        if "/sites/" in p or p.endswith(".review.json"):
            continue
        r = json.load(open(p, encoding="utf-8"))
        rv = p[:-5] + ".review.json"
        v = json.load(open(rv, encoding="utf-8")) if os.path.exists(rv) else {}
        rejected = r.get("verdict") == "UNSURE" and v.get("decision") == "reject"
        if r.get("verdict") == "NEEDS_ERIC" or rejected:
            if v.get("decision") == "approve":
                continue
            why = f"review rejected: {v.get('reason', '')}" if rejected else r.get("why", "")
            rows.append({"list": r.get("list", ""), "name": r["name"], "problem": f"no usable events page: {why[:120]}",
                         "tried": f"address {r.get('org_url', '')}; page {r.get('event_page') or '-'}"[:400],
                         "perplexity_prompt": prompt(r["name"], "", True)})
    for r in rows:
        r["correct_url"] = keep.get((r["list"], r["name"]), "")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    print(write(), "row(s) in", OUT)
