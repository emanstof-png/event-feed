# Waterfall run 1, Dec 1 2026 (~10:50pm to 10:56pm ET)

Sandbox only. Two lean `switch` agents (Haiku), 40 organizations each, 80 in total:
A01-A20 and B01-B20 (the original 40), C01-C20 (method 3 list), D01-D20 (methods 4 and 5 list).
Tools from commit ae95caf.

## What went wrong

**The agents ran only methods 1 and 2.** The agent file was changed to list five tools just before
the run, but the app was still using its earlier copy of the agent with two tools. Methods 3, 4 and 5
were never called. This run does not test the full waterfall.

## What the run does show

- Loop followed exactly: 76 organizations have result lines, every method 2 line follows a method 1 FALSE, no order problems.
- Cost: 29,378 tokens (69 calls, 4 min 57 s) and 34,924 tokens (79 calls, 5 min 13 s).
- **Method 1 crashed on 4 of 80 pages** (B08 Chabad Georgetown, D03 Washington Printmakers, D06 Washington Studio School,
  D12 Han Ma Um): "Invalid IPv6 URL" from a badly written address in the page code. Each was retried, logged
  "failed twice" and skipped, so none of the four reached any later method.
- 18 POSITIVE on method 1, 7 POSITIVE on method 2, 51 FALSE on both (these are the ones methods 3 to 5 should take).

## Positives

Method 1 (calendar feed): A01 Meetup 5 upcoming; A02 Luma 2; A06 Kol Ami 209; A07 Adas Israel 30; A12 Quincy (no upcoming events);
A13 OPMH 19; A14 St. Margaret's 30; B01 One Heart Sangha 4; B04 Unity Center 17; B07 Beth El Hebrew (no upcoming events, homepage);
B09 Beth El MC 30; B10 Hayden Center 1; B17 Meetup 10; C02 Meetup 10; C03 Luma 14; C06 Meetup 10; C10 Meetup 4;
D07 Writer's Center 19 (site-wide feed `writer.org/?post_type=tribe_events&ical=1`).

Method 2 (RSS): A03 Nova Labs 132 items; A04 SPAIN 25; A08 Bethesda Friends 46; A10 thekf.org 10; B12 Cornell Club 28;
C01 Salsa Vida 10 (`.../washington-dc/feed/`); C05 U.S. Chess Center 10 (`chessctr.org/calendar/feed/`).

Notes: C01, C05 and the four Meetup/Luma pages in the C list were POSITIVE on method 3 when tested alone; in the waterfall
an earlier method takes them first, as designed. Whether the RSS feeds for C01 and C05 carry the events (and not page comments)
is not checked by the tool beyond "has items".

## FALSE on methods 1 and 2 (51)

A05 (403), A09, A11, A15, A16, A17, A18, A19, A20, B02, B03, B05, B06, B11 (403), B13, B14, B15, B16, B18, B19, B20,
C04, C07, C08, C09 (keep out), C11, C12, C13 (403), C14, C15 (no answer), C16 (403), C17, C18, C19 (403), C20,
D01, D02, D04, D05, D08, D09, D10, D11, D13, D14, D15, D16, D17 (404), D18, D19, D20.

## Log file

```
D03 | method1_ical.py | failed twice
D06 | method1_ical.py | failed twice
B08 | method1_ical.py | failed twice
D12 | method1_ical.py | failed twice
```
