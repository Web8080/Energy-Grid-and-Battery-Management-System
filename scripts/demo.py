"""
Energy Grid Simulation Demo
Author: Victor Ibhafidon
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from energy_grid.core import FleetSimulator  # noqa: E402

if __name__ == "__main__":
    result = FleetSimulator.demo(12).run(48)
    result.pop("trace", None)
    print(json.dumps(result, indent=2))
