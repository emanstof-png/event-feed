"""prefs.py: Eric's hard preferences as code. Reads preferences.json (the only place the patterns live).
reason(text) -> "" if allowed, else the banned reason ("alcohol-centred", "comedy", "dance (not tango)")."""
import json, os, re

P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "preferences.json"), encoding="utf-8"))
_ALLOW = re.compile("|".join(P["allow_phrases"]), re.I)
_BANNED = [(b["reason"], b["rule"], re.compile("|".join(b["patterns"]), re.I),
            re.compile("|".join(b["unless"]), re.I) if b["unless"] else None) for b in P["banned"]]
EXCLUDED_LISTS = set(P["excluded_lists"])


def match(text):
    """(reason, rule, matched words) or None."""
    raw = text or ""
    cut = _ALLOW.sub(" ", raw)
    for why, rule, rx, unless in _BANNED:
        m = rx.search(cut)
        if m and not (unless and unless.search(raw)):
            return why, rule, m.group(0)
    return None


def reason(text):
    m = match(text)
    return m[0] if m else ""


_LF = P.get("low_fit")
_LF_RX = re.compile("|".join(_LF["patterns"]), re.I) if _LF else None
_LF_UN = re.compile("|".join(_LF["unless"]), re.I) if _LF and _LF.get("unless") else None


def low_fit(text):
    """(fit, reason, rule, matched words) when a series is a low-conversation game-store night, else None."""
    if not _LF_RX:
        return None
    m = _LF_RX.search(text or "")
    if m and not (_LF_UN and _LF_UN.search(text)):
        return _LF["fit"], _LF["reason"], _LF["rule"], m.group(0)
    return None


# Nov 29: census volume rules (preferences.json "census_drop"); separate from the hard "banned" list.
_CD = [(c["reason"], c["rule"], c["fields"], re.compile("|".join(c["patterns"]), re.I),
        re.compile("|".join(c["unless"]), re.I) if c.get("unless") else None)
       for c in P.get("census_drop", {}).get("rules", [])]


def census_match(row):
    """(reason, rule, matched words) for a feed row dict (Title, Venue, ...) hitting a census_drop rule, else None."""
    for why, rule, fields, rx, unless in _CD:
        text = " | ".join(row.get(f, "") or "" for f in fields)
        m = rx.search(text)
        if m and not (unless and unless.search(text)):
            return why, rule, m.group(0)
    ad = P.get("census_drop", {}).get("all_day_no_venue")
    if ad and not (row.get("Time") or "").strip() and not (row.get("Venue") or "").strip():
        t = row.get("Title", "") or ""
        if not re.search("|".join(ad["unless"]), t, re.I):
            return ad["reason"], ad["rule"], "no time, no venue"
    return None
