# Methods 6 and 7: test on 40 + 40 Sheet rows (Dec 2, 1:35am)

Tools at commit 7c2b3f9, run in the Composio sandbox by the plain loop `m67/run.sh` (no AI, no tokens).
Lists: `m67/browser40_names.txt` (Sheet tag browser), `m67/stealth40_names.txt` (Sheet tag stealth).
Each tool run alone on its list (methods 1 to 5 were not run first). Nothing written to the Sheet.

## Method 6 (browser) on 40 browser-tagged rows
- 12 POSITIVE (E04 E11 E16 E17 E20 E22 E25 E26 E27 E31 E34 E37), all from the rendered text, none from a frame.
- 19 opened in the browser, no upcoming dates.
- 7 refused on the plain request (HTTP 403): E07 E08 E13 E28 E33 E36 E38. 1 no answer (E10). 1 keep out (E18).

Looked at 8 of the 19 no-date pages afterwards (live, same sandbox):
- Wrong page, FALSE is right: E03 (a past-events page), E05 (Wilson Center homepage, only past dates).
- Widget never filled in, even after 12 seconds: E14 All Souls (Timely), E39 Mindfulness Center (Mindbody),
  E19 Won Buddhism (Wix), E09 Heartfulness. Cause not known yet.
- Filled in slowly, tool stopped waiting too early: E01 East City Bookshop (14 characters at 3 s, 393 at 12 s),
  E21 Art of Living (7 at 3 s, 2,606 at 12 s). Still no dates read at 12 s.
- Not looked at: the other 11.

## Method 7 (refused) on 40 stealth-tagged rows
- 0 POSITIVE.
- 24 no answer. Checked 8: 6 site names do not resolve to any address (3 confirmed as not existing:
  templeshalomcc.org, jinternship.org, lamontdharma.org), 1 bad certificate, 1 timeout.
- 12 not refused: the plain request loaded the page (11 with HTTP 200, 1 redirect). Not a job for method 7.
- 2 refused by the plain request and by the honest browser (F01 Politics and Prose, F13).
- 1 keep out (F24). 1 gone, 404 (F26).

## Time
80 pages, 727 seconds of tool time, about 9 seconds a page. No crashes, no "failed twice".

## Raw results
Method 6 lines:

    E04 rendered: 3 upcoming | E11 1 | E16 4 | E17 1 | E20 1 | E22 2 | E25 1 | E26 2 | E27 6 | E31 4 | E34 4 | E37 12
    rendered, no dates: E01 E02 E03 E05 E06 E09 E12 E14 E15 E19 E21 E23 E24 E29 E30 E32 E35 E39 E40
    page not read HTTP 403: E07 E08 E13 E28 E33 E36 E38 | no answer: E10 | keep out: E18

Method 7 lines:

    refused both ways: F01 F13
    not refused: F04 F05 F08 F09(307) F12 F16 F18 F20 F22 F30 F32 F36
    keep out: F24 | gone 404: F26
    no answer: F02 F03 F06 F07 F10 F11 F14 F15 F17 F19 F21 F23 F25 F27 F28 F29 F31 F33 F34 F35 F37 F38 F39 F40

## Step 0 look at the no-date pages (Dec 2, 1:50am), before any fix is built
17 of the 19 opened again in the honest browser, 10 second wait plus one scroll, every data file the page pulled in checked for dates.
- No data file with an upcoming date on any of the 17. The "catch the data call" fix would have changed nothing here.
- About 9 have no calendar on the page at all: homepages (E05 wilsoncenter.org, E29 saintjn.org, E30 wri.org,
  E35 americanactionforum.org), a past-events page (E03), and events pages with no dated events in the text
  (E12, E15, E24, E40; not confirmed by eye).
- 8 have a real widget that did not draw: E14 Timely, E39 Mindbody, E01 Bookmanager, E19 Wix, E23 StyledCalendar
  (a skin over Google Calendar), E29's ACS scheduler frame (frame failed to load), E09 Heartfulness and
  E21 Art of Living (their own apps). Why each did not draw is not known yet.
- E06 (Galaxy Digital volunteer calendar): 3,666 characters, no dates read. Possibly a month grid; not checked.
- E02, E32: not classified.
Conclusion: the three fixes as designed are not shown to turn any of these pages POSITIVE. Design on hold.
