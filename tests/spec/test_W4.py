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


# ---- onboarding makes no extra request after a refusal, and opens no browser for a page that did not load ----

from collections import Counter
from datetime import timedelta

import find_site
from readers import browser as browser_reader
from readers import rss as rss_reader

SITE = "https://refuses.example"
CLUB = "https://club.example/"


class SiteNet(Net):
    """Net that can also serve a page body. pages[url] = html is sent with a 200. fallback, when set, is the answer
    for every other page of the site (robots.txt stays missing)."""
    def __init__(self):
        super().__init__()
        self.pages, self.fallback = {}, None

    def send(self, method):
        base = super().send(method)

        def go(url, **kw):
            if self.fallback is not None and url not in self.answers and not url.endswith("/robots.txt"):
                self.answers[url] = [self.fallback]
            r = base(url, **kw)
            if r.status_code == 200 and url in self.pages:
                r.text = self.pages[url]
                r.content = r.text.encode()
            return r
        return go


@pytest.fixture
def site(monkeypatch):
    n = SiteNet()
    monkeypatch.setattr(requests, "get", n.send("GET"))
    monkeypatch.setattr(requests, "post", n.send("POST"))
    return n


def site_walk(row_url, browser, pinned=False):
    """Step 1 of onboarding (find_page) on a test site, with the browser given."""
    row = {"row": 2, "name": "Test Group", "url": row_url, "category": "", "method": "none", "feed_url": "", "status": ""}
    if pinned:
        row["event_page"] = row_url
    return onboard.find_page(row, browser, time.time() + 60, lambda *a: None)


def pages_asked(net):
    """Every request to a page, robots.txt left out, in the order they were made."""
    return [url for _, url, _ in net.log if not url.endswith("/robots.txt")]


def test_refused_homepage_means_the_given_address_on_that_site_is_never_requested(site):
    site.answer(SITE + "/", 403)
    browser = RecordingBrowser(403, "refused")
    page, cands, reason = site_walk(SITE + "/events", browser)
    assert pages_asked(site) == [SITE + "/"], f"asked after a refusal: {pages_asked(site)}"
    assert browser.opened == []
    assert page is None and reason == "blocked"


def test_a_page_refused_on_a_site_ends_the_links_followed_on_that_site(site):
    site.pages[SITE + "/"] = '<html><body><a href="/events">Events</a> <a href="/calendar">Calendar</a></body></html>'
    site.answer(SITE + "/events", 403)
    browser = RecordingBrowser(200, "ok")
    site_walk(SITE + "/", browser)
    assert pages_asked(site) == [SITE + "/", SITE + "/events"], f"asked after a refusal: {pages_asked(site)}"
    assert browser.opened == []


def test_a_site_that_refused_one_page_is_not_opened_in_the_browser_for_another(site):
    site.answer(SITE + "/events", 403)               # the homepage answers 200 with a page that has no links
    browser = RecordingBrowser(200, "ok")
    site_walk(SITE + "/events", browser)
    assert pages_asked(site) == [SITE + "/", SITE + "/events"]
    assert browser.opened == [], f"opened in the browser after a refusal: {browser.opened}"


@pytest.mark.parametrize("pinned", [False, True], ids=["site walk", "pinned page"])
def test_a_site_that_answers_503_everywhere_never_opens_the_browser(site, pinned):
    site.fallback = 503
    browser = RecordingBrowser(503, "error")
    page, cands, reason = site_walk(SITE + "/events", browser, pinned)
    assert browser.opened == [], f"an outage was opened in the browser: {browser.opened}"
    asked = Counter(pages_asked(site))
    assert asked and all(n <= 2 for n in asked.values()), f"a page was asked more than twice: {dict(asked)}"
    assert page is None and reason == "unreachable"


@pytest.mark.parametrize("status,word", [(401, "refused"), (403, "refused"), (429, "refused"), (500, "error"), (503, "error")])
def test_find_site_check_does_not_open_the_browser_for_a_page_that_did_not_load(site, status, word):
    site.answer(CLUB, status)
    browser = RecordingBrowser(200, "ok")
    r = find_site.check(CLUB, "Club", browser, lambda *a: None)
    assert browser.opened == [], f"a {status} page was opened in the browser"
    assert r["ok"] is False and r["reason"].startswith(f"does not load (HTTP {status}") and word in r["reason"], r["reason"]
    assert len(site.asked(CLUB)) == (2 if status >= 500 else 1)


def test_find_site_check_does_not_open_the_browser_for_a_challenge_page(site):
    site.pages[CLUB] = "<html><body>Just a moment... Checking your browser before accessing the site.</body></html>"
    browser = RecordingBrowser(200, "ok")
    r = find_site.check(CLUB, "Club", browser, lambda *a: None)
    assert browser.opened == [] and r["ok"] is False and r["reason"].startswith("does not load (HTTP 200") and "refused" in r["reason"]


def test_find_site_check_still_opens_the_browser_for_a_page_that_loaded_with_little_text(site):
    browser = RecordingBrowser(200, "ok")
    find_site.check(CLUB, "Club", browser, lambda *a: None)       # the test site answers 200 with a nearly empty page
    assert browser.opened == [CLUB]


def test_rss_reader_asks_for_the_feed_through_the_honest_get(monkeypatch):
    feed_url, asked = "https://feeds.example/events.rss", []

    def honest_get(url, **kw):
        asked.append(url)
        return types.SimpleNamespace(content=b"<rss></rss>", text="<rss></rss>", status_code=200)

    def parse(arg, *a, **kw):
        assert not isinstance(arg, str), f"feedparser was given an address to fetch by itself: {arg}"
        return types.SimpleNamespace(entries=[{"title": "Chess Night", "published": "", "summary": "", "link": ""}])

    def read_text(text, name, **kw):
        return [common.event((common.today() + timedelta(days=3)).isoformat(), "Chess Night", name)]

    monkeypatch.setattr(rss_reader, "get", honest_get, raising=False)
    monkeypatch.setattr(rss_reader.feedparser, "parse", parse)
    monkeypatch.setattr(rss_reader, "extract_events_from_text", read_text)
    events = rss_reader.read({"name": "Test Group", "url": SITE + "/", "feed_url": feed_url})
    assert asked == [feed_url]
    assert [e["title"] for e in events] == ["Chess Night"]


def test_browser_reader_does_not_open_an_iframe_that_robots_txt_keeps_out(monkeypatch):
    main, open_frame, kept_out = SITE + "/events", "https://widgets.example/calendar", "https://kept-out.example/calendar"
    opened = []

    class FakePage:
        def set_default_timeout(self, ms):
            pass

        def goto(self, url, **kw):
            opened.append(url)
            return types.SimpleNamespace(status=200)

        def content(self):
            return "<html><body>" + "Events are listed here every week. " * 5 + "</body></html>"

        def eval_on_selector_all(self, selector, script):
            return [open_frame, kept_out]

        def close(self):
            pass

    class FakeContext:
        def new_page(self):
            return FakePage()

        def close(self):
            pass

    class FakeBrowser:
        def new_context(self, **kw):
            return FakeContext()

    monkeypatch.setattr(browser_reader, "robots_allows", lambda url: "kept-out" not in url)
    monkeypatch.setattr(browser_reader, "_collect", lambda rep, texts, seen: (lambda page: page))
    monkeypatch.setattr(browser_reader, "_settle", lambda page: None)
    text, rep = browser_reader._render(FakeBrowser(), {"url": main, "name": "Test Group"})
    assert opened == [main, open_frame], f"opened: {opened}"
    assert rep["iframes"] == 1
