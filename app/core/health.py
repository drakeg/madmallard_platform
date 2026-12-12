"""Minimal health endpoints. Responses never expose infrastructure details."""

from django.db import connections
from django.db.utils import DatabaseError, InterfaceError, OperationalError
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


@require_GET
@never_cache
def live(request):
    """Process can serve HTTP; intentionally does not touch the database."""
    return JsonResponse({"status": "ok"})


@require_GET
@never_cache
def ready(request):
    """The configured database can service queries; does not expose errors."""
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            if cursor.fetchone() != (1,):
                return JsonResponse({"status": "unavailable"}, status=503)
    except (DatabaseError, InterfaceError, OperationalError):
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})
