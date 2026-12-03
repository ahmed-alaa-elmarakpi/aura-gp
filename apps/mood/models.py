from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from common.fields import EncryptedTextField


class MoodLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mood_logs",
    )
    mood_score = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    emotion_tag = models.CharField(max_length=50, blank=True)
    notes = EncryptedTextField(blank=True)
    logged_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "mood_logs"
        ordering = ["-logged_at"]
        indexes = [models.Index(fields=["user", "logged_at"])]

    def __str__(self):
        return f"{self.user_id}: {self.mood_score}/5 @ {self.logged_at:%Y-%m-%d}"
