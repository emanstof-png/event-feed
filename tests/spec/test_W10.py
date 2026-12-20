"""W10: The same event appears once. Check: two copies of one event give one row.
Covers readers/common.py dedupe (used by fetch.py) and build_weekend.py (run as a script in a tmp_path copy)."""
import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

from readers.common import dedupe

ROOT = Path(__file__).resolve().parents[2]


def test_dedupe_two_copies_give_one_row():
    e = {"date": "2026-12-20", "time": "19:00", "title": "Tango Night", "source": "S", "venue": "", "link": "", "desc": ""}
    out = dedupe([dict(e), dict(e)])
    assert len(out) == 1


def test_build_weekend_two_copies_give_one_row(tmp_path):
    for name in ("build_weekend.py", "prefs.py", "preferences.json", "sources_methods.csv", "elite_methods.csv"):
        shutil.copy(ROOT / name, tmp_path / name)
    row = {"Date": "2026-12-20", "Time": "19:00", "Title": "Philosophy Discussion Circle", "Venue": "Library",
           "Source": "Test Group", "Link": "https://example.org/e"}
    with open(tmp_path / "feed_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        w.writeheader()
        w.writerows([row, dict(row)])
    subprocess.run([sys.executable, "build_weekend.py", "2026-12-19", "2026-12-31"], cwd=tmp_path, check=True,
                   capture_output=True, timeout=60,
                   env={k: v for k, v in os.environ.items() if k != "NOT_BEFORE"})
    out = list(csv.DictReader(open(tmp_path / "weekend_feed.csv", encoding="utf-8")))
    assert [r["Title"] for r in out] == ["Philosophy Discussion Circle"]
