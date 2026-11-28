# Eric's preferences: the standing filter

Stated Nov 28, 2026. Applies to every feed, list and suggestion.

**Hard rule:** Eric does not like drinking. Never surface bars, drinks, happy hours, breweries, wine events,
comedy shows or dance socials other than tango. "Social" means recurring small gatherings where people
talk; the rules live in `preferences.json` and `check.py` enforces them.

The point is making friends, which takes seeing the same small group again and again. So:

1. **Recurring first**: same people, same time, weekly or monthly.
2. **Room to talk**: lectures with Q&A or a reception, discussion groups, learning circles,
   meditation sits with tea, shared meals.
3. **Mostly free.**
4. **No alcohol-centred events**: bars, pubs, breweries, happy hours, wine or beer events.
5. **No dance except tango** (tango, milonga, practica fine; salsa, bachata, swing, kizomba, zouk,
   ballroom, ecstatic dance out).
6. **No comedy shows.**

Not wanted: one-off shows, concerts, big public events.

Applied by: `build_weekend.py` (drops banned rows to the Filtered Out tab; nightlife list off),
`regulars.csv` (Regulars tab), and `check.py` (fails on any banned row).
