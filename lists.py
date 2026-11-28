"""Which source list a script works on. Same code, same readers, same rules for every list;
only the file and tab names differ. Pick with the FEED_LIST environment variable
(main by default; the GitHub workflows take it as the "list" input)."""
import os

LISTS = {
    "main":  dict(csv="sources_methods.csv", sources="Sources", feed="Feed", feed_test="Feed_test",
                  run_log="Run_log", playbook="PLAYBOOK.md", prefix="", out=""),
    "elite": dict(csv="elite_methods.csv", sources="Elite Sources", feed="Elite Feed", feed_test="Elite Feed_test",
                  run_log="Elite Run_log", playbook="ELITE_PLAYBOOK.md", prefix="elite_", out="_elite"),
    # Nov 21: candidates from the nightlife source search (briefs/SCOUT_NIGHT.md); git only, no sheet tab yet
    "nightlife": dict(csv="nightlife_methods.csv", sources="Nightlife Sources", feed="Nightlife Feed",
                  feed_test="Nightlife Feed_test", run_log="Nightlife Run_log", playbook="NIGHTLIFE_PLAYBOOK.md",
                  prefix="nightlife_", out="_nightlife"),
    # Nov 28: census lists (briefs/CENSUS.md): every NEW org from the Jewish, meditation and think-tank censuses
    "jewish": dict(csv="jewish_methods.csv", sources="Jewish Sources", feed="Jewish Feed",
                  feed_test="Jewish Feed_test", run_log="Jewish Run_log", playbook="JEWISH_PLAYBOOK.md",
                  prefix="jewish_", out="_jewish"),
    "meditation": dict(csv="meditation_methods.csv", sources="Meditation Sources", feed="Meditation Feed",
                  feed_test="Meditation Feed_test", run_log="Meditation Run_log", playbook="MEDITATION_PLAYBOOK.md",
                  prefix="meditation_", out="_meditation"),
    "thinktanks": dict(csv="thinktanks_methods.csv", sources="Think Tank Sources", feed="Think Tank Feed",
                  feed_test="Think Tank Feed_test", run_log="Think Tank Run_log", playbook="THINKTANKS_PLAYBOOK.md",
                  prefix="thinktanks_", out="_thinktanks"),
}

def name():
    n = os.environ.get("FEED_LIST", "main").strip() or "main"
    if n not in LISTS:
        raise SystemExit(f"FEED_LIST={n!r}; choose one of {sorted(LISTS)}")
    return n

def current():
    return LISTS[name()]


def do_not_scrape(list_name=None):
    """Names on DO_NOT_SCRAPE.csv for this list (Nov 28): no public calendar, or blocked from GitHub.
    Every fetch, render, find and discover job skips them; searches treat them as already known."""
    import csv
    n = list_name or name()
    try:
        return {r["name"] for r in csv.DictReader(open("DO_NOT_SCRAPE.csv", newline="", encoding="utf-8")) if r["list"] == n}
    except FileNotFoundError:
        return set()

def allowed(rows):
    """Rows a job may touch: not on DO_NOT_SCRAPE.csv and not paused."""
    dns = do_not_scrape()
    return [r for r in rows if r["name"] not in dns and (r.get("paused") or "").strip().upper() != "TRUE"]
