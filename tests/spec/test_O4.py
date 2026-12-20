"""O4: Each group sits in exactly one list.
Check: a group in two lists fails the check. Runs check.check_sorting on small csv files in a temp folder,
then on the repo's real lists."""
import csv
from pathlib import Path

import pytest

import check


def write(name, rows):
    with open(name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["row", "name", "category"])
        for i, (n, c) in enumerate(rows, start=2):
            w.writerow([i, n, c])


@pytest.fixture
def two_lists(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(check, "LISTS", {"main": {"csv": "main.csv"}, "elite": {"csv": "elite.csv"}})
    monkeypatch.setattr(check, "problems", [])
    return check.problems


def test_group_in_two_lists_fails(two_lists):
    write("main.csv", [("Book Club", "Books"), ("Chess Group", "Games")])
    write("elite.csv", [("  book club ", "Clubs")])      # same group, other case and spaces
    check.check_sorting()
    assert any("SORTING" in p and "Book Club" in p.title() and "main" in p and "elite" in p for p in two_lists)


def test_each_group_in_one_list_passes(two_lists):
    write("main.csv", [("Book Club", "Books"), ("Chess Group", "Games")])
    write("elite.csv", [("Embassy Salon", "Embassies")])
    check.check_sorting()
    assert two_lists == []


def test_real_lists_have_no_group_in_two_lists(monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parents[2])
    monkeypatch.setattr(check, "problems", [])
    check.check_sorting()
    assert [p for p in check.problems if "is in both" in p] == []
