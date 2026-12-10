# CMS-03 — Domain integrity and deployment notes

**Status:** In review. No production DNS or TLS changes.

The Django Domain model normalizes hostnames to lowercase, trims whitespace and final DNS dots, and rejects URL schemes, paths, ports, wildcards, underscores and invalid label characters. Localhost is allowed for the development preview.

A case-insensitive unique database constraint prevents any two tenants from claiming the same host. A conditional unique database constraint prevents more than one primary Domain row per Business. Model validation catches most collisions in Django Admin before submission; database constraints protect concurrent writes.

## Migration safety

Before migrating a deployed database:

1. Back up the existing database.
2. Inspect Domain rows, including duplicates that differ only in case or a final dot and multiple primary rows for one business.
3. Run `python manage.py migrate`. The data migration normalizes valid existing hostnames but **fails rather than silently deleting or assigning** conflicting rows.
4. If a conflict is reported, correct it explicitly, then retry. The application will not change DNS records.

This migration does not synchronize the legacy `Business.primary_domain` text field and does not guarantee each business has a primary domain. Those remain follow-up work before any production cutover.

## Verify

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test businesses.test_domain_integrity
python manage.py test
```

Local Docker preview continues to use port 8020 only when launched with the separately maintained local Compose file. Do not use Terraform apply or change real DNS as part of this change.
