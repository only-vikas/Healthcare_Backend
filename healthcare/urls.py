"""URL configuration for healthcare project."""

from django.contrib import admin
from django.urls import include, path

from healthcare.views import ApiRootView, HealthCheckView

urlpatterns = [
    path("", ApiRootView.as_view(), name="api-root"),
    path("admin/", admin.site.urls),
    path("api/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/auth/", include("accounts.urls")),
    path("api/patients/", include("patients.urls")),
    path("api/doctors/", include("doctors.urls")),
    path("api/mappings/", include("mappings.urls")),
]

handler404 = "healthcare.views.json_404_handler"
handler500 = "healthcare.views.json_500_handler"
