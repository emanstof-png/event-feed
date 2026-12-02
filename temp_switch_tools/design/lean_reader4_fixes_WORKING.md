# WORKING FILE (temporary): lean reader 4 fixes, Dec 1-2

This file holds the plan and the progress so nothing is lost if the chat is compacted.
Update the "Progress" section after every step. Delete this file when the work is confirmed.

## Plan (approved by Eric, Dec 1 11:53pm: "Implement")

1. Trim step missing dates (A19 Brookings, C17 JNF). Cause: `read4_trim.py` looks for dates one line at a time;
   a date split over two lines is missed. Fix: find dates in the whole text the way method 4 does, then keep the
   lines each date sits on, plus 3 lines either side.
2. Bender JCC (D02) 20 events short in the trimmed reading. Look first, then fix.
3. Reader wrote its own parser scripts. Add a rule: write the event lines yourself; run no command other than the ones given.
4. Big calendar pages that barely shrink: leave them.
Then rerun the trimmed reading on the same 18 pages plus A19 and C17, and compare with the full reading already saved.

## Progress

- [done, Dec 1 11:55pm, lead, no AI] Step 2 looked at. On D02 the trimmed reading has 2 events a day where the full
  reading has 3, on 20 days. All 35 events the trimmed reading lacks ARE in the trimmed text file. So trimming did
  not lose them: the reader's own parser script did. Fix 3 is the fix for this. No change to the trim tool for D02.
- [done, Dec 2, Opus agent, no AI reading] Step 1. `read4_trim.py` now finds dates in the whole text (new `date_spans()` in
  method 4; `upcoming_dates()` unchanged) and keeps every line a date sits on. Rerun on the 20 pages: A19 CHANGED 5 dates,
  C17 CHANGED 2 dates. 13 trimmed files the same size; B15, D03, D04, D09, D10 grew; none shrank. Old files in /home/user/read4/old/.
- [done, Dec 2 ~12:05am, lead] Step 3: reader rule added to the reader prompt ("write the event lines yourself; no scripts; no command
  other than the cat and check commands; include every event shown for a day"). Old readings moved to /home/user/read4/old/run1_events/.
- [done, Dec 2 ~12:12am] Rerun of the trimmed reading on 20 pages (two standard Haiku agents). Trimmed reading now finds everything
  the full reading finds on all 18 comparable pages (Bender JCC 87 and 87). Brookings and JNF read correctly.
  Cost 331,312 Haiku tokens, about 16,600 per page, against 22,300 for full text: 26% cheaper under standard agents.
- [done] Results saved to `../test_results/lean_reader4_test_dec1.md` ("Run 2 after fixes"). Project note updated.
- [open] True lean agent (nothing loaded) and smaller batches not measured: the app does not load new agent files in this session.
- [open] Fantom Comics (A20) 3-event disagreement not looked at. Temple Micah "NO Machon"/"CANCELLED" notices are kept as events.
- [open] Unchanged-page skip not tested (nothing writes last.txt yet; fingerprints must live in git).

## Where things are

- Tools: this folder's parent, `read4_trim.py`, `read4_check.py`, `common.py`, `method4_pagetext.py`.
- Sandbox files: `/home/user/read4/` (ID.txt trimmed, ID_full.txt full, ID_events*.txt readings, trim.txt, log.txt).
  The sandbox can reset; if it has, pull the tools fresh and rerun the trim first.
- The 20 pages: `/home/claude/proto_methods/read4_20.txt` (session file), also listed here:

A11 https://www.templemicah.org/calendar/
A17 https://www.phillipscollection.org/events
A18 https://capitaljewishmuseum.org/calendar/?all_events=1
A19 https://www.brookings.edu/events/
A20 https://ma.to/venue/fantomcomics
B13 https://www.surlatable.com/locations/va/alexandria/cooking-classes-163.html
B14 https://eli.org/events-archive
B15 https://www.jewishroc.org/events-2-0v68G
B19 https://www.benton.org/events
C12 https://francedc.org/events
C17 https://www.jnf.org/jnf-in-your-area/midatlantic
D01 https://www.shakespearetheatre.org/tickets-and-events/special-offers/under-35
D02 https://www.benderjccgw.org/calendar/month/
D03 https://www.washingtonprintmakers.com/classes-and-workshops
D04 https://www.acfdc.org/events
D05 https://salsawithsilvia.com/
D06 https://www.washingtonstudioschool.org/pubilc-programming-events
D08 https://www.volunteeralexandria.org/partner-events-calendar
D09 https://classicalartssociety.org/concert-schedule
D10 https://www.harshalom.org/events
