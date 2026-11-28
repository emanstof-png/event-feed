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
