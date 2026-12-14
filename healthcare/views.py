"""Core project-level health check and fallback JSON error views."""

import logging

from django.db import DatabaseError, connections
from django.http import JsonResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class ApiRootView(APIView):
    """Service overview and discoverable API endpoint directory."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(
            {
                "service": "Healthcare Backend API",
                "status": "running",
                "endpoints": {
                    "health": reverse("health-check", request=request),
                    "auth": {
                        "register": reverse("auth-register", request=request),
                        "login": reverse("auth-login", request=request),
                        "token_refresh": reverse("auth-token-refresh", request=request),
                        "profile": reverse("auth-profile", request=request),
                    },
                    "patients": reverse("patient-list", request=request),
                    "doctors": reverse("doctor-list", request=request),
                    "mappings": reverse("mapping-list-create", request=request),
                },
            },
            status=status.HTTP_200_OK,
        )


class HealthCheckView(APIView):
    """Lightweight readiness endpoint checking application and PostgreSQL connectivity."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connections["default"].cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
        except DatabaseError as exc:
            logger.error("Health check database failure: %s", exc)
            return Response(
                {"status": "error", "database": "unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(
            {"status": "ok", "database": "connected"},
            status=status.HTTP_200_OK,
        )


def json_404_handler(request, exception=None):
    return JsonResponse(
        {
            "error": {
                "code": "not_found",
                "message": "The requested endpoint was not found.",
            }
        },
        status=404,
    )


def json_500_handler(request):
    return JsonResponse(
        {
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected internal error occurred.",
            }
        },
        status=500,
    )
