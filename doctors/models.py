"""Doctor database model."""

from django.conf import settings
from django.db import models


class Doctor(models.Model):
    """Represents a medical practitioner registered in the system."""

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="doctors",
    )
    name = models.CharField(max_length=150)
    specialization = models.CharField(max_length=120, db_index=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    license_number = models.CharField(max_length=64, unique=True, null=True, blank=True)
    experience_years = models.PositiveSmallIntegerField(null=True, blank=True)
    hospital_name = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"Dr. {self.name} ({self.specialization})"
