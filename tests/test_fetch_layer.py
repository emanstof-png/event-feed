"""The fetch layer's pause between requests to one host (readers/common.py). Not a SPEC requirement row,
so it lives outside tests/spec. No network and no real waiting: a fake clock records the sleeps."""
import time
import types

import pytest
import requests

from readers import common


class Ok:
    status_code, text, content, url = 200, "", b"", ""

    def raise_for_status(self):
        pass


@pytest.fixture
def clock(monkeypatch):
    slept = []
    monkeypatch.setattr(requests, "get", lambda url, **kw: Ok())
    monkeypatch.setattr(common, "PAUSE_SECONDS", 1.0)
    monkeypatch.setattr(common, "time", types.SimpleNamespace(sleep=slept.append, monotonic=lambda: 100.0))
    for host in ("a.example", "b.example"):
        common._ROBOTS[host] = None          # no robots.txt: only the pause is under test
    return slept


def test_second_request_to_one_host_waits_one_second(clock):
    common.get("https://a.example/1")
    assert clock == []
    common.get("https://a.example/2")
    assert clock == [1.0]


def test_another_host_is_not_held_up(clock):
    common.get("https://a.example/1")
    common.get("https://b.example/1")
    assert clock == []


def test_robots_txt_request_counts_toward_the_pause(clock):
    del common._ROBOTS["a.example"]          # the first page request on this host reads its robots.txt first
    common.get("https://a.example/1")
    assert clock == [1.0]
