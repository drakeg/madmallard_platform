# Health checks and monitoring — OPS-02

## HTTP endpoints

| Path | Meaning | Success | Failure |
| --- | --- | --- | --- |
| `/health/live/` | Django process can respond to HTTP | 200, `{"status":"ok"}` | Service unavailable / connection failed |
| `/health/ready/` | Django process can query its configured database | 200, `{"status":"ok"}` | 503, `{"status":"unavailable"}` |

Both endpoints are GET-only, bypass tenant resolution, and use `Cache-Control: no-store` and no user/business/secret identifiers. Liveness makes **no database queries**, so a database outage should not cause the process to be restarted in a loop. Readiness performs a minimal `SELECT 1` using Django's default database connection.

The endpoints **do not** indicate that migrations, background jobs, Caddy, DNS, TLS, outbound email, S3, backups, or content synchronization are healthy. Do not treat these as proof of production readiness.

## Docker review

On the connected Mac, with the isolated review container running on port 8020:

```bash
curl -fsS http://127.0.0.1:8020/health/live/
curl -fsS http://127.0.0.1:8020/health/ready/
```

Use `curl -f` or an HTTP monitor that treats 503 as unhealthy. A health monitor should use readiness to decide whether the instance should receive business traffic, and use liveness for process monitoring. Keep HTTP monitoring on a trusted network or protect it at the reverse proxy.

## Operating policy

- Check readiness periodically; alert on sustained 503 or repeated timeouts, not a single transient failure.
- Monitor the application, database capacity, backup age and TLS certificate expiration separately.
- Never publish stack traces or DB connection strings in health responses.
- Use a deployment runbook to verify domain routing, migrations, authenticated admin, and backup restoration.
- Production probe frequency, failure thresholds, and notification destinations must be configured for the actual deployment and customer requirements.

## Regression tests

The `core.test_health` suite covers successful responses, safe 503 on database failure, liveness skipping tenant routing, cache headers, and GET-only behavior. No new database model or migration is introduced.
