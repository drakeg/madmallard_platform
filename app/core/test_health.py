from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(ALLOWED_HOSTS=["testserver"])
class HealthEndpointTests(TestCase):
    def test_liveness_does_not_query_database(self):
        with patch("businesses.middleware.Domain.objects") as domains:
            response = self.client.get(reverse("health_live"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"status": "ok"})
        self.assertEqual(response["Cache-Control"], "max-age=0, no-cache, no-store, must-revalidate, private")
        domains.assert_not_called()

    def test_readiness_success(self):
        response = self.client.get(reverse("health_ready"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"status": "ok"})

    def test_readiness_failure_returns_non_sensitive_503(self):
        with patch("core.health.connections") as connections:
            connections.__getitem__.side_effect = OperationalError("private DB hostname")
            response = self.client.get(reverse("health_ready"))
        self.assertEqual(response.status_code, 503)
        self.assertJSONEqual(response.content, {"status": "unavailable"})
        self.assertNotIn(b"private DB hostname", response.content)

    def test_health_checks_reject_post(self):
        for name in ("health_live", "health_ready"):
            with self.subTest(name=name):
                self.assertEqual(self.client.post(reverse(name)).status_code, 405)
