"""Read-only queries for the mood app.

`tz_offset` is the user's clock offset from UTC in minutes (Cairo in winter
is 120, in summer 180). It decides where a "day" starts and ends. With the
default of 0, days are UTC days.
"""

from datetime import UTC, datetime, timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import MoodLog


def _user_logs(user):
    return MoodLog.objects.filter(user=user)


def _local_day_start(day, tz_offset):
    """The UTC moment at which `day` (a date) begins on the user's clock."""
    midnight = datetime(day.year, day.month, day.day, tzinfo=UTC)
    return midnight - timedelta(minutes=tz_offset)


def list_user_mood_logs(user, *, date_from=None, date_to=None, tz_offset=0):
    """The user's check-ins, newest first. `date_from` / `date_to` are inclusive days."""
    qs = _user_logs(user)
    if date_from is not None:
        qs = qs.filter(logged_at__gte=_local_day_start(date_from, tz_offset))
    if date_to is not None:
        next_day = date_to + timedelta(days=1)
        qs = qs.filter(logged_at__lt=_local_day_start(next_day, tz_offset))
    return qs.order_by("-logged_at", "-id")


def get_user_mood_log(user, log_id):
    """One of the user's check-ins. Someone else's id raises Http404."""
    return get_object_or_404(_user_logs(user), pk=log_id)


def mood_trend(user, *, days=7, tz_offset=0, now=None):
    """Average mood per day for the last `days` days, today included.

    Days without a check-in are still returned (average None, count 0) so a
    chart always gets exactly `days` points, oldest first. Grouping is done
    in Python: a user logs a handful of check-ins a day, so the window is tiny.
    """
    now = now or timezone.now()
    today = (now + timedelta(minutes=tz_offset)).date()
    first_day = today - timedelta(days=days - 1)

    rows = (
        _user_logs(user)
        .filter(
            logged_at__gte=_local_day_start(first_day, tz_offset),
            logged_at__lt=_local_day_start(today + timedelta(days=1), tz_offset),
        )
        .order_by()
        .values_list("logged_at", "mood_score")
    )
    scores_by_day = {}
    for logged_at, score in rows:
        local_day = (logged_at + timedelta(minutes=tz_offset)).date()
        scores_by_day.setdefault(local_day, []).append(score)

    points = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        scores = scores_by_day.get(day, [])
        points.append(
            {
                "date": day,
                "average_score": round(sum(scores) / len(scores), 2) if scores else None,
                "count": len(scores),
            }
        )

    all_scores = [s for scores in scores_by_day.values() for s in scores]
    return {
        "days": days,
        "tz_offset": tz_offset,
        "from": first_day,
        "to": today,
        "total_count": len(all_scores),
        "overall_average": round(sum(all_scores) / len(all_scores), 2) if all_scores else None,
        "points": points,
    }
