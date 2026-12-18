# Security summary

- No hardcoded secrets in current code. Legacy database and broker URLs have
  no credential defaults and must come from the environment.
- Default Grafana credentials were removed from the documentation. Set
  observability credentials from environment variables, never defaults.
- Pickle model loading was removed from the legacy trainer. The forecasting
  artifact is a checksummed .npz of coefficients, verified by the health check.
- Mutating API endpoints require an API key when ENERGY_GRID_API_KEY is set,
  compared in constant time, and refuse to run in production without one.
- Docker runs as a non-root user. Compose binds localhost, read-only
  filesystem, all capabilities dropped, no new privileges.
- CI runs a pattern security scan, tests, health check, pip-audit and a
  Docker build with read-only workflow permissions. Dependabot is enabled.
- Battery safety limits are enforced in code: state of charge bounds, charge
  and discharge rate caps, aggregate feeder cap, stale telemetry and offline
  fail-safe holds, and human override holds. All are covered by tests.
- Remaining exposure: default credentials and placeholder passwords existed
  in earlier commits and documentation. They were local development defaults,
  not production secrets, but anything real that ever reused them should be
  changed. The legacy cloud backend has not been run against live Postgres,
  Redis or RabbitMQ in this build and needs its own integration test pass.
