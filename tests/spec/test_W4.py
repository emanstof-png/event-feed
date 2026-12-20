"""W4: A refused group is recorded as refused and is not tried by another route in that run.
Check: a test site answering 403 gets one request.

This covers the fetch layer only: readers/common.py get() and request(), and onboard.fetch() with the
onboarding verdict built from it. It does not cover the scan as a whole (fetch.py still falls back to the
browser after an error; the coverage table that records "refused" is W13).
No network: requests.get and requests.post are replaced by a recorder that counts requests per URL."""
import sys
import time
import types

import pytest
import requests

from readers import common

PAGE = "https://refuses.example/events"
ROBOTS = "https://refuses.example/robots.txt"


class Resp:
    def __init__(self, status, url, text=""):
        self.status_code, self.url, self.text, self.content = status, url, text, text.encode()

    def raise_for_status(self):
        if self.status_code >= 400:
            err = requests.HTTPError(f"{self.status_code} for {self.url}")
            err.response = self
            raise err


class Net:
    """Stand-in for the network. answer(url, *outcomes) sets what the site says, one outcome per request
    (the last one repeats). An outcome is a status number, or an exception to raise."""
    def __init__(self):
        self.log, self.answers, self.used = [], {}, {}

    def answer(self, url, *outcomes):
        self.answers[url] = list(outcomes)

    def asked(self, url):
        return [entry for entry in self.log if entry[1] == url]

    def send(self, method):
        def go(url, **kw):
            self.log.append((method, url, dict(kw.get("headers") or {})))
            outcomes = self.answers.get(url) or [404 if url.endswith("/robots.txt") else 200]
            n = self.used[url] = self.used.get(url, 0) + 1
            what = outcomes[min(n, len(outcomes)) - 1]
            if isinstance(what, BaseException):
                raise what
            if isinstance(what, str):               # a robots.txt body
                return Resp(200, url, what)
            return Resp(what, url, "<html><body>page</body></html>")
        return go


@pytest.fixture
def net(monkeypatch):
    n = Net()
    monkeypatch.setattr(requests, "get", n.send("GET"))
    monkeypatch.setattr(requests, "post", n.send("POST"))
    # A stand-in for curl_cffi counts too: any request sent by that route is a request to the site.
    pkg, sub = types.ModuleType("curl_cffi"), types.ModuleType("curl_cffi.requests")
    sub.get, sub.post = n.send("curl_cffi GET"), n.send("curl_cffi POST")
    pkg.requests = sub
    monkeypatch.setitem(sys.modules, "curl_cffi", pkg)
    monkeypatch.setitem(sys.modules, "curl_cffi.requests", sub)
    return n


def read(how):
    """The ways code in this repo reaches a page: get(), and request() for a GET and for a POST."""
    if how == "get":
        return common.get(PAGE, timeout=25)
    if how == "request GET":
        return common.request(PAGE, "GET")
    return common.request(PAGE, "POST", data="a=1")


HOWS = ["get", "request GET", "request POST"]


@pytest.mark.parametrize("how", HOWS)
@pytest.mark.parametrize("status", [401, 403, 429])
def test_refusing_answer_gets_one_request_and_shows_as_refused(net, status, how):
    net.answer(PAGE, status)
    with pytest.raises(requests.HTTPError) as caught:
        read(how)
    assert len(net.asked(PAGE)) == 1, f"a {status} answer was asked {len(net.asked(PAGE))} times"
    assert caught.value.response.status_code == status
    assert common.is_refused(caught.value)


def test_refusal_is_not_retried_after_a_wait(net, monkeypatch):
    """A 429 is not slept on and asked again. (A 503 is: see below.)"""
    slept = []
    monkeypatch.setattr(common, "RETRY_BACKOFF", 5)
    monkeypatch.setattr(common, "time", types.SimpleNamespace(sleep=slept.append, monotonic=time.monotonic))
    net.answer(PAGE, 429)
    with pytest.raises(requests.HTTPError):
        common.get(PAGE)
    assert slept == [] and len(net.asked(PAGE)) == 1


def test_robots_txt_keep_out_means_no_request_to_the_page(net):
    net.answer(ROBOTS, "User-agent: *\nDisallow: /events\n")
    with pytest.raises(common.Refused) as caught:
        common.get(PAGE)
    assert net.asked(PAGE) == [], "the disallowed page was requested"
    assert caught.value.status is None and "robots.txt" in caught.value.reason
    assert common.is_refused(caught.value)


@pytest.mark.parametrize("how", ["request GET", "request POST"])
def test_robots_txt_keep_out_covers_request_too(net, how):
    net.answer(ROBOTS, "User-agent: *\nDisallow: /\n")
    with pytest.raises(common.Refused):
        read(how)
    assert net.asked(PAGE) == []


def test_robots_txt_that_names_us_applies(net):
    net.answer(ROBOTS, "User-agent: event-feed\nDisallow: /\n\nUser-agent: *\nAllow: /\n")
    with pytest.raises(common.Refused):
        common.get(PAGE)
    assert net.asked(PAGE) == []


def test_robots_txt_is_read_once_per_host(net):
    net.answer(ROBOTS, "User-agent: *\nDisallow: /private\n")
    common.get(PAGE)
    common.get("https://refuses.example/other")
    assert len(net.asked(ROBOTS)) == 1


@pytest.mark.parametrize("robots", [404, 503, requests.ConnectionError("down"), "User-agent: *\nDisallow: /private\n"],
                         ids=["missing", "5xx", "unreadable", "allows this page"])
def test_page_is_requested_when_robots_txt_does_not_forbid_it(net, robots):
    net.answer(ROBOTS, robots)
    assert common.get(PAGE).status_code == 200
    assert len(net.asked(PAGE)) == 1


def test_503_answered_twice_gets_two_requests_and_fails_as_an_error(net):
    net.answer(PAGE, 503)
    with pytest.raises(requests.HTTPError) as caught:
        common.get(PAGE)
    assert len(net.asked(PAGE)) == 2, f"a 503 was asked {len(net.asked(PAGE))} times"
    assert caught.value.response.status_code == 503
    assert not common.is_refused(caught.value) and not isinstance(caught.value, common.Refused)


def test_timeout_twice_gets_two_requests_and_fails_as_an_error(net):
    net.answer(PAGE, requests.Timeout("slow"))
    with pytest.raises(requests.Timeout) as caught:
        common.get(PAGE)
    assert len(net.asked(PAGE)) == 2
    assert not common.is_refused(caught.value)


def test_503_then_200_is_one_retry_and_a_page(net):
    net.answer(PAGE, 503, 200)
    assert common.get(PAGE).status_code == 200
    assert len(net.asked(PAGE)) == 2


def test_200_gets_one_request(net):
    assert common.get(PAGE).status_code == 200
    assert len(net.asked(PAGE)) == 1


def test_every_request_names_us_including_robots_txt(net):
    common.get(PAGE, headers={"User-Agent": "Mozilla/5.0 (made up)"})
    assert net.asked(ROBOTS) and net.asked(PAGE)
    for _, url, headers in net.log:
        assert headers.get("User-Agent") == common.USER_AGENT, f"{url} was sent as {headers.get('User-Agent')!r}"


# ---- onboard.fetch(): the same answers as the onboarding code sees them ----

import onboard


def stub_get(monkeypatch, what):
    """onboard.get raises (or returns) what a site's answer produces."""
    def get(url, **kw):
        if isinstance(what, BaseException):
            raise what
        return what
    monkeypatch.setattr(onboard, "get", get)


def http_error(status, body="<html><body>Service Unavailable</body></html>"):
    err = requests.HTTPError(f"{status} error")
    err.response = Resp(status, PAGE, body)
    return err


@pytest.mark.parametrize("status", [401, 403, 429])
def test_fetch_marks_a_refusing_answer_as_refused(monkeypatch, status):
    stub_get(monkeypatch, http_error(status))
    rec = onboard.fetch(PAGE)
    assert rec["outcome"] == "refused" and rec["blocked"] is True and rec["status"] == status


def test_fetch_marks_a_robots_keep_out_as_refused(monkeypatch):
    stub_get(monkeypatch, common.Refused(PAGE))
    rec = onboard.fetch(PAGE)
    assert rec["outcome"] == "refused" and rec["blocked"] is True and rec["status"] is None


@pytest.mark.parametrize("what", [http_error(503), http_error(500), http_error(406), requests.Timeout("slow"),
                                  requests.ConnectionError("down")],
                         ids=["503", "500", "406", "timeout", "connection error"])
def test_fetch_marks_an_outage_as_error_not_refused(monkeypatch, what):
    stub_get(monkeypatch, what)
    rec = onboard.fetch(PAGE)
    assert rec["outcome"] == "error" and rec["blocked"] is False


def test_fetch_marks_a_good_page_ok(monkeypatch):
    stub_get(monkeypatch, Resp(200, PAGE, "<html><body>" + "Events happen here every week. " * 120 + "</body></html>"))
    rec = onboard.fetch(PAGE)
    assert rec["outcome"] == "ok" and rec["blocked"] is False and rec["status"] == 200


# ---- the onboarding verdict built from those answers ----

class StubBrowser:
    """A browser that loads nothing: what the onboarding code sees when the browser also gets an outage or a refusal."""
    def __init__(self, status, outcome):
        self.status, self.outcome = status, outcome

    def render(self, url):
        return {"url": url, "final": url, "status": self.status, "blocked": self.outcome == "refused", "html": "", "frames": [],
                "calls": [], "error": "", "outcome": self.outcome}


def onboard_group(monkeypatch, fetch_answer, browser, pinned=False):
    monkeypatch.setattr(onboard, "fetch", lambda url: {"url": url, "final": url, "html": "", "error": "", **fetch_answer})
    row = {"row": 2, "name": "Test Group", "url": "https://refuses.example/", "category": "", "method": "none", "feed_url": "",
           "status": ""}
    if pinned:
        row["event_page"] = PAGE
    return onboard.onboard_one("main", row, browser, lambda *a: None)


@pytest.mark.parametrize("pinned", [False, True], ids=["site walk", "pinned page"])
def test_a_site_that_answers_503_everywhere_is_an_error_not_blocked(monkeypatch, pinned):
    rec = onboard_group(monkeypatch, {"status": 503, "blocked": False, "outcome": "error", "error": "HTTPError: 503"},
                        StubBrowser(503, "error"), pinned)
    assert rec["verdict"] == "NEEDS_ERIC" and rec["why"].startswith("error:")
    assert rec["pages_checked"] and all(p["outcome"] == "error" and p["blocked"] is False for p in rec["pages_checked"])


@pytest.mark.parametrize("pinned", [False, True], ids=["site walk", "pinned page"])
def test_a_site_that_answers_403_everywhere_stays_blocked(monkeypatch, pinned):
    rec = onboard_group(monkeypatch, {"status": 403, "blocked": True, "outcome": "refused", "error": "HTTPError: 403"},
                        StubBrowser(403, "refused"), pinned)
    assert rec["verdict"] == "BLOCKED"
    assert rec["pages_checked"] and all(p["outcome"] == "refused" and p["blocked"] is True for p in rec["pages_checked"])


# ---- a refusal ends the page for the run: the browser is not a second route ----

class RecordingBrowser(StubBrowser):
    """A browser that remembers every page it was asked to open."""
    def __init__(self, status, outcome):
        super().__init__(status, outcome)
        self.opened = []

    def render(self, url):
        self.opened.append(url)
        return super().render(url)


@pytest.mark.parametrize("pinned", [False, True], ids=["site walk", "pinned page"])
def test_a_page_that_refused_is_not_opened_in_the_browser(monkeypatch, pinned):
    browser = RecordingBrowser(403, "refused")
    onboard_group(monkeypatch, {"status": 403, "blocked": True, "outcome": "refused", "error": "HTTPError: 403"}, browser, pinned)
    assert browser.opened == [], f"a site that refused us was opened in the browser: {browser.opened}"


def test_browser_does_not_open_a_page_robots_txt_keeps_out(monkeypatch):
    monkeypatch.setattr(onboard, "robots_allows", lambda url: False)
    monkeypatch.setattr(onboard.Browser, "_start", lambda self: pytest.fail("the browser was started for a keep-out page"))
    rec = onboard.Browser().render(PAGE)
    assert rec["blocked"] is True and rec["outcome"] == "refused" and rec["html"] == ""
