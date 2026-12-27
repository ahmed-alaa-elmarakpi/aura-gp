"""Write operations (business rules) for the mood app."""

from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import MoodLog

# Phones and laptops drift a little; don't reject a "just now" timestamp.
FUTURE_TOLERANCE = timedelta(minutes=5)

EDITABLE_FIELDS = {"mood_score", "emotion_tag", "notes", "logged_at"}


def _check_not_future(logged_at):
    if logged_at > timezone.now() + FUTURE_TOLERANCE:
        raise ValidationError({"logged_at": ["logged_at cannot be in the future."]})


def create_mood_log(*, user, mood_score, emotion_tag="", notes="", logged_at=None):
    """Record a check-in. `logged_at` defaults to now."""
    if logged_at is None:
        logged_at = timezone.now()
    else:
        _check_not_future(logged_at)
    return MoodLog.objects.create(
        user=user,
        mood_score=mood_score,
        emotion_tag=emotion_tag,
        notes=notes,
        logged_at=logged_at,
    )


def update_mood_log(*, log, **changes):
    """Change the given fields of a check-in (only the fields passed are touched)."""
    unknown = set(changes) - EDITABLE_FIELDS
    if unknown:
        raise ValueError(f"Not editable: {sorted(unknown)}")
    if "logged_at" in changes:
        _check_not_future(changes["logged_at"])
    if changes:
        for field, value in changes.items():
            setattr(log, field, value)
        log.save(update_fields=list(changes))
    return log


def delete_mood_log(*, log):
    log.delete()
