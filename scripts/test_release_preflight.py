import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.release_preflight import parse_environment, validate_release, main


class ReleasePreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.backup = root / "backup.sqlite3"
        self.envfile = root / ".env"
        with sqlite3.connect(self.backup) as db:
            db.execute("CREATE TABLE django_migrations (id INTEGER PRIMARY KEY)")
            db.execute("INSERT INTO django_migrations VALUES (1)")
        self.host = "demo.example.com"
        self.config = {
            "DJANGO_DEBUG": "False",
            "DJANGO_SECRET_KEY": "a" * 60,
            "DJANGO_ALLOWED_HOSTS": self.host,
            "DJANGO_CSRF_TRUSTED_ORIGINS": "https://" + self.host,
            "DJANGO_SECURE_SSL_REDIRECT": "True",
            "DJANGO_SECURE_HSTS_SECONDS": "60",
        }

    def test_release_passes_valid_configuration_and_restore(self):
        self.assertEqual(validate_release(self.config, self.backup, self.host), [])

    def test_debug_and_weak_key_block_release(self):
        config = dict(self.config, DJANGO_DEBUG="True", DJANGO_SECRET_KEY="dev-only")
        errors = validate_release(config, self.backup, self.host)
        self.assertTrue(any("DJANGO_DEBUG" in error for error in errors))
        self.assertTrue(any("DJANGO_SECRET_KEY" in error for error in errors))
        self.assertNotIn("dev-only", str(errors))

    def test_missing_hostname_and_https_controls_block(self):
        config = dict(self.config, DJANGO_ALLOWED_HOSTS="*", DJANGO_CSRF_TRUSTED_ORIGINS="",
                      DJANGO_SECURE_SSL_REDIRECT="False", DJANGO_SECURE_HSTS_SECONDS="0")
        self.assertGreaterEqual(len(validate_release(config, self.backup, self.host)), 4)

    def test_invalid_public_hostname_is_rejected(self):
        for hostname in ("foo_bar.example.com", "-bad.example.com", "a..example.com", "localhost"):
            with self.subTest(hostname=hostname):
                errors = validate_release(self.config, self.backup, hostname)
                self.assertTrue(any("hostname" in error for error in errors))

    def test_old_or_corrupt_backup_blocks(self):
        old = datetime.now(timezone.utc).timestamp() - 48 * 3600
        os.utime(self.backup, (old, old))
        self.assertTrue(any("older than" in error for error in validate_release(
            self.config, self.backup, self.host)))
        self.backup.write_bytes(b"not a database")
        self.assertTrue(any("integrity" in error for error in validate_release(
            self.config, self.backup, self.host, max_backup_age_hours=72)))

    def test_parse_env_never_evaluates_shell(self):
        self.envfile.write_text(
            'DJANGO_SECRET_KEY="$(echo secret)"\nDJANGO_DEBUG=False\n'
            'export DJANGO_ALLOWED_HOSTS="demo.example.com"\n'
        )
        config = parse_environment(self.envfile)
        self.assertEqual(config["DJANGO_SECRET_KEY"], "$(echo secret)")
        self.assertEqual(config["DJANGO_ALLOWED_HOSTS"], self.host)

    def test_cli_passes_and_does_not_mutate_backup(self):
        self.envfile.write_text("".join(f"{key}={value}\n" for key, value in self.config.items()))
        snapshot = self.backup.read_bytes()
        result = main(["--env-file", str(self.envfile), "--backup", str(self.backup),
                       "--hostname", self.host])
        self.assertEqual(result, 0)
        self.assertEqual(self.backup.read_bytes(), snapshot)

    def test_cli_blocks_missing_file_without_secrets(self):
        with patch("builtins.print") as printer:
            result = main(["--env-file", str(self.envfile), "--backup",
                           str(self.backup), "--hostname", self.host])
        self.assertEqual(result, 1)
        self.assertNotIn(self.config["DJANGO_SECRET_KEY"], str(printer.call_args_list))


if __name__ == "__main__":
    unittest.main()
