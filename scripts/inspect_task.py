"""Read-only inventory; safe on the development host and makes no model calls."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from agenthon_agent.task import load_task

parser = argparse.ArgumentParser()
parser.add_argument("--task-dir", type=Path, required=True)
args = parser.parse_args()
task = load_task(args.task_dir)
print(json.dumps({"category": task.category, "timeout_seconds": task.timeout_seconds,
                  "files": [{"path": p.as_posix(), "bytes": (task.root / p).stat().st_size} for p in task.files],
                  "prompt_characters": len(task.context())}, indent=2))
