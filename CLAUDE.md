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
- A requirement's test is `tests/spec/test_<ID>.py`, written from its Check in `SPEC.md`. A stage may read BUILT or higher only while every test in that file passes. Tests that fail today are named in `tests/spec/expected_failures.txt`. Never add a line there to hide a test that used to pass, and never edit a test to make it pass. Prove a new test goes red when the feature is broken.
- One task per branch. Open a pull request. Eric merges. Never commit to main yourself. The GitHub jobs commit their own result files there; code, rules and specs go through a pull request.
- Before saying a task is finished, run the check and the tests, and show the commands and their output.
- Before opening a pull request, have the `reviewer` agent review the change against `SPEC.md`. It can only read, so give it the output of `git diff origin/main`, the requirement IDs, and the check and test output.
- Development and tests never write production data. `SPEC.md` says what production is.
- Read a group's row in the Sheet before touching that group.
- Never invent an event. Say what was checked live and what came from an old log.
- A fault found in existing code becomes a GitHub Issue. Do not fix it inside an unrelated task.
- Eric is not a software engineer. Answer him in plain words, short bullets, answer first.
- The first sentence of every reply to Eric states the answer or main fact itself. Never open with a sentence that counts, grades or describes what follows without saying it. Bad: "Each limit has a standard fix, and one never reaches zero." Good: "Tests come from the spec. The reviewer stays partly on trust." If a sentence could be deleted without losing a fact, delete it.
- Operating rules: `RULES.md`. Older notes, background only: `docs/CLAUDE_HISTORY.md`.
