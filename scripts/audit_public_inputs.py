"""Audit permitted public input interfaces without executing tasks or inspecting graders."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from agenthon_agent.task import load_task


def audit(units: Path) -> dict:
    records = []
    for unit in sorted(units.iterdir()):
        if not unit.is_dir() or not (unit / "instruction.md").is_file():
            continue
        task = load_task(unit)
        suffixes = Counter(path.suffix.lower() for path in task.files)
        records.append({
            "unit": unit.name,
            "category": task.category,
            "input_files": len(task.files),
            "input_bytes": sum((task.root / path).stat().st_size for path in task.files),
            "instruction_characters": len(task.instruction),
            "context_characters": len(task.context()),
            "card_timeout_seconds": task.timeout_seconds,
            "legacy_app_data": "/app/data" in task.instruction,
            "environment_data": any(path.parts[:2] == ("environment", "data") for path in task.files),
            "explicit_seed_mention": bool(re.search(r"\bseed\b", task.instruction, re.I)),
            "plotly_mention": "plotly" in task.instruction.lower(),
            "python_sources_over_old_preview": sum(
                (task.root / path).stat().st_size > 1800
                for path in task.files if path.suffix.lower() == ".py"
            ),
            "suffixes": dict(sorted(suffixes.items())),
        })
    return {
        "mode": "public_input_audit_only; no model, generated code, grader or task verdict",
        "units": len(records),
        "counts": {key: sum(bool(row[key]) for row in records) for key in (
            "legacy_app_data", "environment_data", "explicit_seed_mention", "plotly_mention",
            "python_sources_over_old_preview",
        )},
        "max_input_bytes": max((row["input_bytes"] for row in records), default=0),
        "max_input_files": max((row["input_files"] for row in records), default=0),
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--units", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.units)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "records"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
