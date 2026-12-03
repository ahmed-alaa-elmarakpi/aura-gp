from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class WellnessDomain(models.Model):
    domain_name = models.CharField(max_length=100, unique=True)
    description = models.TextField()

    class Meta:
        db_table = "wellness_domains"
        ordering = ["domain_name"]

    def __str__(self):
        return self.domain_name


class WellnessExercise(models.Model):
    class Category(models.TextChoices):
        BREATHING = "breathing", "Breathing"
        GROUNDING = "grounding", "Grounding"
        RELAXATION = "relaxation", "Relaxation"

    domain = models.ForeignKey(
        WellnessDomain, on_delete=models.CASCADE, related_name="exercises"
    )
    title = models.CharField(max_length=150)
    category = models.CharField(max_length=50, choices=Category.choices)
    instructions = models.TextField()
    duration_seconds = models.PositiveIntegerField()

    class Meta:
        db_table = "wellness_exercises"
        ordering = ["domain", "title"]
        indexes = [models.Index(fields=["domain", "category"])]

    def __str__(self):
        return self.title


class UserExerciseLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exercise_logs",
    )
    exercise = models.ForeignKey(
        WellnessExercise, on_delete=models.CASCADE, related_name="logs"
    )
    completed_at = models.DateTimeField()
    post_exercise_rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    class Meta:
        db_table = "user_exercise_logs"
        ordering = ["-completed_at"]
        indexes = [models.Index(fields=["user", "completed_at"])]

    def __str__(self):
        return f"{self.user_id} - {self.exercise_id} @ {self.completed_at:%Y-%m-%d}"
