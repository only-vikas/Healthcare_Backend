"""URL routing for doctor management endpoints."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from doctors.views import DoctorViewSet

router = SimpleRouter()
router.register("", DoctorViewSet, basename="doctor")

urlpatterns = [
    path("", include(router.urls)),
]
