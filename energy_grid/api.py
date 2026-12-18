"""
Energy Grid Simulation API
Author: Victor Ibhafidon

FastAPI service over the simulated fleet. Mutating endpoints require the
ENERGY_GRID_API_KEY header when that environment variable is set, and are
refused in production mode when it is not set.
"""

from __future__ import annotations

import hmac
import os

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from energy_grid.core import FleetSimulator, optimise_schedule, simulated_signals

app = FastAPI(title="Energy Grid Battery Management (simulation)", version="1.0.0")
fleet = FleetSimulator.demo(12)


def require_key(x_api_key: str | None) -> None:
    expected = os.getenv("ENERGY_GRID_API_KEY", "")
    if expected:
        if not x_api_key or not hmac.compare_digest(x_api_key, expected):
            raise HTTPException(401, "invalid or missing API key")
    elif os.getenv("ENVIRONMENT") == "production":
        raise HTTPException(503, "ENERGY_GRID_API_KEY must be set in production")


class SimulateRequest(BaseModel):
    devices: int = Field(12, ge=1, le=500)
    intervals: int = Field(48, ge=1, le=336)


class OverrideRequest(BaseModel):
    device_id: str
    hold: bool


@app.get("/health")
def health() -> dict:
    return {"status": "healthy", "service": "energy-grid-simulation", "source": "simulated"}


@app.get("/fleet")
def get_fleet() -> dict:
    return fleet.state()


@app.get("/signals")
def signals(intervals: int = 48) -> dict:
    if not 1 <= intervals <= 336:
        raise HTTPException(422, "intervals must be 1 to 336")
    rows = simulated_signals(intervals)
    return {"source": "simulated", "signals": rows,
            "schedule_kw_per_device": optimise_schedule(rows, fleet.limits)}


@app.post("/simulate")
def simulate(req: SimulateRequest, x_api_key: str | None = Header(None)) -> dict:
    require_key(x_api_key)
    return FleetSimulator.demo(req.devices).run(req.intervals)


@app.post("/override")
def override(req: OverrideRequest, x_api_key: str | None = Header(None)) -> dict:
    require_key(x_api_key)
    for battery in fleet.batteries:
        if battery.device_id == req.device_id:
            battery.override_hold = req.hold
            return {"device_id": req.device_id, "override_hold": req.hold}
    raise HTTPException(404, "device not found")


@app.get("/analytics")
def analytics() -> dict:
    result = FleetSimulator.demo(12).run(48)
    result.pop("trace", None)
    return result


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    result = FleetSimulator.demo(12).run(48)
    rows = "".join(
        f"<tr><td>{r['hour']:.1f}</td><td>{r['demand_kw']}</td>"
        f"<td>{r['price_gbp_per_kwh']}</td><td>{r['fleet_kw']}</td><td>{r['mean_soc']}</td></tr>"
        for r in result["trace"][::2]
    )
    return f"""<!doctype html><html><head><title>Energy Grid Simulation</title></head>
<body style="font-family:sans-serif;max-width:900px;margin:2rem auto">
<h1>Energy Grid Battery Management</h1>
<p>Simulation only. No real grid, battery or market data.</p>
<p>Devices: {result['devices']} | Baseline cost GBP {result['baseline_cost_gbp']} |
Optimised cost GBP {result['optimised_cost_gbp']} |
Simulated saving {result['simulated_saving_percent']}%</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Hour</th><th>Demand kW</th><th>Price GBP/kWh</th><th>Fleet kW</th><th>Mean SoC</th></tr>
{rows}</table></body></html>"""
