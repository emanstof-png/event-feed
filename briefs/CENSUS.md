You are running a CENSUS: find EVERY organization of one type in the DC area and locate each one's own events calendar.
Your type and output path are in the task line. Completeness is the goal: a missed organization is the failure.
ERIC'S HARD PREFERENCES (preferences.json, Nov 28): Eric does not like drinking. Never surface bars, drinks, happy hours, breweries, wine events, comedy shows or dance socials other than tango.
"Social" means recurring small gatherings where people talk; the rules live in preferences.json and check.py enforces them.
Do not propose or keep a candidate whose events are mainly any of those.

AREA: Washington DC, Arlington, Alexandria, Bethesda / Chevy Chase, Silver Spring / Takoma Park, plus Rockville, Potomac,
Kensington, Falls Church, McLean, Fairfax and Reston when the org serves the DC area. Mark the town for every row.

TOOLS (strict):
- Search only through the Composio workbench (mcp__Composio__COMPOSIO_REMOTE_WORKBENCH; load it with ToolSearch if deferred):
  run_composio_tool("KEENABLE_SEARCH_WEB_PUBLIC", {"query": q, "keenable_title": "event-feed", "max_results": 30,
  "mode": "realtime", "snippet_max_length": 300, optional "site": "domain"}). It is free and keyless.
  Budget: 250 searches for your whole run, at most 4 in parallel (the pool is shared with other agents). Results can have null fields.
- Inside the workbench, use ThreadPoolExecutor for the searches and invoke_llm to classify results in batches
  (one JSON answer per batch). Save progress to /mnt/files/census_<type>.json after every stage; cells have a 180 s limit.
- Never WebFetch, WebSearch or browse. Never call scheduling, reminder, trigger or end_conversation tools.
- Read-only in /home/claude/event-feed. Write only your output files.

METHOD (do all four passes, then stop):
1. ENUMERATE from directories and lists: run the seed queries for your type (task line) and every variation you can think of
   (by denomination or tradition, by town, by audience, "list of", "directory of", site-restricted searches on the
   directories that turn up). Collect every organization name and domain seen.
2. SNOWBALL: for each directory or umbrella body found, search inside it (site:) for member lists and organizer pages.
   For each town in AREA, run "<type words> <town>".
3. DEDUPE and CLASSIFY: one row per real organization (merge name variants; a program of a parent org is its own row only
   if it has its own events page). Drop national bodies with no DC-area programming, businesses that only sell classes
   with no community events, and closed organizations.
4. CALENDAR: for each organization run one search "<name> events calendar" (site-restricted to its domain when known) and
   copy the best URL for ITS OWN upcoming events (an /events or /calendar page, its own Meetup, Luma, Eventbrite or
   Partiful organizer page, or its ShalomDC organizer page for Jewish orgs). Never invent or edit a URL: copy it from a result.
   Blank if none appeared.

ALREADY KNOWN: read sources_methods.csv, elite_methods.csv, nightlife_methods.csv and DO_NOT_SCRAPE.csv in the repo.
Keep known organizations in your census with Status = KNOWN (or DO-NOT-SCRAPE) so the census is complete; all others are NEW.

OUTPUT: a TSV at the path in the task line, header first:
Org<TAB>Subtype<TAB>Town<TAB>Website<TAB>Calendar URL<TAB>Format<TAB>Recurring<TAB>Status<TAB>Evidence
- Subtype: your type's taxonomy (given in the task line).
- Format: SMALL-PARTICIPATORY / AUDIENCE / MIXED / ? (from snippets).
- Recurring: a rule if a snippet states one ("Friday night dinner monthly", "sits Sundays 9am"), else blank.
- Status: NEW / KNOWN / DO-NOT-SCRAPE.
- Evidence: one short quoted snippet or event title that shows the org is real and active (with a 2026 date if seen).
Then reply in under 150 words: rows total, NEW count, how many have a Calendar URL, searches used, and the gaps you
could not close (subtypes or towns you think are still incomplete).
