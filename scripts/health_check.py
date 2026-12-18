"""
Energy Grid Health Check
Author: Victor Ibhafidon

Fail-closed checks: model checksum, safety limits, simulation run, API health.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    checks = {}
    manifest = json.loads((ROOT / "models" / "MANIFEST.json").read_text())
    artifact = ROOT / "models" / manifest["artifact"]
    checks["model_checksum"] = hashlib.sha256(artifact.read_bytes()).hexdigest() == manifest["sha256"]
    from energy_grid.core import Battery, FleetSimulator, SafetyLimits, apply_command
    limits = SafetyLimits()
    held = apply_command(Battery("check", telemetry_age_s=9999), 5.0, limits)
    checks["stale_telemetry_held"] = held.applied_kw == 0.0 and held.status == "held"
    result = FleetSimulator.demo(4).run(48)
    checks["simulation_runs"] = result["devices"] == 4 and result["intervals"] == 48
    from fastapi.testclient import TestClient
    from energy_grid.api import app
    checks["api_health"] = TestClient(app).get("/health").status_code == 200
    print(json.dumps({"healthy": all(checks.values()), "checks": checks}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
