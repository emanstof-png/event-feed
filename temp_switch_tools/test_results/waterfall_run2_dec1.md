# Waterfall run 2, Dec 1 2026 (~11:22pm ET)

Sandbox only. No AI: a plain test loop ran the five tools in order on each organization, stopping at the
first POSITIVE (the same loop the switch agent follows). Used because the app was still loading the agent's
old two-tool file. Tools from commit 1c6d5b8 (includes the crash fix in `common.py`).

List: the 55 organizations that run 1 left without an answer (51 FALSE on methods 1 and 2, plus the 4 that crashed).

## Result

- 237 result lines, no crashes, empty log.
- Method 3 (event data in the page): 6. Method 4 (page text): 26. Method 5 (repeating events): 7.
- No method: 16. Of these, 8 pages could not be read (five HTTP 403, one keep-out, one no answer, one 404) and
  8 were read but nothing was found (candidates for the browser method).

## All 80 together (run 1 + run 2)

| Method | Organizations |
|---|---|
| 1 Calendar feed | 18 |
| 2 RSS feed | 7 |
| 3 Event data in the page | 6 |
| 4 Page text | 26 |
| 5 Repeating events | 7 |
| No method: page read, nothing found | 8 |
| No method: page refused, gone or keep-out | 8 |

64 of 80 got a method.

## Each of the 55

| ID | Method | Detail |
|---|---|---|
| A05 | none | HTTP 403 |
| A09 | none | nothing found |
| A11 | 4 | 35 upcoming dates |
| A15 | 4 | 1 date (homepage) |
| A16 | 4 | 1 date, 2027-01-25 |
| A17 | 4 | 9 dates |
| A18 | 4 | 5 dates |
| A19 | 4 | 5 dates |
| A20 | 4 | 8 dates |
| B02 | 3 | 14 upcoming |
| B03 | 3 | 3 upcoming |
| B05 | none | nothing found |
| B06 | none | nothing found |
| B08 | none | nothing found (no crash now) |
| B11 | none | HTTP 403 |
| B13 | 4 | 3 dates |
| B14 | 4 | 3 dates |
| B15 | 4 | 31 dates |
| B16 | 4 | 1 date (homepage) |
| B18 | 4 | 6 dates (a single event's page) |
| B19 | 4 | 8 dates |
| B20 | 5 | weekly; thu,sat,sun; 10:30 (Solid State Books: check, may be opening hours) |
| C04 | 3 | 26 upcoming |
| C07 | 3 | 5 upcoming |
| C08 | 3 | 10 upcoming |
| C09 | none | keep out (robots.txt) |
| C11 | 3 | 2 upcoming |
| C12 | 4 | 2 dates, first 2027-01-22 |
| C13 | none | HTTP 403 |
| C14 | none | nothing found |
| C15 | none | no answer |
| C16 | none | HTTP 403 |
| C17 | 4 | 2 dates, first 2027-01-13 |
| C18 | none | nothing found |
| C19 | none | HTTP 403 |
| C20 | none | nothing found |
| D01 | 4 | 1 date |
| D02 | 4 | 38 dates |
| D03 | 4 | 18 dates (crashed in run 1) |
| D04 | 4 | 13 dates |
| D05 | 4 | 7 dates |
| D06 | 4 | 4 dates (crashed in run 1) |
| D08 | 4 | 6 dates |
| D09 | 4 | 12 dates |
| D10 | 4 | 47 dates |
| D11 | 5 | weekly; thu; 20:45 |
| D12 | 5 | monthly; 1,3 thu; 19:30 (crashed in run 1) |
| D13 | 4 | 2 dates |
| D14 | none | nothing found |
| D15 | 5 | weekly; sun; 09:00, weekly; sun; 17:30, monthly; 2 sun; 09:30 |
| D16 | 5 | monthly; 1 sun; 14:00, weekly; sun; 14:00 |
| D17 | none | HTTP 404 |
| D18 | 5 | 5 rules incl. weekly; sun; 09:00 and weekly; sun; 11:00 |
| D19 | 5 | weekly; wed; 19:30 |
| D20 | 4 | 15 dates (old posts; known wrong-page problem) |

## To look at

- B20 Solid State Books: the rule "Thursday, Saturday, Sunday 10:30" may be opening hours or a story time. Not checked.
- D20 Mindfulness Community: known false POSITIVE on old posts.
- One-date pages (A15, A16, B16, D01) pass under the one-date bar.
- The switch agent itself has still not run five tools. A small run is needed once the app loads the new agent file.
