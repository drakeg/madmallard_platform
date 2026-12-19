# Deployment, preflight and rollback runbook — OPS-03

**Status (2026-12-18):** Application and local preflight checks implemented; **not** approved for public deployment. No DNS, AWS resources, costs, or production customer data are authorized by this document.

## Release responsibilities and boundaries

- **Owner:** authorizes paid infrastructure, production DNS cutover, production release, and any restoration that loses later writes.
- **Engineer:** prepares reviewable PR, obtains passing CI and tests, produces backup, validates preflight and rollout, records exact commit, migrates data only under release authorization.
- **Rollback approver:** owner or delegated on-call operator; records incident, chosen target SHA and data recovery point.
- This repository supports local Docker, optional AWS Terraform infrastructure, and Caddy TLS. An AWS deployment **does not happen** from merging code or running preflight.

## Gate A — code and change review

1. Verify branch protection/required reviews and GitHub CI (Django tests, Docker image build, Terraform validate). Never claim "pass" from a queued or missing check.
2. Review all changed dependencies and migrations; compare database schema changes and rollback compatibility before approval.
3. Confirm any feature flags, domain-to-tenant mappings, tenant permissions, CSRF handling and production secret storage are understood.
4. Identify release commit SHA and immutable image digest; capture previous release SHA/image digest for rollback.
5. Create a change record with who approved it, expected cost, target environment, URL, maintenance window, and rollback owner.

## Gate B — persistent data and settings

1. Back up the **actual target** SQLite database using Django `backup_sqlite`, not `cp` of a live database; verify with `verify_sqlite_backup`. Copy backups to encrypted, access-controlled off-host storage and record exact recovery point. See [SQLite recovery](sqlite-backup-restore.md).
2. Check schema migrations for reversibility and rehearse with a **disposable restored backup**; never first test a destructive migration in production.
3. Supply production secrets separately from Git and Docker images: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, precise `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS), SSL redirect/HSTS values and tenancy settings.
4. Run the **read-only preflight** from the repository root, using a private env file and the verified backup:

   ```bash
   python3 scripts/release_preflight.py \
     --env-file /secure/path/production.env \
     --backup /secure/path/backup-YYYYMMDD.sqlite3 \
     --hostname example.com
   ```

   The preflight refuses missing/weak secrets, DEBUG=True, wildcard/mismatched hostnames, missing HTTPS origin/redirect/HSTS, stale/corrupt backups, and does not print secret values. It makes no network calls or resource changes. It **cannot** prove DNS, Caddy, proxy headers or actual certificate issuance. The default backup freshness limit is 24 hours.

5. Review `python manage.py check --deploy` **inside the final production configuration**. Some settings may be behind a reverse proxy: verify forwarded HTTPS headers cannot be spoofed and redirect loops do not occur.
6. Check filesystem permissions, backup retention and encryption, media storage, baseline hardening, credentials and least-privilege access. Never copy an unencrypted backup into a public CI artifact.

## Gate C — infrastructure change preview (manual / approved)

Review Terraform changes in a non-production environment first. Do not use `make tf-apply` until the owner explicitly authorizes costs and changes.

```bash
terraform -chdir=terraform/environments/prod fmt -check -recursive
terraform -chdir=terraform/environments/prod init -backend=false
terraform -chdir=terraform/environments/prod validate
# Against a properly configured, authorized backend, review a plan; never apply blindly:
terraform -chdir=terraform/environments/prod plan -out=/secure/private/location/release.tfplan
terraform -chdir=terraform/environments/prod show /secure/private/location/release.tfplan
```

**Important:** The `plan` can contact cloud resources, and plan files can contain secrets. Use an explicitly authorized account and private directory. Do not commit or upload plans. An `init -backend=false` validation is not equivalent to a real production state-backed plan. The published Terraform templates may require additional environment configuration and a working SSM association before deployment.

Before making a DNS cutover, confirm registrar/DNS ownership, A/AAAA records, Caddy/Let's Encrypt reachability and valid certificates, forwarding to the Django container, correct Host/CSRF handling, and cost ownership. DNS changes require owner approval and a separately verified reversal plan.

## Gate D — controlled application rollout

1. Put the deployment into maintenance/change control if required, and verify the latest snapshot/recovery point is complete.
2. Prepare the exact tagged image/build matching the approved commit, with persistent database and static storage **outside** the image and with a private Docker network.
3. Run schema migrations in the designated deployment workflow. Stop on any migration error; do not blindly retry with a different schema.
4. Start the approved application version; verify the service is binding only to expected ports.
5. From the approved network, run `/health/live/` and `/health/ready/`; success is 200 JSON `{"status":"ok"}`. Check representative tenant homepages and published pages on their **real** domains, that unknown domains do not leak tenant data, and that Django admin login and tenant-scoped editor permissions work. Check HTTPS certificate details and Caddy logs.
6. Monitor logs, response errors, database health and customer-impacting workflows. Record approved release SHA, migration versions, tested endpoints, time and approver.

A local `runserver` container (port 8020) is a review environment, **not** a production rollout. Do not expose it publicly.

## Gate E — application rollback

If readiness, tenant isolation, data integrity or business workflows fail:

1. Stop traffic or route back to the **last known-good** application image/revision; preserve error logs and the current database for investigation.
2. Determine whether the deployed migrations are backward-compatible with the previous application binary. If compatible, roll back the image while leaving the database schema in place.
3. If migrations are **not** backward-compatible, choose a reviewed schema rollback or full backup restoration. A DB restore **discards writes since the snapshot**, so the owner must explicitly authorize the chosen recovery point and customer-impacting data loss.
4. For snapshot recovery, stop all DB writers, use the [isolated-restore runbook](sqlite-backup-restore.md), preserve current files including WAL/SHM for forensics, and never mix stale sidecar files with the restored database.
5. If changes included Terraform, DNS or TLS, roll those back **separately** using reviewed plans and the provider-specific approach. Do not automatically run `terraform destroy`.
6. Recheck both health endpoints, individual tenant domains, authenticated admin, migrations, and representative content. Record incident outcome and the restored data timestamp.

## Gate F — release documentation and handoff

- Record actual CI URLs, reviewed PR, release SHA, image digest, Terraform plan summary, target environment, migration list, backup location (without credentials), DNS/TLS verification, smoke tests, rollback result and operator sign-off.
- Update `RELEASES.md` and the current Sprint review. Close issues only with verified acceptance; put partial work or failed checks back into the backlog.
- Maintain an incident/defect backlog and validate recovery procedures on a schedule.

## Outstanding production blockers

1. **SEC-01:** Production Caddy/TLS and reverse proxy headers have not been validated on a real deployment.
2. **OPS-01 follow-up:** Off-host encrypted retention and full restore (media/configuration) need an operational trial.
3. **OPS-03:** This runbook is a documented procedure and automated read-only preflight; a full authorized deployment and rollback exercise remains outstanding.
4. **Tenant fallback:** Current middleware can serve the default tenant on an unknown valid host. Require a deliberate, tested policy before serving paying customers with multiple real domains.
5. **Database durability:** SQLite single-instance operation is acceptable for review but needs capacity and backup policy before production.

**No deployment or cloud resources are changed by this PR.**
