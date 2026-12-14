"""API views for Patient-Doctor mappings."""

from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from mappings.models import PatientDoctorMapping
from mappings.serializers import MappingCreateSerializer, MappingReadSerializer
from patients.models import Patient


class MappingListCreateView(generics.ListCreateAPIView):
    """
    GET /api/mappings/  - List all mappings belonging to the authenticated user's patients.
    POST /api/mappings/ - Assign a doctor to a patient owned by the authenticated user.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            PatientDoctorMapping.objects.filter(patient__created_by=self.request.user)
            .select_related("patient", "doctor", "assigned_by")
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return MappingCreateSerializer
        return MappingReadSerializer

    def perform_create(self, serializer):
        serializer.save(assigned_by=self.request.user)


class MappingDetailView(APIView):
    """
    GET /api/mappings/<patient_id>/ - Retrieve all doctors assigned to a specific patient.
    DELETE /api/mappings/<id>/      - Remove a specific mapping by mapping ID.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, pk: int):
        patient = Patient.objects.filter(pk=pk).first()
        if patient is None:
            raise NotFound("Patient not found.")
        if patient.created_by_id != request.user.id:
            raise PermissionDenied(
                "You do not have permission to view mappings for this patient."
            )

        mappings = (
            PatientDoctorMapping.objects.filter(patient=patient)
            .select_related("patient", "doctor", "assigned_by")
        )
        serializer = MappingReadSerializer(mappings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk: int):
        mapping = (
            PatientDoctorMapping.objects.select_related("patient").filter(pk=pk).first()
        )
        if mapping is None:
            raise NotFound("Patient-doctor mapping not found.")
        if mapping.patient.created_by_id != request.user.id:
            raise PermissionDenied(
                "You do not have permission to delete this patient-doctor mapping."
            )

        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
