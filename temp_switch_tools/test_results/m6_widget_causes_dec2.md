# Method 6: why 8 widgets did not draw, and what would fix each (Dec 2)

Checked live in the Composio sandbox on Dec 2, about 6:30 to 7:15am UTC. Every page was opened with the honest
browser: user agent `common.UA`, the same robots.txt route as `browser.py`, no retries, a handful of loads per page.
No tool file was changed. Scratch scripts are in the sandbox under `/home/user/m67/` (`diag.py` logs refused
requests, errors and text over time; `fix.py` is a copy of `browser.render` with each candidate fix as an option;
`grid.py` holds the scratch month-grid and "12/4 Friday" readers).

## Short answer

- 4 of the 11 pages can be made readable by honest changes: E06, E14 (needs a new address), E21, E23.
- 5 have no upcoming events to read right now. The widget is empty, retired or broken for every visitor:
  E01, E02, E09, E19, E39.
- 2 are kept out by robots.txt. They go on the owner's own-browser list: E29, E32 (E32's widget is also broken).
- One fault in `browser.py` affects every page: while the tool waits, the browser's request handler is paused,
  so pages load slowly or never finish loading. It changed the result on none of these 11 pages, but it should be fixed.

## Per page

| Page | Widget | Cause | Evidence | Fix | Upcoming dates with the fix |
| --- | --- | --- | --- | --- | --- |
| E14 all-souls.org/church-events | Timely | Wrong page. It is a "submit your event" form; the Timely script only draws an "Add Event" button. The real calendar is a month grid at events.timely.fun/rw9v3rgy/ whose cells show times and titles but no dates; the full date is in each event's label | Script `data-src=.../rw9v3rgy/fes` (fes = front-end submission). Page text: "please submit your event using the Time.ly form". No refused requests. At events.timely.fun/rw9v3rgy/ (robots: allow all, HTTP 200): heading "December 2026", bare day numbers, 0 dates read; each event has a label like "Tuesday, today, 7:30pm - 9:30pm, Jubilee Singers, All Souls Church Unitarian, 1 December 2026" | Change the Sheet address to https://events.timely.fun/rw9v3rgy/ and also read event labels (fix C) | 26 (at the new address, labels read) |
| E39 themindfulnesscenter.org/classes | Mindbody (healcode) | No events. The studio's Mindbody site is deactivated. Separately, the page never finished loading in our tool (the paused-handler fault), so the widget never even asked for its data | Fault: after 15 s `document.readyState` was still "interactive"; 9 same-site scripts were still waiting. With the handler kept running: "complete" and the widget drew: "No locations are configured for this studio." The page's own Mindbody link (clients.mindbodyonline.com, robots allows) says "This site is deactivated." | None. Wrong or dead source; back to onboarding | 0 (the one "date" on the Mindbody page is its clock) |
| E01 eastcitybookshop.com/events | Bookmanager | No events. The widget drew; the shop's event list is empty today | All 5 calls to api.bookmanager.com answered 200. The events call `customer/event/v2/list` returned `{"rows":[]}`. Page shows the "Events" heading and nothing under it | None now. Re-test later | 0 |
| E19 washingtonwonbuddhism.org/calendar | Wix "Google Event Calendar" app | No events. Wix has retired the app: its frame has no address, for any visitor | The page code gives the app's address as `labs.wixapps.net/apps/tpa-unavailable/widget?app=Google_Event_Calendar`. The frame (874x958, "Google Event Calendar") stayed blank after 25 s and after scrolling; no request was made for it; nothing kept out | None. The group must publish its calendar some other way; back to onboarding | 0 |
| E23 ohevsholom.org/upcoming-events | StyledCalendar (Google Calendar skin) | Two things. (1) The frame is marked "load when scrolled into view" and sits at the bottom of the page, so it never loaded. (2) Once loaded, it is a month grid ("December 2026", bare day numbers), which the date reader cannot read | Frame `loading="lazy"`, never requested in 25 s (no styledcalendar request at all). After one scroll to the bottom: 2,813 characters, still 0 dates. Sample lines: "December 2026" / "5" / "Hanukkah (Day 1)" / "6" / "Book Club: Kissing Girls on Shabbat by Sara Glass (2024)" | Scroll once (fix D) + month-grid reader (fix A) | 18. Note: this temple is in Harrisburg, Pennsylvania, not the DC area |
| E29 saintjn.org | ACS scheduler frame | Kept out by robots.txt. Our route blocked the frame, as it should. Also, saintjn.org is the homepage | Blocked frame: secure.accessacs.com/access/viewscheduler.aspx?sn=96614&cid=000...&view=table. That host's robots.txt is `User-agent: *` / `Disallow: /`. This is the "chrome error" frame seen earlier | None honest. Owner's own-browser list | not tried (keep out) |
| E09 heartfulness.us/calendar | own WordPress plugin | No events. The site's calendar plugin is not running: the page prints its raw placeholder | Visible text: "Calendar" / "[events_calendar]". The same placeholder is in the plain page code. Only error: one 404 on the plugin's stylesheet (`elementor-centers/event-lisitng/css/list.css`) | None. Broken for every visitor; back to onboarding for another page | 0 |
| E21 members.us.artofliving.org (courses) | own app | Dates are written as "12/4 Friday" (month/day, then the day name). The date reader only knows "Fri, 12/4". Load time was not the problem today | Today's unchanged `browser.render`: HTTP 200, 2,606 characters in 9 s, 0 dates. Sample lines: "Mantra Meditation" / "ONLINE" / "12/4 Friday" / ", 8:00 AM - 9:30 AM ET" / "12/5 Saturday". One page error ("Canceled reinitialization") and a Stripe frame kept out by robots, neither of which matters | Read "12/4 Friday" (fix B) | 14 |
| E06 connect.volunteerarlington.org/calendar | Galaxy Digital | Month grid, as suspected | "DECEMBER 2026", then "1" / "Aspire Community..." / "The People's Pan..." / "VIEW 100+ MORE" / "2" ... No refused requests, no errors | Month-grid reader (fix A) | 30 |
| E02 faccwdc.org/civicrm/event/list | CiviCRM | No events | Table "Current and Upcoming Events" says "None found." | None now | 0 |
| E32 israelbonds.com/community/events | CalendarWiz | No calendar draws. The site's embed code is broken: WordPress turned its quote marks into curly quotes, so the code shows as text and never runs. CalendarWiz's own calendar pages are kept out by robots.txt | Visible text includes `function popevent_45493859(eventid) { ... “//www.calendarwiz.com/calendars/popup.php ...`. `<div id="cw-calendar">` stays empty; no calendarwiz.com request was made. calendarwiz.com robots.txt: `Disallow: /calendars/` | None honest. Owner's own-browser list | not tried (keep out) |

What was checked for every page: refused or kept-out requests, status codes, console errors and page errors,
text inside shadow roots (none on any page), canvases (none), frames and their text, text over time (5, 15, 25 s),
and the date forms. No page hid its events in a shadow root, a canvas, a tab or behind a cookie banner.

## The fixes, most useful first

1. **A. Month-grid reader: 2 pages (E06, E23).** In `method6_browser.py`, when the rendered text has a heading
   like "December 2026" followed by day numbers in order, count each day number that has text under it as one date.
   Scratch version: 30 dates on E06, 18 on E23. Caution: some grids list a whole week's day numbers first and the
   events after (Timely does). There the scratch reader counted 5 days, but the wrong ones. Count it as a yes/no
   signal only; do not trust which days it picks.
2. **B. Read "12/4 Friday": 1 page (E21).** Add one pattern to `upcoming_dates` (month/day, then the day name,
   which picks the year, like the existing "Fri, 12/4" rule). This changes method 4's file, which methods 4 and 6
   share. Scratch version: 14 dates.
3. **C. Read event labels: 1 page (E14, after its address is changed).** In `browser.py`, also collect the
   `aria-label` and `title` text the page gives screen readers, keeping only labels with more than 30 letters, so
   bare day cells such as "December 5, 2026" are skipped. StyledCalendar labels every day cell, filled or not, and
   would otherwise count empty days. Scratch version: 26 dates at events.timely.fun/rw9v3rgy/, 0 extra on E23.
4. **D. Scroll once to the bottom: 1 page (E23, together with A).** In `browser.py`, after the first second of
   waiting, scroll to the end of the page once, so frames marked "load when visible" start loading.
5. **E. Keep the browser's request handler running while waiting: 0 pages on this list, but every page benefits.**
   In `browser.py`, wait with `page.wait_for_timeout(1000)` instead of `time.sleep(1)`. With `time.sleep` the
   robots check (`_route`) only runs during the one-second text reads, so every request waits up to a second.
   On E39, 9 scripts were still waiting after 15 s and the page never finished loading. With the change it
   finished loading, and the widget drew its text within about 5 s.
6. Optional, owner's call: set the browser's clock to Washington time (`timezone_id="America/New_York"`).
   The headless browser runs on UTC, so StyledCalendar showed "12a Special Hannukah Shabbat Service" and
   "10:45p Hanukkah Dinner". Late-evening events can move to the next day. It changes no date count here.
   It is a locale setting, not a disguise, but it is a browser-setting change, so it needs the owner's yes.

Not worth building for these pages: reading shadow roots (no page used one), waiting longer than the current 30 s
(no page needed more than 8 s once the request handler kept running), and catching data calls
(none of the empty pages had a data call with events in it).

## Address and onboarding notes (no tool change)

- E14: Sheet address should be https://events.timely.fun/rw9v3rgy/, not the submission form.
- E23: Temple Ohev Sholom is in Harrisburg, PA (2345 North Front Street). It should probably not be in a DC list.
- E29: the Sheet address is the homepage, and its calendar frame is kept out by robots. Owner's own-browser list.
- E32: the embed is broken on the site, and CalendarWiz keeps robots out of /calendars/. Owner's own-browser list.
- E09, E19, E39: the page or widget is dead for every visitor. Back to onboarding to look for another source.
- E01, E02: the calendar works but is empty today. Re-test later. Not a tool problem.

## What is verified and what is not

- Verified live, Dec 2: every cause and number in the table, and every fix count, each from a scratch run on that page.
- Not verified: that fixes A to E behave the same once built into the real tools. The scratch code is a copy
  with options, not the tools. Fix A has only been seen on two grid layouts, plus one (Timely) where it picks
  the wrong days. Whether E01, E02 and E19 will ever have events again is unknown.
- Mistake made during the check: in one command I ran a plain request to the E29 ACS scheduler address in the
  same command that first showed it was robots-disallowed (one load, HTTP 200). Nothing from that load was
  used. It should not have been opened.
