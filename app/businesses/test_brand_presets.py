from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from businesses.models import Business


@override_settings(ALLOWED_HOSTS=["testserver"], DEFAULT_TENANT_SLUG="brand")
class BrandPresetTests(TestCase):
    def setUp(self):
        self.business = Business.objects.create(
            slug="brand", public_name="Example Business", is_active=True,
            theme_key="solutions", template_key="solutions",
        )

    def test_supported_preset_renders_matching_homepage(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="theme-solutions"')
        self.assertContains(response, "Technology, ")

    def test_unknown_template_and_theme_use_safe_default(self):
        # Simulate a legacy database row; no untrusted template path is loaded.
        Business.objects.filter(pk=self.business.pk).update(
            theme_key="../unsafe", template_key="../../settings"
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="theme-default"')
        self.assertContains(response, "Example Business")
        self.assertNotContains(response, "theme-../unsafe")

    def test_model_validation_rejects_unknown_preset(self):
        self.business.template_key = "unknown"
        with self.assertRaises(ValidationError):
            self.business.full_clean()

    def test_superuser_admin_uses_preset_select_fields(self):
        user = get_user_model().objects.create_superuser(
            username="preset-admin", password="test-only", email="admin@example.com"
        )
        self.client.force_login(user)
        response = self.client.get(
            reverse("admin:businesses_business_change", args=[self.business.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<select name="theme_key"', html=False)
        self.assertContains(response, '<select name="template_key"', html=False)
        self.assertContains(response, "Mad Mallards Adventures")
        self.assertContains(response, "Mad Mallard Solutions")
