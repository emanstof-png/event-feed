# TEMPORARY: switch tools under test (Dec 1)

These files are under test and NOT confirmed. No weekly job, check or workflow uses them. Do not build on them.

- `method1_ical.py`: looks in a calendar page's code for an iCal feed, pings it, prints POSITIVE or FALSE.
- `method2_rss.py`: looks for an RSS feed, pings it, prints POSITIVE or FALSE.
- `method3_pagedata.py`: looks for event data built into the page (an Event item in an ld+json block, with a name and a start date). No ping. Prints POSITIVE or FALSE.
- `method4_pagetext.py`: counts upcoming dates in the page's visible text. One or more is POSITIVE. No ping. The weekly reader for these pages is `readers/html.py` (Haiku).
- `method5_recurring.py`: looks in the visible text for a repeating day with a time ("every Thursday 7pm", "1st and 3rd Mondays 7pm") and saves it as a rule `readers/recurring.py` can use (`weekly; thu; 19:00`). Rules that reader cannot express ("every other", "last Friday") are not counted.
- `common.py`: shared parts (fetch, robots.txt check, saving the result line). The robots.txt check reads * and $ wildcards (Dec 1), so rules like Squarespace's `Disallow:/*?format=json` are honored.

This folder is the master copy. Fixes are made here first; the test sandbox pulls a fresh copy before each run and is never edited directly.

When methods 1 and 2 are confirmed, these move to a permanent folder on main and this folder and its branch are deleted.
