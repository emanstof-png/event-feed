"""O7: Code writes the method and status to the row from that result. Nobody types a label.
Check: a row that differs from its saved result fails the check.  Tested with check.check_receipts and
onboard_apply.tag, inside pytest's tmp_path (the repo's onboard/ files are never touched)."""
import json

import check
import onboard_apply

RECEIPT = {"list": "main", "name": "Test Group", "verdict": "PROVEN", "method": "ical",
           "feed_url": "https://example.org/cal.ics", "event_page": "https://example.org/events",
           "checked": "2026-12-01 10:00", "upcoming": 3,
           "samples": [{"date": "2026-12-05", "title": "Talk"}, {"date": "2026-12-06", "title": "Walk"},
                       {"date": "2026-12-07", "title": "Sit"}]}
RPATH = "onboard/main/test-group.json"


def make_row(**kw):
    r = {"row": "2", "name": "Test Group", "url": RECEIPT["event_page"], "method": RECEIPT["method"],
         "feed_url": RECEIPT["feed_url"], "status": f"PROVEN: 3 upcoming 2026-12-01 via ical; receipt {RPATH}"}
    r.update(kw)
    return r


def run(tmp_path, monkeypatch, row, receipt=RECEIPT):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "onboard" / "main").mkdir(parents=True)
    (tmp_path / RPATH).write_text(json.dumps(receipt), encoding="utf-8")
    check.problems.clear()
    check.check_receipts([row], "main")
    out = list(check.problems)
    check.problems.clear()
    return out


def test_row_equal_to_its_receipt_passes(tmp_path, monkeypatch):
    assert run(tmp_path, monkeypatch, make_row()) == []


def test_row_with_a_different_method_fails(tmp_path, monkeypatch):
    probs = run(tmp_path, monkeypatch, make_row(method="rss"))
    assert any("differ from the receipt" in p for p in probs), probs


def test_row_with_a_different_feed_fails(tmp_path, monkeypatch):
    probs = run(tmp_path, monkeypatch, make_row(feed_url="https://example.org/other.ics"))
    assert any("differ from the receipt" in p for p in probs), probs


def test_row_with_a_different_event_page_fails(tmp_path, monkeypatch):
    probs = run(tmp_path, monkeypatch, make_row(url="https://example.org/elsewhere"))
    assert any("event page" in p for p in probs), probs


def test_proven_row_without_a_receipt_fails(tmp_path, monkeypatch):
    probs = run(tmp_path, monkeypatch, make_row(status="PROVEN: typed by hand"))
    assert any("needs 'receipt" in p for p in probs), probs


def test_proven_row_whose_receipt_says_empty_fails(tmp_path, monkeypatch):
    probs = run(tmp_path, monkeypatch, make_row(), dict(RECEIPT, verdict="EMPTY"))
    assert any("receipt says EMPTY" in p for p in probs), probs


def test_non_proven_row_whose_receipt_says_proven_fails(tmp_path, monkeypatch):
    row = make_row(method="none", feed_url="", status=f"EMPTY: typed by hand, nothing found; receipt {RPATH}")
    probs = run(tmp_path, monkeypatch, row)
    assert probs, "a row labelled EMPTY with method none, while its receipt says PROVEN via ical, passed the check"


def test_tag_writes_row_from_receipt_and_check_accepts_it(tmp_path, monkeypatch):
    new = onboard_apply.tag({"name": "Test Group", "notes": ""}, RECEIPT, None, "main")
    assert (new["method"], new["feed_url"]) == ("ical", RECEIPT["feed_url"])
    assert new["status"].startswith("PROVEN") and RPATH in new["status"]
    row = make_row(method=new["method"], feed_url=new["feed_url"], status=new["status"], url=new["url"])
    assert run(tmp_path, monkeypatch, row) == []
