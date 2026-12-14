"""API views for Doctor management."""

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from doctors.models import Doctor
from doctors.serializers import DoctorSerializer


class DoctorViewSet(viewsets.ModelViewSet):
    """CRUD operations for doctor records accessible to authenticated users."""

    serializer_class = DoctorSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Doctor.objects.select_related("created_by").all()
        specialization = self.request.query_params.get("specialization")
        search = self.request.query_params.get("search")

        if specialization:
            queryset = queryset.filter(specialization__icontains=specialization.strip())
        if search:
            term = search.strip()
            queryset = queryset.filter(
                Q(name__icontains=term)
                | Q(specialization__icontains=term)
                | Q(hospital_name__icontains=term)
            )
        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
