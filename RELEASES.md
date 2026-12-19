# Releases and deployment notes

This repository uses pull requests for staged changes. **Merging code is not an authorization to deploy production infrastructure or migrate production data.**

## Release policy

- Review and green Django, Docker, Terraform, and release-preflight CI are required before a release candidate is accepted.
- Use semantic versioning when creating a tagged release. Keep test-only behavior and documentation changes in PRs without falsely claiming a production release.
- For any public release, record tag, commit SHA, image digest, migrations, deployment destination, backup recovery point, approval, monitoring verification, and rollback status.
- See [Deployment & rollback](docs/deployment-rollback-runbook.md).

## Unreleased

- **OPS-03** (PR pending): release preflight gate, tests and deployment/rollback runbook.
- **OPS-02** (PR #23): liveness/readiness endpoints, merged after green CI.
- **OPS-01 / TEST-01** (PR #22): SQLite backup verification and Docker CI smoke tests.
- **CMS-03** (PR #21): normalized tenant hostname validation.

No production release is claimed by this changelog.
