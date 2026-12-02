# TEMPORARY: switch tools (Dec 1-2)

Temporary folder. No weekly job, check or workflow uses these files yet.

**Status (Eric, Dec 2, 4:10am): method 6 (browser) is done and in this folder. Test on 40 Sheet browser rows: POSITIVE on 16 of the 16 pages that had upcoming events; the other 24 were wrong pages, pages with no events, or sites closed to us (`test_results/m6_rerun_dec2.md`). Method 7 (refused pages) is built and parked: Eric chose to do browser by itself first.**

Status (Eric, Dec 2): methods 3, 4 and 5 are done. The lean reader for method 4 is accepted. Methods 1 and 2 work.
Not yet done: the switch agent has not run all the tools in one go, the lean reader agent has not run from its own file, and method 6 has not been tested on pages chosen by the new page finder.

## Method tools (which method reads a page)

- `method1_ical.py`: looks in a calendar page's code for an iCal feed, pings it, prints POSITIVE or FALSE.
- `method2_rss.py`: looks for an RSS feed, pings it, prints POSITIVE or FALSE.
- `method3_pagedata.py`: looks for event data built into the page (an Event item in an ld+json block, with a name and a start date). No ping. Prints POSITIVE or FALSE.
- `method4_pagetext.py`: counts upcoming dates in the page's visible text. One or more is POSITIVE. No ping. The weekly reader for these pages is `readers/html.py` (Haiku).
- `method5_recurring.py`: looks in the visible text for a repeating day with a time ("every Thursday 7pm", "1st and 3rd Mondays 7pm") and saves it as a rule `readers/recurring.py` can use (`weekly; thu; 19:00`). Rules that reader cannot express ("every other", "last Friday") are not counted.
- `method6_browser.py` (results line: `browser`): for pages a script or frame fills in. Reads each frame's own address plainly (at most 5), then one honest browser render. One upcoming date is POSITIVE. The detail lists signals (widget names, frames, visible characters). Run with `timeout 90`.
- `method7_refused.py` (results line: `refused`): for pages that refuse a plain request (401, 403, 429, 503 or a challenge page). One try with the same honest browser; no retries, no waiting out a challenge. Still refused is FALSE `refused` (Eric's Sunday Chrome list). Run with `timeout 90`.

Test loop order: 1, 2, 3, 4, 5, 6, 7. Methods 6 and 7 get `timeout 90`; the others keep 60. Design: `design/m6_m7_browser_dec2.md`.

## Lean weekly reader for method 4 pages (accepted Dec 2)

Order of use: trim, then the reader agent, then check. Test results: `test_results/lean_reader4_test_dec1.md`.

- `read4_trim.py`: cuts a method 4 page to its upcoming-date lines plus 3 lines either side (links kept as `words [address]`), saves ID.txt and ID_full.txt under READ4_DIR, prints CHANGED, UNCHANGED (same fingerprint as last.txt) or FALSE.
- `read4_check.py`: keeps a reader's events only when the date is upcoming and in the text and at least half the title's 4+ letter words are in the text; prints `kept N dropped M`.
- `read4_reader_agent.md`: the lean Haiku reader's agent file (one tool, nothing else loaded). Reads `ID.txt`, writes `ID_events.txt`, one line per event, then runs the check. Copy to `~/.claude/agents/reader4.md` to use it.

## Shared

- `browser.py`: the one honest headless Chromium page for methods 6 and 7. User agent `common.UA`, no stealth, images/media/fonts skipped, robots.txt keep-out pages and frames never opened, text read until it stops growing (capped near 45 s). `refused(status, text)` says whether the site said no.
- `common.py`: shared parts (fetch, robots.txt check, saving the result line). The robots.txt check reads * and $ wildcards (Dec 1), so rules like Squarespace's `Disallow:/*?format=json` are honored. `visible_text(code, links=True, base=page)` writes links as `words [address]` (default off).

## Test sandbox setup

Pull a fresh copy, then install the browser once after a sandbox reset (1 to 2 minutes; prints `browser ready`):

    mkdir -p /home/user/tools && cd /home/user/tools && for f in common.py method1_ical.py method2_rss.py method3_pagedata.py method4_pagetext.py method5_recurring.py browser.py method6_browser.py method7_refused.py setup_browser.sh; do curl -sfS -o $f "https://raw.githubusercontent.com/emanstof-png/event-feed/temp-switch-tools/temp_switch_tools/$f?nocache=$RANDOM"; done
    bash setup_browser.sh

This folder is the master copy. Fixes are made here first; the test sandbox pulls a fresh copy before each run and is never edited directly.

`design/` holds the approved designs and the working file. `test_results/` holds every test run.

When the whole waterfall is confirmed, these move to a permanent folder on main and this folder and its branch are deleted.
