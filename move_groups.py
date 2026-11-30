#!/usr/bin/env python3
"""move_groups.py: move groups between lists, or drop a duplicate copy, in the repo's CSVs.

    python move_groups.py plan.json

plan.json: {"ops": [
   {"op": "move", "from": "main", "to": "elite", "names": ["..."], "category": "optional new category"},
   {"op": "drop", "from": "main", "names": ["..."], "kept_in": "elite"},     # a duplicate: the other copy stays
   {"op": "recategorize", "list": "elite", "names": ["..."], "category": "Galleries & museums"}]}

What it keeps straight: every source list is renumbered to match its Sheet tab after the rows are
deleted; moved rows go to the bottom of the target with the next row numbers; elite-only columns
(programs, access) are carried into notes when a row leaves elite; DO_NOT_SCRAPE labels follow the
group; onboarding receipts move with it. It prints the Sheet plan (rows to copy and delete, by tab)
so the Sheet is changed the same way (see the events-onboarding skill, "Moving groups").
Afterwards: sync_playbook.py for each list, then check.py."""
import csv, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lists
from onboard import slug


def load(p):
    raw = open(p, "rb").read(4096)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8"))), ("\r\n" if b"\r\n" in raw else "\n")


def save(p, rows, eol, cols):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator=eol, extrasaction="ignore"); w.writeheader(); w.writerows(rows)


def main(plan_path):
    plan = json.load(open(plan_path, encoding="utf-8"))
    data = {}
    for L, cfg in lists.LISTS.items():
        rows, eol = load(cfg["csv"])
        data[L] = {"rows": rows, "eol": eol, "cols": list(rows[0].keys()) if rows else []}
    sheet = {"copy": [], "delete": {}, "set_category": [], "set_notes": []}
    moved_to = {}
    for op in plan["ops"]:
        if op["op"] == "recategorize":
            for r in data[op["list"]]["rows"]:
                if r["name"] in op["names"]:
                    r["category"] = op["category"]
                    sheet["set_category"].append([op["list"], r["name"], op["category"]])
            continue
        src = data[op["from"]]
        found = {r["name"] for r in src["rows"]}
        missing = [n for n in op["names"] if n not in found]
        if missing:
            sys.exit(f"not in {op['from']}: {missing}")
        for r in list(src["rows"]):
            if r["name"] not in op["names"]:
                continue
            sheet["delete"].setdefault(op["from"], []).append([int(r["row"]), r["name"]])
            src["rows"].remove(r)
            if op["op"] == "drop":
                continue
            tgt = data[op["to"]]
            if any(x["name"].lower() == r["name"].lower() for x in tgt["rows"]):
                sys.exit(f"{r['name']} is already in {op['to']}: use drop, not move")
            new = {c: r.get(c, "") for c in tgt["cols"]}
            if op["from"] == "elite" and op["to"] != "elite" and (r.get("programs") or r.get("access")):
                new["notes"] = (r["notes"] + f" | Elite programs: {r.get('programs', '')}; access: {r.get('access', '')}").strip(" |")[:1500]
                sheet["set_notes"].append([op["to"], r["name"], new["notes"]])
            if op.get("category"):
                new["category"] = op["category"]
                sheet["set_category"].append([op["to"], r["name"], op["category"]])
            new["row"] = str(len(tgt["rows"]) + 2)
            tgt["rows"].append(new)
            sheet["copy"].append([op["from"], int(r["row"]), r["name"], op["to"], int(new["row"])])
            moved_to[r["name"]] = (op["from"], op["to"])
    for L, d in data.items():                      # renumber: the Sheet shifts up when rows are deleted
        if L in sheet["delete"]:
            for i, r in enumerate(d["rows"]):
                r["row"] = str(i + 2)
    # receipts and status paths follow the group
    for name, (a, b) in moved_to.items():
        old, new = f"onboard/{a}/{slug(name)}.json", f"onboard/{b}/{slug(name)}.json"
        if os.path.exists(old):
            os.makedirs(os.path.dirname(new), exist_ok=True)
            rec = json.load(open(old, encoding="utf-8")); rec["list"] = b; rec["moved"] = f"{a} -> {b}"
            json.dump(rec, open(new, "w", encoding="utf-8"), indent=1, ensure_ascii=False); os.remove(old)
            if os.path.exists(old[:-5] + ".review.json"):
                os.rename(old[:-5] + ".review.json", new[:-5] + ".review.json")
            for r in data[b]["rows"]:
                if r["name"] == name:
                    r["status"] = r["status"].replace(old, new)
    for L, d in data.items():
        save(lists.LISTS[L]["csv"], d["rows"], d["eol"], d["cols"])
    # do-not-scrape: moved groups change list; dropped copies lose their entry if the kept copy has one
    dns, eol = load("DO_NOT_SCRAPE.csv")
    dropped = {(L, n) for op in plan["ops"] if op["op"] == "drop" for L in [op["from"]] for n in op["names"]}
    out, sheet["dns"] = [], []
    for d in dns:
        if (d["list"], d["name"]) in dropped:
            sheet["dns"].append(["remove", d["list"], d["name"]]); continue
        if d["name"] in moved_to and moved_to[d["name"]][0] == d["list"]:
            sheet["dns"].append(["relabel", d["list"], d["name"], moved_to[d["name"]][1]])
            d["list"] = moved_to[d["name"]][1]
        out.append(d)
    save("DO_NOT_SCRAPE.csv", out, eol, list(dns[0].keys()))
    json.dump(sheet, open("move_plan_sheet.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({k: (len(v) if isinstance(v, list) else {a: len(b) for a, b in v.items()}) for k, v in sheet.items()}))


if __name__ == "__main__":
    main(sys.argv[1])
