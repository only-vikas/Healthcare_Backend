"""Admin registration for Doctor model."""

from django.contrib import admin

from doctors.models import Doctor


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "specialization", "email", "license_number", "created_at")
    search_fields = ("name", "specialization", "email", "license_number", "hospital_name")
    list_filter = ("specialization", "created_at")
    readonly_fields = ("created_at", "updated_at")
