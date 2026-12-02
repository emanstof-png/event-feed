# Method 6 rerun after the four fixes (Dec 2, about 2:15 to 2:35am ET)

Built from `design/m6_fixes_dec2.md`, commit 7458d5f. Run in the Composio sandbox by the plain loop `m67/run.sh`
(no AI, no tokens). Same honest user agent, same robots.txt rules. Nothing written to the Sheet.

The four changes:
1. The browser now waits without freezing the page, so the page keeps loading while the tool waits.
2. After the first second, the browser scrolls to the bottom of the page once, so parts that load only when seen start loading.
3. The date reader (shared by methods 4 and 6) now reads "12/4 Friday" (month/day, then the day name).
4. Method 6 has a month-grid reader, used only when the page text gave no dates: a "December 2026" line, then
   the day numbers 1, 2, 3 ... in order, each with text under it. The result says "rendered grid" because it is a
   yes/no signal; which exact days it picks is not to be trusted.

## Totals, the 40 browser pages

| | First run (Dec 2, 1:30am) | Rerun (Dec 2, 2:25am) |
|---|---|---|
| POSITIVE | 12 | 16 |
| Opened, no dates | 19 | 15 |
| Refused (HTTP 403) | 7 | 7 |
| No answer | 1 (E10) | 0 |
| Kept out by robots.txt | 1 (E18) | 1 (E18) |

All 12 earlier POSITIVE pages are still POSITIVE.

## Every page whose result changed

- **E06 Volunteer Arlington: no dates -> POSITIVE (grid, 30 days).** Change 4. The page is a month calendar
  ("DECEMBER 2026", then day numbers with events under them). Expected.
- **E21 Art of Living courses: no dates -> POSITIVE (39 dates).** Change 3. The page writes dates as "12/4 Friday".
  Expected. The count moves from load to load: two later loads, one with the old browser and one with the new,
  both gave 14 dates (2,606 characters each). The 39 came from one heavier load of the same page; the result is POSITIVE either way.
- **E23 Ohev Sholom: no dates -> POSITIVE (grid, 18 days).** Changes 2 and 4: the scroll makes the calendar
  frame load, and the grid reader reads it. Expected. (Reminder: this temple is in Harrisburg, PA.)
- **E10 Bipartisan Policy Center: no answer -> POSITIVE (1 date, "DEC 7, 2026").** The site, not the fixes.
  In the first run the site did not answer at all. This time it answered, and the date is in the ordinary
  "DEC 7, 2026" form, which the old date reader also reads (checked: old and new reader both find 1 date
  on the same text).

Count changed, result the same:
- **E37 National Museum of Women in the Arts: 12 -> 13 dates.** Changes 1 and 2. With the page no longer frozen
  while the tool waits, a donation banner loads too ("Give by December 31 ... we'll match it"), and its date is counted.
  Checked: the old browser gave 2,065 characters and 12 dates, the new one 2,868 characters and 13 dates, a few
  minutes apart. Not an event, but the page was already POSITIVE with 12 real event dates.

Still no dates, as the causes report said they would be: E01 (empty Bookmanager list), E02 (no events), E09 (broken
plugin), E14 (wrong page; needs the Timely address and label reading, which were not approved), E19 (retired Wix app),
E29 and E32 (calendar kept out by robots.txt), E39 (deactivated Mindbody site), plus the homepages and pages with no
dated events (E03, E05, E12, E15, E24, E30, E35, E40). None was expected to turn POSITIVE.

## Method 4 check: same 20 pages before and after change 3

Run with method 4 on the 20 pages of the Dec 1 test (D01 to D20), first with the old code, then with the new code,
about two minutes apart.

- 18 pages: same result and same date count.
- **D07 Writer's Center: 6 -> 7 dates.** The site, not the code. The page prints today's date in its date picker
  ("This Month / 2026-12-02"), and that is the extra date. To check, the page was read once more and both the old and
  the new date reader were run on the same text: both gave 7. The first read most likely got a copy of the page
  saved before midnight, whose picker still showed Dec 1.
- **D11 Ecstatic Dance DC: "no answer" -> "no dates".** The site, not the code: it did not answer the first request,
  and answered the second. Both results are FALSE.

Then, to be sure: each of the 20 pages was read once, and the old and new date reader were run on the same text.
All 19 readable pages gave exactly the same dates (D17 is gone, HTTP 404). Change 3 changed nothing on these 20 pages.

Today's numbers differ slightly from the Dec 1 test (D02 38 -> 37, D10 47 -> 46) because Dec 1 is now past.

## Time per page

- First run: 659 seconds for 40 pages. One page (E10, no answer) took 414 seconds because the sandbox paused the
  loop; without it, 245 seconds for 39 pages, about 6.3 seconds a page.
- Rerun: 280 seconds for 40 pages, 7.0 seconds a page; without E10, 271 seconds for 39 pages, about 6.9 seconds a page.
- So the fixes add about half a second a page. The slowest page was E34 (24 seconds, before 9); it is still POSITIVE
  with the same 4 dates.

## Raw result lines

Method 6 rerun (`b2.out`):

    E01 | browser | FALSE | rendered, no dates | widgets: bookmanager; frames: 0; visible chars: 18
    E02 | browser | FALSE | rendered, no dates | widgets: none; frames: 0; visible chars: 756
    E03 | browser | FALSE | rendered, no dates | widgets: squarespace; frames: 0; visible chars: 3520
    E04 | browser | POSITIVE | rendered: 3 upcoming | widgets: none; frames: 1; visible chars: 1035
    E05 | browser | FALSE | rendered, no dates | widgets: none; frames: 1; visible chars: 3548
    E06 | browser | POSITIVE | rendered grid: 30 upcoming | widgets: galaxydigital; frames: 0; visible chars: 49976
    E07 | browser | FALSE | page not read: HTTP 403
    E08 | browser | FALSE | page not read: HTTP 403
    E09 | browser | FALSE | rendered, no dates | widgets: none; frames: 0; visible chars: 181
    E10 | browser | POSITIVE | rendered: 1 upcoming | widgets: none; frames: 1; visible chars: 4984
    E11 | browser | POSITIVE | rendered: 1 upcoming | widgets: none; frames: 0; visible chars: 1197
    E12 | browser | FALSE | rendered, no dates | widgets: squarespace; frames: 0; visible chars: 1318
    E13 | browser | FALSE | page not read: HTTP 403
    E14 | browser | FALSE | rendered, no dates | widgets: timely,squarespace; frames: 0; visible chars: 4382
    E15 | browser | FALSE | rendered, no dates | widgets: none; frames: 1; visible chars: 6432
    E16 | browser | POSITIVE | rendered: 4 upcoming | widgets: none; frames: 0; visible chars: 3044
    E17 | browser | POSITIVE | rendered: 1 upcoming | widgets: none; frames: 0; visible chars: 3758
    E18 | browser | FALSE | page not read: keep out (robots.txt)
    E19 | browser | FALSE | rendered, no dates | widgets: wix; frames: 0; visible chars: 329
    E20 | browser | POSITIVE | rendered: 1 upcoming | widgets: wix; frames: 1; visible chars: 4726
    E21 | browser | POSITIVE | rendered: 39 upcoming | widgets: none; frames: 1; visible chars: 29
    E22 | browser | POSITIVE | rendered: 2 upcoming | widgets: none; frames: 1; visible chars: 1416
    E23 | browser | POSITIVE | rendered grid: 18 upcoming | widgets: none; frames: 1; visible chars: 2064
    E24 | browser | FALSE | rendered, no dates | widgets: none; frames: 1; visible chars: 3286
    E25 | browser | POSITIVE | rendered: 1 upcoming | widgets: none; frames: 1; visible chars: 7594
    E26 | browser | POSITIVE | rendered: 2 upcoming | widgets: none; frames: 1; visible chars: 2951
    E27 | browser | POSITIVE | rendered: 6 upcoming | widgets: none; frames: 0; visible chars: 4041
    E28 | browser | FALSE | page not read: HTTP 403
    E29 | browser | FALSE | rendered, no dates | widgets: none; frames: 1; visible chars: 7961
    E30 | browser | FALSE | rendered, no dates | widgets: none; frames: 1; visible chars: 6706
    E31 | browser | POSITIVE | rendered: 4 upcoming | widgets: none; frames: 1; visible chars: 3073
    E32 | browser | FALSE | rendered, no dates | widgets: none; frames: 0; visible chars: 5346
    E33 | browser | FALSE | page not read: HTTP 403
    E34 | browser | POSITIVE | rendered: 4 upcoming | widgets: none; frames: 1; visible chars: 1007
    E35 | browser | FALSE | rendered, no dates | widgets: none; frames: 2; visible chars: 6481
    E36 | browser | FALSE | page not read: HTTP 403
    E37 | browser | POSITIVE | rendered: 13 upcoming | widgets: none; frames: 1; visible chars: 2404
    E38 | browser | FALSE | page not read: HTTP 403
    E39 | browser | FALSE | rendered, no dates | widgets: mindbody,healcode; frames: 3; visible chars: 8804
    E40 | browser | FALSE | rendered, no dates | widgets: none; frames: 1; visible chars: 1152

Times (rerun): E01 7s, E02 12, E03 6, E04 10, E05 8, E06 8, E07 0, E08 1, E09 6, E10 9, E11 7, E12 6, E13 1, E14 7,
E15 7, E16 6, E17 7, E18 0, E19 7, E20 9, E21 15, E22 12, E23 7, E24 6, E25 11, E26 7, E27 6, E28 1, E29 7, E30 9,
E31 8, E32 9, E33 1, E34 24, E35 8, E36 1, E37 9, E38 1, E39 8, E40 6.

Times (first run): E01 11s, E02 8, E03 8, E04 9, E05 7, E06 8, E07 0, E08 1, E09 7, E10 414, E11 8, E12 7, E13 1,
E14 6, E15 8, E16 8, E17 7, E18 0, E19 7, E20 9, E21 9, E22 9, E23 9, E24 6, E25 8, E26 7, E27 5, E28 1, E29 8, E30 8,
E31 9, E32 10, E33 1, E34 9, E35 7, E36 1, E37 5, E38 1, E39 7, E40 5.

Method 4, old code (before) and new code (after); only D07 and D11 differ:

    D01 POSITIVE 1 date, first 2026-12-18      (same after)
    D02 POSITIVE 37, first 2026-12-02          (same)
    D03 POSITIVE 18, first 2026-12-02          (same)
    D04 POSITIVE 13, first 2026-12-02          (same)
    D05 POSITIVE 7, first 2026-12-04           (same)
    D06 POSITIVE 4, first 2026-12-04           (same)
    D07 POSITIVE 6, first 2026-12-03           after: POSITIVE 7, first 2026-12-02 (site: date picker shows today)
    D08 POSITIVE 6, first 2026-12-05           (same)
    D09 POSITIVE 12, first 2026-12-11          (same)
    D10 POSITIVE 46, first 2026-12-02          (same)
    D11 FALSE page not read: no answer         after: FALSE no upcoming dates in the page text (site answered)
    D12 FALSE no upcoming dates                (same)
    D13 POSITIVE 2, first 2026-12-10           (same)
    D14 FALSE no upcoming dates                (same)
    D15 FALSE no upcoming dates                (same)
    D16 FALSE schedule page: 2 dates, repeating rule stated   (same)
    D17 FALSE page not read: HTTP 404          (same)
    D18 FALSE no upcoming dates                (same)
    D19 FALSE schedule page: 1 dates, repeating rule stated   (same)
    D20 POSITIVE 15, first 2027-01-18          (same)

## What was checked live and what was not

- Live, Dec 2 in the sandbox: both method 4 runs, the same-text old/new comparison on all 20 pages, the 40-page
  method 6 rerun, and one extra load each of E10, E21 (old and new browser), E37 (old and new browser) and D07 to explain changes.
- Not checked: why E21 gave 39 dates in the loop and 14 on the next two loads (the page itself varied); whether the
  grid reader's chosen days are the real event days (it is a yes/no signal by design).
- Built as written, with one reading: "day numbers rising" is built as 1, 2, 3 ... in order, because grids show the
  last days of the previous month first (E23 shows Nov 29 and 30 before Dec 1, and Jan 1 to 9 after Dec 31).
  Lines that are only a day name ("Sat") do not count as text under a day.

## Grade with the non-pages set aside (lead's check, Dec 2, 2:45am)
Rerun totals, corrected: 16 POSITIVE, 16 opened with no dates, 7 refused (403), 1 keep out = 40.
The 16 no-date pages, each looked at live in the honest browser:
- Wrong page, 6: E03 (past-events page), E05, E30, E35 (homepages), E29 (homepage; its calendar frame is keep-out), E14 (a "submit your event" form).
- No upcoming events for any visitor, 8: E01, E02 (empty lists), E09, E19, E39 (widget dead), E12 (nothing under "Upcoming"), E15, E40 (only past events listed).
- Repeating schedule and no dates, 1: E24 (a method 5 page, not a browser page).
- Broken embed plus keep-out, 1: E32.
Pages that had upcoming dated events in a browser: 16. Method 6 POSITIVE on 16 of 16. No known miss.
Not checked: whether each POSITIVE page's dates are real events (the first weekly read shows that).
