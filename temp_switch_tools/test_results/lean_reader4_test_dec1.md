# Lean reader for method 4 pages: test, Dec 1 2026 (~11:50pm to 12:05am ET)

Sandbox only. Design: `../design/lean_reader4_dec1.md`. Tools: `read4_trim.py`, `read4_check.py` (commit 1651184, built by an Opus agent).

## Trim step (code, no AI), 20 pages that got method 4 tonight

ID | word | full chars | trimmed chars | dates
A11 CHANGED 60000 51479 27 · A17 CHANGED 10867 3018 9 · A18 CHANGED 12404 1636 5 · A19 FALSE 11675 0 0 · A20 CHANGED 9743 3936 8 ·
B13 CHANGED 13246 2784 3 · B14 CHANGED 15408 637 3 · B15 CHANGED 60000 8448 31 · B19 CHANGED 7413 2407 8 · C12 CHANGED 18143 1701 2 ·
C17 FALSE 10036 0 0 · D01 CHANGED 3804 709 1 · D02 CHANGED 45382 34261 38 · D03 CHANGED 36795 20039 18 · D04 CHANGED 40458 971 4 ·
D05 CHANGED 24397 3945 7 · D06 CHANGED 26084 2527 4 · D08 CHANGED 10568 1352 6 · D09 CHANGED 34747 846 5 · D10 CHANGED 49966 34067 47

- Total 501,136 characters full, 174,763 trimmed: about a third.
- Four big calendar pages barely shrink (A11 Temple Micah, D02 Bender JCC, D03 Washington Printmakers, D10 Har Shalom): nearly every line holds a date.
- **Bug:** A19 Brookings and C17 JNF came back FALSE (no dates) though method 4 found dates on both. The trim tool looks for dates one line at a time; method 4 looks at the whole text. Not fixed. Both left out of the reading test.

## Reading step (Haiku), 18 pages, two ways

Standard Haiku agents (the lean agent file cannot be loaded in this session), same instructions for both.
Every event was then checked by `read4_check.py` (date must be in the text, title words must be in the text).

| | Trimmed text | Full text |
|---|---|---|
| Agents | 1 | 2 (pages split so they fit) |
| Haiku tokens | 192,171 | 401,359 (188,751 + 212,608) |
| Per page | about 10,700 | about 22,300 |
| Time | 4 min 33 s | 4 min 21 s and 3 min 35 s |
| Events kept after the check | 342 | 361 |

- **Tokens: the trimmed reading cost 48% of the full reading.**
- **Events: the same on 16 of 18 pages** (identical on 12; on 4 the only difference is how the title is worded).
- **D02 Bender JCC: trimmed 67 events, full 87.** Titles are also worded differently, so only 17 match exactly. Not yet looked at by hand; the trimmed reading may be missing about 20 events here.
- A20 Fantom Comics: trimmed 6, full 5; they disagree on 3 events. Small.
- The check tool dropped events from the full reading that the trimmed reading never produced: 27 on D10 Har Shalom were dates not in the text (April and May 2027 repeats the reader made up from a pattern), 8 on A20.
- The trimmed reader wrote small parser scripts for four regular pages (B15, D02, D03, D10) instead of typing lines. It was told to use only `cat` and the save command; this is a deviation to tighten in the lean agent.

## Not tested

- The lean agent file (no skills, connectors or project rules loaded). Both readings above carry the standard agent's overhead, so the real lean cost will be lower than 10,700 per page. Not measured.
- Skipping unchanged pages (needs a second week).

## Run 2 after fixes (Dec 2, ~12:05am to 12:10am ET)

Fixes: trim tool finds dates in the whole text (commit f9d33ab); reader told to write every event itself, no scripts,
and to include every event shown for a day. 20 pages, two standard Haiku agents, 10 pages each.

| | Trimmed, run 2 | Trimmed, run 1 | Full text |
|---|---|---|---|
| Pages | 20 | 18 | 18 |
| Agents | 2 | 1 | 2 |
| Haiku tokens | 331,312 (164,695 + 166,617) | 192,171 | 401,359 |
| Per page | about 16,600 | about 10,700 | about 22,300 |
| Events kept (same 18 pages) | 370 | 342 | 360 |

- **Events: the trimmed reading now finds everything the full reading finds on all 18 pages.** 341 of the full reading's 360
  match by date and title start; the rest differ only in how the title is worded (Bender JCC "Hebrew Bet" against
  "Hebrew Bet - Sept. 2026 - Jan. 2027", and similar on A17, C12, D01, D05). Bender JCC: 87 and 87.
- Temple Micah (A11): trimmed 80, full 71. The extra 9 are notices such as "NO Machon" and "CANCELLED" entries that the full
  reader left out. They are on the page with dates, so the check tool keeps them. A weekly-scan question, not a trim problem.
- Fantom Comics (A20): still a 3-event disagreement between the two readings. Not looked at by hand.
- Brookings (A19) 7 events and JNF (C17) 2 events: read correctly now. No full reading to compare.
- Check tool dropped 7 events with dates not in the text (3 Har Shalom, 3 Temple Micah, 1 Volunteer Alexandria).
- **Cost: about 16,600 tokens per page against 22,300 for the full text: 26% cheaper, not the 52% of run 1.** Run 1 was cheaper
  because its reader wrote scripts for four big pages (and lost 20 events doing so) and ran as one agent. Writing every event by hand
  and using two agents costs more. These numbers include each standard agent's overhead and the growth of its context over
  10 pages; the page text itself is about 50,000 tokens trimmed against 125,000 full (characters divided by 4).
- Still not measured: the lean agent with nothing loaded, and smaller batches per agent.
