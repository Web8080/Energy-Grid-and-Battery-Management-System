# Deployment

## Local, one command
```bash
docker compose up --build
```
Then open http://127.0.0.1:8000/ and check http://127.0.0.1:8000/health.
The compose service binds to localhost only, runs read-only with all Linux
capabilities dropped and no new privileges.

## Without Docker
```bash
python3 -m venv venv && venv/bin/pip install -r requirements-light.txt
venv/bin/python scripts/health_check.py
venv/bin/uvicorn energy_grid.api:app --host 127.0.0.1 --port 8000
```

## Production notes
Set ENVIRONMENT=production and a strong ENERGY_GRID_API_KEY. Mutating
endpoints refuse to run in production without the key. Terminate TLS at a
reverse proxy, restrict network access, and keep the service simulation-only
until real device drivers, grid compliance and hardware validation exist.

## Rollback
```bash
docker compose down
git checkout <previous-known-good-commit>
docker compose up --build
```
