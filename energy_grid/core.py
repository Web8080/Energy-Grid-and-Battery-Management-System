"""
Energy Grid Simulation Core
Author: Victor Ibhafidon

Deterministic battery fleet simulation with enforced safety limits.
All demand, price and device data in this module is simulated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SafetyLimits:
    min_soc: float = 0.15
    max_soc: float = 0.95
    max_charge_kw: float = 5.0
    max_discharge_kw: float = 5.0
    max_telemetry_age_s: float = 300.0
    reserve_soc: float = 0.25

    def validate(self) -> None:
        if not 0 <= self.min_soc < self.reserve_soc < self.max_soc <= 1:
            raise ValueError("state of charge limits are inconsistent")
        if self.max_charge_kw <= 0 or self.max_discharge_kw <= 0:
            raise ValueError("power limits must be positive")
        if self.max_telemetry_age_s <= 0:
            raise ValueError("telemetry age limit must be positive")


@dataclass
class Battery:
    device_id: str
    capacity_kwh: float = 13.5
    soc: float = 0.55
    online: bool = True
    telemetry_age_s: float = 0.0
    override_hold: bool = False
    energy_charged_kwh: float = 0.0
    energy_discharged_kwh: float = 0.0

    def validate(self, limits: SafetyLimits) -> None:
        if self.capacity_kwh <= 0 or not math.isfinite(self.capacity_kwh):
            raise ValueError("capacity must be positive and finite")
        if not math.isfinite(self.soc) or not 0 <= self.soc <= 1:
            raise ValueError("soc must be between 0 and 1")
        if self.telemetry_age_s < 0 or not math.isfinite(self.telemetry_age_s):
            raise ValueError("telemetry age must be finite and non-negative")
        limits.validate()


@dataclass(frozen=True)
class CommandResult:
    device_id: str
    requested_kw: float
    applied_kw: float
    soc_after: float
    status: str
    reason: str


def apply_command(
    battery: Battery,
    requested_kw: float,
    limits: SafetyLimits,
    interval_hours: float = 0.5,
    efficiency: float = 0.92,
) -> CommandResult:
    """Apply one signed power command. Positive charges, negative discharges.

    Fail-safe rules are enforced before any energy moves: offline devices,
    stale telemetry and human override holds all result in zero power.
    """
    battery.validate(limits)
    if not math.isfinite(requested_kw):
        raise ValueError("requested power must be finite")
    if interval_hours <= 0 or not 0 < efficiency <= 1:
        raise ValueError("interval and efficiency are invalid")

    def held(reason: str) -> CommandResult:
        return CommandResult(battery.device_id, requested_kw, 0.0, battery.soc, "held", reason)

    if battery.override_hold:
        return held("human_override")
    if not battery.online:
        return held("device_offline")
    if battery.telemetry_age_s > limits.max_telemetry_age_s:
        return held("stale_telemetry")

    applied = max(-limits.max_discharge_kw, min(limits.max_charge_kw, requested_kw))
    clipped = applied != requested_kw
    if applied > 0:
        headroom_kwh = (limits.max_soc - battery.soc) * battery.capacity_kwh
        max_kw = max(0.0, headroom_kwh / (interval_hours * efficiency))
        if applied > max_kw:
            applied, clipped = max_kw, True
        energy = applied * interval_hours * efficiency
        battery.soc += energy / battery.capacity_kwh
        battery.energy_charged_kwh += applied * interval_hours
    elif applied < 0:
        available_kwh = (battery.soc - limits.min_soc) * battery.capacity_kwh
        max_kw = max(0.0, available_kwh * efficiency / interval_hours)
        if -applied > max_kw:
            applied, clipped = -max_kw, True
        delivered = -applied * interval_hours
        battery.soc -= delivered / (efficiency * battery.capacity_kwh)
        battery.energy_discharged_kwh += delivered
    battery.soc = max(0.0, min(1.0, battery.soc))
    return CommandResult(
        battery.device_id, requested_kw, round(applied, 6), round(battery.soc, 6),
        "clipped" if clipped else "applied",
        "safety_limit" if clipped else "ok",
    )


def simulated_signals(intervals: int = 48, seed: int = 42) -> list[dict]:
    """Deterministic simulated half-hourly demand and price signals."""
    if intervals <= 0:
        raise ValueError("intervals must be positive")
    rows = []
    state = seed
    for i in range(intervals):
        state = (1103515245 * state + 12345) % (2**31)
        noise = (state / 2**31 - 0.5)
        hour = (i % 48) / 2
        demand = 24 + 9 * math.exp(-((hour - 8) ** 2) / 8) + 15 * math.exp(-((hour - 18.5) ** 2) / 6)
        demand += 1.2 * noise
        price = 0.14 + 0.008 * demand + 0.05 * math.exp(-((hour - 18.5) ** 2) / 4) + 0.01 * noise
        rows.append({
            "interval": i, "hour": hour,
            "demand_kw": round(demand, 4),
            "price_gbp_per_kwh": round(max(0.05, price), 5),
            "source": "simulated",
        })
    return rows


def optimise_schedule(signals: list[dict], limits: SafetyLimits | None = None) -> list[float]:
    """Greedy price-ranked schedule: charge in cheapest third, discharge in dearest third."""
    limits = limits or SafetyLimits()
    limits.validate()
    if not signals:
        return []
    prices = sorted(r["price_gbp_per_kwh"] for r in signals)
    low = prices[max(0, len(prices) // 3 - 1)]
    high = prices[min(len(prices) - 1, (2 * len(prices)) // 3)]
    schedule = []
    for row in signals:
        price = row["price_gbp_per_kwh"]
        if price <= low:
            schedule.append(limits.max_charge_kw)
        elif price >= high:
            schedule.append(-limits.max_discharge_kw)
        else:
            schedule.append(0.0)
    return schedule


@dataclass
class FleetSimulator:
    batteries: list[Battery] = field(default_factory=list)
    limits: SafetyLimits = field(default_factory=SafetyLimits)

    @classmethod
    def demo(cls, devices: int = 12) -> "FleetSimulator":
        if devices <= 0:
            raise ValueError("devices must be positive")
        return cls([Battery(f"sim-battery-{i+1:03d}", soc=0.35 + (i % 6) * 0.08)
                    for i in range(devices)])

    def run(self, intervals: int = 48) -> dict:
        signals = simulated_signals(intervals)
        schedule = optimise_schedule(signals, self.limits)
        baseline_cost = sum(r["demand_kw"] * 0.5 * r["price_gbp_per_kwh"] for r in signals)
        grid_cost = 0.0
        held = clipped = 0
        trace = []
        for row, scheduled_kw in zip(signals, schedule):
            per_device_kw = scheduled_kw
            # Aggregate grid connection cap: fleet power is scaled so the
            # simulated feeder is never asked for more than 60 percent of
            # current demand in either direction.
            aggregate_cap_kw = max(5.0, row["demand_kw"] * 0.6)
            if abs(per_device_kw) * len(self.batteries) > aggregate_cap_kw:
                per_device_kw = aggregate_cap_kw / len(self.batteries)
                if scheduled_kw < 0:
                    per_device_kw = -per_device_kw
            fleet_kw = 0.0
            for battery in self.batteries:
                result = apply_command(battery, per_device_kw, self.limits)
                fleet_kw += result.applied_kw
                held += result.status == "held"
                clipped += result.status == "clipped"
            net_kw = max(0.0, row["demand_kw"] + fleet_kw)
            export_kw = max(0.0, -(row["demand_kw"] + fleet_kw))
            grid_cost += net_kw * 0.5 * row["price_gbp_per_kwh"]
            grid_cost -= export_kw * 0.5 * row["price_gbp_per_kwh"] * 0.7
            trace.append({**row, "fleet_kw": round(fleet_kw, 4),
                          "mean_soc": round(sum(b.soc for b in self.batteries) / len(self.batteries), 4)})
        saving = baseline_cost - grid_cost
        return {
            "source": "simulated",
            "devices": len(self.batteries),
            "intervals": intervals,
            "baseline_cost_gbp": round(baseline_cost, 4),
            "optimised_cost_gbp": round(grid_cost, 4),
            "simulated_saving_gbp": round(saving, 4),
            "simulated_saving_percent": round(100 * saving / baseline_cost, 3) if baseline_cost else 0.0,
            "held_commands": held,
            "clipped_commands": clipped,
            "final_mean_soc": trace[-1]["mean_soc"] if trace else None,
            "trace": trace,
        }

    def state(self) -> dict:
        return {
            "source": "simulated",
            "devices": [{
                "device_id": b.device_id, "capacity_kwh": b.capacity_kwh,
                "soc": round(b.soc, 4), "online": b.online,
                "telemetry_age_s": b.telemetry_age_s,
                "override_hold": b.override_hold,
                "energy_charged_kwh": round(b.energy_charged_kwh, 4),
                "energy_discharged_kwh": round(b.energy_discharged_kwh, 4),
            } for b in self.batteries],
            "limits": self.limits.__dict__,
        }
