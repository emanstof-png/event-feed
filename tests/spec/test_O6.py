"""O6: Code tries the methods cheapest first and stops at the first that is Proven.
Check: each group has a saved result showing which method won and the events it returned.

Proven (SPEC, Words): the method returned at least 1 upcoming event, with a date and a title, that matches the
group's own event page by date and by title. When the page shows 2 or more upcoming events, 2 must match.

No network, no browser, no waiting. The page is a hand-built dict in the shape find_page returns, the feed
reader returns events we choose, and the browser opens nothing. Dates are built from today's date, so the
tests never go stale. The page-text reader (events_from_html) finds nothing here: these tests are about what
a calendar feed has to match, not about what the page itself shows."""
import json
import signal
import time
from datetime import timedelta

import pytest
import requests

import onboard

GAMES = "https://games.example"
PAGE_URL = GAMES + "/events"
ICS = GAMES + "/events.ics"
ROW = {"row": 2, "name": "Test Games", "url": GAMES + "/", "category": "", "method": "none", "feed_url": "", "status": ""}
NO_DATES = "title only: the page shows no readable dates"
NOT_LINKED = "the events page is not linked from the organization's homepage"
NOT_A_LIST = "the events page does not show a list of events"

CHESS, BOARD, PAINT = "Chess Night", "Board Game Night", "Painting Workshop"


def log(_line):
    pass


class StubBrowser:
    """A browser that opens nothing: render() returns an empty page record, or raises what it was given."""
    def __init__(self, raises=None):
        self.raises = raises

    def render(self, url):
        if self.raises:
            raise self.raises
        return {"url": url, "final": url, "status": None, "blocked": False, "html": "", "frames": [], "calls": [],
                "error": "", "outcome": "error"}

    def close(self):
        pass


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no_network(*a, **k):
        raise AssertionError("a test reached the network")
    monkeypatch.setattr(requests, "get", no_network)
    monkeypatch.setattr(requests, "post", no_network)
    monkeypatch.setattr(requests.Session, "request", no_network)
    monkeypatch.setattr(onboard, "events_from_html", lambda html, base: [])
    old = signal.getsignal(signal.SIGALRM)
    yield
    signal.alarm(0)                                     # run() sets an alarm for each group and a handler for it
    signal.signal(signal.SIGALRM, old)


def day(n):
    return (onboard.today() + timedelta(days=n)).isoformat()


def shown(n, style="year"):
    """How a page may print the date n days from today."""
    d = onboard.today() + timedelta(days=n)
    return {"year": d.strftime("%B %d, %Y"), "weekday": d.strftime("%a, %b %d"), "inferred": d.strftime("%b %d")}[style]


def event(title, n):
    return {"date": day(n), "how_sure": "year", "time": "18:00", "title": title,
            "link": GAMES + "/event/" + onboard.slug(title), "confident": True, "upcoming": True}


def make_page(items, page_events, from_home=True, url=PAGE_URL):
    """items: the lines of text the page shows. page_events: what find_page's reader saw on it."""
    body = "".join(f"<li>{t}</li>" for t in items)
    html = f'<html><body><a href="{ICS}">Add to calendar</a><ul>{body}</ul></body></html>'
    return {"url": url, "asked": url, "via": ["homepage", "Events"] if from_home else ["search"], "from_home": from_home,
            "own": True, "platform": False, "status": 200, "blocked": False, "error": "", "html": html,
            "events": page_events, "rendered": None}


def climb(monkeypatch, page, feed_events, br=None):
    """Run the ladder on the page. The calendar feed on the page answers with feed_events."""
    monkeypatch.setattr(onboard, "reader_events", lambda method, feed, row: list(feed_events))
    return onboard.ladder(ROW, page, br or StubBrowser(), time.time() + 60, log)


def onboard_group(monkeypatch, page, feed_events, br=None):
    monkeypatch.setattr(onboard, "reader_events", lambda method, feed, row: list(feed_events))
    monkeypatch.setattr(onboard, "find_page", lambda row, br, deadline, log: (page, [page], "found"))
    return onboard.onboard_one("main", dict(ROW), br or StubBrowser(), log)


def run_group(monkeypatch, tmp_path, page, br, feed_events=()):
    """The whole run for one group, with a list file and a receipts folder in tmp_path. Returns the saved result."""
    csv_path = tmp_path / "list.csv"
    csv_path.write_text("row,name,url,category,method,feed_url,status,paused\n2,Test Games,https://games.example/,,none,,,\n",
                        encoding="utf-8")
    monkeypatch.setattr(onboard.lists, "LISTS", {"main": {"csv": str(csv_path)}})
    monkeypatch.setattr(onboard.lists, "do_not_scrape", lambda list_name=None: set())
    monkeypatch.setattr(onboard, "OUT", str(tmp_path / "out"))
    monkeypatch.setattr(onboard, "find_page", lambda row, br, deadline, log: (page, [page], "found"))
    monkeypatch.setattr(onboard, "reader_events", lambda method, feed, row: list(feed_events))
    onboard.run("main", ["Test Games"], "onboard", br, log)
    saved = tmp_path / "out" / "main" / (onboard.slug("Test Games") + ".json")
    return json.loads(saved.read_text(encoding="utf-8"))


def ical_candidates(unsure):
    return [u for u in unsure if u["method"] == "ical"]


# A page that shows three events, each with its date. The feed offers the same three.
THREE = [(CHESS, 3), (BOARD, 10), (PAINT, 17)]


def three_on_page(style="year", from_home=True):
    return make_page([f"{t} on {shown(n, style)}" for t, n in THREE], [event(t, n) for t, n in THREE], from_home)


# ---- date and title both have to match ----

def test_feed_with_titles_on_the_page_but_other_dates_is_not_proven(monkeypatch):
    feed = [event(t, n + 1) for t, n in THREE]            # same titles, every date one day off
    winner, tried, unsure = climb(monkeypatch, three_on_page(), feed)
    assert winner is None, f"won by {winner and winner['method']} with dates the page does not show"
    assert tried[0]["method"] == "ical" and tried[0]["matched_page"] == 0
    why = [u["why"] for u in ical_candidates(unsure)]
    assert why and "date and title" in why[0]


def test_feed_with_dates_on_the_page_but_other_titles_is_not_proven(monkeypatch):
    feed = [event("Quilting Circle", 3), event("Poetry Reading", 10), event("Trivia Evening", 17)]
    winner, tried, unsure = climb(monkeypatch, three_on_page(), feed)
    assert winner is None
    assert tried[0]["matched_page"] == 0 and ical_candidates(unsure)


def test_feed_with_titles_and_dates_on_the_page_wins_by_calendar_feed(monkeypatch):
    other_day_same_title = event(CHESS, 24)               # the title is on the page, this date is not
    feed = [event(t, n) for t, n in THREE] + [other_day_same_title, event("Quilting Circle", 31)]
    winner, tried, unsure = climb(monkeypatch, three_on_page(), feed)
    assert winner and winner["method"] == "ical" and winner["feed_url"] == ICS
    assert [(e["title"], e["date"]) for e in winner["events"]] == [(t, day(n)) for t, n in THREE], \
        "the winner's events must be the ones that match the page"
    assert tried[0]["step"] == 1 and tried[0]["matched_page"] == 3


@pytest.mark.parametrize("style", ["year", "weekday", "inferred"],
                         ids=["year printed", "weekday printed", "no year, no weekday"])
def test_every_way_a_page_prints_a_date_counts(monkeypatch, style):
    winner, _, _ = climb(monkeypatch, three_on_page(style), [event(t, n) for t, n in THREE])
    assert winner and winner["method"] == "ical"


# ---- how many must match ----

def test_page_showing_three_upcoming_events_is_not_proven_by_one_match(monkeypatch):
    feed = [event(CHESS, 3), event("Quilting Circle", 24), event("Poetry Reading", 31)]   # only the first is on the page
    winner, tried, unsure = climb(monkeypatch, three_on_page(), feed)
    assert winner is None
    assert tried[0]["matched_page"] == 1
    why = [u["why"] for u in ical_candidates(unsure)]
    assert why and "only 1" in why[0] and "3 upcoming" in why[0], why


def test_page_showing_one_upcoming_event_is_proven_by_one_match(monkeypatch):
    page = make_page([f"{CHESS} on {shown(3)}"], [event(CHESS, 3)])
    feed = [event(CHESS, 3), event("Quilting Circle", 24), event("Poetry Reading", 31)]
    winner, tried, _ = climb(monkeypatch, page, feed)
    assert winner and winner["method"] == "ical"
    assert [e["title"] for e in winner["events"]] == [CHESS] and tried[0]["matched_page"] == 1


def test_page_showing_two_upcoming_events_is_not_proven_by_one_match(monkeypatch):
    page = make_page([f"{CHESS} on {shown(3)}", f"{BOARD} on {shown(10)}"], [event(CHESS, 3), event(BOARD, 10)])
    winner, _, unsure = climb(monkeypatch, page, [event(CHESS, 3), event("Quilting Circle", 24)])
    assert winner is None and ical_candidates(unsure)


# ---- a page that shows no dates at all ----

def no_dates_page():
    return make_page([CHESS, BOARD], [event(CHESS, 3), event(BOARD, 10)])


def test_page_with_no_readable_dates_is_proven_by_title_alone_and_the_receipt_says_so(monkeypatch):
    rec = onboard_group(monkeypatch, no_dates_page(), [event(CHESS, 3), event(BOARD, 10)])
    assert rec["verdict"] == "PROVEN" and rec["method"] == "ical" and rec["feed_url"] == ICS
    assert rec["notes"] == [NO_DATES]


def test_title_only_proof_still_needs_two_matches_when_the_page_shows_two_upcoming_events(monkeypatch):
    rec = onboard_group(monkeypatch, no_dates_page(), [event(CHESS, 3), event("Quilting Circle", 10)])
    assert rec["verdict"] != "PROVEN" and rec["method"] == "none"


def test_a_page_that_shows_dates_never_falls_back_to_title_alone(monkeypatch):
    winner, _, _ = climb(monkeypatch, three_on_page(), [event(t, n + 1) for t, n in THREE])
    assert winner is None


# ---- a method that works is kept ----

def game_kastle_page(url=PAGE_URL):
    """The page lists three events as text, but its reader saw only one card: not linked from the homepage, not a list."""
    items = [f"{t} on {shown(n)}" for t, n in THREE]
    return make_page(items, [event(CHESS, 3)], from_home=False, url=url)


def many_feed_events():
    return [event(t, n) for t, n in THREE] + [event("Open Gaming Day", 24 + 7 * i) for i in range(5)]


def test_working_method_is_kept_when_the_page_is_not_linked_and_not_a_list(monkeypatch):
    rec = onboard_group(monkeypatch, game_kastle_page(), many_feed_events())
    assert rec["checks"]["own_site"] is True
    assert rec["checks"]["linked_from_org"] is False and rec["checks"]["a_list"] is False
    assert rec["verdict"] == "PROVEN", f"verdict {rec['verdict']}: {rec['why']}"
    assert rec["method"] == "ical" and rec["feed_url"] == ICS
    assert NOT_LINKED in rec["notes"] and NOT_A_LIST in rec["notes"]


def test_page_off_the_organizations_own_site_still_needs_eric(monkeypatch):
    monkeypatch.setattr(onboard, "ladder", lambda *a, **k: pytest.fail("the ladder ran on a page that is not the group's own"))
    rec = onboard_group(monkeypatch, game_kastle_page("https://other-site.example/events"), many_feed_events())
    assert rec["checks"]["own_site"] is False
    assert rec["verdict"] == "NEEDS_ERIC" and rec["method"] == "none" and rec["feed_url"] == ""


def test_receipt_always_has_a_notes_list(monkeypatch):
    rec = onboard_group(monkeypatch, three_on_page(), [event(t, n) for t, n in THREE])
    assert rec["verdict"] == "PROVEN" and rec["notes"] == []


# ---- the saved result ----

def test_saved_result_of_a_proven_group_shows_the_method_the_feed_and_the_events(monkeypatch, tmp_path):
    feed = [event(t, n) for t, n in THREE] + [event(CHESS, 24)]    # the last one's date is not on the page
    saved = run_group(monkeypatch, tmp_path, three_on_page(), StubBrowser(), feed)
    assert saved["verdict"] == "PROVEN"
    assert saved["method"] == "ical" and saved["feed_url"] == ICS
    assert saved["upcoming"] == 3, "only events that match the page by date and title count"
    assert [(s["date"], s["title"]) for s in saved["samples"]] == [(day(n), t) for t, n in THREE]
    assert saved["tried"][0]["step"] == 1 and saved["tried"][0]["method"] == "ical" and saved["tried"][0]["matched_page"] == 3
    assert saved["notes"] == []


# ---- steps are saved as they run ----

def test_steps_are_in_the_receipt_before_a_timeout_ends_the_group(monkeypatch):
    page = make_page(["Nothing dated here"], [event(CHESS, 3), event(BOARD, 10)])
    page["html"] = "<html><body><p>Nothing dated here</p></body></html>"        # no calendar clue: steps 1 to 5 record and move on
    progress = {}
    with pytest.raises(TimeoutError):
        onboard_group_with_progress(monkeypatch, page, StubBrowser(TimeoutError("took too long")), progress)
    assert [t["step"] for t in progress["rec"]["tried"]] == [1, 2, 3, 4, 5]
    assert progress["rec"]["pages_checked"], "the page that was checked is in the receipt too"


def onboard_group_with_progress(monkeypatch, page, br, progress):
    monkeypatch.setattr(onboard, "find_page", lambda row, br, deadline, log: (page, [page], "found"))
    return onboard.onboard_one("main", dict(ROW), br, log, progress)


def test_ladder_adds_each_step_to_the_list_it_is_given(monkeypatch):
    monkeypatch.setattr(onboard, "reader_events", lambda method, feed, row: [event(t, n) for t, n in THREE])
    mine = []
    winner, tried, _ = onboard.ladder(ROW, three_on_page(), StubBrowser(), time.time() + 60, log, tried=mine)
    assert winner and tried is mine and [t["step"] for t in mine] == [1]


def test_timeout_record_keeps_the_steps_tried_and_is_an_error_not_a_refusal(monkeypatch, tmp_path):
    page = make_page(["Nothing dated here"], [event(CHESS, 3), event(BOARD, 10)])
    page["html"] = "<html><body><p>Nothing dated here</p></body></html>"
    saved = run_group(monkeypatch, tmp_path, page, StubBrowser(TimeoutError("took too long")))
    assert saved["verdict"] == "NEEDS_ERIC" and saved["why"].startswith("timed out")
    assert saved["outcome"] == "error"
    assert [t["step"] for t in saved["tried"]] == [1, 2, 3, 4, 5]
    assert saved["pages_checked"] and saved["pages_checked"][0]["url"] == PAGE_URL


def test_script_error_record_keeps_the_steps_tried(monkeypatch, tmp_path):
    page = make_page(["Nothing dated here"], [event(CHESS, 3), event(BOARD, 10)])
    page["html"] = "<html><body><p>Nothing dated here</p></body></html>"
    saved = run_group(monkeypatch, tmp_path, page, StubBrowser(RuntimeError("boom")))
    assert saved["verdict"] == "NEEDS_ERIC" and saved["why"].startswith("script error")
    assert [t["step"] for t in saved["tried"]] == [1, 2, 3, 4, 5]
    assert saved["pages_checked"]


# ---- a feed that refuses is recorded as refused, any other failure as an error ----

from readers.common import Refused


def answered(status):
    """The error requests raises when a site answers with this status."""
    reply = requests.Response()
    reply.status_code = status
    return requests.HTTPError(f"{status} for {ICS}", response=reply)


def first_step_result(monkeypatch, error):
    def reader(method, feed, row):
        raise error
    monkeypatch.setattr(onboard, "reader_events", reader)
    winner, tried, _ = onboard.ladder(ROW, three_on_page(), StubBrowser(), time.time() + 60, log)
    assert winner is None and tried[0]["step"] == 1 and tried[0]["method"] == "ical"
    return tried[0]["result"]


@pytest.mark.parametrize("error", [answered(401), answered(403), answered(429), Refused(ICS)],
                         ids=["401", "403", "429", "robots.txt keep-out"])
def test_feed_that_refuses_is_recorded_as_refused(monkeypatch, error):
    result = first_step_result(monkeypatch, error)
    assert result.startswith("refused:"), result


@pytest.mark.parametrize("error", [answered(500), answered(503), requests.ConnectionError("down"), requests.Timeout("slow"),
                                   RuntimeError("boom")],
                         ids=["500", "503", "connection error", "timeout", "other"])
def test_feed_that_fails_for_any_other_reason_is_recorded_as_an_error(monkeypatch, error):
    result = first_step_result(monkeypatch, error)
    assert result.startswith("error:"), result


# ---- a calendar the page builds by script: 1 event on the page as fetched, all 3 after a browser load ----

class ScriptBrowser(StubBrowser):
    """A browser whose page, once loaded, shows the lines it was given. It remembers each page it opened."""
    def __init__(self, lines):
        super().__init__()
        self.lines, self.opened = lines, []

    def render(self, url):
        self.opened.append(url)
        body = "".join(f"<li>{t}</li>" for t in self.lines)
        return {"url": url, "final": url, "status": 200, "blocked": False, "html": f"<html><body><ul>{body}</ul></body></html>",
                "frames": [], "calls": [], "error": "", "outcome": "ok"}


def script_built_page():
    """As fetched the page shows one of its events. Its reader, after a browser load, saw all three."""
    return make_page([f"{CHESS} on {shown(3)}"], [event(t, n) for t, n in THREE])


def three_feed_events():
    return [event(t, n) for t, n in THREE]


def test_feed_is_proven_when_the_browser_load_shows_the_events_the_page_as_fetched_does_not(monkeypatch):
    br = ScriptBrowser([f"{t} on {shown(n)}" for t, n in THREE])
    winner, tried, _ = climb(monkeypatch, script_built_page(), three_feed_events(), br)
    assert winner and winner["method"] == "ical" and tried[0]["matched_page"] == 3
    assert [e["title"] for e in winner["events"]] == [t for t, _ in THREE]
    assert br.opened == [PAGE_URL], "the page is loaded in the browser once and the load is kept"


def test_same_feed_is_not_proven_when_the_browser_load_shows_nothing_more(monkeypatch):
    winner, tried, unsure = climb(monkeypatch, script_built_page(), three_feed_events(), StubBrowser())
    assert winner is None and tried[0]["matched_page"] == 1
    why = [u["why"] for u in ical_candidates(unsure)]
    assert why and "only 1" in why[0] and "3 upcoming" in why[0], why


def test_matches_gives_the_longer_list_when_the_page_as_fetched_gives_fewer_than_need(monkeypatch):
    br = ScriptBrowser([f"{t} on {shown(n)}" for t, n in THREE])
    got = onboard.matches(three_feed_events(), script_built_page(), br, {}, need=2)
    assert [e["title"] for e in got] == [t for t, _ in THREE]


def test_matches_keeps_the_page_as_fetched_when_the_browser_load_shows_less(monkeypatch):
    br = ScriptBrowser([])
    got = onboard.matches(three_feed_events(), script_built_page(), br, {}, need=2)
    assert [e["title"] for e in got] == [CHESS]


def test_matches_with_four_arguments_asks_for_one_and_does_not_open_the_browser_when_the_page_gives_it(monkeypatch):
    br = ScriptBrowser([f"{t} on {shown(n)}" for t, n in THREE])
    got = onboard.matches(three_feed_events(), script_built_page(), br, {})
    assert [e["title"] for e in got] == [CHESS] and br.opened == []
