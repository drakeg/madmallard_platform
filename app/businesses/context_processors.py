from django.conf import settings
from businesses.models import BRAND_PRESETS
from urllib.parse import urlencode


def tenant(request):
    current = getattr(request, "tenant", None)
    # Keep navigation inside the chosen site when previewing via ?tenant=.
    # This parameter is never used in production.
    preview_query = ""
    if (
        settings.DEBUG
        and current is not None
        and request.GET.get("tenant") == current.slug
    ):
        preview_query = "?" + urlencode({"tenant": current.slug})
    allowed_theme_keys = {key for key, _ in BRAND_PRESETS}
    theme_key = getattr(current, "theme_key", "default")
    if theme_key not in allowed_theme_keys:
        theme_key = "default"
    return {
        "tenant": current,
        "tenant_preview_query": preview_query,
        "tenant_theme_key": theme_key,
    }
