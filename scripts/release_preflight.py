#!/usr/bin/env python3
"""Read-only deployment preflight. This command NEVER deploys or changes DNS.

For a proposed HTTPS production deployment, validate explicit Django settings,
a recent verified SQLite backup, and the expected public hostname. Do not print
secret values or include the env file in PRs.
"""

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from core.sqlite_recovery import RecoveryError, verify_backup  # noqa: E402


def parse_environment(path):
    """Read KEY=VALUE lines from a private Django env file, without shell eval."""
    config = {}
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            raise ValueError(f"Invalid environment entry at line {number}")
        name, value = line.split("=", 1)
        name = name.strip()
        if name not in {
            "DJANGO_SECRET_KEY", "DJANGO_DEBUG", "DJANGO_ALLOWED_HOSTS",
            "DJANGO_CSRF_TRUSTED_ORIGINS", "DJANGO_SECURE_SSL_REDIRECT",
            "DJANGO_SECURE_HSTS_SECONDS", "DJANGO_TRUST_PROXY_SSL_HEADER",
        }:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        config[name] = value
    return config


def validate_release(config, backup_path, hostname, max_backup_age_hours=24, now=None):
    """Return actionable errors, never secrets; no mutations or external calls."""
    errors = []
    expected = hostname.strip().lower().rstrip(".")
    try:
        parsed = urlsplit("https://" + expected)
        if (
            parsed.hostname != expected or parsed.port is not None or
            not expected or "/" in expected or "*" in expected or
            expected in {"localhost", "127.0.0.1"} or "." not in expected or
            len(expected) > 253 or any(
                not 1 <= len(label) <= 63 or
                not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
                for label in expected.split(".")
            )
        ):
            errors.append("Expected hostname must be a public DNS hostname.")
    except ValueError:
        errors.append("Expected hostname is invalid.")

    if config.get("DJANGO_DEBUG", "").lower() not in ("false", "0"):
        errors.append("DJANGO_DEBUG must explicitly be False.")
    secret = config.get("DJANGO_SECRET_KEY", "")
    if len(secret) < 32 or secret.lower().startswith(("change-me", "dev-only", "generate-")):
        errors.append("DJANGO_SECRET_KEY must be at least 32 characters and not a known placeholder.")

    hosts = {
        item.strip().lower()
        for item in config.get("DJANGO_ALLOWED_HOSTS", "").split(",")
        if item.strip()
    }
    if "*" in hosts or expected not in hosts:
        errors.append("DJANGO_ALLOWED_HOSTS must explicitly include the expected hostname without '*'.")
    origins = {
        item.strip().lower().rstrip("/")
        for item in config.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
        if item.strip()
    }
    if "https://" + expected not in origins:
        errors.append("DJANGO_CSRF_TRUSTED_ORIGINS must include https://<expected-hostname>.")
    if config.get("DJANGO_SECURE_SSL_REDIRECT", "").lower() not in ("true", "1"):
        errors.append("DJANGO_SECURE_SSL_REDIRECT must be True after TLS proxy validation.")
    try:
        hsts = int(config.get("DJANGO_SECURE_HSTS_SECONDS", "0"))
    except ValueError:
        hsts = 0
    if hsts < 1:
        errors.append("Enable a tested, nonzero DJANGO_SECURE_HSTS_SECONDS for public launch.")

    backup = Path(backup_path).expanduser()
    if not backup.is_file():
        errors.append("A verified backup file must exist before release.")
    else:
        age = ((now or datetime.now(timezone.utc)).timestamp() - backup.stat().st_mtime) / 3600
        if age < -0.1 or age > max_backup_age_hours:
            errors.append(f"Backup must be no older than {max_backup_age_hours} hours.")
        try:
            verify_backup(backup)
        except (RecoveryError, OSError, ValueError):
            errors.append("Backup failed the isolated restore/integrity verification.")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", required=True, type=Path, help="Local, private environment file")
    parser.add_argument("--backup", required=True, type=Path, help="Previously created SQLite backup")
    parser.add_argument("--hostname", required=True, help="Expected public DNS hostname")
    parser.add_argument("--max-backup-age-hours", type=int, default=24)
    args = parser.parse_args(argv)
    if args.max_backup_age_hours < 1:
        parser.error("--max-backup-age-hours must be positive")
    try:
        config = parse_environment(args.env_file)
    except (OSError, ValueError) as exc:
        print(f"BLOCKED: Cannot read deployment configuration ({type(exc).__name__}).")
        return 1
    errors = validate_release(config, args.backup, args.hostname, args.max_backup_age_hours)
    if errors:
        print("DEPLOYMENT BLOCKED — read-only preflight did not pass:")
        for error in errors:
            print(f" - {error}")
        return 1
    print("Preflight checks passed: explicit settings, hostname, and recent restored SQLite backup.")
    print("This does NOT deploy infrastructure or prove proxy/TLS/DNS is configured correctly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
