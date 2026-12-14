"""Serializers and validation for Doctor records."""

from rest_framework import serializers

from doctors.models import Doctor
from healthcare.validators import (
    normalize_optional_email,
    normalize_optional_unique_str,
    validate_clean_name,
    validate_phone_number,
)


class DoctorSerializer(serializers.ModelSerializer):
    """Serializer for creating, listing, updating, and retrieving Doctor records."""

    created_by = serializers.ReadOnlyField(source="created_by.id")
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    license_number = serializers.CharField(
        max_length=64, required=False, allow_blank=True, allow_null=True
    )

    class Meta:
        model = Doctor
        fields = (
            "id",
            "created_by",
            "name",
            "specialization",
            "email",
            "phone",
            "license_number",
            "experience_years",
            "hospital_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")

    def to_internal_value(self, data):
        if isinstance(data, dict):
            data = data.dict() if hasattr(data, "dict") else dict(data)
            for nullable_field in ("email", "license_number"):
                if data.get(nullable_field) == "":
                    data[nullable_field] = None
        return super().to_internal_value(data)

    def _validate_unique_ci(self, field_name: str, value: str | None, label: str) -> str | None:
        if not value:
            return None
        qs = Doctor.objects.filter(**{f"{field_name}__iexact": value})
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"A doctor with this {label} already exists.")
        return value

    def validate_name(self, value: str) -> str:
        return validate_clean_name(value, label="Doctor name")

    def validate_specialization(self, value: str) -> str:
        return validate_clean_name(value, label="Specialization")

    def validate_email(self, value: str | None) -> str | None:
        normalized = normalize_optional_email(value)
        return self._validate_unique_ci("email", normalized, "email")

    def validate_license_number(self, value: str | None) -> str | None:
        normalized = normalize_optional_unique_str(value)
        return self._validate_unique_ci("license_number", normalized, "license number")

    def validate_phone(self, value: str | None) -> str:
        return validate_phone_number(value)

    def validate_experience_years(self, value: int | None) -> int | None:
        if value is not None and (value < 0 or value > 80):
            raise serializers.ValidationError("Experience years must be between 0 and 80.")
        return value
