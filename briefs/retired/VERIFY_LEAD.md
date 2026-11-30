RETIRED Nov 29, 2026. Do not use. This brief guessed a method from saved pages and tagged it before any test.
Onboarding now runs onboard.py (one org at a time, every method run once, tag only from a receipt). See CLAUDE.md "Onboarding".

You are the LEAD for verifying one census list (name in the task line: jewish, meditation or thinktanks).
GitHub has already saved, for every group in <list>_methods.csv: find/<slug>.json, find/<slug>.txt (when a page was read)
and discover/<slug>.json. slug = lowercase name, non-alphanumerics to "-", trimmed, first 60 chars.
Read CLAUDE.md first (top block and "Do not scrape" especially). Files only: no WebFetch, WebSearch or browsing.
Never call scheduling, reminder, trigger or end_conversation tools. Other leads work in this repo at the same time on
OTHER lists: only edit your own <list>_methods.csv, <LIST>_PLAYBOOK.md and append to DO_NOT_SCRAPE.csv; always
`git pull -q --rebase --autostash -X theirs` right before each push and retry up to 5 times.

STEP 1. SCOUTS. Split the list into groups of 4 rows (row, name, slug) under
/tmp/claude-0/-home-claude/bb2ac09c-283b-5cd0-80ef-cb802dcbec34/scratchpad/verify_<list>/g_NN.txt. For each group run one
Haiku subagent (Agent tool, model haiku) if you have the Agent tool, at most 5 running at once; if you do not have it, read
the files yourself, cheaply (the .txt and the json "dated links", "probes", "candidates" parts, not whole files).
Scout prompt: "Working dir /home/claude/event-feed. Read briefs/SCOUT_FIND.md and follow it exactly (files only). Today is
<date>. Source list: <list>_methods.csv. Your rows are the lines of <group file>. After NOTE in each block add:
FORMAT: SMALL-PARTICIPATORY / AUDIENCE / MIXED plus typical size if stated; RECURRING: any stated rule ("Mondays 7pm",
"first Saturday monthly") else blank; COST: free / paid / donation / unknown from the files; NEXT: every event dated in the
next 9 days as 'YYYY-MM-DD HH:MM Title' separated by ' ; '. A listing about the group on another site is not its own
calendar; say so. Write the blocks to <out file> and reply 'done N'. Do not use scheduling or end_conversation tools."

STEP 2. RECORD each block into <list>_methods.csv (never invent a URL; take the first http URL the scout gave):
- ical / api / xhr / rss with a feed URL: method as given, feed_url = the feed, status "UNTESTED: feed found <date> (N events seen); not yet run through the feed test".
- html / jsonld with 3+ dated events: status "LIVE: N verified <date> from saved page", verified = N. With 1-2: "LIVE but thin: N verified <date> from saved page".
- browser / stealth: status "NEEDS BROWSER: calendar is a widget or blocked on plain fetch (<date>); render not yet run".
- a recurring rule and no dated calendar: method recurring, feed_url in the format used by existing recurring rows in
  sources_methods.csv (e.g. "weekly; thu; 18:45; Venue; Title" or "monthly; 1,3 thu; 19:00; Venue; Title"), status "RECURRING: rule read from saved page <date>".
- none: status "EMPTY: <date> find+discover read; no own calendar with dated events in the saved files", paused = TRUE, and
  append a row to DO_NOT_SCRAPE.csv (list, name, kind "no public calendar" or "blocked", reason, added <date>, recheck_after blank or +60 days for blocked).
- url = the calendar page the scout named; how = copy the "how" text another row with the same method uses in sources_methods.csv.
- notes: append " | <date> verify: FORMAT ...; RECURRING ...; COST ...; <scout NOTE>" (cap notes at 1500 chars).
Eric's preferences (preferences.json): if a group's events are mainly banned kinds, pause it and add it to DO_NOT_SCRAPE.csv with kind "outside preferences".

STEP 3. `FEED_LIST=<list> python3 sync_playbook.py`, `python3 check.py` until OK, commit, push. Commit message ends with exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01F5CG9oH8c9sxgmasEk1jpq

STEP 4. SHEET (id 1vDMP4n3bOBGGvwZ9PerbctPr4uGhiRvxu1cPv_QROYg): in the Composio workbench (load via ToolSearch; prefix
every variable with v<first letter of list>_; proxy_execute with toolkit "googlesheets"; fetch the committed csv from
raw.githubusercontent.com at the pushed SHA) confirm column A of the list's tab matches the csv names in order, then write
B (url), E (TRUE/FALSE paused), I:N (method, feed_url, status, verified, notes, how). Also reload the "Do Not Scrape" tab from DO_NOT_SCRAPE.csv.

STEP 5. Dispatch for your list: feedtest.yml, rawfetch.yml and render.yml with inputs[list]=<list>
(`gh api -X POST repos/emanstof-png/event-feed/actions/workflows/<w>.yml/dispatches -f ref=main -f "inputs[list]=<list>"`). Do not wait.

STEP 6. Save /tmp/claude-0/-home-claude/bb2ac09c-283b-5cd0-80ef-cb802dcbec34/scratchpad/verify_<list>/next9.tsv:
Date, Time, Title, Group, Format, Cost, Link for every NEXT event the scouts found (for the lead to build a preview).

REPLY in under 150 words: counts by status (LIVE, thin, feed untested, needs browser, recurring, empty/do-not-scrape),
counts by FORMAT, how many NEXT events in the next 9 days, the 8 most promising SMALL-PARTICIPATORY recurring groups
(name: rule), commit SHA, and anything not done.
