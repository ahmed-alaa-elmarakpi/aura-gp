from django.conf import settings
from django.db import models

from common.fields import EncryptedTextField


class Conversation(models.Model):
    class Mode(models.TextChoices):
        TEXT = "text", "Text"
        VOICE = "voice", "Voice"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    mode = models.CharField(max_length=20, choices=Mode.choices)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "conversations"
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["user", "started_at"])]

    def __str__(self):
        return f"Conversation {self.pk} ({self.mode})"


class Message(models.Model):
    class SenderType(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    detected_domain = models.ForeignKey(
        "wellness.WellnessDomain",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages",
    )
    sender_type = models.CharField(max_length=20, choices=SenderType.choices)
    text_content = EncryptedTextField()
    # Column kept for the ERD; audio is not stored (see NFR / privacy decision).
    audio_reference = models.CharField(max_length=255, blank=True)
    urgency_score = models.FloatField(null=True, blank=True)
    is_crisis = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "messages"
        ordering = ["created_at"]
        indexes = [models.Index(fields=["conversation", "created_at"])]

    def __str__(self):
        return f"Message {self.pk} ({self.sender_type})"
