# Coding agent and contributor instructions

Follow the root README and the active [Agile backlog](docs/agile-delivery-plan.md).

1. Work in short branches/PRs against `main`; update Sprint/backlog state with evidence. Never mark an unmerged PR as Done.
2. Keep public tenant content isolated. For any tenant-bearing feature, test cross-tenant access, unpublished content, and editor permissions.
3. Protect customer data: never commit `.env`, `*.sqlite3`, backups, Terraform plan/state, credentials, or full connection strings.
4. Run relevant Django tests and `python3 -m unittest scripts.test_release_preflight`; validate Docker builds and the image's absence of secrets. Record whether checks were executed or not.
5. Avoid unapproved cost or destructive changes. No AWS Terraform apply/destroy, DNS updates, customer data overwrite, production restore, or deployment without explicit owner authorization.
6. The local Docker review stack uses port 8020 and an untracked `app/compose.local-review.yml`. Preserve its database and all other containers.
7. Check real CI results before merging. Repair failing checks; do not replace safety checks with status assertions.
8. For release work, use [the deployment and rollback runbook](docs/deployment-rollback-runbook.md) and note whether preflight, backups, live TLS/DNS, and recovery have actually been validated.
9. Keep README badges accurate and dynamic; use only technologies, workflows and version numbers verified from manifests and GitHub configuration. Do not hardcode passing state.
10. Prefer maintainable, responsive, white-label SMB features; retain required third-party attribution.
