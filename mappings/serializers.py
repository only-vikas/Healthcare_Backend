"""Serializers for Patient-Doctor mappings."""

from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from doctors.models import Doctor
from mappings.models import PatientDoctorMapping
from patients.models import Patient


class PatientSummarySerializer(serializers.ModelSerializer):
    """Compact patient summary embedded in mapping responses."""

    class Meta:
        model = Patient
        fields = ("id", "name", "age", "gender")


class DoctorSummarySerializer(serializers.ModelSerializer):
    """Compact doctor summary embedded in mapping responses."""

    class Meta:
        model = Doctor
        fields = (
            "id",
            "name",
            "specialization",
            "email",
            "phone",
            "license_number",
            "hospital_name",
        )


class MappingReadSerializer(serializers.ModelSerializer):
    """Detailed read representation of a Patient-Doctor assignment."""

    patient = PatientSummarySerializer(read_only=True)
    doctor = DoctorSummarySerializer(read_only=True)
    assigned_by = serializers.ReadOnlyField(source="assigned_by.id")

    class Meta:
        model = PatientDoctorMapping
        fields = ("id", "patient", "doctor", "notes", "assigned_by", "assigned_at")
        read_only_fields = fields


class MappingCreateSerializer(serializers.ModelSerializer):
    """Validates and creates a Patient-Doctor assignment."""

    patient = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.all(),
        error_messages={"does_not_exist": "Patient with ID {pk_value} does not exist."},
    )
    doctor = serializers.PrimaryKeyRelatedField(
        queryset=Doctor.objects.all(),
        error_messages={"does_not_exist": "Doctor with ID {pk_value} does not exist."},
    )

    class Meta:
        model = PatientDoctorMapping
        fields = ("id", "patient", "doctor", "notes")
        read_only_fields = ("id",)

    def to_internal_value(self, data):
        if isinstance(data, dict):
            data = data.dict() if hasattr(data, "dict") else dict(data)
            if "patient" not in data and "patient_id" in data:
                data["patient"] = data["patient_id"]
            if "doctor" not in data and "doctor_id" in data:
                data["doctor"] = data["doctor_id"]
        return super().to_internal_value(data)

    def validate(self, attrs: dict) -> dict:
        request = self.context.get("request")
        patient = attrs["patient"]
        doctor = attrs["doctor"]

        if request is not None and patient.created_by_id != request.user.id:
            raise PermissionDenied(
                "You do not have permission to assign doctors to this patient."
            )

        if PatientDoctorMapping.objects.filter(patient=patient, doctor=doctor).exists():
            raise serializers.ValidationError(
                "This doctor is already assigned to the selected patient."
            )

        return attrs

    def to_representation(self, instance):
        return MappingReadSerializer(instance, context=self.context).data
