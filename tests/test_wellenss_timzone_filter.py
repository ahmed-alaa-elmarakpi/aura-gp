"""exercise-logs date filters are calendar days in the user's time zone."""

from datetime import UTC, datetime
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.wellness.models import UserExerciseLog, WellnessExercise

URL = "/api/v1/wellness/exercise-logs/"


@pytest.fixture
def api(db):
    user = get_user_model().objects.create_user(
        email="a@example.com", password="x", full_name="A", age=22
    )
    client = APIClient()
    client.force_authenticate(user)
    client.user = user
    return client


def log_at(api, *args):
    """Create a log completed at the given UTC time; return its id."""
    exercise = WellnessExercise.objects.first()
    log = UserExerciseLog.objects.create(
        user=api.user, exercise=exercise, completed_at=datetime(*args, tzinfo=UTC)
    )
    return log.id


def ids(api, query):
    r = api.get(URL + query)
    assert r.status_code == 200, r.json()
    return {item["id"] for item in r.json()["data"]["results"]}


def test_day_is_taken_in_the_given_time_zone(api):
    # 22:30 UTC on the 24th is 00:30 on the 25th in Cairo (UTC+2 in winter).
    late_24th_utc = log_at(api, 2026, 12, 24, 22, 30)
    day = "date_from=2026-12-25&date_to=2026-12-25"
    assert ids(api, f"?{day}&timezone=Africa/Cairo") == {late_24th_utc}
    assert ids(api, f"?{day}") == set()  # default is still UTC
    assert ids(api, f"?{day}&timezone=UTC") == set()


def test_day_boundaries_are_inclusive_and_exclusive_correctly(api):
    last_minute = log_at(api, 2026, 12, 25, 21, 59)  # 23:59 Cairo on the 25th
    next_day = log_at(api, 2026, 12, 25, 22, 0)  # 00:00 Cairo on the 26th
    q = "timezone=Africa/Cairo"
    assert ids(api, f"?date_from=2026-12-25&date_to=2026-12-25&{q}") == {last_minute}
    assert ids(api, f"?date_from=2026-12-26&date_to=2026-12-26&{q}") == {next_day}
    assert ids(api, f"?date_from=2026-12-25&date_to=2026-12-26&{q}") == {last_minute, next_day}


def test_daylight_saving_time_is_handled(api):
    # Egypt is UTC+3 in summer: 21:30 UTC on 1 July is 00:30 on 2 July.
    summer = log_at(api, 2026, 7, 1, 21, 30)
    q = "timezone=Africa/Cairo"
    assert ids(api, f"?date_from=2026-07-02&date_to=2026-07-02&{q}") == {summer}
    assert ids(api, f"?date_from=2026-07-01&date_to=2026-07-01&{q}") == set()


def test_time_zone_behind_utc(api):
    # 03:00 UTC on the 25th is 22:00 on the 24th in New York (UTC-5).
    evening = log_at(api, 2026, 12, 25, 3, 0)
    q = "timezone=America/New_York"
    assert ids(api, f"?date_from=2026-12-24&date_to=2026-12-24&{q}") == {evening}
    assert ids(api, f"?date_from=2026-12-25&date_to=2026-12-25&{q}") == set()


def test_only_date_from_or_only_date_to(api):
    early = log_at(api, 2026, 12, 20, 12, 0)
    late = log_at(api, 2026, 12, 30, 12, 0)
    q = "timezone=Africa/Cairo"
    assert ids(api, f"?date_from=2026-12-25&{q}") == {late}
    assert ids(api, f"?date_to=2026-12-25&{q}") == {early}


def test_timestamps_in_the_response_stay_in_utc(api):
    log_at(api, 2026, 12, 24, 22, 30)
    r = api.get(URL + "?timezone=Africa/Cairo")
    assert r.json()["data"]["results"][0]["completed_at"] == "2026-12-24T22:30:00Z"


@pytest.mark.parametrize("tz", ["Nope/Zone", "Africa", "../etc/passwd", "EST5EDT5", "Cairo"])
def test_unknown_time_zone_is_a_validation_error(api, tz):
    r = api.get(URL, {"timezone": tz})
    body = r.json()
    assert r.status_code == 400
    assert body["error"]["code"] == "validation_error"
    assert "timezone" in body["error"]["details"]


@pytest.mark.parametrize("date_value", ["0001-01-01", "9999-12-31", "1999-12-31"])
def test_extreme_dates_are_rejected_not_a_500(api, date_value):
    r = api.get(URL, {"date_from": date_value, "timezone": "Africa/Cairo"})
    assert r.status_code == 400
    assert "date_from" in r.json()["error"]["details"]


def test_range_validation_still_works(api):
    r = api.get(URL + "?date_from=2026-12-31&date_to=2026-12-01&timezone=Africa/Cairo")
    assert r.status_code == 400 and "date_from" in r.json()["error"]["details"]
