"""Centralized exception handling for consistent JSON API error responses."""

import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def _extract_error_code(exc: Exception, status_code: int) -> str:
    if isinstance(exc, APIException):
        code = getattr(exc, "default_code", None)
        if code:
            return str(code)
    status_map = {
        status.HTTP_400_BAD_REQUEST: "bad_request",
        status.HTTP_401_UNAUTHORIZED: "authentication_failed",
        status.HTTP_403_FORBIDDEN: "permission_denied",
        status.HTTP_404_NOT_FOUND: "not_found",
        status.HTTP_405_METHOD_NOT_ALLOWED: "method_not_allowed",
        status.HTTP_409_CONFLICT: "conflict",
    }
    return status_map.get(status_code, "api_error")


def _extract_message(data) -> str:
    if isinstance(data, dict):
        if "detail" in data:
            return str(data["detail"])
        if "non_field_errors" in data and data["non_field_errors"]:
            return str(data["non_field_errors"][0])
        for value in data.values():
            if isinstance(value, list) and value:
                return str(value[0])
            if isinstance(value, str):
                return value
    elif isinstance(data, list) and data:
        return str(data[0])
    return "Request failed."


def custom_exception_handler(exc, context):
    """Normalize DRF, Django validation, and DB integrity errors into a consistent JSON envelope."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        exc = ValidationError(detail=detail)

    response = exception_handler(exc, context)

    if response is not None:
        if isinstance(exc, Http404):
            code = "not_found"
            message = "The requested resource was not found."
            details = None
        else:
            code = _extract_error_code(exc, response.status_code)
            message = _extract_message(response.data)
            details = response.data if isinstance(response.data, (dict, list)) else None

        payload = {
            "error": {
                "code": code,
                "message": message,
            }
        }
        if details is not None and not (
            isinstance(details, dict) and list(details.keys()) == ["detail"]
        ):
            payload["error"]["details"] = details

        response.data = payload
        return response

    if isinstance(exc, IntegrityError):
        logger.warning("Database integrity error: %s", exc)
        return Response(
            {
                "error": {
                    "code": "conflict",
                    "message": "A record with these unique details already exists or violates a constraint.",
                }
            },
            status=status.HTTP_409_CONFLICT,
        )

    logger.exception("Unhandled API exception: %s", exc)
    return Response(
        {
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected internal error occurred.",
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
