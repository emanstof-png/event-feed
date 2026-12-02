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
BETWEEN = re.compile(r'\bbetween\s+(\d{1,2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?)\s+and\s+', re.I)
MAX_RULES = 8


def clocks(sentence):
    """Every time of day in the sentence as HH:MM. A range gives its start only. A time without
    am/pm that is not the start of a range is ignored ("10:15 business meeting")."""
    sentence = BETWEEN.sub(r'\1 to ', sentence)            # "between 2:00 and 3:00 pm" is a range
    out = ["12:00"] if re.search(r'\bnoon\b', sentence, re.I) else []
    for h, m, ap, ap_end in TIME.findall(sentence):
        ap = (ap or ap_end).lower().replace(".", "")
        if not ap or not 1 <= int(h) <= 12:
            continue
        out.append("%02d:%s" % (int(h) % 12 + (12 if ap == "pm" else 0), m or "00"))
    return list(dict.fromkeys(out))


def days(sentence):
    """The repeating-day parts of the sentence, without a time: 'weekly; thu' or 'monthly; 1,3 thu'."""
    monthly = list(re.finditer(r'\b(%s(?:\s*(?:,|and|&)\s*%s)*)\s+%ss?\b' % (ORDS, ORDS, DAY), sentence, re.I))
    if monthly:
        return ["monthly; %s %s" % (",".join(map(str, sorted({ORD[o.lower()] for o in re.findall(ORDS, m.group(1), re.I)}))),
                                     m.group(2)[:3].lower()) for m in monthly]
    found = [d[:3].lower() for d in re.findall(r'\b(?:every|each|weekly on)\s+%s\b' % DAY, sentence, re.I)]
    if found:
        found += [d[:3].lower() for d in re.findall(r'\b(?:and|&|,)\s+%s\b' % DAY, sentence, re.I)]
    else:
        found = [d[:3].lower() for d in re.findall(r'\b%sdays\b' % DAY.replace('(?:day)?', ''), sentence, re.I)]
    return ["weekly; %s" % ",".join(dict.fromkeys(found))] if found else []


def sentences(text):
    """Sentences, line by line. A line whose last sentence has a repeating day and no time is read
    together with the first sentence of the next line ("First & Third Thursdays" / "7:30 p.m.")."""
    lines = [[s for s in re.split(r'(?<=[.!?])\s+', line) if s] for line in text.split("\n")]
    out = []
    for i, line in enumerate(lines):
        if not line:
            continue
        last = line[-1]
        if i + 1 < len(lines) and lines[i + 1] and days(last[:300]) and not clocks(" ".join(line)):
            line = line[:-1] + [last + " " + lines[i + 1][0]]
        out += line
    return out


def rules(text):
    """Rules found in the text, in the weekly reader's format. One rule per time."""
    out = []
    for sentence in sentences(text):
        sentence = sentence[:300]
        if CANNOT.search(sentence):
            continue
        for day in days(sentence):
            out += ["%s; %s" % (day, when) for when in clocks(sentence)]
    return list(dict.fromkeys(out))[:MAX_RULES]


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
