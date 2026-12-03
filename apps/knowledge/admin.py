from django.contrib import admin
from django.contrib.auth import get_user_model

from .models import KnowledgeResource


@admin.register(KnowledgeResource)
class KnowledgeResourceAdmin(admin.ModelAdmin):
    list_display = ["title", "domain", "admin", "verified_source", "vector_sync_status", "updated_at"]
    list_filter = ["domain", "vector_sync_status"]
    search_fields = ["title", "verified_source", "content_text"]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "admin":
            User = get_user_model()
            kwargs["queryset"] = User.objects.filter(role=User.Role.ADMIN)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
