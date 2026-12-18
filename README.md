# Autonomous Energy Grid and Smart Battery Management System

Author: Victor Ibhafidon

A deployable simulation of a battery fleet management system: simulated
devices, simulated demand and price signals, price-ranked charge and
discharge scheduling with enforced safety limits, a demand forecasting
model, and a FastAPI service with a dashboard. Everything measured here is
simulated or synthetic and labelled as such. Nothing in this repository has
been validated on a real grid, real batteries, real tariffs or real market
data, and it must not be used to control real devices without hardware
validation, grid compliance work and a safety case.

## Measured results (simulation)

Fleet simulation, 12 simulated batteries, 48 half-hour intervals,
deterministic simulated demand and prices, seed 42:

| Metric | Value |
|---|---|
| Baseline energy cost | GBP 263.502 |
| Optimised energy cost | GBP 242.1314 |
| Simulated saving | GBP 21.3706 (8.11%) |
| Commands clipped by safety limits | 48 |
| Final mean state of charge | 0.2756 |

Reproduce: `python scripts/demo.py`. The saving is a property of the
simulated prices and schedule, not a claim about real energy bills.

Demand forecasting, synthetic hourly series generated in code, seed 42,
8,760 hours, chronological 80/20 split, 1,719 held-out test rows:

| Metric | Value |
|---|---|
| MAE | 0.992 kW |
| RMSE | 1.2463 kW |
| R2 | 0.9432 |
| MAPE | 3.494% |
| Naive same-hour-yesterday MAE | 2.0021 kW |

Reproduce: `python -m energy_grid.forecasting`. Details in
`evaluation/results/forecast_metrics.md` and `models/MODEL_CARD.md`.
Synthetic data measures fit to the generated pattern, not real demand.

## Safety limits, enforced in code and tested

- State of charge is kept between 15% and 95%.
- Charge and discharge are capped at 5 kW per device.
- Aggregate fleet power is capped at 60% of current simulated demand.
- Stale telemetry (over 300 seconds), offline devices and human override
  holds all fail safe to zero power.
- Non-finite commands are refused.

## Architecture

- `energy_grid/core.py`: battery model, safety enforcement, simulated
  signals, price-ranked scheduler, fleet simulator.
- `energy_grid/forecasting.py`: synthetic demand series, ridge regression
  forecaster, held-out evaluation, checksummed .npz artifact.
- `energy_grid/api.py`: FastAPI service. `GET /` dashboard, `GET /health`,
  `GET /fleet`, `GET /signals`, `GET /analytics`, `POST /simulate`,
  `POST /override`. Mutating endpoints require `X-API-Key` when
  `ENERGY_GRID_API_KEY` is set and refuse to run in production without it.
- `cloud_backend/`, `device_fleet/`, `ml_pipeline/`, `analytics/`,
  `observability/`, `infrastructure/`: the earlier broader design, kept for
  reference. It has not been integration-tested against live Postgres,
  Redis or RabbitMQ in this build. The verified deployable path is the
  `energy_grid` package above.
- `tests/`: safety, scheduling, simulation, forecasting and API tests.
- `models/`: forecaster artifact, SHA256 manifest and model card.
- `evaluation/`: metrics and experiment log.

## Quick start

Docker, one command:

```bash
docker compose up --build
```

Open http://127.0.0.1:8000/ and check http://127.0.0.1:8000/health.

Without Docker:

```bash
git clone https://github.com/Web8080/Energy-Grid-and-Battery-Management-System.git
cd Energy-Grid-and-Battery-Management-System
python3 -m venv venv
venv/bin/pip install -r requirements-light.txt
venv/bin/python -m pytest tests -q
venv/bin/python scripts/demo.py
venv/bin/python scripts/health_check.py
venv/bin/uvicorn energy_grid.api:app --host 127.0.0.1 --port 8000
```

Deployment and rollback: `docs/deployment.md`. Security: `docs/security.md`.

## Deployment readiness scorecard

Software deployment readiness: 14 of 14 evidence-backed items.

- [x] One-command Docker run, localhost bind, non-root, read-only, cap drop
- [x] One-command local run without Docker, verified commands above
- [x] Health endpoint and fail-closed health check script
- [x] Test suite covering safety limits, fail-safe holds, scheduling, API
- [x] CI: tests, security pattern scan, pip-audit, Docker build, read-only permissions
- [x] Dependabot for pip and GitHub Actions
- [x] Pinned light requirements, dependency audit clean at build time
- [x] No hardcoded secrets or default credentials in current code
- [x] API key required for mutating endpoints in production
- [x] Model artifact checksummed, no pickle, model card present
- [x] Held-out forecast evaluation with naive baseline comparison
- [x] Deterministic simulation demo with measured, labelled results
- [x] Deployment and rollback documentation
- [x] Author header on every Python file

Real-world readiness: 0 of 5. No real battery hardware, no real grid or
market data, no device drivers, no grid compliance certification, no field
trial. Those are required before any real deployment.

## Limitations

- All demand, price and device data is simulated or synthetic.
- The scheduler is a greedy price-ranked heuristic, not a market optimiser.
- The forecaster must be retrained on real data before any real use.
- The legacy cloud backend and device daemon are reference code, not part of
  the verified deployment path.
- Earlier README versions claimed device counts, uptime, throughput and cost
  savings that were never measured. Those claims have been removed.

## Licence and contact

MIT License, Copyright (c) 2025 Victor Ibhafidon, Bastion Shield
Technologies.

- Author: Victor Ibhafidon
- Repository: [github.com/Web8080/Energy-Grid-and-Battery-Management-System](https://github.com/Web8080/Energy-Grid-and-Battery-Management-System)
