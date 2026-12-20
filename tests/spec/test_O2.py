"""O2: A new group is compared by name and web domain with every list and the do-not-scrape list. A match is dropped.
Check: adding a known group is rejected. Runs add_groups.main on copies of the csv files in a temp folder."""
import csv
import json
import shutil
from pathlib import Path

import pytest

import add_groups
import lists

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def work(tmp_path, monkeypatch):
    for cfg in lists.LISTS.values():
        shutil.copy(ROOT / cfg["csv"], tmp_path / cfg["csv"])
    shutil.copy(ROOT / "DO_NOT_SCRAPE.csv", tmp_path / "DO_NOT_SCRAPE.csv")
    (tmp_path / "onboard" / "sites").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def counts():
    return {k: len(list(csv.DictReader(open(c["csv"], newline="", encoding="utf-8")))) for k, c in lists.LISTS.items()}


def receipt(name, url):
    rec = {"name": name, "url": url, "verdict": "FOUND", "source": "test",
           "sort": {"final": {"list": "main", "category": "Test", "by": "test", "quote": "q"}}}
    p = Path("onboard/sites") / (name.replace(" ", "_") + ".json")
    p.write_text(json.dumps(rec), encoding="utf-8")


def first_row(key):
    return next(csv.DictReader(open(lists.LISTS[key]["csv"], newline="", encoding="utf-8")))


def test_known_name_is_dropped_in_every_list(work):
    before = counts()
    for key in lists.LISTS:
        known = first_row(key)["name"]
        receipt(known.upper(), "https://brand-new-domain-for-test.example/")
        add_groups.main({known.upper()})
    assert counts() == before


def test_known_web_domain_is_dropped_in_every_list(work):
    before = counts()
    for i, key in enumerate(lists.LISTS):
        dom = add_groups.dom(first_row(key)["url"])
        receipt(f"Totally New Name {i}", f"https://{dom}/")
        add_groups.main({f"Totally New Name {i}"})
    assert counts() == before


def test_do_not_scrape_name_is_dropped(work):
    with open("DO_NOT_SCRAPE.csv", "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["main", "Zzz Blocked Test Group", "test", "test", "2026-01-01", ""])
    before = counts()
    receipt("Zzz Blocked Test Group", "https://zzz-blocked-test.example/")
    add_groups.main({"Zzz Blocked Test Group"})
    assert counts() == before


def test_new_group_is_added(work):
    before = counts()
    receipt("Zzz Brand New Test Group", "https://zzz-brand-new-test.example/")
    add_groups.main({"Zzz Brand New Test Group"})
    assert counts()["main"] == before["main"] + 1
