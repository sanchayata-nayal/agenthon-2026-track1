"""Authored read-only input inspection, runnable as standalone sandboxed Python.

Task Python is read as text, never imported. No eval, exec, external calls, or
output files are used. Windows tests exercise helpers on synthetic fixtures only.
"""
from __future__ import annotations

import csv
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

MAX_CHARS = 12000
MAX_FILES = 12
MAX_READ_BYTES = 128 * 1024
MAX_SOURCE_CHARS = 10000
MAX_PARQUET_SAMPLE_BYTES = 8 * 1024**2
UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
EXCLUDED = {"checks", "reference", "reference_data", "solution", "dev", "__pycache__", ".git"}
CONTROL_FILES = {"instruction.md", "card.toml", "manifest.json", "Dockerfile", "AGENTS.md", "test.sh", "conftest.py"}
KINDS = {".py": "python", ".csv": "csv", ".tsv": "tsv", ".json": "json", ".jsonl": "jsonl",
         ".parquet": "parquet", ".pqt": "parquet", ".pq": "parquet", ".xlsx": "xlsx",
         ".xlsm": "xlsx", ".html": "text", ".htm": "text", ".txt": "text", ".md": "text",
         ".yaml": "text", ".yml": "text", ".xml": "text", ".zip": "zip"}


def _redact(text: str) -> str:
    return UUID.sub("[identifier redacted]", text)


def _clip(value: object, limit: int = 160) -> str:
    text = _redact(str(value))
    return text if len(text) <= limit else text[:max(0, limit - 15)] + "...[truncated]"


def _dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _clean(value: object, depth: int = 0) -> object:
    if depth > 12:
        return "[nested value truncated]"
    if isinstance(value, str):
        return _redact(value)
    if isinstance(value, dict):
        return {_redact(str(k)): _clean(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_clean(item, depth + 1) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return f"[nonfinite {value}]"
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return _clip(value)


def _read_text(path: Path, byte_limit: int = MAX_READ_BYTES) -> tuple[str, bool]:
    with path.open("rb") as stream:
        raw = stream.read(byte_limit + 1)
    return raw[:byte_limit].decode("utf-8-sig", errors="replace"), len(raw) > byte_limit


def _columns(names: list[str], instruction: str, maximum: int = 8) -> list[str]:
    # Prefer columns explicitly mentioned in supplied prose, then identifiers.
    meaningful = [name for name in names if name and name in instruction]
    identifiers = [name for name in names if name.lower() in {"id", "date", "identifier", "ticker", "time", "timestamp"}]
    return list(dict.fromkeys(meaningful + identifiers + names))[:maximum]


def _csv_detail(path: Path, instruction: str) -> dict:
    text, clipped = _read_text(path, 64 * 1024)
    reader = csv.reader(io.StringIO(text), delimiter="\t" if path.suffix.lower() == ".tsv" else ",")
    header = next(reader, [])
    if len(header) > 256:
        return {"column_count": len(header), "headers": [_clip(v, 80) for v in header[:24]],
                "rows": [], "truncated": True, "reason": "Too many columns for safe row sampling"}
    selected = _columns(header, instruction)
    indices = [header.index(name) for name in selected]
    rows = []
    for _ in range(3):
        row = next(reader, None)
        if row is None:
            break
        rows.append([_clip(row[index] if index < len(row) else "", 100) for index in indices])
    more = next(reader, None) is not None
    return {"column_count": len(header), "headers": [_clip(v, 80) for v in header[:24]],
            "sample_columns": selected, "rows": rows, "truncated": clipped or more or len(header) > 24}


def _json_structure(value: object, depth: int = 0) -> object:
    if isinstance(value, dict):
        if depth >= 4:
            return {"type": "object", "key_count": len(value), "keys": [_clip(k, 80) for k in list(value)[:16]], "truncated": True}
        return {"type": "object", "key_count": len(value),
                "values": {_clip(k, 80): _json_structure(v, depth + 1) for k, v in list(value.items())[:24]},
                "truncated": len(value) > 24}
    if isinstance(value, list):
        return {"type": "array", "length": len(value),
                "items": [_json_structure(item, depth + 1) for item in value[:3]] if depth < 4 else [],
                "truncated": len(value) > 3 or depth >= 4}
    if isinstance(value, str):
        return _clip(value, 180)
    if isinstance(value, float) and not math.isfinite(value):
        return f"[nonfinite {value}]"
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return _clip(value)


def _json_detail(path: Path) -> dict:
    text, clipped = _read_text(path)
    if clipped:
        return {"preview": _clip(text, 1200), "truncated": True,
                "reason": "JSON exceeds the 128 KiB parse limit; partial content was not parsed"}
    value = json.loads(text, parse_constant=lambda token: f"[nonfinite {token}]")
    return {"structure": _json_structure(value), "truncated": False}


def _parquet_detail(path: Path, instruction: str) -> dict:
    import pyarrow.parquet as pq

    file = pq.ParquetFile(path, memory_map=False, pre_buffer=False,
                          thrift_string_size_limit=256 * 1024, thrift_container_size_limit=20000)
    metadata = file.metadata
    names = list(file.schema_arrow.names)
    selected = _columns(names[:256], instruction)
    schemas = [{"name": _clip(field.name, 80), "type": _clip(field.type, 100)}
               for field in list(file.schema_arrow)[:48]]
    detail = {"rows": metadata.num_rows, "columns": metadata.num_columns,
              "row_groups": metadata.num_row_groups, "schema": schemas, "sample_columns": selected,
              "sample_rows": [], "truncated": len(names) > 48}
    if not metadata.num_row_groups or not selected:
        return detail
    group = metadata.row_group(0)
    # Column chunk expansion bounds sampling, even though only three rows are kept.
    selected_bytes = sum(group.column(index).total_uncompressed_size for index in range(group.num_columns)
                         if group.column(index).path_in_schema.split(".")[0] in selected)
    detail["first_group_selected_uncompressed_bytes"] = selected_bytes
    if selected_bytes > MAX_PARQUET_SAMPLE_BYTES:
        detail["sample_skipped"] = "Selected first-row-group columns exceed the 8 MiB sampling limit"
        detail["truncated"] = True
        return detail
    batch = next(file.iter_batches(batch_size=3, row_groups=[0], columns=selected, use_threads=False), None)
    if batch is not None:
        detail["sample_rows"] = [{_clip(k, 80): _clip(v, 100) for k, v in row.items()} for row in batch.to_pylist()]
    return detail


def _xlsx_detail(path: Path) -> dict:
    # Inspect the archive budget first; no VBA, formulas, or external links run.
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 4096 or sum(item.file_size for item in members) > 32 * 1024**2:
            return {"truncated": True, "reason": "XLSX expanded archive exceeds inspection limits"}
    import openpyxl

    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        sheets = []
        for name in workbook.sheetnames[:6]:
            sheet = workbook[name]
            first = next(sheet.iter_rows(min_row=1, max_row=1, max_col=24, values_only=True), ())
            sheets.append({"name": _clip(name, 80), "rows": sheet.max_row, "columns": sheet.max_column,
                           "headers": [_clip(cell, 100) for cell in first]})
        return {"sheet_count": len(workbook.sheetnames), "sheets": sheets, "truncated": len(workbook.sheetnames) > 6}
    finally:
        workbook.close()


def _detail(path: Path, kind: str, instruction: str) -> dict:
    if kind in {"csv", "tsv"}:
        return _csv_detail(path, instruction)
    if kind == "json":
        return _json_detail(path)
    if kind == "jsonl":
        text, clipped = _read_text(path, 32 * 1024)
        lines = text.splitlines()
        return {"rows": [_json_structure(json.loads(line)) for line in lines[:3]],
                "truncated": clipped or len(lines) > 3}
    if kind == "parquet":
        return _parquet_detail(path, instruction)
    if kind == "xlsx":
        return _xlsx_detail(path)
    if kind == "zip":
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            return {"member_count": len(members), "expanded_bytes": sum(item.file_size for item in members),
                    "members": [_clip(item.filename, 160) for item in members[:12]], "truncated": len(members) > 12}
    limit = MAX_SOURCE_CHARS if kind == "python" else 1800
    text, clipped = _read_text(path, min(MAX_READ_BYTES, limit * 4))
    return {"source" if kind == "python" else "preview": _clip(text, limit),
            "truncated": clipped or len(text) > limit, "executed": False}


def _priority(path: Path) -> tuple:
    kind = KINDS.get(path.suffix.lower(), "other")
    order = {"python": 0, "parquet": 1, "json": 2, "csv": 3, "tsv": 3, "xlsx": 4, "text": 5, "jsonl": 5, "zip": 6}
    return order.get(kind, 9), path.as_posix()


def _eligible(root: Path) -> tuple[list[Path], bool]:
    result, nodes = [], 0
    for current, directories, files in os.walk(root, followlinks=False):
        directories[:] = sorted(name for name in directories if name not in EXCLUDED and not name.startswith(".")
                                and not (Path(current) / name).is_symlink())
        for name in sorted(files):
            nodes += 1
            if nodes > 8192:
                return sorted(result, key=_priority), True
            path = Path(current) / name
            if name in CONTROL_FILES or name.startswith((".", "oracle_", "answer_key", "test_", "verifier")):
                continue
            if path.suffix.lower() not in KINDS or path.is_symlink() or not stat.S_ISREG(path.lstat().st_mode):
                continue
            result.append(path)
    return sorted(result, key=_priority), False


def _fit(record: dict, budget: int) -> dict | None:
    if len(_dump(record)) <= budget:
        return record
    result = {key: value for key, value in record.items() if key != "detail"}
    result["truncated"] = True
    detail = record.get("detail", {})
    # Keep authored source readable rather than serializing it twice.
    is_source = isinstance(detail, dict) and "source" in detail
    text = detail["source"] if is_source else _dump(detail)
    low, high, best = 0, len(text), None
    while low <= high:
        middle = (low + high) // 2
        result["detail"] = {"source" if is_source else "bounded_detail": text[:middle] + "...[truncated]"}
        if len(_dump(result)) <= budget:
            best = dict(result)
            low = middle + 1
        else:
            high = middle - 1
    return best


def inspect_inputs(root: Path) -> dict:
    """Read input metadata; this authored helper may be tested on synthetic files."""
    root = Path(root)
    candidates, enumeration_clipped = _eligible(root)
    instruction_path = root / "instruction.md"
    instruction = _read_text(instruction_path)[0] if instruction_path.is_file() else ""
    summary = {"version": 1, "files": [], "eligible_files": len(candidates), "inspected_files": 0,
               "omitted_files": len(candidates), "truncated": enumeration_clipped, "budget_chars": MAX_CHARS}
    for path in candidates[:MAX_FILES]:
        kind = KINDS[path.suffix.lower()]
        record = {"path": _clip(path.relative_to(root).as_posix(), 512), "kind": kind,
                  "bytes": path.stat().st_size, "status": "ok", "truncated": False}
        try:
            detail = _detail(path, kind, instruction)
            record["detail"] = _clean(detail)
            record["truncated"] = bool(detail.get("truncated", False))
        except Exception as exc:
            record["status"] = "error"
            record["error_type"] = type(exc).__name__
            record["error"] = _clip(f"{type(exc).__name__}: {exc}", 240)
        remaining = MAX_CHARS - len(_dump(summary)) - 160
        fitted = _fit(record, min(remaining, 11000 if kind == "python" else 2400))
        if fitted is None:
            break
        summary["files"].append(fitted)
        summary["inspected_files"] = len(summary["files"])
        summary["omitted_files"] = len(candidates) - len(summary["files"])
        summary["truncated"] |= bool(fitted.get("truncated"))
    summary["truncated"] |= summary["omitted_files"] > 0
    return summary


def build_inspection_code() -> str:
    """Copy only this authored standalone module, never code supplied by a task."""
    return Path(__file__).read_text(encoding="utf-8")


def parse_inspection(stdout: str) -> dict:
    if not isinstance(stdout, str) or len(stdout.strip()) > MAX_CHARS:
        raise ValueError("Inspection summary exceeds its 12000-character contract")
    result = json.loads(stdout, parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite summary")))
    if not isinstance(result, dict) or result.get("version") != 1 or not isinstance(result.get("files"), list):
        raise ValueError("Invalid inspection summary shape")
    if len(result["files"]) > MAX_FILES or any(not isinstance(item, dict) for item in result["files"]):
        raise ValueError("Invalid inspected file list")
    for key in ("eligible_files", "inspected_files", "omitted_files"):
        if type(result.get(key)) is not int or result[key] < 0:
            raise ValueError("Invalid inspection coverage counts")
    if result["inspected_files"] != len(result["files"]) or result["eligible_files"] != result["inspected_files"] + result["omitted_files"]:
        raise ValueError("Inconsistent inspection coverage counts")
    return result


def format_inspection(stdout: str) -> str:
    """Tolerant readable parent-side formatting; malformed output never crashes."""
    try:
        summary = parse_inspection(stdout)
        text = "INPUT INSPECTION (bounded metadata; source text was never executed):\n" + json.dumps(summary, ensure_ascii=False, indent=2)
        return _clip(text, MAX_CHARS)
    except (ValueError, TypeError, RecursionError, OverflowError):
        sample = _clip(stdout if isinstance(stdout, str) else "[nontext output]", 1000)
        return "Input inspection summary was unavailable or malformed. Bounded diagnostic:\n" + sample


if __name__ == "__main__":
    if sys.platform != "linux" or not os.environ.get("TASK_DIR"):
        print("The standalone inspector requires the verified Linux sandbox and TASK_DIR.", file=sys.stderr)
        raise SystemExit(2)
    try:
        print(_dump(inspect_inputs(Path(os.environ["TASK_DIR"]))))
    except Exception as error:
        print(_clip(f"Input inspection unavailable: {type(error).__name__}: {error}", 300), file=sys.stderr)
        raise SystemExit(1)
