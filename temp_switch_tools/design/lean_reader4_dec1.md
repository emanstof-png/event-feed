# Design: lean weekly reader for method 4 pages (Dec 1, Eric asked for a test on 20)

Goal: read a method 4 page's events each week for far fewer Haiku tokens, with the same events.
Test only. Sandbox only. Nothing goes to the Sheet. Do not touch the method tools' behavior.

## Part 1: trim tool `read4_trim.py` (code, no AI)

usage: `python3 read4_trim.py ID "PAGE"`

- Reads the page with `common.read_page` (plain honest request, robots.txt honored).
- Makes the visible text WITH links: before tags are stripped, `<a href="X">words</a>` becomes `words [absolute X]`.
  (Add an option to `common.visible_text`, default off so methods 4 and 5 are unchanged.)
- Finds the lines that hold an upcoming date, using method 4's own `upcoming_dates` on each line.
- Keeps each such line plus the 3 lines before and 3 after. Overlapping windows merge. Blocks are separated by a blank line.
- Writes `/home/user/read4/ID.txt` (trimmed) and, for the comparison test only, `/home/user/read4/ID_full.txt`
  (the full visible text with links, cut at 60,000 characters as the old reader does).
- Fingerprint = sha1 of the trimmed text. If `/home/user/read4/last.txt` has a line `ID fingerprint` that matches, print UNCHANGED.
  Otherwise print CHANGED. If the page cannot be read or has no upcoming dates, print FALSE.
- Appends one line to `/home/user/read4/trim.txt`: `ID | word | full chars | trimmed chars | dates found | fingerprint`.

## Part 2: lean reader agent (Haiku) - written and launched by the lead, not part of the build

Reads `ID.txt`, writes `ID_events.txt`, one event per line: `YYYY-MM-DD | HH:MM or blank | title | venue | link`.

## Part 3: check tool `read4_check.py` (code, no AI)

usage: `python3 read4_check.py ID [SUFFIX]`  (SUFFIX "" reads ID_events.txt against ID.txt; SUFFIX "_full" reads ID_events_full.txt against ID_full.txt)

- Keeps an event only if its date is today or later, is one of the dates `upcoming_dates` finds in that text file,
  and at least half of the title's words of 4+ letters appear in that text file (case ignored).
- Writes kept events to `ID_events_ok.txt` (or `ID_events_full_ok.txt`), dropped ones to `/home/user/read4/log.txt` with the reason.
- Prints `kept N dropped M`.

## Test (20 pages that got method 4 tonight)

A11 A17 A18 A19 A20 B13 B14 B15 B19 C12 C17 D01 D02 D03 D04 D05 D06 D08 D09 D10
(pages: see `test_results/waterfall_run2_dec1.md` for the addresses in the result lines, and the lists it names).

Two Haiku readings of the same 20: one from the trimmed files, one from the full files. Compare the checked events
(date + title) and the Haiku tokens used. Pass: the trimmed reading finds the same events for far fewer tokens.
