# TEMPORARY: switch tools under test (Dec 1)

These files are under test and NOT confirmed. No weekly job, check or workflow uses them. Do not build on them.

- `method1_ical.py`: looks in a calendar page's code for an iCal feed, pings it, prints POSITIVE or FALSE.
- `method2_rss.py`: looks for an RSS feed, pings it, prints POSITIVE or FALSE.
- `common.py`: shared parts (fetch, robots.txt check, saving the result line).

This folder is the master copy. Fixes are made here first; the test sandbox pulls a fresh copy before each run and is never edited directly.

When methods 1 and 2 are confirmed, these move to a permanent folder on main and this folder and its branch are deleted.
