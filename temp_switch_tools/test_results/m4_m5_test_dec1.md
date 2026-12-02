# Methods 4 and 5 test, Dec 1 2026 (about 9:55pm ET)

Sandbox only. Tools alone, no agent. Nothing written to the Sheet.
20 fresh organizations from the Sheet's repo copies (none from the earlier tests, no paused or
do-not-scrape rows), picked at random with seed 20261201:
- D01 to D10: rows tagged `html` with status LIVE (expected: method 4 POSITIVE).
- D11 to D20: rows tagged `recurring` (expected: method 5 POSITIVE; the Sheet's rule is shown).
Both tools ran on all 20. Tool versions: commit 408e114.

## Results

| ID | Organization | Sheet tag (rule) | Method 4 | Method 5 |
|---|---|---|---|---|
| D01 | Shakespeare Theatre Young Prose Night | html | FALSE (miss: tool bug A) | FALSE |
| D02 | Bender JCC of Greater Washington | html | POSITIVE 38 dates | FALSE |
| D03 | Washington Printmakers Gallery | html | POSITIVE 18 | FALSE |
| D04 | Austrian Cultural Forum Washington | html | POSITIVE 13 | FALSE |
| D05 | Salsa With Silvia DC | html | POSITIVE 7 | FALSE |
| D06 | Washington Studio School | html | POSITIVE 4 | FALSE |
| D07 | The Writer's Center (Bethesda) | html | POSITIVE 2 | FALSE |
| D08 | Volunteer Alexandria | html | FALSE (miss: tool bug B) | FALSE |
| D09 | Classical Arts Society of Washington | html | POSITIVE 12 | FALSE |
| D10 | Congregation Har Shalom | html | POSITIVE 47 | POSITIVE monthly; 2,4 sun; 16:00 |
| D11 | Ecstatic Dance DC | weekly; thu; 20:45 | FALSE | POSITIVE weekly; thu; 20:45 (exact match) |
| D12 | Han Ma Um Korean Zen Center | monthly; 1,3 thu; 19:30 | FALSE | FALSE (miss: tool bug C) |
| D13 | Baila DC (socials, Ticket Tailor) | monthly; 1,3 thu; 19:00 | POSITIVE 2 | FALSE |
| D14 | Mindfulness Practice Center of Fairfax | weekly; tue-fri; 07:00 | FALSE | FALSE (rule not on this page) |
| D15 | Riverside Meditation (Brookmont Church) | weekly; sun; 09:00 | FALSE | POSITIVE weekly; sun; 09:00 (match) + 2 more |
| D16 | DC Contact Improv | weekly; sun; 14:00-17:00 | POSITIVE 2 | POSITIVE monthly; 1 sun; 14:00 + weekly; sun; 15:00 |
| D17 | Arlington Meditation | weekly; mon-fri; 07:00 | FALSE (page gone, HTTP 404) | FALSE (404) |
| D18 | Sandy Spring Friends Meeting | weekly; sun; 11:00 | FALSE | POSITIVE 4 rules, all real (weekly sun 09:00, 2nd/4th sun 09:00, 1st sun 09:00, weekly thu 19:30) |
| D19 | Maryland Buddhist Vihara | weekly; sat; 17:00 | POSITIVE 1 (New Year, Jan 1) | POSITIVE weekly; wed; 19:30 |
| D20 | Mindfulness Community (Washington Buddhist Vihara) | weekly; sun; 18:30 | POSITIVE 15 | FALSE |

## Scores

- **Method 4 on the 10 `html` rows: 8 of 10.** Both misses are tool bugs with clear fixes (A, B).
- **Method 5 on the 10 `recurring` rows:** 5 POSITIVE with real rules (D11 exact, D15 match, D16, D18, D19).
  1 miss from a tool bug (D12, fix C). 1 correct FALSE (D14: the Sheet's rule is not on this page).
  1 page gone (D17, 404: a calendar-finding problem). 2 FALSE (D13, D20) that method 4 catches first.
- **Inside the waterfall (method 4 runs first):** of the 10 `recurring` rows, 4 stop at method 4
  (D13, D16, D19, D20). D13 and D20 list real dated events. D16 and D19 are the cost of the
  one-date bar: a stray date (a status note, a New Year event) stops them before method 5.
- No crashes, no errors.

## Tool bugs found (not fixed yet)

- **A (method 4):** month names in capitals are missed. Shakespeare writes "Friday, DEC 18, 2026".
  Fix: accept DEC as well as Dec and December.
- **B (method 4):** a date written as day name plus month/day with no year is missed.
  Volunteer Alexandria writes "Sat, 3/6" under a "March 2027" heading. Fix: accept "Sat, 3/6".
- **C (method 5):** a rule split over two lines is missed. Han Ma Um writes "First & Third Thursdays"
  on one line and "7:30-8:30 p.m." on the next. Fix: read each line together with the next one.
- **D (method 5, small):** "between 2:00 and 3:00 pm" gives 3pm instead of 2pm (DC Contact Improv).
  Fix: treat "and" as a range word between two times.

## Notes from the hand check

- The Sheet's old rules were not always better than the tool's. Maryland Buddhist Vihara's Sheet
  rule (Saturday 5pm) is "by arrangement" on the page; the tool found "Every Wednesday 7:30-9:00 PM".
- Sandy Spring and Brookmont list several real rules. The old reader takes one rule per row;
  how several rules go to the Sheet is a production question.
- "Every Day", "Last Sunday" and "Every Other Sunday" were skipped, as designed.

## Raw result lines

```
D01 | method 4 page text | FALSE | no upcoming dates in the page text
D02 | method 4 page text | POSITIVE | https://www.benderjccgw.org/calendar/month/ | 38 upcoming dates, first 2026-12-01
D03 | method 4 page text | POSITIVE | https://www.washingtonprintmakers.com/classes-and-workshops | 18 upcoming dates, first 2026-12-02
D04 | method 4 page text | POSITIVE | https://www.acfdc.org/events | 13 upcoming dates, first 2026-12-02
D05 | method 4 page text | POSITIVE | https://salsawithsilvia.com/ | 7 upcoming dates, first 2026-12-04
D06 | method 4 page text | POSITIVE | https://www.washingtonstudioschool.org/pubilc-programming-events | 4 upcoming dates, first 2026-12-04
D07 | method 4 page text | POSITIVE | https://writer.org/free-events-calendar/ | 2 upcoming dates, first 2026-12-03
D08 | method 4 page text | FALSE | no upcoming dates in the page text
D09 | method 4 page text | POSITIVE | https://classicalartssociety.org/concert-schedule | 12 upcoming dates, first 2026-12-11
D10 | method 4 page text | POSITIVE | https://www.harshalom.org/events | 47 upcoming dates, first 2026-12-01
D11 | method 4 page text | FALSE | no upcoming dates in the page text
D12 | method 4 page text | FALSE | no upcoming dates in the page text
D13 | method 4 page text | POSITIVE | https://www.tickettailor.com/all-tickets/bailadc | 2 upcoming dates, first 2026-12-10
D14 | method 4 page text | FALSE | no upcoming dates in the page text
D15 | method 4 page text | FALSE | no upcoming dates in the page text
D16 | method 4 page text | POSITIVE | https://www.dccontactimprov.net/ | 2 upcoming dates, first 2026-12-20
D17 | method 4 page text | FALSE | page not read: HTTP 404
D18 | method 4 page text | FALSE | no upcoming dates in the page text
D19 | method 4 page text | POSITIVE | https://www.marylandbuddhistvihara.org/practices-and-events | 1 upcoming dates, first 2027-01-01
D20 | method 4 page text | POSITIVE | https://www.mindfulnessdc.org/news-events | 15 upcoming dates, first 2027-01-18
D01 | method 5 recurring | FALSE | no repeating day with a time in the page text
D02 | method 5 recurring | FALSE | no repeating day with a time in the page text
D03 | method 5 recurring | FALSE | no repeating day with a time in the page text
D04 | method 5 recurring | FALSE | no repeating day with a time in the page text
D05 | method 5 recurring | FALSE | no repeating day with a time in the page text
D06 | method 5 recurring | FALSE | no repeating day with a time in the page text
D07 | method 5 recurring | FALSE | no repeating day with a time in the page text
D08 | method 5 recurring | FALSE | no repeating day with a time in the page text
D09 | method 5 recurring | FALSE | no repeating day with a time in the page text
D10 | method 5 recurring | POSITIVE | https://www.harshalom.org/events | monthly; 2,4 sun; 16:00
D11 | method 5 recurring | POSITIVE | https://ecstaticdance.org/dance/ecstatic-dance-dc/ | weekly; thu; 20:45
D12 | method 5 recurring | FALSE | no repeating day with a time in the page text
D13 | method 5 recurring | FALSE | no repeating day with a time in the page text
D14 | method 5 recurring | FALSE | no repeating day with a time in the page text
D15 | method 5 recurring | POSITIVE | https://www.brookmontchurch.org/ | weekly; sun; 09:00 || weekly; sun; 17:30 || monthly; 2 sun; 09:30
D16 | method 5 recurring | POSITIVE | https://www.dccontactimprov.net/ | monthly; 1 sun; 14:00 || weekly; sun; 15:00
D17 | method 5 recurring | FALSE | page not read: HTTP 404
D18 | method 5 recurring | POSITIVE | https://dcquakers.org/meetings/sandy-spring/ | monthly; 1 sun; 09:00 || weekly; sun; 09:00 || monthly; 2,4 sun; 09:00 || weekly; thu; 19:30
D19 | method 5 recurring | POSITIVE | https://www.marylandbuddhistvihara.org/practices-and-events | weekly; wed; 19:30
D20 | method 5 recurring | FALSE | no repeating day with a time in the page text
```

## Test list (ID | name | page | list | tag | Sheet rule or status)

```
D01|Shakespeare Theatre Young Prose Night|https://www.shakespearetheatre.org/tickets-and-events/special-offers/under-35|main|html|LIVE: 6 verified Nov 28 from saved page
D02|Bender JCC of Greater Washington|https://www.benderjccgw.org/calendar/month/|elite|html|LIVE: 25+ dated events on the month view Oct 24
D03|Washington Printmakers Gallery|https://www.washingtonprintmakers.com/classes-and-workshops|main|html|LIVE: 7 verified Nov 28 from saved page
D04|Austrian Cultural Forum Washington|https://www.acfdc.org/events|elite|html|LIVE: 4 verified Oct 17
D05|Salsa With Silvia DC|https://salsawithsilvia.com/|main|html|LIVE: 3 verified Nov 28 from saved page
D06|Washington Studio School|https://www.washingtonstudioschool.org/pubilc-programming-events|main|html|LIVE but thin: 2 verified Nov 28 from saved page
D07|The Writer's Center (Bethesda)|https://writer.org/free-events-calendar/|main|html|LIVE: 9 verified Oct 17
D08|Volunteer Alexandria|https://www.volunteeralexandria.org/partner-events-calendar|main|html|LIVE: 3 verified Oct 17
D09|Classical Arts Society of Washington|https://classicalartssociety.org/concert-schedule|main|html|LIVE: 5 verified Nov 28 from saved page
D10|Congregation Har Shalom|https://www.harshalom.org/events|jewish|html|LIVE: 6 verified 2026-11-28 from saved page
D11|Ecstatic Dance DC|https://ecstaticdance.org/dance/ecstatic-dance-dc/|main|recurring|weekly; thu; 20:45; Edgewood Arts Center
D12|Han Ma Um Korean Zen Center|https://hanmaumdc.org|meditation|recurring|monthly; 1,3 thu; 19:30
D13|Baila DC (socials)|https://www.tickettailor.com/all-tickets/bailadc|main|recurring|monthly; 1,3 thu; 19:00; La Cosecha
D14|Mindfulness Practice Center of Fairfax|https://mpcf.org/|meditation|recurring|weekly; tue wed thu fri; 07:00
D15|Riverside Meditation Community (Brookmont Church)|https://brookmontchurch.org|meditation|recurring|weekly; sun; 09:00; Brookmont Church
D16|DC Contact Improv|https://www.dccontactimprov.net/|main|recurring|weekly; sun; 14:00-17:00; Dance Place
D17|Arlington Meditation|https://virginiameditation.org/schedule|meditation|recurring|weekly; mon tue wed thu fri; 07:00
D18|Sandy Spring Friends Meeting|https://dcquakers.org/meetings/sandy-spring|meditation|recurring|weekly; sun; 11:00
D19|Maryland Buddhist Vihara|https://marylandbuddhistvihara.org/practices-and-events|meditation|recurring|weekly; sat; 17:00
D20|Mindfulness Community (Washington Buddhist Vihara meetings)|https://mindfulnessdc.org/news-events|meditation|recurring|weekly; sun; 18:30-20:30
```

## Follow-up, Dec 1 ~10:10pm: the stray dates, and the tool's rules against the Sheet's

### What the stray dates were (checked live)

- DC Contact Improv: "2026: Nov 29 and Dec 20 and 27 / 2027 Jan 1 and 3", a note about renting another studio. The page's main content is "every Sunday 2:00 to 5:00 pm".
- Maryland Buddhist Vihara: "New Year Celebration 2027, January 1". A real one-off event on a page that is mainly a weekly schedule.
- Mindfulness Community: 15 dates such as "Sunday January 18". With no year, the tool read them as 2027, but January 18 2027 is a Monday. They are old posts from January 2026, not upcoming.
- Baila DC: "Thu Dec 10", "Thu Dec 17". Real ticketed dates; correct.

The weekly Haiku reader for page text (`readers/haiku.py`) is told to take only events with a specific date and to ignore items without a date, so it would not pick up "every Wednesday 7:30pm".

### Tool rules against the Sheet's rules (the 10 `recurring` rows)

| ID | Organization | Sheet's rule | Tool's rule | Verdict |
|---|---|---|---|---|
| D11 | Ecstatic Dance DC | weekly thu 20:45 | weekly thu 20:45 | exact match |
| D12 | Han Ma Um | monthly 1,3 thu 19:30 | none | page says "First & Third Thursdays, 7:30 p.m." on two lines; bug C fix gives an exact match |
| D13 | Baila DC | monthly 1,3 thu 19:00 | none (method 4 has the dates) | page now lists Dec 10 and Dec 17 (2nd and 3rd Thursdays); the Sheet's rule looks out of date |
| D14 | Mindfulness Practice Center of Fairfax | weekly tue-fri 07:00 | none | the Sheet's rule is not on this page (page shows a Thursday-evening class) |
| D15 | Brookmont Church meditation | weekly sun 09:00 | weekly sun 09:00 (+2 other services) | match |
| D16 | DC Contact Improv | weekly sun 14:00-17:00 | monthly 1st sun 14:00 + weekly sun 15:00 | close; bug D fix gives weekly sun 14:00 |
| D17 | Arlington Meditation | weekly mon-fri 07:00 | none | page gone (404) |
| D18 | Sandy Spring Friends | weekly sun 11:00 | weekly sun 09:00 (+3 more) | partial: page says "Other Sundays: 9am & 11am"; the tool keeps only the first time (bug E) |
| D19 | Maryland Buddhist Vihara | weekly sat 17:00 | weekly wed 19:30 | tool is better: page says Saturday is "by arrangement" and "Every Wednesday 7:30-9:00 PM" |
| D20 | Mindfulness Community | weekly sun 18:30 | none | the rule is not stated on this page; its dated posts are old |

Today: 3 match (D11, D15, D19 better than the Sheet). After fixes C, D, E: 6 match or better (adds D12, D16, D18). 3 are page problems for the calendar-finding step (D13 out-of-date rule, D14 and D20 rule not on the page, D17 gone).

New bug E (method 5): "9am & 11am" in one sentence keeps only 9am. Fix: keep every time in the sentence.

### Proposed corrections for strays (not built)

1. Method 4: a date written with a day name but no year ("Sunday January 18") only counts if the day name matches. Removes old posts.
2. Method 4: when the page also states a repeating rule, and the rule would give more events in the next 3 weeks than the page has upcoming dates, method 4 says FALSE and the page goes on to method 5. Pages that are mainly a dated calendar (Har Shalom: 47 dates, 1 rule) stay with method 4. Pages that are mainly a weekly schedule (DC Contact Improv, Maryland Buddhist Vihara) go to method 5. Cost: a one-off event on a schedule page (the Vihara's New Year) is not read.

## Run 2 after fixes (Dec 1)

Sandbox only, tools alone, same 20 pages, nothing written to the Sheet. Tool versions: commit 9b127a6
(md5 of common.py, method4_pagetext.py and method5_recurring.py in the sandbox matched the repo).
No errors and no timeouts. Every rule method 5 produced was fed to `readers/recurring.py` and gave events.

| ID | Organization | Method 4: run 1 -> run 2 | Method 5: run 1 -> run 2 |
|---|---|---|---|
| D01 | Shakespeare Theatre Young Prose Night | FALSE -> POSITIVE 1 date | FALSE -> FALSE |
| D02 | Bender JCC | POSITIVE 38 -> same | FALSE -> same |
| D03 | Washington Printmakers Gallery | POSITIVE 18 -> same | FALSE -> same |
| D04 | Austrian Cultural Forum | POSITIVE 13 -> same | FALSE -> same |
| D05 | Salsa With Silvia DC | POSITIVE 7 -> same | FALSE -> same |
| D06 | Washington Studio School | POSITIVE 4 -> same | FALSE -> POSITIVE monthly; 1 fri; 18:00 |
| D07 | The Writer's Center | POSITIVE 2 -> POSITIVE 7 | FALSE -> same |
| D08 | Volunteer Alexandria | FALSE -> POSITIVE 6 dates | FALSE -> same |
| D09 | Classical Arts Society | POSITIVE 12 -> same | FALSE -> same |
| D10 | Congregation Har Shalom | POSITIVE 47 -> same | monthly; 2,4 sun; 16:00 -> same |
| D11 | Ecstatic Dance DC | FALSE -> same | weekly; thu; 20:45 -> same |
| D12 | Han Ma Um Korean Zen Center | FALSE -> same | FALSE -> POSITIVE monthly; 1,3 thu; 19:30 |
| D13 | Baila DC | POSITIVE 2 -> same | FALSE -> same |
| D14 | Mindfulness Practice Center of Fairfax | FALSE -> same | FALSE -> same |
| D15 | Brookmont Church | FALSE -> same | 3 rules -> same 3 rules |
| D16 | DC Contact Improv | POSITIVE 2 -> FALSE schedule page | monthly 1 sun 14:00 + weekly sun 15:00 -> monthly 1 sun 14:00 + weekly sun 14:00 |
| D17 | Arlington Meditation | FALSE 404 -> same | FALSE 404 -> same |
| D18 | Sandy Spring Friends Meeting | FALSE -> same | 4 rules -> 5 rules (adds weekly; sun; 11:00) |
| D19 | Maryland Buddhist Vihara | POSITIVE 1 -> FALSE schedule page | weekly; wed; 19:30 -> same |
| D20 | Mindfulness Community | POSITIVE 15 -> POSITIVE 15 (unchanged) | FALSE -> same |

### Expected results

- D01 method 4 POSITIVE (fix 1): met (1 date, 2026-12-18).
- D08 method 4 POSITIVE (fix 2): met (6 dates, first 2026-12-05).
- D20 method 4 FALSE (fix 3): NOT met. Still 15 dates, first 2027-01-18. Fix 3 dropped none of them, so on
  this page the day name is not written right before the month in a form the tool reads ("Sunday January 18",
  "Sunday, January 18", "Sun 18 January" all work in the offline test). The exact wording was not checked:
  the run rules allow only the two tools on these pages, so the page was not opened another way.
  No special case was added for this site.
- D20 method 5 FALSE: met.
- D16 and D19 method 4 FALSE "schedule page" (fix 4): met (2 dates and 1 date, rule stated).
- D16 and D19 method 5 POSITIVE: met.
- D10 method 4 POSITIVE 47 and D13 method 4 POSITIVE 2: met, unchanged.
- D12 method 5 monthly; 1,3 thu; 19:30 (fix 5): met, the Sheet's exact rule.
- D16 method 5 includes weekly; sun; 14:00 (fix 6): met.
- D18 method 5 includes weekly; sun; 11:00 (fix 7): met.
- Every other line the same as run 1: not met; three changes, below.

### Unexpected changes

- D06 Washington Studio School, method 5: FALSE -> monthly; 1 fri; 18:00. Most likely fix 5 (a "First Fridays"
  style line read together with a time on the next line); the page wording was not checked. Method 4 still
  stops this page first (4 dates, so fix 4 does not apply).
- D07 The Writer's Center, method 4: 2 -> 7 dates, first date 2026-12-03 -> 2026-12-01. Most likely fix 1
  (capital month names) or fix 2 (day name plus month/day); the page wording was not checked. Still POSITIVE.
- D16 DC Contact Improv, method 5: weekly; sun; 15:00 is gone. In run 1 the 15:00 came from the end of
  "between 2:00 and 3:00 pm"; fix 6 reads that as a range starting at 14:00. The 3:00 to 5:00 jam does not
  give its own rule, so its time has no am/pm in a sentence that names the day (or it sits past the
  300-character cut). The page's main rule, every Sunday 2:00 to 5:00 pm, is matched by 14:00.

### Raw result lines (run 2)

```
D01 | method 4 page text | POSITIVE | https://www.shakespearetheatre.org/tickets-and-events/special-offers/under-35 | 1 upcoming dates, first 2026-12-18
D02 | method 4 page text | POSITIVE | https://www.benderjccgw.org/calendar/month/ | 38 upcoming dates, first 2026-12-01
D03 | method 4 page text | POSITIVE | https://www.washingtonprintmakers.com/classes-and-workshops | 18 upcoming dates, first 2026-12-02
D04 | method 4 page text | POSITIVE | https://www.acfdc.org/events | 13 upcoming dates, first 2026-12-02
D05 | method 4 page text | POSITIVE | https://salsawithsilvia.com/ | 7 upcoming dates, first 2026-12-04
D06 | method 4 page text | POSITIVE | https://www.washingtonstudioschool.org/pubilc-programming-events | 4 upcoming dates, first 2026-12-04
D07 | method 4 page text | POSITIVE | https://writer.org/free-events-calendar/ | 7 upcoming dates, first 2026-12-01
D08 | method 4 page text | POSITIVE | https://www.volunteeralexandria.org/partner-events-calendar | 6 upcoming dates, first 2026-12-05
D09 | method 4 page text | POSITIVE | https://classicalartssociety.org/concert-schedule | 12 upcoming dates, first 2026-12-11
D10 | method 4 page text | POSITIVE | https://www.harshalom.org/events | 47 upcoming dates, first 2026-12-01
D11 | method 4 page text | FALSE | no upcoming dates in the page text
D12 | method 4 page text | FALSE | no upcoming dates in the page text
D13 | method 4 page text | POSITIVE | https://www.tickettailor.com/all-tickets/bailadc | 2 upcoming dates, first 2026-12-10
D14 | method 4 page text | FALSE | no upcoming dates in the page text
D15 | method 4 page text | FALSE | no upcoming dates in the page text
D16 | method 4 page text | FALSE | schedule page: 2 dates, repeating rule stated
D17 | method 4 page text | FALSE | page not read: HTTP 404
D18 | method 4 page text | FALSE | no upcoming dates in the page text
D19 | method 4 page text | FALSE | schedule page: 1 dates, repeating rule stated
D20 | method 4 page text | POSITIVE | https://www.mindfulnessdc.org/news-events | 15 upcoming dates, first 2027-01-18
D01 | method 5 recurring | FALSE | no repeating day with a time in the page text
D02 | method 5 recurring | FALSE | no repeating day with a time in the page text
D03 | method 5 recurring | FALSE | no repeating day with a time in the page text
D04 | method 5 recurring | FALSE | no repeating day with a time in the page text
D05 | method 5 recurring | FALSE | no repeating day with a time in the page text
D06 | method 5 recurring | POSITIVE | https://www.washingtonstudioschool.org/pubilc-programming-events | monthly; 1 fri; 18:00
D07 | method 5 recurring | FALSE | no repeating day with a time in the page text
D08 | method 5 recurring | FALSE | no repeating day with a time in the page text
D09 | method 5 recurring | FALSE | no repeating day with a time in the page text
D10 | method 5 recurring | POSITIVE | https://www.harshalom.org/events | monthly; 2,4 sun; 16:00
D11 | method 5 recurring | POSITIVE | https://ecstaticdance.org/dance/ecstatic-dance-dc/ | weekly; thu; 20:45
D12 | method 5 recurring | POSITIVE | https://www.hanmaumdc.org/ | monthly; 1,3 thu; 19:30
D13 | method 5 recurring | FALSE | no repeating day with a time in the page text
D14 | method 5 recurring | FALSE | no repeating day with a time in the page text
D15 | method 5 recurring | POSITIVE | https://www.brookmontchurch.org/ | weekly; sun; 09:00 || weekly; sun; 17:30 || monthly; 2 sun; 09:30
D16 | method 5 recurring | POSITIVE | https://www.dccontactimprov.net/ | monthly; 1 sun; 14:00 || weekly; sun; 14:00
D17 | method 5 recurring | FALSE | page not read: HTTP 404
D18 | method 5 recurring | POSITIVE | https://dcquakers.org/meetings/sandy-spring/ | monthly; 1 sun; 09:00 || weekly; sun; 09:00 || weekly; sun; 11:00 || monthly; 2,4 sun; 09:00 || weekly; thu; 19:30
D19 | method 5 recurring | POSITIVE | https://www.marylandbuddhistvihara.org/practices-and-events | weekly; wed; 19:30
D20 | method 5 recurring | FALSE | no repeating day with a time in the page text
```

## Lead's check of run 2 (Dec 1, ~10:40pm)

- Fix 3 works on the lines it was meant for: "WMC Online, Sunday January 25" is no longer counted (checked directly).
- D20 Mindfulness Community still comes back POSITIVE because the same old posts also mention dates with no year and no day name ("they show February 11 as their intended arrival date"). Code cannot tell those from upcoming dates. The page is a news archive of 2026 posts, which is a wrong-page problem for the calendar-finding step. No special case added.
- D06 Washington Studio School: the new rule "monthly; 1 fri; 18:00" comes from "12/4 First Friday ArtWalk" followed by "Dec 04, 2026, 6:00 PM" (fix 5 joining two lines). Method 4 stops this page first (4 dates), so the waterfall result is unchanged.
- D07 Writer's Center: 7 dates instead of 2, still POSITIVE. Cause not traced.
