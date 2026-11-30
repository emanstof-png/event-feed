#!/usr/bin/env python3
"""onboard_apply.py: Onboarding Step 4. Writes each org's tag into <list>_methods.csv from its receipt.
No agent types a method: the method, feed and status come only from onboard/<list>/<slug>.json
(written by onboard.py after a run that returned events) and, for UNSURE receipts, the Haiku review
in onboard/<list>/<slug>.review.json ({"decision": "approve" | "reject", "candidate": 0, "reason": "..."},
see briefs/ONBOARD_REVIEW.md).

    python onboard_apply.py --list thinktanks [--names "Org A" ...]

Then: FEED_LIST=<list> python sync_playbook.py, python check.py, commit, and copy the list's tab to the Sheet.
check.py fails if a PROVEN row does not match its receipt."""
import argparse, csv, json, os, re, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lists
from onboard import slug, OUT, TZ

HOW = {
    "ical": "readers/ical.py parses the .ics in J (recurring rules expanded).",
    "api": "readers/api.py calls the JSON in J ({start} date substitution); known shape or Haiku. Browser fallback on error/0.",
    "xhr": "readers/api.py replays the call in J (URL, then #JSON request options: post/headers/filter, {start}/{end} filled in); known shape. Browser fallback on error/0.",
    "rss": "readers/rss.py parses the RSS in J; Haiku extracts dates. Browser fallback on 0.",
    "jsonld": "readers/html.py fetches B; JSON-LD if present, else Haiku on page text. Browser fallback on error/0.",
    "html": "readers/html.py fetches B; JSON-LD if present, else Haiku on page text. Browser fallback on error/0.",
    "browser": "readers/browser.py renders B with the stealth browser, then Haiku extracts events.",
    "stealth": "readers/browser.py renders B with the stealth browser, then Haiku extracts events.",
    "recurring": "recurring: fetch.py generates dates from the rule in J (readers/recurring.py).",
    "none": "skipped by fetch.py; see K for why.",
}


def tried_note(rec):
    parts = [f"{t.get('step')} {t.get('method')}: {t.get('result')}" for t in rec.get("tried", [])]
    return "; ".join(parts)


def tag(row, rec, review, L):
    """Return the new values for one row, from the receipt (and review) only."""
    day = (rec.get("checked") or datetime.now(TZ).strftime("%Y-%m-%d"))[:10]
    rpath = f"{OUT}/{L}/{slug(row['name'])}.json"
    page = rec.get("event_page") or ""
    via = " > ".join(rec.get("linked_via") or [])
    verdict, method, feed, samples = rec.get("verdict"), rec.get("method", "none"), rec.get("feed_url", ""), rec.get("samples", [])
    reviewed = ""
    if verdict == "UNSURE" and review:
        if review.get("decision") == "approve" and rec.get("candidates"):
            c = rec["candidates"][int(review.get("candidate", 0))]
            verdict, method, feed, samples = "PROVEN", c["method"], c.get("feed_url", ""), c.get("samples", [])
            reviewed = f" (Haiku review approved: {review.get('reason', '')[:120]})"
        elif review.get("decision") == "reject":
            verdict = "NEEDS_ERIC"
            rec = {**rec, "why": f"Haiku review rejected: {review.get('reason', '')[:160]}"}
    new = {}
    if verdict == "PROVEN":
        n = len(samples) if method == "recurring" else max(rec.get("upcoming", 0), len(samples))
        thin = " (thin)" if method != "recurring" and n < 3 else ""
        new = {"method": method, "feed_url": feed, "verified": "recurring" if method == "recurring" else str(n),
               "status": f"PROVEN: {'rule quoted from page' if method == 'recurring' else f'{n} upcoming'}{thin} {day} via {method}{reviewed}; receipt {rpath}"}
        if page:
            new["url"] = page
    elif verdict == "BLOCKED":
        new = {"method": "none", "feed_url": "", "verified": "", "status": f"BLOCKED: {day} onboard: {rec.get('why', '')}; receipt {rpath}"}
    elif verdict == "EMPTY":
        new = {"method": "none", "feed_url": "", "verified": "", "status": f"EMPTY: {day} onboard: {rec.get('why', '')}; event page {page}; receipt {rpath}"}
    elif verdict == "UNSURE":
        new = {"method": "none", "feed_url": "", "verified": "", "status": f"NEEDS REVIEW: {day} onboard: {rec.get('why', '')}; receipt {rpath}"}
    else:
        new = {"method": "none", "feed_url": "", "verified": "", "status": f"NEEDS ERIC: {day} onboard: {rec.get('why', '')}; receipt {rpath}"}
    new["how"] = HOW.get(new["method"], HOW["none"])
    smp = "; ".join(f"{s['date']} {s['title'][:60]}" for s in samples)
    note = f"{day} onboard: page {page or '-'}{f' (via {via})' if via else ''}; tried: {tried_note(rec)}" + (f"; samples: {smp}" if smp else "")
    old = (row.get("notes") or "").strip()
    new["notes"] = (note + (" | " + old if old else ""))[:1500]
    return new


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("--names", nargs="*", default=[])
    a = ap.parse_args(argv)
    L = a.list
    path = lists.LISTS[L]["csv"]
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    cols = list(rows[0].keys())
    counts, changed = {}, 0
    for r in rows:
        if a.names and r["name"] not in a.names:
            continue
        rp = os.path.join(OUT, L, slug(r["name"]) + ".json")
        if not os.path.exists(rp):
            continue
        rec = json.load(open(rp, encoding="utf-8"))
        vp = rp[:-5] + ".review.json"
        review = json.load(open(vp, encoding="utf-8")) if os.path.exists(vp) else None
        new = tag(r, rec, review, L)
        r.update(new)
        changed += 1
        k = new["status"].split(":")[0]
        counts[k] = counts.get(k, 0) + 1
    raw = open(path, "rb").read(4096)
    eol = "\r\n" if b"\r\n" in raw else "\n"           # keep the file's own line endings: a one-row change stays one row in git
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator=eol); w.writeheader(); w.writerows(rows)
    print(f"{L}: {changed} row(s) tagged from receipts: {counts}")


if __name__ == "__main__":
    main()
