"""
Energy Grid Tests
Author: Victor Ibhafidon
"""

import math

import pytest
from fastapi.testclient import TestClient

from energy_grid.api import app
from energy_grid.core import Battery, FleetSimulator, SafetyLimits, apply_command, optimise_schedule, simulated_signals
from energy_grid.forecasting import train_and_evaluate

LIMITS = SafetyLimits()
client = TestClient(app)


def test_charge_respects_rate_and_soc_ceiling():
    b = Battery("a", soc=0.94)
    r = apply_command(b, 50.0, LIMITS)
    assert r.applied_kw <= LIMITS.max_charge_kw
    assert b.soc <= LIMITS.max_soc + 1e-9
    assert r.status == "clipped"


def test_discharge_respects_soc_floor():
    b = Battery("a", soc=0.16)
    r = apply_command(b, -50.0, LIMITS)
    assert b.soc >= LIMITS.min_soc - 1e-9
    assert r.status == "clipped"


def test_stale_telemetry_fails_safe():
    r = apply_command(Battery("a", telemetry_age_s=301), -5.0, LIMITS)
    assert (r.applied_kw, r.status, r.reason) == (0.0, "held", "stale_telemetry")


def test_offline_and_override_hold():
    assert apply_command(Battery("a", online=False), 5.0, LIMITS).reason == "device_offline"
    assert apply_command(Battery("a", override_hold=True), 5.0, LIMITS).reason == "human_override"


def test_nonfinite_command_refused():
    with pytest.raises(ValueError):
        apply_command(Battery("a"), math.nan, LIMITS)


def test_schedule_charges_cheap_discharges_dear():
    signals = simulated_signals(48)
    schedule = optimise_schedule(signals, LIMITS)
    cheapest = min(range(48), key=lambda i: signals[i]["price_gbp_per_kwh"])
    dearest = max(range(48), key=lambda i: signals[i]["price_gbp_per_kwh"])
    assert schedule[cheapest] > 0 and schedule[dearest] < 0


def test_simulation_deterministic_and_saves():
    a = FleetSimulator.demo(12).run(48)
    b = FleetSimulator.demo(12).run(48)
    assert a == b
    assert a["source"] == "simulated"
    assert a["optimised_cost_gbp"] < a["baseline_cost_gbp"]


def test_forecast_beats_naive_on_held_out_synthetic():
    m = train_and_evaluate()["metrics"]
    assert m["test_rows"] > 1000
    assert m["mae_kw"] < m["naive_yesterday_mae_kw"]


def test_api_health_fleet_analytics():
    assert client.get("/health").json()["status"] == "healthy"
    assert len(client.get("/fleet").json()["devices"]) == 12
    assert client.get("/analytics").json()["source"] == "simulated"
    assert "Simulation only" in client.get("/").text


def test_api_simulate_and_override(monkeypatch):
    monkeypatch.setenv("ENERGY_GRID_API_KEY", "test-key")
    assert client.post("/simulate", json={}).status_code == 401
    ok = client.post("/simulate", json={"devices": 3, "intervals": 48},
                     headers={"X-API-Key": "test-key"})
    assert ok.status_code == 200 and ok.json()["devices"] == 3
    hold = client.post("/override", json={"device_id": "sim-battery-001", "hold": True},
                       headers={"X-API-Key": "test-key"})
    assert hold.json()["override_hold"] is True
    client.post("/override", json={"device_id": "sim-battery-001", "hold": False},
                headers={"X-API-Key": "test-key"})
    assert client.post("/override", json={"device_id": "nope", "hold": True},
                       headers={"X-API-Key": "test-key"}).status_code == 404
