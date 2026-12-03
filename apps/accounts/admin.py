from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import AssessmentResponse, DynamicProfile, TrustedContact, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-created_at"]
    list_display = ["email", "full_name", "age", "role", "is_active", "created_at"]
    list_filter = ["role", "is_active", "is_staff"]
    search_fields = ["email", "full_name"]
    readonly_fields = ["created_at", "last_login"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "age", "role")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "created_at")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "full_name", "age", "role", "password1", "password2"),
        }),
    )


@admin.register(DynamicProfile)
class DynamicProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "onboarding_skipped", "updated_at"]
    list_filter = ["onboarding_skipped"]
    search_fields = ["user__email", "user__full_name"]
    raw_id_fields = ["user"]


@admin.register(AssessmentResponse)
class AssessmentResponseAdmin(admin.ModelAdmin):
    list_display = ["user", "question_code", "answer_score", "submitted_at"]
    list_filter = ["question_code"]
    search_fields = ["user__email", "question_code"]
    raw_id_fields = ["user"]


@admin.register(TrustedContact)
class TrustedContactAdmin(admin.ModelAdmin):
    list_display = ["user", "contact_name", "relationship", "is_primary"]
    list_filter = ["is_primary", "relationship"]
    search_fields = ["user__email", "contact_name"]
    raw_id_fields = ["user"]
