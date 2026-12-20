# SPEC: DC events feed

## Purpose
One Google Sheet listing the upcoming events of chosen DC-area groups, refreshed weekly, so Eric can pick what to attend.

## Parts
1. Onboarding: bring in a group and decide how its calendar is read.
2. Weekly scan: read every onboarded group's calendar and load the Sheet.

## Words
- Group: one organization with its own row in a list.
- List: main, elite, jewish, meditation, thinktanks.
- Method: how a group's calendar is read. One of: calendar feed, RSS, page data, page text, repeating rule, browser.
- Proven: the method returned at least 1 upcoming event, with a date and a title, that matches the group's own event page by date and by title. When the page shows 2 or more upcoming events, 2 must match.
- Refused: the site answered 401, 403 or 429, or its robots.txt disallows the page.
- Master record: the Google Sheet "Event Calendars". It holds every group, its method and its status. Files in the repo mirror it.
- Production: the Sources tabs and Feed tabs of that Sheet. Test tabs are separate.

## Part 1. Onboarding
| ID | Requirement | Check |
| --- | --- | --- |
| O1 | Candidate groups come from an AI search. | Not specified yet |
| O2 | A new group is compared by name and web domain with every list and the do-not-scrape list. A match is dropped. | Adding a known group is rejected |
| O3 | Code confirms the group's own website before the group gets a row. | A listing site or wrong site is rejected |
| O4 | Each group sits in exactly one list. | A group in two lists fails the check |
| O5 | The page where the group publishes its own events is recorded on its row. | The row has that page, and 2 events seen on it |
| O6 | Code tries the methods cheapest first and stops at the first that is Proven. AI is used only where code cannot decide. | Each group has a saved result showing which method won and the events it returned |
| O7 | Code writes the method and status to the row from that result. Nobody types a label. | A row that differs from its saved result fails the check |
| O8 | Status uses one fixed set of words. | A row with any other word fails the check |
| O9 | A group that fails in a weekly scan goes back to O6. | Not specified yet |

## Part 2. Weekly scan
| ID | Requirement | Check |
| --- | --- | --- |
| W1 | A run covers every group in every list that is not paused and not on the do-not-scrape list. | The coverage table has one line per such group |
| W2 | Each group is read with the method on its row. The scan never chooses a method. | A group with no method is reported as "no method" and not read |
| W3 | Requests name us truthfully. No disguised requests. | No request in the run path sets a browser name |
| W4 | A refused group is recorded as refused and is not tried by another route in that run. | A test site answering 403 gets one request |
| W5 | AI is used only to turn page text into events. | The run's only AI step is the page reader |
| W6 | Every event's date and title appear in the text it was read from. | An invented event is dropped by the checker |
| W7 | Each event has a date, title, venue, link, source, category and description. Time may be blank for an all-day event. | A row with a blank field stops the load |
| W8 | The feed holds events from the start date through the end date, in Eastern time. Events already over are left out. | A test event that ended an hour ago is left out |
| W9 | Rows matching the preferences below are removed and listed on the Filtered Out tab. | A test "happy hour" and a test children's class are both removed |
| W10 | The same event appears once. | Two copies of one event give one row |
| W11 | Groups are read in parallel. | A run uses more than one worker |
| W12 | Output columns: Pick (tick box), Date, Time, Title, Venue, Source, Link, Category, Description. Sorted by date, then time. | The loaded tab matches this header and order |
| W13 | Every run writes a coverage table: one line per group with one result (read, empty, refused, paused, no method, error). | A run with a group missing from the table fails |
| W14 | Trial runs write to a test tab. A Feed tab is replaced only by a run that passed W6, W7, W9 and W13, after the old tab is backed up. | A failing run leaves the Feed tab unchanged |
| W15 | The scan runs weekly with no computer involved. | Two scheduled runs in a row finish without hand work |

## Preferences (used by W9)
- Banned: bars, drinks, happy hours, breweries, wine events, comedy, dance other than tango.
- Skipped: grief support groups, disability support groups, a group's own business meetings, children's and teens' programs, member chores.
- Not wanted: one-off shows, concerts, big public events.
- Wanted: small recurring gatherings where people talk. Mostly free.
- The rules live in `preferences.json`, read through `prefs.py`. `PREFERENCES.md` explains them. Do not relax them without Eric.

## Limits
- Requests name us truthfully, under our own name. No disguised requests, no stealth browser.
- A refusal (401, 403, 429) or a robots.txt keep-out ends that group for the run. No second try by another route.
- Groups on `DO_NOT_SCRAPE.csv` are never fetched, rendered, searched for or re-added. A blocked row waits for its `recheck_after` date.
- No Anthropic API key on GitHub.
- No paid tools.
- No step that needs many approvals from Eric.
- Operated from a phone.

## Out of scope for now
- The nightlife list.
- Copying ticked rows to the Itinerary tab and Google Calendar.
- The Regulars tab.

## Open questions for Eric
1. Google Calendar feeds whose robots.txt says keep out (about 35 groups): count as refused, or read them?
2. One Feed tab for all lists, or one per list?
3. Which day and time does the weekly run start, and how many days ahead does it cover?
4. What are the status words for a group's row (O8)?
5. Must every row have a description, or may it be blank?
6. Do the Itinerary copy and the Regulars tab belong in this spec?
7. O2: a new group on a known web domain but a different page (a university's centers share one domain). Today it is kept. Drop it, or keep it?
8. W10: one event listed by two different groups gives two rows today. Is that "the same event"?
9. W3: the browser method runs a real browser, which sends a browser name. Is that allowed, or does W3 rule the browser method out?
