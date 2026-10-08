"""Check basic deliverable safety; this is not the official scorer."""
from __future__ import annotations

import json
import math
import os
import re
import stat
import unicodedata
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024
RESERVED = {"reward.json", "reward.txt", "pytest_report.json"}


class OutputError(ValueError):
    pass


def validate_outputs(root: Path) -> list[str]:
    names, total, count, nodes = set(), 0, 0, 0
    files = []
    for path in root.rglob("*"):
        nodes += 1
        if nodes > 4096:
            raise OutputError("More than 4096 output nodes")
        relative = path.relative_to(root)
        info = path.lstat()
        if len(relative.parts) > (8 if stat.S_ISREG(info.st_mode) else 7):
            raise OutputError("Output folder depth must be less than eight")
        name = relative.as_posix()
        if any(unicodedata.normalize("NFC", part) != part or "\\" in part or any(ord(c) < 32 or ord(c) == 127 for c in part) for part in relative.parts):
            raise OutputError("Unsafe or non-NFC output name")
        try:
            name.encode("utf-8", errors="strict")
        except UnicodeError as exc:
            raise OutputError("Output name is not valid UTF-8") from exc
        if re.match(r"^[A-Za-z]:", relative.parts[0]):
            raise OutputError("Drive-like output name")
        key = unicodedata.normalize("NFC", name).casefold()
        if key in names:
            raise OutputError("Output names collide by case or Unicode form")
        names.add(key)
        if stat.S_ISLNK(info.st_mode) or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise OutputError("Output links or special files are forbidden")
        if info.st_mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
            raise OutputError("Special output permission bits are forbidden")
        if stat.S_ISDIR(info.st_mode):
            continue
        count += 1
        total += info.st_size
        if count > 256 or total > MAX_BYTES or info.st_size > MAX_BYTES:
            raise OutputError("Output file count or 64 MiB size limit exceeded")
        if info.st_nlink != 1:
            raise OutputError("Hard links are forbidden")
        if os.name == "posix" and info.st_size > 64 * max(512, getattr(info, "st_blocks", 0) * 512):
            raise OutputError("Heavily sparse files are forbidden")
        if path.name in RESERVED:
            raise OutputError("The agent must not produce verifier reward/report files")
        if path.suffix.lower() == ".json":
            try:
                with path.open(encoding="utf-8") as stream:
                    document = json.load(stream, parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Non-finite JSON")))
                pending = [(document, 0)]
                while pending:
                    item, depth = pending.pop()
                    if depth > 64:
                        raise ValueError("JSON nesting exceeds 64 levels")
                    if isinstance(item, float) and not math.isfinite(item):
                        raise ValueError("Non-finite JSON number")
                    if isinstance(item, dict):
                        pending.extend((value, depth + 1) for value in item.values())
                    elif isinstance(item, list):
                        pending.extend((value, depth + 1) for value in item)
            except (ValueError, UnicodeError, RecursionError) as exc:
                raise OutputError(f"Malformed JSON deliverable: {name}") from exc
        files.append(name)
    if not files:
        raise OutputError("No deliverables produced")
    return sorted(files)
