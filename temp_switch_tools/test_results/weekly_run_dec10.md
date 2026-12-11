# First weekly run with the honest setup (Dec 10, 2026, evening)

Eric: "Run it with agents. Populate the week." Main Sources list only (first pass). Window: Dec 10 to Dec 20.
The old GitHub jobs were not used: they fetch disguised as Chrome (readers/common.py, stealth render).

## How it ran (all in the Composio sandbox, our real name on every request)
1. Feeds by code: repo `fetch.py --csv --methods ical,api,xhr,rss,recurring` with `readers/common.py::get` swapped
   (sandbox copy only) for a plain request with the switch tools' user agent and robots.txt check; browser fallback off.
2. Pages: `run/run_page.py ID URL` for every html, jsonld, browser, stealth and rss row: plain read, trimmed with
   read4_trim to dates up to Dec 20; if no date, one render with the honest browser (browser.py). A 401/403/429 is
   recorded as refused and not retried.
3. Seven Haiku agents (reader4 instructions, general-purpose agent with the sandbox tool) read 49 trimmed pages;
   read4_check kept 290 lines, dropped 3. About 635,000 Haiku tokens, under 2.5 minutes each.
4. `build_weekend.py 2026-12-10 2026-12-20` merged, deduped and applied preferences.json. Loaded to the Feed tab.

## Result
- Feed tab: 362 events from 56 groups. 45 rows dropped by preferences.json; 15 Hill Center children's classes removed by hand (skip list).
- Feeds (42 groups): 28 returned events (318 in the 21-day window), 4 empty, 10 errors: 7 Google Calendar feeds and the
  DC Policy Events feed are behind keep-out (open decision); Rock Creek Conservancy 403; Interintellect server error.
- Pages (78 groups): 49 read (35 plain, 14 honest browser), 19 opened with no date in the window, 10 refused.
- Refused: Johns Hopkins Bloomberg Center, Politics and Prose, Lost City Books, Yoga District, American University,
  Columbia Club, Michigan Club, DC Supper Club, Le Cercle Francophone, Bachata Brunch DC.

## Faults found
- First version of run_page.py tried the honest browser after a 403. Five pages got that one try (3 refused again,
  2 opened: Yoga District, American University). Their text was deleted, the rule fixed, both recorded as refused.
- read4_trim's 60,000 character cut lost Hill Center's Dec 15 to 20 events; re-read with a larger cut in 4 parts.
- Nova Labs is a month grid: the text does not tie events to days, so the reader returned nothing.
- The sandbox clock is UTC, so tonight's events (Dec 10) were mostly dropped as past.
- preferences.json let children's dance classes through ("ballet", "hip hop" under a kids' brand).
- Not run: elite, jewish, meditation, thinktanks lists.
