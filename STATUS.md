# STATUS (updated Dec 19)

Stages: BUILT (code exists, tests pass) > TESTED (worked on a named sample) > ROLLED OUT (ran on every group it applies to) > LIVE (the scheduled run uses it). Never write "done" alone.

## Numbers (counted from the list files, Dec 19)
- 716 groups in 5 lists (main 136, elite 49, jewish 191, meditation 153, thinktanks 187). Nightlife is out of scope.
- 202 have a proven label (old labels, not a fresh test). 293 say NEEDS BROWSER. 105 UNTESTED. 106 EMPTY.
- Last run: Dec 10, main list only, 362 events from 56 groups. It was a partial run.

## Components
| # | Component | Stage | Where | Note |
| --- | --- | --- | --- | --- |
| 1 | Lists of groups | LIVE | Sheet + `*_methods.csv` | Labels on 398 rows are old or missing |
| 2 | Intake (duplicates, website, sorting) | LIVE | main | |
| 3 | Calendar page finder (AI readers) | TESTED | skill | 18 groups, Dec 1 |
| 4 | Method switch (6 honest tools) | TESTED | branch `temp-switch-tools` | 40 groups. Not on main |
| 5 | Honest fetch and browser | TESTED | branch `temp-switch-tools` | main still fetches disguised as Chrome |
| 6 | Feed readers (calendar feed, RSS, data call) | LIVE | main `readers/` | |
| 7 | Page reader and checker | TESTED | branch `temp-switch-tools` | 49 pages, Dec 10 |
| 8 | Preferences filter | LIVE | `preferences.json` | Lets children's classes through |
| 9 | Sheet loader | BUILT | done by hand | |
| 10 | Runner for every list | NOT BUILT | | |
| 11 | Coverage table | NOT BUILT | | |
| 12 | Discovery of new groups | NOT BUILT | prompts only | |
| 13 | Weekly schedule | NOT BUILT | `weekly.yml` needs a key that is ruled out | |

## Next, in order
1. Merge the December tools into main; remove the disguised fetch from the run path.
2. Tests for the Dec 10 faults.
3. Runner + coverage table, feeds only, writing to a test tab.
4. Page reader inside the runner.
5. Run the method switch over the 398 rows.

## Waiting on Eric
- Google Calendar keep-out (about 35 groups): honor it or not.
- One Feed tab for all lists, or one per list.

Roadmap: project doc "Setup roadmap (Dec 19)". History: `docs/CLAUDE_HISTORY.md`.
