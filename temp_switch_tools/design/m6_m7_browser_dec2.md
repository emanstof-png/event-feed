# Methods 6 and 7: browser and refused pages (design, Dec 2)

Approved by Eric Dec 2 ("Build them into the test doc for demo"). Build only what is written here.

## Rules that do not bend

- The browser says what it is. Its user agent is `common.UA`, the same line the plain requests send.
  No stealth plugin, no changed fingerprint, no faked headers, no cookies carried in.
- robots.txt keep-out is final: a page that `common.allowed()` refuses is never opened, plainly or in the browser.
- A refusal is never forced. No retries on a refusal, no waiting for a challenge page to clear, no captcha.
- One upcoming date is enough for POSITIVE (same bar as method 4). No maximum.
- Nothing is written anywhere except the results line `finish()` already writes.

## Sandbox check (done Dec 2 by the lead)

The Composio sandbox can run a browser. Setup takes about 1 to 2 minutes after a reset:

    pip install -q playwright
    python3 -m playwright install --only-shell chromium
    sudo -n python3 -m playwright install-deps chromium

example.com rendered in 1.7 s with the honest user agent. Memory is small (976 MB): one page at a time.

## Files to add in temp_switch_tools/

### setup_browser.sh
The three commands above. Safe to run twice. Prints `browser ready` when a test launch works.

### browser.py (shared by methods 6 and 7)
`render(url)` returns `(status, text, note)`:
- `allowed(url)` false: return `(None, "", "keep out (robots.txt)")` without opening anything.
- Launch headless Chromium, one context with `user_agent=common.UA`, one page.
- Block images, media and fonts (speed). Block any frame or page load whose address `allowed()` refuses.
- `goto(url, wait_until="domcontentloaded", timeout=20000)`. Status = the main response status.
- Wait until the text stops growing: read the text length each second; stop when it is the same 3 times
  in a row, or 30 seconds after load, whichever comes first. Whole call capped near 45 seconds.
- Text = the visible text of the page plus the visible text of every frame in it, one block per frame.
- Any error (timeout, crash, browser missing): return `(None, "", "<short reason>")`. Never raise.
- `refused(status, text)`: true for status 401, 403, 429, 503, or a short page whose text says
  "Just a moment", "Checking your browser", "Access denied", "Attention Required", "verify you are human".

### method6_browser.py ID PAGE  (method name in the results line: `browser`)
For pages that load but show nothing because a script or a frame fills them in.
1. `read_page(PAGE)`. Cannot be read (keep out, no answer, any HTTP error): FALSE with that reason. Stop.
2. Signals, written into the detail (they explain the result, they do not decide it): known widget names in the
   code (mindbody, healcode, wix, bookmanager, galaxydigital, keepandshare, wellnessliving, calendly, sawyer,
   marianatek, timely, squarespace, tockify, elfsight), count of frames, and how many characters of visible text.
3. Cheap try: each frame address in the code (skip video, map, ad, social and captcha hosts; at most 5):
   plain `read_page`, then `upcoming_dates(visible_text(...))` from method 4. Any date:
   POSITIVE `frame <address>: N upcoming`. Stop.
4. Render: `browser.render(final address)`. Refused in the browser: FALSE `refused in browser`.
   Otherwise `upcoming_dates(text)`: one or more is POSITIVE `rendered: N upcoming`; none is
   FALSE `rendered, no dates` (plus the render note if there was one).

### method7_refused.py ID PAGE  (method name in the results line: `refused`)
Replaces the Sheet's "stealth" tag with an honest version: one try with the same honest browser.
1. Keep out by robots.txt: FALSE `keep out (robots.txt)`. Stop.
2. One plain request. Status 200 and not a refusal page: FALSE `not refused` (this method has nothing to do).
   404 or 410: FALSE `gone`. No answer: FALSE `no answer`.
3. Refused (see `refused()`): one `browser.render(PAGE)`.
   - Still refused, or a challenge page: FALSE `refused` (goes to Eric's Sunday Chrome list).
   - Loaded: `upcoming_dates(text)`; one or more is POSITIVE `honest browser: N upcoming`;
     none is FALSE `loaded in browser, no dates`.

## Test loop change
Methods 6 and 7 need more time than the plain tools: the loop gives them `timeout 90` (the others keep 60).
Order: 1, 2, 3, 4, 5, 6, 7.

## First test pages (from the Dec 1 run of 80)
Browser: A09, B05, B06, B08, C14, C18, C20, D14. Refused: A05, B11, C13, C16, C19.

    A05 | https://www.shalomdc.org/all-events/category/fed-events/
    A09 | https://www.heartwidth.com/calendar
    B05 | https://asiafoundation.org/events
    B06 | https://www.choicesihar.org/calendar
    B08 | https://www.chabadgeorgetown.com/woodburn
    B11 | https://shalomdc.org/organizer/washington-hebrew-congregation
    C13 | https://chabadcc.org
    C14 | https://dupontcirclebid.org/events/calendar
    C16 | https://jgsgw.org
    C18 | https://members.us.artofliving.org/us-en/centers/meetups/a054600000C7j5HAAR?timeZone=EST&viewMode=cards&embed=true
    C19 | https://www.exploretock.com/dc-urban-oasis/event/619754
    C20 | https://jcrafts.org/special-events
    D14 | https://mpcf.org/
