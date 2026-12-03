from django.contrib import admin

from .models import CrisisHotline


@admin.register(CrisisHotline)
class CrisisHotlineAdmin(admin.ModelAdmin):
    list_display = [
        "organization_name",
        "region_code",
        "phone_number",
        "availability_hours",
        "is_active",
    ]
    list_filter = ["is_active", "region_code"]
    search_fields = ["organization_name", "region_code", "phone_number"]
