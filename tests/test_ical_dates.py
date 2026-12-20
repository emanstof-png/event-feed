"""The calendar-feed reader gives every event its date and time in Eastern time (SPEC W8 says the feed is
kept in Eastern time, and the date match in O6 compares these dates with the dates on the group's page).
A feed in UTC (Google Calendar) puts an evening event on the next day if the date is taken as written."""
from datetime import date, timedelta
from types import SimpleNamespace

from readers import ical

DAYS_AHEAD = 7


def _feed(*vevents):
    body = "\r\n".join(vevents)
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//EN\r\n" + body + "\r\nEND:VCALENDAR\r\n").encode()


def _vevent(uid, start_line, title="Evening talk"):
    return "\r\n".join(["BEGIN:VEVENT", f"UID:{uid}@test", "DTSTAMP:20260101T000000Z", start_line,
                        f"SUMMARY:{title}", "LOCATION:Room 1", "END:VEVENT"])


def _read(monkeypatch, raw):
    monkeypatch.setattr(ical, "get", lambda url, *a, **k: SimpleNamespace(content=raw))
    return ical.read({"name": "Test group", "url": "https://example.org/events", "feed_url": "https://example.org/e.ics"},
                     window_days=21)


def _stamp(d, hhmm):
    return d.strftime("%Y%m%d") + "T" + hhmm + "00"


def test_utc_evening_event_keeps_its_eastern_date_and_time(monkeypatch):
    # 03:30 UTC is 22:30 (winter) or 23:30 (summer) Eastern on the day before.
    day = date.today() + timedelta(days=DAYS_AHEAD)
    evs = _read(monkeypatch, _feed(_vevent("a", "DTSTART:" + _stamp(day, "0330") + "Z")))
    assert [e["date"] for e in evs] == [(day - timedelta(days=1)).isoformat()]
    assert evs[0]["time"] in ("22:30", "23:30")


def test_event_in_another_time_zone_is_moved_to_eastern(monkeypatch):
    # 21:00 in Los Angeles is 00:00 the next day in New York, winter and summer alike.
    day = date.today() + timedelta(days=DAYS_AHEAD)
    evs = _read(monkeypatch, _feed(_vevent("b", "DTSTART;TZID=America/Los_Angeles:" + _stamp(day, "2100"))))
    assert [e["date"] for e in evs] == [(day + timedelta(days=1)).isoformat()]
    assert evs[0]["time"] == "00:00"


def test_event_already_in_eastern_is_unchanged(monkeypatch):
    day = date.today() + timedelta(days=DAYS_AHEAD)
    evs = _read(monkeypatch, _feed(_vevent("c", "DTSTART;TZID=America/New_York:" + _stamp(day, "1900"))))
    assert [(e["date"], e["time"]) for e in evs] == [(day.isoformat(), "19:00")]


def test_all_day_event_keeps_its_date(monkeypatch):
    day = date.today() + timedelta(days=DAYS_AHEAD)
    evs = _read(monkeypatch, _feed(_vevent("d", "DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"))))
    assert [(e["date"], e["time"]) for e in evs] == [(day.isoformat(), "")]


def test_time_with_no_zone_is_taken_as_written(monkeypatch):
    day = date.today() + timedelta(days=DAYS_AHEAD)
    evs = _read(monkeypatch, _feed(_vevent("e", "DTSTART:" + _stamp(day, "2030"))))
    assert [(e["date"], e["time"]) for e in evs] == [(day.isoformat(), "20:30")]
