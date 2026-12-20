"""O3: Code confirms the group's own website before the group gets a row.
Check: a listing site or wrong site is rejected. Runs find_site.check with fake pages; no network."""
import pytest

import find_site

FILLER = "We meet every week in Washington, DC at 1600 Test Street NW 20001. " * 12


def page(title, h1=""):
    return f"<html><head><title>{title}</title></head><body><h1>{h1 or title}</h1><p>{FILLER}</p></body></html>"


class Browser:
    def render(self, url):
        return {"html": "", "blocked": True, "final": url, "status": 0}


@pytest.fixture
def web(monkeypatch):
    """Fake the page fetchers. pages: url -> html. Records every url asked for."""
    asked = []
    pages = {}

    def fetch(url):
        asked.append(url)
        html = pages.get(url, "")
        return {"html": html, "final": url, "status": 200 if html else 404, "blocked": False}

    monkeypatch.setattr(find_site.ob, "fetch", fetch)
    monkeypatch.setattr(find_site.ob, "stealth_fetch", lambda url: {"html": "", "blocked": True, "status": 0})
    return pages, asked


def run(url, name):
    return find_site.check(url, name, Browser(), lambda *a: None)


def test_listing_and_social_sites_are_rejected_without_loading(web):
    pages, asked = web
    for url in ("https://www.facebook.com/capitolhillbookclub", "https://www.yelp.com/biz/capitol-hill-book-club",
                "https://www.eventbrite.com/e/12345", "https://www.meetup.com/find/?keywords=books"):
        pages[url] = page("Capitol Hill Book Club")
        assert find_site.check(url, "Capitol Hill Book Club", Browser(), lambda *a: None)["ok"] is False
    assert asked == []


def test_wrong_site_is_rejected(web):
    pages, _ = web
    pages["https://www.someotherclub.org/"] = page("Some Other Club")
    r = run("https://www.someotherclub.org/", "Capitol Hill Book Club")
    assert r["ok"] is False and "does not match" in r["reason"]


def test_same_name_in_another_city_is_rejected(web):
    pages, _ = web
    html = page("Maple Book Circle").replace("Washington, DC at 1600 Test Street NW 20001", "Denver, Colorado at 5 Test Road 80202")
    pages["https://maplebookcircle.org/"] = html
    r = run("https://maplebookcircle.org/", "Maple Book Circle")
    assert r["ok"] is False and "no DC-area" in r["reason"]


def test_the_groups_own_site_is_accepted(web):
    pages, _ = web
    pages["https://capitolhillbookclub.org/"] = page("Capitol Hill Book Club")
    assert run("https://capitolhillbookclub.org/", "Capitol Hill Book Club")["ok"] is True
