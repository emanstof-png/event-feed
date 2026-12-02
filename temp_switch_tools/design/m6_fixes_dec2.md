# Method 6 fixes (design, Dec 2). Approved by Eric: "Go and rerun"

Source: `test_results/m6_widget_causes_dec2.md`. Build these four changes and nothing else.
Not approved, do not build: reading screen-reader labels (fix C), changing the browser's clock, any feed or data-call step.
All rules in `design/m6_m7_browser_dec2.md` still hold (honest user agent, keep-out final, no forcing a refusal).

1. Waiting fix (`browser.py`). Wait with `page.wait_for_timeout(1000)`, not `time.sleep(1)`, so the page's
   requests keep moving while the tool waits.
2. Scroll once (`browser.py`). After the first second of waiting, scroll to the bottom of the page one time,
   so frames that load only when seen start loading. Then carry on with the normal "text stopped growing" wait.
3. Date form "12/4 Friday" (`method4_pagetext.py`, shared `upcoming_dates`). Month/day followed by a day name;
   the day name picks the year, same rule and same 400 day limit as the existing "Fri, 12/4" form.
4. Month-grid reader (`method6_browser.py` only, not in `upcoming_dates`). Used only when the rendered text gave
   no dates. A heading "December 2026" (month name and year alone on a line, any letter case) followed by day
   numbers alone on their lines, rising. A day number counts when it has at least one line of text under it
   before the next day number, and the date is today or later. One or more: POSITIVE
   `rendered grid: N upcoming`. It is a yes/no signal; the detail says "grid" so nobody trusts the exact days.

## Test
- Rerun `test_results/m67/browser40.txt` with method 6 through `test_results/m67/run.sh`.
  The 12 POSITIVE (E04 E11 E16 E17 E20 E22 E25 E26 E27 E31 E34 E37) must stay POSITIVE.
  Expected to turn POSITIVE: E06, E21, E23. Report every page whose word changed, and why.
- Method 4 must not change: run method 4 before and after change 3 on the 20 pages of the Dec 1 method 4/5 test
  (`test_results/m4_m5_test_dec1.md` lists them) and report any page whose word or date count changed.
- Save results to `test_results/m6_rerun_dec2.md`.
