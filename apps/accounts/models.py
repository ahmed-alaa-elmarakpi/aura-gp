from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """AURA user (ERD table `users`). Login is by email."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ADMIN = "admin", "Admin"

    full_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=255, unique=True)
    age = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(16), MaxValueValidator(120)]
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "age"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    def __str__(self):
        return self.email


class DynamicProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="dynamic_profile",
    )
    onboarding_skipped = models.BooleanField(default=False)
    dominant_domains = models.JSONField(default=list, blank=True)
    emotional_patterns = models.JSONField(default=list, blank=True)
    recurring_triggers = models.JSONField(default=list, blank=True)
    cognitive_distortions = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dynamic_profiles"

    def __str__(self):
        return f"Profile of {self.user_id}"


class AssessmentResponse(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="assessment_responses",
    )
    question_code = models.CharField(max_length=50)
    answer_score = models.IntegerField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "assessment_responses"
        ordering = ["user", "question_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question_code"],
                name="uniq_assessment_user_question",
            )
        ]

    def __str__(self):
        return f"{self.user_id}:{self.question_code}={self.answer_score}"


class TrustedContact(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trusted_contacts",
    )
    contact_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=30)
    relationship = models.CharField(max_length=50)
    is_primary = models.BooleanField(default=False)

    class Meta:
        db_table = "trusted_contacts"
        ordering = ["-is_primary", "contact_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_primary=True),
                name="uniq_primary_trusted_contact_per_user",
            )
        ]

    def __str__(self):
        return f"{self.contact_name} ({self.relationship})"
