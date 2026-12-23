"""One error format for the whole API.

Every error response looks like this:

    {
      "success": false,
      "error": {
        "code": "validation_error",      # stable, machine-readable
        "message": "Invalid input.",      # human-readable summary
        "details": {"email": ["..."]}     # field errors / extras, or null
      }
    }
"""

import math

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import set_rollback
from rest_framework_simplejwt.exceptions import InvalidToken


class InvalidCredentials(exceptions.APIException):
    """Wrong email/password. Deliberately vague so it doesn't reveal which accounts exist."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Invalid email or password."
    default_code = "invalid_credentials"


def error_body(code, message, details=None):
    return {
        "success": False,
        "error": {"code": code, "message": message, "details": details},
    }


def _message(detail):
    """A single readable string from whatever DRF put in `exc.detail`."""
    if isinstance(detail, dict):
        return str(detail.get("detail", "Request failed."))
    if isinstance(detail, list):
        return str(detail[0]) if detail else "Request failed."
    return str(detail)


def custom_exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    if not isinstance(exc, exceptions.APIException):
        return None  # unexpected error: let Django's 500 handler deal with it

    headers = {}
    if getattr(exc, "auth_header", None):
        headers["WWW-Authenticate"] = exc.auth_header
    if getattr(exc, "wait", None):
        headers["Retry-After"] = str(math.ceil(exc.wait))

    details = None
    if isinstance(exc, exceptions.ValidationError):
        code, message = "validation_error", "Invalid input."
        details = exc.detail
        if isinstance(details, list):  # error not tied to a field
            details = {"non_field_errors": details}
    elif isinstance(exc, exceptions.Throttled):
        code, message = "throttled", "Too many requests. Try again later."
        if exc.wait is not None:
            details = {"retry_after": math.ceil(exc.wait)}
    elif isinstance(exc, InvalidToken):
        code, message = "token_not_valid", _message(exc.detail)
    else:
        code, message = exc.default_code, _message(exc.detail)

    set_rollback()
    return Response(
        error_body(code, message, details),
        status=exc.status_code,
        headers=headers,
    )
