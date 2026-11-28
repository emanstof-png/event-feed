# How the events feed works

This system finds small gatherings you can join, like dinners, discussion groups and classes. It reads each DC-area community's own calendar and puts everything in one Google Sheet. The aim is gatherings where you talk to people. Big public shows still appear in the feed today, and a view that hides them is the next thing to build.

## The flow

1. The Sources tabs list each community, its calendar address and how we read it.
2. GitHub runs free jobs that save each calendar page. No AI, no cost.
3. Small AI models, called scouts, read the saved pages and pull out dated events.
4. A script merges the results, removes duplicates and loads the Feed and Elite Feed tabs.
5. You tick rows and say "capture". They are copied to Itinerary.

Sources → saved pages → scouts → merge and dedupe → Feed → you tick → Itinerary

## The tabs in the Sheet

- Sources: the main list of communities.
- Elite Sources: a second list of higher-end institutions, such as private clubs, museums, embassies and chambers.
- Feed: upcoming events from the main list. You tick rows here.
- Elite Feed: the same for the elite list.
- Itinerary: events you picked.
- Do Not Scrape: groups we skip, because they have no public calendar or their site blocks us.
- Accuracy Check: where you compare our results with live sites.
- Suggested: not built yet.

## Words we use

- Method: how we read a calendar. Calendar feed (a file made for sharing events), data call (the hidden request a calendar widget makes), page text, browser render (a hidden browser loads the page first), or recurring rule (only "every Thursday" is posted, so we make the dates).
- Proven: 3 or more real dated events read from the group's own calendar.
- Untested: a way to read it exists, but no job has tried it.
- Do not scrape: a group we leave alone.
- Census: finding every group of one type.
- Scout: a small AI model that reads saved pages.
- Lists: main (most groups), elite (higher-end institutions) and nightlife (late-night venues, kept in the background).
  Since Nov 28 also jewish, meditation and thinktanks: every new group the three censuses found, one tab each on the Sheet.

## What to say

- "Run the feed for this weekend": builds that window's events.
- "Capture": copies ticked rows to Itinerary and your Google Calendar.
- "Add these groups": adds and tests them.
- "Recheck the empty ones": retries groups that found nothing.
- "Run a census for chess clubs": finds every group of that type.
- "How accurate was it": compares results with the live pages.

## Known limits

- Saturday nights are thin, because small groups meet on weeknights and Sundays.
- Some groups have no public calendar or block us (Do Not Scrape tab).
- A new group only counts once proven.
- Times and details come from the group's page, so click the link before going.

Last updated Nov 28, 2026.
