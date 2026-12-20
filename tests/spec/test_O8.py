"""O8: Status uses one fixed set of words.
Check: a row with any other word fails the check.  Tested against check.check_rows (pure, no files read)."""
import check


def row(method="ical", status="PROVEN: 3 upcoming 2026-12-01 via ical; receipt onboard/main/x.json"):
    feed = "https://example.org/cal.ics" if method == "ical" else ""
    how = "readers/ical.py parses the .ics in J." if method == "ical" else "skipped by fetch.py; see K for why."
    return {"row": "2", "name": "Test Group", "url": "https://example.org/events", "category": "Test",
            "paused": "", "method": method, "feed_url": feed, "status": status, "verified": "3", "notes": "", "how": how}


def problems_for(r):
    check.problems.clear()
    check.check_rows([r])
    out = list(check.problems)
    check.problems.clear()
    return out


def test_known_status_word_passes():
    assert problems_for(row()) == []


def test_unknown_status_word_fails():
    probs = problems_for(row(status="WORKS GREAT: looked fine"))
    assert any("status must start with" in p for p in probs), probs


def test_lowercase_status_word_fails():
    probs = problems_for(row(status="proven: 3 upcoming"))
    assert any("status must start with" in p for p in probs), probs


def test_blank_status_fails():
    probs = problems_for(row(status=""))
    assert any("status must start with" in p for p in probs), probs


def test_word_that_only_starts_like_a_status_word_fails():
    probs = problems_for(row(status="PROVENANCE UNKNOWN"))
    assert any("status" in p for p in probs), probs


def test_unknown_status_word_fails_for_a_row_with_no_method():
    probs = problems_for(row(method="none", status="WORKS GREAT: looked fine"))
    assert any("status" in p for p in probs), probs
