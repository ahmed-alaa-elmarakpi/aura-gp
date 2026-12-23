"""JSON versions of Django's 404 and 500 pages, for /api/ paths only."""

from django.http import JsonResponse
from django.views import defaults

from .exceptions import error_body


def api_not_found(request, exception=None):
    if request.path.startswith("/api/"):
        return JsonResponse(error_body("not_found", "Not found."), status=404)
    return defaults.page_not_found(request, exception)


def api_server_error(request):
    if request.path.startswith("/api/"):
        return JsonResponse(
            error_body("server_error", "Something went wrong on our side."), status=500
        )
    return defaults.server_error(request)
