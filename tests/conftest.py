"""Requirement tests live in tests/spec/test_<ID>.py, one file per requirement in SPEC.md.

tests/spec/expected_failures.txt names the tests that fail on today's code.
Only those tests may fail, and only by a failed assert. Every other test must pass.
A named test that starts passing turns the run red until its line is removed.
tests/test_features.py ties that list to the stage words in FEATURES.md.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
EXPECTED = ROOT / "tests" / "spec" / "expected_failures.txt"


def expected_failures():
    lines = EXPECTED.read_text(encoding="utf-8").splitlines() if EXPECTED.exists() else []
    return {ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")}


def pytest_collection_modifyitems(config, items):
    known = expected_failures()
    for item in items:
        p = Path(str(item.fspath))
        name = getattr(item, "originalname", None) or item.name
        if p.parent.name == "spec" and f"{p.name}::{name}" in known:
            item.add_marker(pytest.mark.xfail(reason="listed in tests/spec/expected_failures.txt",
                                              strict=True, raises=AssertionError))


@pytest.fixture(autouse=True)
def no_waiting_between_requests(monkeypatch):
    """The fetch layer waits between requests to one host (and before a retry). Tests never wait."""
    from readers import common
    monkeypatch.setattr(common, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(common, "RETRY_BACKOFF", 0)
    for table in (common._ROBOTS, common._next_slot):
        table.clear()   # each test starts with no cached robots.txt and no pause history
