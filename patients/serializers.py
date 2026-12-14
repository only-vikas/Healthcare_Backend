"""Serializers and domain validation for Patient records."""

from datetime import date

from django.utils import timezone
from rest_framework import serializers

from healthcare.validators import (
    normalize_optional_email,
    validate_clean_name,
    validate_phone_number,
)
from patients.models import BloodGroupChoices, GenderChoices, Patient


class PatientSerializer(serializers.ModelSerializer):
    """Serializer for creating, reading, and updating Patient records."""

    created_by = serializers.ReadOnlyField(source="created_by.id")
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = Patient
        fields = (
            "id",
            "created_by",
            "name",
            "age",
            "date_of_birth",
            "gender",
            "email",
            "phone",
            "address",
            "blood_group",
            "medical_history",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")

    def to_internal_value(self, data):
        if isinstance(data, dict):
            data = data.dict() if hasattr(data, "dict") else dict(data)
            if isinstance(data.get("gender"), str):
                gender_map = {choice.lower(): choice for choice in GenderChoices.values}
                raw_gender = data["gender"].strip().lower()
                if raw_gender in gender_map:
                    data["gender"] = gender_map[raw_gender]
                else:
                    data["gender"] = data["gender"].strip()
            if isinstance(data.get("blood_group"), str):
                data["blood_group"] = data["blood_group"].strip().upper()
            if data.get("email") == "":
                data["email"] = None
        return super().to_internal_value(data)

    def validate_name(self, value: str) -> str:
        return validate_clean_name(value, label="Patient name")

    def validate_age(self, value: int | None) -> int | None:
        if value is not None and (value < 0 or value > 150):
            raise serializers.ValidationError("Age must be between 0 and 150.")
        return value

    def validate_date_of_birth(self, value: date | None) -> date | None:
        if value is not None:
            today = timezone.localdate()
            if value > today:
                raise serializers.ValidationError("Date of birth cannot be in the future.")
            if (today.year - value.year) > 150:
                raise serializers.ValidationError("Date of birth cannot be more than 150 years ago.")
        return value

    def validate_email(self, value: str | None) -> str | None:
        return normalize_optional_email(value)

    def validate_phone(self, value: str | None) -> str:
        return validate_phone_number(value)

    def validate_blood_group(self, value: str | None) -> str:
        if not value:
            return ""
        if value not in BloodGroupChoices.values:
            raise serializers.ValidationError(
                f"Blood group must be one of: {', '.join(BloodGroupChoices.values)}."
            )
        return value
