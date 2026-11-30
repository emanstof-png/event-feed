#!/usr/bin/env python3
"""sort_check.py: validate the Haiku sort reads and write each group's final list (Eric, Nov 30).

    python sort_check.py                       # every onboard/sites/<slug>.sort.json
    python sort_check.py --categories          # print each list's categories for the Haiku batch line

For each group: the quote must appear in the site snapshot; the list must be one of the six; the category
must already exist in that list. The final list is
  - the list when the code (labels, keywords, or its best guess) and Haiku agree, with the Haiku category, or
  - "ask Eric" (disagreement, unclear, bad quote, unknown category), with both picks and the quote.
Haiku reads every group (it picks the category anyway), so agreement costs nothing extra.
Writes sort.final into onboard/sites/<slug>.json and prints a summary."""
import csv, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lists
from sort_site import ORDER


def categories():
    out = {}
    for L, cfg in lists.LISTS.items():
        if os.path.exists(cfg["csv"]):
            out[L] = sorted({(r.get("category") or "").strip() for r in csv.DictReader(open(cfg["csv"], encoding="utf-8"))} - {""})
    return out


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def main():
    cats = categories()
    if "--categories" in sys.argv:
        print(json.dumps(cats, ensure_ascii=False)); return
    summary = {}
    for sp in sorted(glob.glob("onboard/sites/*.sort.json")):
        rp = sp.replace(".sort.json", ".json")
        if not os.path.exists(rp):
            continue
        rec = json.load(open(rp, encoding="utf-8"))
        s = rec.get("sort") or {}
        h = json.load(open(sp, encoding="utf-8"))
        snap = s.get("snapshot") or {}
        text = norm(" ".join([snap.get("top", ""), " ".join(snap.get("headings", [])), snap.get("body", ""), snap.get("about", "")]))
        problems = []
        q = norm(h.get("quote", ""))
        if h.get("unclear"):
            problems.append(f"Haiku: unclear ({h['unclear']})")
        elif not q or len(q.split()) < 3 or q not in text:
            problems.append("quote not found in the site snapshot")
        hl = h.get("list", "")
        if hl and hl not in ORDER:
            problems.append(f"unknown list {hl}")
        code_list = s.get("decided") or s.get("code_pick") or ""
        final_list = ""                       # code and Haiku must agree on the list (Meridian: keywords alone said thinktanks)
        if hl and hl == code_list:
            final_list = hl
        elif hl:
            problems.append(f"code says {code_list} ({s.get('by') or 'best guess'}), Haiku says {hl}")
        cat = h.get("category", "")
        if final_list and cat not in cats.get(final_list, []):
            problems.append(f"category {cat!r} is not one of {final_list}'s categories")
        if problems or not final_list:
            s["final"] = {"ask_eric": "; ".join(problems) or "no list", "code_pick": s.get("code_pick"), "haiku_pick": hl,
                          "quote": h.get("quote", ""), "category": cat}
            k = "ask Eric"
        else:
            s["final"] = {"list": final_list, "category": cat, "quote": h.get("quote", ""),
                          "by": s.get("by") or "haiku agrees with code"}
            k = final_list
        rec["sort"] = s
        json.dump(rec, open(rp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        summary[k] = summary.get(k, 0) + 1
        print(f"{rec['name'][:40]:40} -> {s['final'].get('list') or 'ASK ERIC: ' + s['final']['ask_eric'][:80]}")
    print(summary)


if __name__ == "__main__":
    main()
