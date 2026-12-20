# Known faults in today's code

Temporary list. Each line becomes a GitHub Issue, then this file is deleted.

| Breaks | Fault |
| --- | --- |
| W1 | `lists.py` picks one list from the `FEED_LIST` setting and defaults to main. Every GitHub job does the same. Nothing runs all lists. |
| W3 | `readers/common.py` fetches disguised as a browser. `fetch.py` falls back to the stealth browser. |
| W3 | The honest fetch and the December tools sit on the branch `temp-switch-tools`, not on main. |
| W5 | The page readers in `fetch.py` need an Anthropic key that is ruled out. They return nothing. |
| W5 | Long pages are cut at 60,000 characters before reading. Month-grid calendars cannot be read as text. |
| W8 | The run clock was UTC on Dec 10. Evening events were dropped. |
| W9 | The preferences filter lets children's classes through. |
| O7, O8 | Status labels in the list files are old (LIVE, NEEDS BROWSER). 398 rows have an old or missing label. |
| W7 | `check.py` checks only Date, Title and Link of a feed row. SPEC.md W7 needs seven fields, and the Sheet load is done by hand. |
| W9 | `preferences.json` has no rule for grief or disability support groups, which SPEC.md lists as skipped. |
