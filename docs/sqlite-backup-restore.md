# SQLite backup and recovery runbook (OPS-01)

**Last verified:** December 10, 2026, on the isolated MacBook Docker review environment. The 200 KB demonstration snapshot passed the restore drill and integrity check (16 tables, 24 migration entries). This does **not** demonstrate recovery of a public production instance.

## Scope and safety

This runbook applies only while this installation uses **SQLite**. The backup command uses SQLite's online backup API, which takes a transactionally consistent snapshot while the app continues running. **Do not** copy a live `db.sqlite3` file with `cp`; SQLite can have outstanding writes or WAL state.

Backups contain all site configuration and potentially personal information. The command creates a new output file with owner-only permissions (0600) and refuses to overwrite or follow an existing destination symlink. Save them to a secure location separate from the application machine; the local example directory is **not** an off-site backup or disaster recovery strategy.

## 1. Create an isolated backup

For the Mac Docker preview, use `~/madmallard-platform-local-test/app`:

```bash
mkdir -p db-backups
docker compose -p madmallard-review -f compose.local-review.yml run --rm --no-deps web \
  python manage.py backup_sqlite --output /app/db-backups/snapshot-YYYYMMDD-HHMM.sqlite3
```

Choose a **new** filename each time. Running the command twice with the same path fails safely. The repository excludes `app/db-backups/` from Git. Do not place secrets or backup files inside a container image or public web root.

## 2. Verify a restore without replacing live data

```bash
docker compose -p madmallard-review -f compose.local-review.yml run --rm --no-deps web \
  python manage.py verify_sqlite_backup --path /app/db-backups/snapshot-YYYYMMDD-HHMM.sqlite3
```

The verification tool copies the snapshot into a private, automatically removed temporary SQLite database. It checks `PRAGMA integrity_check`, Django migration-table presence, number of tables and migration entries. It never overwrites the running database.

**What is not verified:** complete business data semantics, external assets/files, application secrets, domain routing, backups of S3 data, or startup under a production TLS proxy. Include those in the full disaster recovery drill before onboarding paying customers.

## 3. Restore a lost or damaged installation (manual operator procedure)

1. Stop the application and confirm there are no active database writers.
2. Make a separate copy of the damaged/current DB and any WAL/SHM sidecars for incident analysis.
3. Verify the selected snapshot with the command above. Confirm it is the intended recovery point and is protected from unauthorized access.
4. Restore the verified snapshot to a **new** standalone destination. The application must remain stopped and its DB path must not be written during the operation. For example, with Python's `sqlite3` API, use `source.backup(destination)` and verify `PRAGMA integrity_check`.
5. After preserving the damaged database, move the restored DB into the application's configured database path with correct ownership and mode. Ensure no stale `-wal` or `-shm` sidecars are mixed with the new DB.
6. Start Django and run `python manage.py check`, `python manage.py showmigrations`, a tenant-aware smoke test for each business, and a login/permission check. Do not consider service restored until the owner approves the recovery.
7. Record snapshot timestamp, data gap/recovery point, application version, operator, and incident outcome.

Do not use a snapshot produced by a **newer** schema against an older application version without checking migration compatibility. Document the recovery time and test it on a disposable instance before relying on it for real customers.

## 4. Planned operating policy

- Run scheduled backups and retain at least multiple historical recovery points; schedule and retention must be chosen based on actual business requirements.
- Encrypt and copy snapshots to separate storage (e.g. a protected private object bucket). Avoid logging records or passwords.
- Monitor backup success and run automated restore verification regularly; perform a quarterly manual full recovery drill.
- Verify database restore, media assets, application configuration, tenant domains, and authentication separately.
- Define RPO/RTO with the customer before representing the platform as production ready.

## Development verification

```bash
docker compose -p madmallard-review -f compose.local-review.yml run --rm --no-deps web python manage.py test
docker compose -p madmallard-review -f compose.local-review.yml run --rm --no-deps web python manage.py check
```

The `docker-smoke` GitHub Actions job builds the application image and runs Django checks/tests inside the image, catching packaging failures that host-only tests may miss.
