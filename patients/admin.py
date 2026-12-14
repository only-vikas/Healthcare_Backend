"""Admin registration for Patient model."""

from django.contrib import admin

from patients.models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "age", "gender", "phone", "created_by", "created_at")
    search_fields = ("name", "email", "phone", "created_by__email")
    list_filter = ("gender", "blood_group", "created_at")
    readonly_fields = ("created_at", "updated_at")
