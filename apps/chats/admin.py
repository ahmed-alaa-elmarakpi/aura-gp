from django.contrib import admin

from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "mode", "started_at", "ended_at"]
    list_filter = ["mode"]
    search_fields = ["user__email"]
    date_hierarchy = "started_at"
    raw_id_fields = ["user"]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Metadata only: message text is private and deliberately not shown."""

    list_display = [
        "id",
        "conversation",
        "sender_type",
        "detected_domain",
        "urgency_score",
        "is_crisis",
        "created_at",
    ]
    list_filter = ["sender_type", "is_crisis", "detected_domain"]
    search_fields = ["conversation__user__email"]
    exclude = ["text_content"]
    raw_id_fields = ["conversation"]
