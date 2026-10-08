"""Run the reviewed organizer example and public checks with host path bindings.

This is an adapted Windows practice check, NOT Docker/g0-g3/House verification.
The official sources are imported unchanged. No generated model code is executed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--track-root", type=Path, default=Path("official/track1"))
parser.add_argument("--out", type=Path, default=Path("runs/exemplar-interface"))
args = parser.parse_args()
track = args.track_root.resolve()
task = track / "units/t1-EXAMPLE-bs-greeks-pde"
output = args.out.resolve()
if output.exists() and any(output.iterdir()):
    parser.error("Use a fresh empty output directory")
sys.path.insert(0, str(track))
from examples.exemplar_agent.solve import solve
import pytest

target = solve(str(task), str(output))
print(f"Organizer deterministic example wrote: {target}")
print("ADAPTED LOCAL PUBLIC CHECKS: host path bindings; no House, Docker or full gate result.")


class HostPathBindings:
    def pytest_collection_modifyitems(self, items):
        for item in items:
            module = item.module
            module.INPUT_DIR = task
            module.INPUT_OPTS = task / "environment/data/options.parquet"
            module.OUTPUT_DIR = output
            module.RESULTS_PATH = output / "results.parquet"


raise SystemExit(pytest.main([str(task / "checks/test_outputs.py"), "-q", "--tb=short", "-p", "no:cacheprovider"],
                            plugins=[HostPathBindings()]))
