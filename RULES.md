# RULES: how this project is run

Ten rules. Each one exists because its absence cost us a session. `check.py` enforces the ones a
script can; CI runs it on every push. The rest are on whoever is working.

1. **The sheet is the truth; the repo mirrors it.** Sources tab columns B, I, J, K, L, M, N are
   the record. `sources_methods.csv` is a snapshot of them and `PLAYBOOK.md` is generated from
   the snapshot by `python sync_playbook.py`. Never edit PLAYBOOK.md by hand. *(checked)*

2. **A method change touches every mirror in the same commit.** Changing I (Method) means J
   (Feed), K (Status), N (How to read), the CSV snapshot and PLAYBOOK all change with it. Tonight
   N was left stale on 34 rows; that is the bug this rule prevents. *(checked: N must name the
   reader module and say whether it reads B or J)*

3. **Browser rows render J when J is a URL, else B.** The widget or embed URL lives in J; the
   org's page lives in B. `fetch.py` does this; N must say which. *(checked)*

4. **Record the cheapest method that worked, not the strongest one.** html before stealth, feed
   before html. `fetch.py` falls back to the browser on its own when the cheap one fails.
   (SPEC.md W2 now says the scan never chooses a method. That fallback is a known fault, and SPEC.md wins.)

5. **UNTESTED is not EMPTY.** A feed the scouts could not reach (calendar.google.com,
   robots-disallowed routes, 5xx) is UNTESTED until GitHub Actions has tried it. EMPTY requires
   a note saying what was checked. *(checked: status vocabulary and EMPTY notes)*

6. **Proof is 1 upcoming, dated, titled event that matches the event page, with samples** (Nov 29; was 3). Counts without samples are not proof; dates
   without years are not proof. Scouts run on the prompts in `briefs/` and report in their fixed
   block format; a brief that only exists in a chat is lost when the chat is compacted.

7. **Say how long before starting; check back, never block.** Any job over a minute gets an
   expected duration up front and a scheduled check, not a silent wait. 20 subagents at once,
   no more.

8. **Do what was asked, to the number asked.** "Top 20" is 20. "This org's calendar" is not a
   search for other orgs.

9. **Secrets live only in GitHub Actions secrets.** Never in the repo, the sheet, or a doc.
   *(checked: a grep for key-shaped strings)*

10. **Every session ends with a handoff in the pull request description, or in the reply to Eric when there is no pull request** (numbers, built / not built,
    confidence, next steps in order) and a green `python check.py`. Stages go in `FEATURES.md`. Then it is safe to compact.
    The same two steps come before announcing any output to Eric, plus reading 5 random rows.

Added Oct 18, 2:55am, after Eric found 166 empty links in the first feed:

11. **Every feed row is clickable.** Link is the event's own URL, else the first link in its
    description, else the organization's calendar page. Never blank. *(checked on the last
    committed feed)*
12. **No live fetching from chat, except one job.** Agents and scouts never WebFetch, search or browse an
    organization's site; each new domain is a permission prompt for Eric. GitHub jobs fetch and
    commit the text; agents read those files. *(checked: no brief may tell a scout to WebFetch)*
    The one exception (Eric, Nov 30): finding a group's calendar pages. An Opus lead gives one group to each
    Haiku reader, who opens the site's sitemap and menu with WebFetch and follows links it opened, never an
    address it made up. No code reads pages for this, and GitHub is not involved. A refusal ends that group.

Added Nov 29, after 125 think tanks were tagged "browser" from a guess:

13. **A tag comes only from a receipt.** A group's method is written by `onboard_apply.py` from its
    `onboard.py` receipt, after the method returned events. No agent types a method into the CSV or the
    Sheet. *(checked: a PROVEN row must match its receipt)*
14. **Blocked is not empty.** BLOCKED means the site refused us; EMPTY means the page loads with no
    upcoming events. Never mark either after one failed fetch.

## Commands

    python check.py                       # before every commit
    python sync_playbook.py               # after any change to sources_methods.csv
    python sync_playbook.py --from-sheet  # with the Google key: refresh the snapshot from the live sheet first
    python check.py --sheet               # with the Google key: snapshot vs live sheet drift
