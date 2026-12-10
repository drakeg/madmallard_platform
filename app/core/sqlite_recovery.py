"""Consistent SQLite backups and isolated restore verification.

Never restore over a running application's database. These helpers only create
new database files, using SQLite's online backup API for consistent snapshots.
"""

import os
import sqlite3
import tempfile
from pathlib import Path


class RecoveryError(ValueError):
    pass


def _check_sqlite_path(path):
    db = Path(path).expanduser().resolve(strict=True)
    if not db.is_file() or not db.stat().st_size:
        raise RecoveryError("SQLite database file is missing or empty.")
    with db.open("rb") as handle:
        signature = handle.read(16)
    if signature != b"SQLite format 3\x00":
        raise RecoveryError("File is not a SQLite database.")
    return db


def verify_backup(path):
    """Restore into a private temporary DB and confirm integrity and schema."""
    backup = _check_sqlite_path(path)
    with tempfile.TemporaryDirectory(prefix="mm-sqlite-restore-") as directory:
        scratch = Path(directory) / "restored.sqlite3"
        with sqlite3.connect(f"file:{backup}?mode=ro", uri=True) as source:
            with sqlite3.connect(scratch) as destination:
                source.backup(destination)
                result = destination.execute("PRAGMA integrity_check").fetchone()[0]
                if result != "ok":
                    raise RecoveryError(f"SQLite integrity check failed: {result}")
                tables = {
                    row[0] for row in destination.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
                if "django_migrations" not in tables:
                    raise RecoveryError("Not a migrated Django SQLite database.")
                return {
                    "integrity": result,
                    "table_count": len(tables),
                    "migration_count": destination.execute(
                        "SELECT COUNT(*) FROM django_migrations"
                    ).fetchone()[0],
                }


def create_backup(source_path, destination_path):
    source = _check_sqlite_path(source_path)
    output = Path(destination_path).expanduser().absolute()
    if output.is_symlink() or source == output.resolve():
        raise RecoveryError("Backup destination must not be a symlink or the source.")
    if not output.parent.is_dir():
        raise RecoveryError("Backup destination directory does not exist.")
    # Exclusive creation avoids replacing existing backups and accidental data loss.
    descriptor = os.open(str(output), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    try:
        with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as connection:
            with sqlite3.connect(output) as backup:
                connection.backup(backup)
        result = verify_backup(output)
        return result
    except Exception:
        output.unlink(missing_ok=True)
        raise
