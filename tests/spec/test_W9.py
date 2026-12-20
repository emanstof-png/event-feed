"""W9: Rows matching the preferences below are removed and listed on the Filtered Out tab.
Check: a test "happy hour" and a test children's class are both removed.
build_weekend.py runs its whole script when imported, so it is run as a script in a tmp folder with
copies of prefs.py and preferences.json and tiny input csv files. The Filtered Out tab is tested as the csv
that feeds it (weekend_filtered_out.csv). The Sheet itself is not touched."""
import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = "Test Group"
ROWS = {
    "happy_hour": "Happy Hour at the Rooftop",
    "children": "Children's Art Class",
    "brewery": "Brewery Tour and Tasting",
    "comedy": "Comedy Night",
    "dance": "Salsa Dance Social",
    "grief": "Grief Support Group",
    "business": "Annual Business Meeting for Members",
    "chore": "Member Chore Day: Set Up Chairs",
    "tango": "Tango Practica",
    "discussion": "Book Discussion Circle",
}


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    d = tmp_path_factory.mktemp("w9")
    for f in ("build_weekend.py", "prefs.py", "preferences.json"):
        shutil.copy(ROOT / f, d / f)
    meta = "name,category,url\n" + f"{SRC},Test,https://example.org\n"
    (d / "sources_methods.csv").write_text(meta, encoding="utf-8")
    (d / "elite_methods.csv").write_text("name,category,url\n", encoding="utf-8")
    with open(d / "feed_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Time", "Title", "Venue", "Source", "Link"])
        for t in ROWS.values():
            w.writerow(["2026-12-20", "19:00", t, "Test Hall", SRC, "https://example.org/e"])
    env = {k: v for k, v in os.environ.items() if k != "NOT_BEFORE"}
    p = subprocess.run([sys.executable, "build_weekend.py", "2026-12-01", "2026-12-31"], cwd=d, env=env,
                       capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    kept = [r["Title"] for r in csv.DictReader(open(d / "weekend_feed.csv", encoding="utf-8"))]
    gone = {r["Title"]: r for r in csv.DictReader(open(d / "weekend_filtered_out.csv", encoding="utf-8"))}
    return kept, gone


def assert_removed(run, key):
    kept, gone = run
    title = ROWS[key]
    assert title not in kept, f"{title!r} reached the feed"
    assert title in gone, f"{title!r} is not listed in the filtered-out csv"
    assert gone[title]["Reason"], "no reason recorded"


def test_happy_hour_is_removed(run):
    assert_removed(run, "happy_hour")


def test_childrens_class_is_removed(run):
    assert_removed(run, "children")


def test_brewery_event_is_removed(run):
    assert_removed(run, "brewery")


def test_comedy_show_is_removed(run):
    assert_removed(run, "comedy")


def test_non_tango_dance_is_removed(run):
    assert_removed(run, "dance")


def test_grief_support_group_is_removed(run):
    assert_removed(run, "grief")


def test_groups_own_business_meeting_is_removed(run):
    assert_removed(run, "business")


def test_member_chore_is_removed(run):
    assert_removed(run, "chore")


def test_tango_and_discussion_rows_are_kept(run):
    kept, gone = run
    for key in ("tango", "discussion"):
        assert ROWS[key] in kept and ROWS[key] not in gone
