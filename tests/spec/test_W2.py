"""W2: Each group is read with the method on its row. The scan never chooses a method.
Check: a group with no method is reported as "no method" and not read.
Uses stand-in reader modules (sys.modules), so there is no network and no browser."""
import importlib
import sys
import types

import pytest

ALL_READERS = ["ical", "api", "rss", "html", "browser", "recurring"]


@pytest.fixture
def scan(monkeypatch):
    """fetch.py with every reader replaced by a recorder. Returns (fetch, calls, behave)."""
    monkeypatch.delenv("FEED_LIST", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    sys.modules.pop("fetch", None)
    fetch = importlib.import_module("fetch")
    calls, behave = [], {}

    def make(name):
        mod = types.ModuleType(f"readers.{name}")

        def read(src, days=21):
            calls.append(name)
            what = behave.get(name)
            if isinstance(what, Exception):
                raise what
            return what or []
        mod.read = read
        return mod

    for n in ALL_READERS:
        monkeypatch.setitem(sys.modules, f"readers.{n}", make(n))
    return fetch, calls, behave


def row(method, tmp_path, fetch):
    """Build a source row the way the scan loads it: from a sources csv."""
    p = tmp_path / "s.csv"
    p.write_text("row,name,url,category,paused,method,feed_url\n"
                 f"2,Test Group,https://example.org/events,Talks,,{method},https://example.org/feed\n", encoding="utf-8")
    return fetch.load_sources_csv(str(p))[0]


@pytest.mark.parametrize("method", ["none", ""])
def test_group_with_no_method_is_not_read(scan, tmp_path, method):
    fetch, calls, _ = scan
    evs, status, err = fetch.run_source(row(method, tmp_path, fetch))
    assert calls == [], f"a group with no method was read by {calls}"
    assert evs == []


@pytest.mark.parametrize("method", ["none", ""])
def test_group_with_no_method_is_reported_as_no_method(scan, tmp_path, method):
    fetch, _, _ = scan
    evs, status, err = fetch.run_source(row(method, tmp_path, fetch))
    assert "no method" in f"{status} {err}".lower(), f"reported as status={status!r} error={err!r}"


def test_row_with_method_rss_is_read_by_the_rss_reader(scan, tmp_path):
    fetch, calls, behave = scan
    ev = {"date": "2099-01-01", "time": "", "title": "Talk", "venue": "", "link": "", "source": "Test Group", "desc": ""}
    behave["rss"] = [ev, {**ev, "title": "Talk 2"}, {**ev, "title": "Talk 3"}]
    evs, status, err = fetch.run_source(row("rss", tmp_path, fetch))
    assert calls == ["rss"] and len(evs) == 3


@pytest.mark.parametrize("outcome", [[], RuntimeError("boom")], ids=["empty read", "failed read"])
def test_failed_or_empty_read_is_not_retried_with_another_method(scan, tmp_path, outcome):
    fetch, calls, behave = scan
    behave["rss"] = outcome
    fetch.run_source(row("rss", tmp_path, fetch))
    assert calls == ["rss"], f"after the rss read came back empty or failed, the scan also used {calls[1:]}"
