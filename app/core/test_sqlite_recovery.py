import os
import sqlite3
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from core.sqlite_recovery import RecoveryError, create_backup, verify_backup


class SQLiteRecoveryTests(SimpleTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.sqlite3"
        self.backup = self.root / "backup.sqlite3"
        with sqlite3.connect(self.source) as db:
            db.execute("CREATE TABLE django_migrations (id INTEGER PRIMARY KEY)")
            db.execute("INSERT INTO django_migrations(id) VALUES (1)")
            db.execute("CREATE TABLE app_records (id INTEGER PRIMARY KEY, title TEXT)")
            db.execute("INSERT INTO app_records VALUES (1, 'important')")
            db.commit()

    def test_backup_and_isolated_restore_preserve_records(self):
        result = create_backup(self.source, self.backup)
        self.assertEqual(result["integrity"], "ok")
        self.assertEqual(result["migration_count"], 1)
        self.assertEqual(verify_backup(self.backup)["table_count"], 2)
        with sqlite3.connect(self.backup) as db:
            self.assertEqual(
                db.execute("SELECT title FROM app_records").fetchone()[0],
                "important",
            )
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o600)

    def test_existing_backup_is_not_overwritten(self):
        self.backup.write_bytes(b"do not replace")
        with self.assertRaises(FileExistsError):
            create_backup(self.source, self.backup)
        self.assertEqual(self.backup.read_bytes(), b"do not replace")

    def test_invalid_backup_is_rejected(self):
        self.backup.write_text("not a database")
        with self.assertRaises(RecoveryError):
            verify_backup(self.backup)

    def test_missing_schema_is_rejected(self):
        empty = self.root / "other.sqlite3"
        with sqlite3.connect(empty) as db:
            db.execute("CREATE TABLE unrelated (id INTEGER)")
        with self.assertRaises(RecoveryError):
            verify_backup(empty)

    def test_symlink_destination_is_rejected(self):
        link = self.root / "link.sqlite3"
        link.symlink_to(self.source)
        with self.assertRaises(RecoveryError):
            create_backup(self.source, link)

    def test_source_file_remains_unchanged(self):
        create_backup(self.source, self.backup)
        with sqlite3.connect(self.source) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM app_records").fetchone()[0], 1)
