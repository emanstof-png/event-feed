"""W8: The feed holds events from the start date through the end date, in Eastern time. Events already over are left out.
Check: a test event that ended an hour ago is left out. (Clock is faked; code under test: readers/common.py in_window.)"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from readers import common

EASTERN = ZoneInfo("America/New_York")


def set_clock(monkeypatch, year, month, day, hour):
    fixed = datetime(year, month, day, hour, 0, tzinfo=EASTERN)

    class FakeDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed.astimezone(tz) if tz else fixed.astimezone(timezone.utc).replace(tzinfo=None)

    monkeypatch.setattr(common, "datetime", FakeDateTime)


def ev(date_s, time_s):
    return {"date": date_s, "time": time_s, "title": "Test", "source": "S"}


def test_window_uses_eastern_day_not_utc(monkeypatch):
    # 8pm Eastern on 2026-12-19 is already 2026-12-20 in UTC
    set_clock(monkeypatch, 2026, 12, 19, 20)
    start, end = common.window(21)
    assert str(start) == "2026-12-19" and str(end) == "2027-01-09"
    assert common.in_window(ev("2026-12-19", "21:00"))
    assert not common.in_window(ev("2026-12-18", "21:00"))


def test_event_that_ended_an_hour_ago_is_left_out(monkeypatch):
    # Now is 8pm Eastern. A 6pm event on the same day is over (events carry only a start time).
    set_clock(monkeypatch, 2026, 12, 19, 20)
    assert not common.in_window(ev("2026-12-19", "18:00"))
