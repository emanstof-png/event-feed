# Design: fixes to methods 4 and 5 (Dec 1, approved by Eric)

Scope: `method4_pagetext.py`, `method5_recurring.py`, and `common.py` only if a shared helper is needed.
Do not touch methods 1, 2, 3, the agent file, the Sheet, or anything on main.
Keep each tool small and plain. Output stays one word (POSITIVE or FALSE) plus the saved result line.

## Method 4 (dates in the page's visible text)

1. Capital months. Count "DEC 18" and "DECEMBER 18, 2026" as well as "Dec 18". Lower-case "may 5" must still not count.
2. Short date with a day name. Count "Sat, 3/6" (day name, then month/day, no year) only when that
   day name is right for that date in this year or next year, and the date is upcoming (same 120-day
   window as other no-year dates is NOT applied here: the day-name match picks the year; the date must be today or later
   and within 400 days).
3. Day-name check. When a no-year month-name date has a day name right before it ("Sunday January 18",
   "Thu Dec 10", "Friday, DEC 18"), count it only if the day name is right for the year the tool would
   assign. If wrong, drop it (it is an old post).
4. Schedule pages step aside. If the page states at least one repeating rule (use method 5's `rules()`
   on the same visible text) and shows fewer than 3 upcoming dates, method 4 says FALSE with the
   detail "schedule page: N dates, repeating rule stated". 3 or more dates: POSITIVE as before.
   No rule on the page: 1 or more dates is POSITIVE as before.

## Method 5 (repeating day with a time)

5. Rules on two lines. When a line has a repeating day and no time, read it together with the next
   line. ("First & Third Thursdays" / "7:30-8:30 p.m." gives monthly; 1,3 thu; 19:30.)
   Do not join when the first line already has a time.
6. "between 2:00 and 3:00 pm" is a range: start is 2pm (14:00).
7. Two separate times in one sentence ("Other Sundays: 9am & 11am") give two rules, one per time.
   A range ("2:00 to 5:00 pm", "7-8:30 p.m.") is still one rule with the start time.
   A time without am/pm that is not part of a range ("10:15 business meeting") is still ignored.
   Keep the cap at 5 rules per page... raise it to 8 so Sandy Spring's rules are not cut off.

## Expected results on the 20 test organizations (list in ../test_results/m4_m5_test_dec1.md)

- D01 Shakespeare: method 4 POSITIVE (fix 1). D08 Volunteer Alexandria: method 4 POSITIVE (fix 2).
- D20 Mindfulness Community: method 4 FALSE (fix 3 drops the old posts); method 5 FALSE.
- D16 DC Contact Improv and D19 Maryland Buddhist Vihara: method 4 FALSE "schedule page" (fix 4); method 5 POSITIVE.
- D10 Har Shalom (47 dates) and D13 Baila DC (2 dates, no rule): method 4 POSITIVE, unchanged.
- D12 Han Ma Um: method 5 POSITIVE with monthly; 1,3 thu; 19:30 (fix 5), the Sheet's exact rule.
- D16: method 5 includes weekly; sun; 14:00 (fix 6). D18 Sandy Spring: includes weekly; sun; 11:00 (fix 7).
- Every other line the same as the first run. Any other change must be explained.
