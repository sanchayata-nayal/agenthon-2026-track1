"""Bounded task inspection; grader assets never enter the model context."""
from __future__ import annotations

import re
import shutil
import stat
import tomllib
from dataclasses import dataclass
from pathlib import Path

UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
EXCLUDED = {"checks", ".git", "reference", "reference_data", "solution", "dev", "__pycache__"}
CONTROL_FILES = {"card.toml", "manifest.json", "Dockerfile", "AGENTS.md", "test.sh"}
MAX_STAGE_BYTES = 42 * 1024 * 1024


class TaskError(ValueError):
    pass


def redact_markers(text: str) -> str:
    # No sentinel registry is read. UUID-shaped strings in supplied prose are suppressed.
    return UUID.sub("[identifier redacted]", text)


@dataclass(frozen=True)
class Task:
    root: Path
    instruction: str
    category: str
    timeout_seconds: float
    files: tuple[Path, ...]

    def context(self) -> str:
        parts = ["TASK INSTRUCTIONS:\n" + self.instruction, "SUPPLIED FILES (relative to TASK_DIR):"]
        if any(relative.parts[:2] == ("environment", "data") for relative in self.files):
            parts.append("INPUT PATH TRANSLATION: legacy /app/data and /input/data in prose mean "
                         "TASK_DIR/environment/data in this task. Example: /app/data/prices.csv -> "
                         "os.path.join(os.environ['TASK_DIR'], 'environment', 'data', 'prices.csv'). "
                         "Use only filenames actually listed below; do not invent or duplicate data.")
        elif any(relative.parts[:1] == ("data",) for relative in self.files):
            parts.append("INPUT PATH TRANSLATION: legacy /app/data means TASK_DIR/data. "
                         "Use the actual supplied filenames listed below.")
        for relative in self.files[:160]:
            path = self.root / relative
            size = path.stat().st_size
            preview = ""
            if path.suffix.lower() in {".csv", ".tsv", ".json", ".txt", ".md", ".py", ".yaml", ".yml"}:
                sample = path.open("rb")
                with sample:
                    preview = sample.read(1800).decode("utf-8", errors="replace")
            parts.append(f"{redact_markers(relative.as_posix())} ({size} bytes)\n{redact_markers(preview)}")
        parts.append("Use TASK_DIR to inspect complete files. Previews may be truncated.")
        return "\n\n".join(parts)[:70000]

    def stage(self, destination: Path) -> None:
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "instruction.md").write_text(self.instruction, encoding="utf-8")
        for relative in self.files:
            source = self.root / relative
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)


def load_task(task_dir: Path) -> Task:
    root = task_dir.resolve()
    if not root.is_dir() or task_dir.is_symlink():
        raise TaskError("Task directory must exist and must not be a symlink")
    instruction = root / "instruction.md"
    if not instruction.is_file() or instruction.is_symlink():
        raise TaskError("Task must contain a regular instruction.md")
    if instruction.stat().st_size > 128 * 1024:
        raise TaskError("instruction.md exceeds the initial agent's 128 KiB limit")
    text = redact_markers(instruction.read_text(encoding="utf-8"))
    category, timeout = "unknown", 1800.0
    card = root / "card.toml"
    if card.exists():
        if card.is_symlink() or card.stat().st_size > 128 * 1024:
            raise TaskError("Invalid task card")
        metadata = tomllib.loads(card.read_text(encoding="utf-8"))
        category = str(metadata.get("metadata", {}).get("category", "unknown"))
        timeout = float(metadata.get("agent", {}).get("timeout_sec", 1800))
        if not 0 < timeout <= 86400:
            raise TaskError("Invalid agent timeout")
    files = []
    total = 0
    for count, path in enumerate(sorted(root.rglob("*"))):
        if count >= 8192:
            raise TaskError("Task tree exceeds the initial agent's 8192-node limit")
        relative = path.relative_to(root)
        if any(part in EXCLUDED or part.startswith(".") for part in relative.parts):
            continue
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise TaskError("Symlinks are not accepted in task inputs")
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode):
            raise TaskError("Special files are not accepted in task inputs")
        if path.name in CONTROL_FILES or path == instruction:
            continue
        if path.name.startswith(("oracle_", "answer_key")):
            continue
        total += info.st_size
        if total > MAX_STAGE_BYTES:
            raise TaskError("Task exceeds the initial agent's 42 MiB staging limit")
        files.append(relative)
    return Task(root, text, category, timeout, tuple(files))
