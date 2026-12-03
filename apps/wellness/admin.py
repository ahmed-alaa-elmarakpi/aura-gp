from django.contrib import admin

from .models import UserExerciseLog, WellnessDomain, WellnessExercise


@admin.register(WellnessDomain)
class WellnessDomainAdmin(admin.ModelAdmin):
    list_display = ["domain_name"]
    search_fields = ["domain_name", "description"]


@admin.register(WellnessExercise)
class WellnessExerciseAdmin(admin.ModelAdmin):
    list_display = ["title", "domain", "category", "duration_seconds"]
    list_filter = ["category", "domain"]
    search_fields = ["title", "instructions"]


@admin.register(UserExerciseLog)
class UserExerciseLogAdmin(admin.ModelAdmin):
    list_display = ["user", "exercise", "completed_at", "post_exercise_rating"]
    list_filter = ["post_exercise_rating", "exercise__category"]
    search_fields = ["user__email", "exercise__title"]
    date_hierarchy = "completed_at"
    raw_id_fields = ["user"]
