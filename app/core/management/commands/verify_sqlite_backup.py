from django.core.management.base import BaseCommand, CommandError

from core.sqlite_recovery import RecoveryError, verify_backup


class Command(BaseCommand):
    help = "Restore a SQLite backup to temporary isolated storage and verify integrity."

    def add_arguments(self, parser):
        parser.add_argument("--path", required=True, help="Backup file path")

    def handle(self, *args, **options):
        try:
            result = verify_backup(options["path"])
        except (RecoveryError, OSError, ValueError) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(
            self.style.SUCCESS(
                f"Restore drill passed: {result['table_count']} tables, "
                f"{result['migration_count']} migrations; integrity ok."
            )
        )
