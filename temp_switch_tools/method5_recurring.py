#!/usr/bin/env python3
"""Method 5: recurring rule.

usage: python3 method5_recurring.py ID "PAGE"
Prints POSITIVE or FALSE and saves one line to the results file.
POSITIVE = the page's visible text states a repeating day with a time, in a form the weekly
reader (readers/recurring.py) can use. The rule is saved the way that reader takes it:
  weekly; thu; 20:45        monthly; 1,3 thu; 19:00
Only weekly-on-named-days and monthly-by-number rules. "Every other", "last Friday" and the like
cannot be written for the reader, so they are not counted.
"""
import re, sys
from common import read_page, visible_text, finish

METHOD = "method 5 recurring"
DAY = r'(Mon|Tues?|Wed(?:nes)?|Thu(?:rs)?|Fri|Sat(?:ur)?|Sun)(?:day)?'
ORD = {"1st": 1, "first": 1, "2nd": 2, "second": 2, "3rd": 3, "third": 3, "4th": 4, "fourth": 4}
ORDS = r'(?:1st|first|2nd|second|3rd|third|4th|fourth)'
CANNOT = re.compile(r'\b(every other|alternat\w+|bi-?weekly|fortnight\w*|last|5th|fifth)\b', re.I)
TIME = re.compile(r'\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?(?:\s*(?:-|–|—|to|until)\s*\d{1,2}(?::\d{2})?\s*(a\.?m\.?|p\.?m\.?))?', re.I)


def clock(sentence):
    """First time of day in the sentence as HH:MM, or None."""
    if re.search(r'\bnoon\b', sentence, re.I):
        return "12:00"
    for h, m, ap, ap_end in TIME.findall(sentence):
        ap = (ap or ap_end).lower().replace(".", "")
        if not ap or not 1 <= int(h) <= 12:
            continue
        hour = int(h) % 12 + (12 if ap == "pm" else 0)
        return "%02d:%s" % (hour, m or "00")
    return None


def rules(text):
    """Rules found in the text, in the weekly reader's format."""
    out = []
    for sentence in re.split(r'\n|(?<=[.!?])\s+', text):
        sentence = sentence[:300]
        if CANNOT.search(sentence):
            continue
        when = clock(sentence)
        if not when:
            continue
        monthly = list(re.finditer(r'\b(%s(?:\s*(?:,|and|&)\s*%s)*)\s+%ss?\b' % (ORDS, ORDS, DAY), sentence, re.I))
        for m in monthly:
            nums = sorted({ORD[o.lower()] for o in re.findall(ORDS, m.group(1), re.I)})
            out.append("monthly; %s %s; %s" % (",".join(map(str, nums)), m.group(2)[:3].lower(), when))
        if monthly:
            continue
        days = [d[:3].lower() for d in re.findall(r'\b(?:every|each|weekly on)\s+%s\b' % DAY, sentence, re.I)]
        if not days:
            days = [d[:3].lower() for d in re.findall(r'\b%sdays\b' % DAY.replace('(?:day)?', ''), sentence, re.I)]
        elif days:
            days += [d[:3].lower() for d in re.findall(r'\b(?:and|&|,)\s+%s\b' % DAY, sentence, re.I)]
        if days:
            out.append("weekly; %s; %s" % (",".join(dict.fromkeys(days)), when))
    return list(dict.fromkeys(out))[:5]


def main():
    gid, page = sys.argv[1], sys.argv[2]
    final, code = read_page(page)
    if final is None:
        return finish(gid, METHOD, "FALSE", "page not read: " + code)
    found = rules(visible_text(code))
    if found:
        return finish(gid, METHOD, "POSITIVE", "%s | %s" % (final, " || ".join(found)))
    finish(gid, METHOD, "FALSE", "no repeating day with a time in the page text")


if __name__ == "__main__":
    main()
