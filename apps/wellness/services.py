"""Write operations (business rules) for the wellness app."""

from datetime import timedelta
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import UserExerciseLog


FUTURE_TOLERANCE = timedelta(minutes=5)


def log_exercise_completion(*, user, exercise, completed_at=None, rating=None):
    """Record that `user` completed `exercise`. `completed_at` defaults to now."""
    now = timezone.now()
    if completed_at is None:
        completed_at = now
    elif completed_at > now + FUTURE_TOLERANCE:
        raise ValidationError({"completed_at": ["completed_at cannot be in the future."]})
    return UserExerciseLog.objects.create(
        user=user,
        exercise=exercise,
        completed_at=completed_at,
        post_exercise_rating=rating,
    )


def set_log_rating(*, log, rating):
    """Set (1-5) or clear (None) the rating of an existing log."""
    log.post_exercise_rating = rating
    log.save(update_fields=["post_exercise_rating"])
    return log
