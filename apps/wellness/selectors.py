"""Read-only queries for the wellness app.

Selectors assume their arguments are already validated (the views do that
with the filter serializers). They only talk to the database.
"""

from django.shortcuts import get_object_or_404
from .models import UserExerciseLog, WellnessDomain, WellnessExercise


def list_domains():
    """All wellness domains, ordered by name."""
    return WellnessDomain.objects.all()


def _exercises():
    return WellnessExercise.objects.select_related("domain")


def list_exercises(*, domain_id=None, category=None):
    """Exercises, optionally filtered by domain id and/or category."""
    qs = _exercises()
    if domain_id is not None:
        qs = qs.filter(domain_id=domain_id)
    if category:
        qs = qs.filter(category=category)
    return qs


def get_exercise(exercise_id):
    """One exercise. Raises Http404 (-> `not_found`) if it doesn't exist."""
    return get_object_or_404(_exercises(), pk=exercise_id)

def _user_logs(user):
    return UserExerciseLog.objects.filter(user=user).select_related("exercise__domain")


def list_user_logs(user, *, exercise_id=None, date_from=None, date_to=None):
    """The user's completed exercises, newest first.

    `date_from` / `date_to` are dates and both ends are inclusive.
    The `-id` tie-breaker keeps page boundaries stable.
    """
    qs = _user_logs(user)
    if exercise_id is not None:
        qs = qs.filter(exercise_id=exercise_id)
    if date_from is not None:
        qs = qs.filter(completed_at__date__gte=date_from)
    if date_to is not None:
        qs = qs.filter(completed_at__date__lte=date_to)
    return qs.order_by("-completed_at", "-id")


def get_user_log(user, log_id):
    """One of the user's logs. Someone else's log id raises Http404."""
    return get_object_or_404(_user_logs(user), pk=log_id)
