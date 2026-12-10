from django.conf import settings
import re

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

BRAND_PRESETS = (
    ("default", "Default"),
    ("adventures", "Mad Mallards Adventures"),
    ("personal_training", "Mad Mallard Personal Training"),
    ("solutions", "Mad Mallard Solutions"),
)

TEMPLATE_PRESETS = (
    ("default", "Default"),
    ("adventures", "Mad Mallards Adventures"),
    ("personal_training", "Mad Mallard Personal Training"),
    ("solutions", "Mad Mallard Solutions"),
)


class Business(models.Model):
    slug = models.SlugField(unique=True)
    public_name = models.CharField(max_length=120)
    legal_name = models.CharField(max_length=160, blank=True)
    tagline = models.CharField(max_length=240, blank=True)
    primary_domain = models.CharField(max_length=255, blank=True)
    theme_key = models.CharField(max_length=80, default="default", choices=BRAND_PRESETS)
    template_key = models.CharField(max_length=80, default="default", choices=TEMPLATE_PRESETS)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.public_name

def canonical_hostname(value):
    """Normalize an ASCII DNS hostname; URLs, ports, wildcards and paths are invalid."""
    if not isinstance(value, str):
        raise ValidationError("Enter a valid hostname.")
    hostname = value.strip().lower().rstrip(".")
    if not hostname or len(hostname) > 253:
        raise ValidationError("Enter a hostname between 1 and 253 characters.")
    if hostname != "localhost" and "." not in hostname:
        raise ValidationError("Use a fully qualified hostname or localhost.")
    labels = hostname.split(".")
    if any(
        not 1 <= len(label) <= 63 or
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
        for label in labels
    ):
        raise ValidationError("Use DNS labels containing letters, numbers or hyphens.")
    return hostname


class Domain(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="domains")
    hostname = models.CharField(max_length=255, unique=True)
    is_primary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("hostname"), name="unique_domain_hostname_ci"
            ),
            models.UniqueConstraint(
                fields=["business"], condition=Q(is_primary=True),
                name="unique_primary_domain_business",
            ),
        ]

    def clean(self):
        super().clean()
        self.hostname = canonical_hostname(self.hostname)
        # Query also protects older rows that have not been normalized yet.
        if Domain.objects.filter(hostname__iexact=self.hostname).exclude(pk=self.pk).exists():
            raise ValidationError({"hostname": "This hostname is already in use."})
        if (
            self.is_primary and self.business_id and
            Domain.objects.filter(
                business_id=self.business_id, is_primary=True
            ).exclude(pk=self.pk).exists()
        ):
            raise ValidationError({"is_primary": "This business already has a primary domain."})

    def save(self, *args, **kwargs):
        self.hostname = canonical_hostname(self.hostname)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.hostname


class BusinessMembership(models.Model):
    """Explicit assignment permitting an editor to work on one business."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="business_memberships"
    )
    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name="memberships"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "business"], name="unique_business_membership"
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.business}"
