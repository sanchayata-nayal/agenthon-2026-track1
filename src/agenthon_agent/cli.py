"""Exact Docker verb contract; diagnostics go to stderr, never output files."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agenthon Track 1 House coding agent")
    parser.add_argument("verb", choices=["solve"])
    parser.add_argument("--task-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--max-requests", type=int, default=8)
    parser.add_argument("--budget-seconds", type=float, default=360)
    args = parser.parse_args(argv)
    # Import here so --help works before Linux-only execution dependencies are initialized.
    from .agent import safe_diagnostic, solve
    try:
        result = solve(args.task_dir, args.out, max_requests=args.max_requests, budget_seconds=args.budget_seconds)
    except Exception as exc:
        print(json.dumps({"completed": False, "reason": safe_diagnostic(str(exc))}), file=sys.stderr)
        return 1
    print(json.dumps(asdict(result)), file=sys.stderr)
    return 0 if result.completed else 1


if __name__ == "__main__":
    raise SystemExit(main())
