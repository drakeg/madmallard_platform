"""Configuration regression tests: production must fail closed."""
import os
import subprocess
import sys
from django.test import SimpleTestCase


class ProductionConfigurationTests(SimpleTestCase):
    def check_settings(self, **overrides):
        env = os.environ.copy()
        for key in ("DJANGO_SECRET_KEY", "DJANGO_ALLOWED_HOSTS", "DJANGO_DEBUG"):
            env.pop(key, None)
        env.update(overrides)
        return subprocess.run(
            [sys.executable, "-c", "import config.settings"],
            env=env, capture_output=True, text=True, check=False,
        )

    def test_production_requires_secret_key(self):
        result = self.check_settings(DJANGO_DEBUG="False",
                                     DJANGO_ALLOWED_HOSTS="example.com")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_requires_allowed_hosts(self):
        result = self.check_settings(DJANGO_DEBUG="False",
                                     DJANGO_SECRET_KEY="some-test-only-key")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_ALLOWED_HOSTS", result.stderr)

    def test_production_rejects_wildcard_hosts(self):
        result = self.check_settings(DJANGO_DEBUG="False",
                                     DJANGO_SECRET_KEY="some-test-only-key",
                                     DJANGO_ALLOWED_HOSTS="*")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Wildcard", result.stderr)

    def test_explicit_production_values_allow_startup(self):
        result = self.check_settings(DJANGO_DEBUG="False",
                                     DJANGO_SECRET_KEY="some-test-only-key",
                                     DJANGO_ALLOWED_HOSTS="example.com")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_local_development_defaults_are_available(self):
        result = self.check_settings(DJANGO_DEBUG="True")
        self.assertEqual(result.returncode, 0, result.stderr)
