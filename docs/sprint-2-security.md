# Sprint 2 — Production settings safety gate

Status: implementation in review (SEC-01, partial). This is **not** a claim of production readiness.

## Local development

Use the existing isolated Docker Compose review stack with `DJANGO_DEBUG=True`, an environment-specific secret, and `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1`. The app's local development fallback key is for non-production use only. Do not expose the Django development server directly to the internet or LAN.

## Required production settings

- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY`: unique, high-entropy secret (never the example value or a key in git)
- `DJANGO_ALLOWED_HOSTS`: comma-separated, explicit canonical hostnames. `*` is rejected in production.
- `DJANGO_CSRF_TRUSTED_ORIGINS`: full HTTPS origins as needed for forms and cross-origin reverse-proxy behavior
- `DEFAULT_TENANT_SLUG`: valid active fallback tenant slug
- `DJANGO_TRUST_PROXY_SSL_HEADER=True` **only** when a trusted proxy strips user-supplied Forwarded headers and sets `X-Forwarded-Proto` accurately
- `DJANGO_SECURE_SSL_REDIRECT=True` after reverse-proxy HTTPS forwarding has been validated. Otherwise redirect loops may occur.
- `DJANGO_SECURE_HSTS_SECONDS`: start with a low value after HTTPS testing and gradually increase. Default is zero; enabling HSTS before TLS readiness could make sites inaccessible.

Production automatically marks session and CSRF cookies Secure. Neither the SSL redirect nor HSTS is activated automatically because the current Caddy/EC2 topology needs live verification first.

## Acceptance and verification

The new tests verify: missing secret, missing hostnames, wildcard hostnames, valid production config, and local development mode. CI sets **non-production** example credentials strictly for tests. On the final deployment host, additionally run:

```sh
DJANGO_DEBUG=False python manage.py check --deploy
```

Review every remaining warning; a passing application test suite alone is not a deployment security audit. Use separate deployment secrets/configuration, verify Caddy/TLS/proxy headers, enforce backups and collect operational logs before launch.

## Follow-up backlog

SEC-01 remains **In Progress** until HTTPS-proxy integration, HSTS/redirect, deployment checks and deployment runbook are validated. OPS-01 backup/restore drill and TEST-01 Docker image smoke test remain independently open. No AWS or DNS changes are authorized by this PR.
