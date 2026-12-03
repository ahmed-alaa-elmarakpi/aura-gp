from django.contrib import admin

from .models import MoodLog


@admin.register(MoodLog)
class MoodLogAdmin(admin.ModelAdmin):
    """Notes are private and deliberately not shown."""

    list_display = ["user", "mood_score", "emotion_tag", "logged_at"]
    list_filter = ["mood_score", "emotion_tag"]
    search_fields = ["user__email", "emotion_tag"]
    date_hierarchy = "logged_at"
    exclude = ["notes"]
    raw_id_fields = ["user"]
