# Read first (loaded at session start)
@SPEC.md
@FEATURES.md

# Commands
- Install: `pip install requests beautifulsoup4 lxml icalendar recurring-ical-events feedparser anthropic tzdata pytest` (same as the check workflow)
- Check the repo: `python check.py` (must print OK)
- Run the tests: `python -m pytest tests/`
- Run one test file: `python -m pytest tests/test_name.py`

# Conventions
- `SPEC.md` says what the product must do. Build only what it says. If it is silent, ask Eric.
- `FEATURES.md` tracks each requirement's stage. Change only a stage word, and only with check output as evidence.
- One task per branch. Open a pull request. Eric merges. Never commit to main yourself. The GitHub jobs commit their own result files there; code, rules and specs go through a pull request.
- Before saying a task is finished, run the check and the tests, and show the commands and their output.
- Before opening a pull request, have the `reviewer` agent review the change against `SPEC.md`. It can only read, so give it the output of `git diff origin/main`, the requirement IDs, and the check and test output.
- Development and tests never write production data. `SPEC.md` says what production is.
- Read a group's row in the Sheet before touching that group.
- Never invent an event. Say what was checked live and what came from an old log.
- A fault found in existing code becomes a GitHub Issue. Do not fix it inside an unrelated task.
- Eric is not a software engineer. Answer him in plain words, short bullets, answer first.
- Operating rules: `RULES.md`. Older notes, background only: `docs/CLAUDE_HISTORY.md`.
