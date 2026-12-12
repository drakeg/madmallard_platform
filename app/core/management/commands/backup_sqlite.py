from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.sqlite_recovery import RecoveryError, create_backup


class Command(BaseCommand):
    help = "Create a consistent, verified SQLite backup without replacing existing files."

    def add_arguments(self, parser):
        parser.add_argument("--output", required=True, help="New backup file path")

    def handle(self, *args, **options):
        database = settings.DATABASES["default"]
        if database["ENGINE"] != "django.db.backends.sqlite3":
            raise CommandError("Only SQLite databases are supported.")
        try:
            result = create_backup(database["NAME"], options["output"])
        except (RecoveryError, OSError, ValueError) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(
            self.style.SUCCESS(
                f"Backup verified: {result['table_count']} tables, "
                f"{result['migration_count']} migrations; integrity ok."
            )
        )
