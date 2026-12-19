# event-feed: read this first

@STATUS.md

## What this is
One Google Sheet of DC-area groups, and a weekly feed of their own upcoming events.
The Sheet "Event Calendars" is the truth. The `*_methods.csv` files mirror it.

## Roles
- Owner: Eric. Decides scope and priority. Approves merges into main.
- Builder: the agent. Writes the spec, the code and the tests.
- Verifier: the tests on GitHub, or a separate agent. The builder never grades its own work.

## Scope
- "The week", "the feed" or "the run" means every list in `lists.py` except nightlife. Never one list unless Eric names it.
- Do what was asked, to the number asked. If scope must shrink, ask before starting, not after.

## Stages
Every piece of work is BUILT, TESTED, ROLLED OUT or LIVE (defined in STATUS.md). Report the stage. Never say "done" alone.

## Eric's preferences (do not relax without his say-so)
- Never surface bars, drinks, happy hours, breweries, wine events, comedy, or dance other than tango.
- "Social" means small recurring gatherings where people talk. Mostly free.
- Skip: grief and disability support groups, a group's own business meetings, children's and teens' programs, member chores.
- The rules are in `preferences.json`, read through `prefs.py`.

## Fetching
- Plain honest requests only, under our own name. No disguised or browser-spoofed requests. No stealth browser.
- A refusal (401, 403, 429) or a robots.txt keep-out ends that group for the run. No second try by another route.
- Groups on `DO_NOT_SCRAPE.csv` are never fetched, searched for or re-added.
- Blocked and empty are different results. Record which.
- No Anthropic key on GitHub. No paid tools.

## Working rules
- Read a group's row before touching the group.
- Never invent an event. Say what was read, and what was checked live versus taken from an old log.
- Tests write to a test tab. Only a passing run writes a real Feed tab.
- Before every commit: `python check.py` must print OK.
- A change to code also updates STATUS.md. The test job blocks the merge otherwise.
- Work on a side branch. Changes reach main through a pull request Eric approves.
- Scout prompts live in `briefs/`. Read them from there.
- Answers to Eric: short bullets, answer first, plain words.

## Session routine
- Start: read STATUS.md (loaded above).
- End: update STATUS.md. Say the stage of each piece touched.

## More
`RULES.md` (operating rules), `readers/README.md` (reading methods), `docs/CLAUDE_HISTORY.md` (how we got here; background only).
