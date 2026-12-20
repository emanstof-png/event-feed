"""W12: Output columns: Pick (tick box), Date, Time, Title, Venue, Source, Link, Category, Description. Sorted by date, then time.
Check: the loaded tab matches this header and order. (The Sheet is not touched: header constant plus the rows the code writes.)"""
import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

import fetch

ROOT = Path(__file__).resolve().parents[2]
HEADER = ["Pick", "Date", "Time", "Title", "Venue", "Source", "Link", "Category", "Description"]


def test_fetch_header_constant():
    assert fetch.FEED_HEADER == HEADER


def test_fetch_main_writes_header_and_sorted_rows(tmp_path, monkeypatch):
    def ev(d, t, title):
        return {"date": d, "time": t, "title": title, "venue": "V", "link": "https://example.org", "source": "Test Group", "desc": "d"}
    events = [ev("2026-12-21", "09:00", "C"), ev("2026-12-20", "19:00", "B"), ev("2026-12-20", "08:00", "A"), ev("2026-12-20", "", "D")]
    (tmp_path / "src.csv").write_text("name,url,category,paused,method,feed_url\nTest Group,https://example.org,Cat,,ical,\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(fetch, "run_with_timeout", lambda src: (events, "LIVE", "", 0.0))
    import readers.haiku
    monkeypatch.setattr(readers.haiku, "summarize", lambda evs: None)
    monkeypatch.setattr(sys, "argv", ["fetch.py", "--csv", "--sources-csv", "src.csv", "--out", "_t"])
    assert fetch.main() == 0
    rows = list(csv.reader(open(tmp_path / "feed_test_t.csv", encoding="utf-8")))
    assert rows[0] == HEADER
    assert [r[3] for r in rows[1:]] == ["A", "B", "D", "C"]   # date, then time; a blank time goes last on its day


def test_build_weekend_writes_header_and_sorted_rows(tmp_path):
    for name in ("build_weekend.py", "prefs.py", "preferences.json", "sources_methods.csv", "elite_methods.csv"):
        shutil.copy(ROOT / name, tmp_path / name)
    base = {"Venue": "Library", "Source": "Test Group", "Link": "https://example.org/e"}
    rows = [dict(base, Date="2026-12-21", Time="09:00", Title="Book Club C"),
            dict(base, Date="2026-12-20", Time="19:00", Title="Book Club B"),
            dict(base, Date="2026-12-20", Time="08:00", Title="Book Club A")]
    with open(tmp_path / "feed_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Date", "Time", "Title", "Venue", "Source", "Link"])
        w.writeheader()
        w.writerows(rows)
    subprocess.run([sys.executable, "build_weekend.py", "2026-12-19", "2026-12-31"], cwd=tmp_path, check=True,
                   capture_output=True, timeout=60,
                   env={k: v for k, v in os.environ.items() if k != "NOT_BEFORE"})
    out = list(csv.reader(open(tmp_path / "weekend_feed.csv", encoding="utf-8")))
    assert out[0] == HEADER
    assert [r[3] for r in out[1:]] == ["Book Club A", "Book Club B", "Book Club C"]
