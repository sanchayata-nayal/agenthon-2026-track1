"""Measure public input inspection in the hardened Linux sandbox, without a model.

Only aggregate reader/execution metadata leaves the probe. Public task values,
templates, inspector stdout/stderr, graders and financial verdicts are excluded.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from agenthon_agent.execution import ExecutionError, execute_python, validate_runtime
from agenthon_agent.task import load_task, redact_markers


OVERALL_SECONDS = 300.0
CHILD_SECONDS = 20.0
REPORT_LIMIT = 12_001  # The inspector's 12,000-character JSON plus a newline.


class InspectionReportError(ValueError):
    """A safe diagnostic about report structure, never an input value."""


def _integer(value: object, label: str) -> int:
    if type(value) is not int or value < 0:
        raise InspectionReportError(f"Invalid {label} count")
    return value


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InspectionReportError("Duplicate report JSON keys")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise InspectionReportError("Non-finite report JSON number")


def _report_metrics(stdout: str, task) -> dict:
    """Strictly check counts/file identities and retain no data previews."""
    from agenthon_agent.inspection import CONTROL_FILES, EXCLUDED, KINDS, parse_inspection

    if not isinstance(stdout, str) or len(stdout) > REPORT_LIMIT:
        raise InspectionReportError("Inspector report exceeds its character bound")
    try:
        json.loads(stdout, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        report = parse_inspection(stdout)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise InspectionReportError("Inspector emitted malformed JSON") from exc
    except ValueError as exc:
        raise InspectionReportError("Inspector report violates its JSON contract") from exc
    if not isinstance(report, dict) or report.get("version") != 1:
        raise InspectionReportError("Inspector report version must be 1")
    files = report.get("files")
    if not isinstance(files, list) or len(files) > 12:
        raise InspectionReportError("Invalid bounded inspector file records")
    eligible = _integer(report.get("eligible_files"), "eligible files")
    inspected = _integer(report.get("inspected_files"), "inspected files")
    omitted = _integer(report.get("omitted_files"), "omitted files")
    if inspected != len(files) or eligible != inspected + omitted:
        raise InspectionReportError("Inspector file coverage counts do not agree")
    supplied = {redact_markers(relative.as_posix()): relative for relative in task.files
                if relative.suffix.lower() in KINDS and relative.name not in CONTROL_FILES
                and not relative.name.startswith((".", "oracle_", "answer_key", "test_", "verifier"))
                and not any(part in EXCLUDED or part.startswith(".") for part in relative.parts)}
    if eligible != len(supplied):
        raise InspectionReportError("Inspector eligible count disagrees with staged supported inputs")
    if type(report.get("truncated")) is not bool or report.get("budget_chars") != 12_000:
        raise InspectionReportError("Inspector report budget metadata is invalid")

    seen = set()
    errors = Counter()
    ok_files = skipped_files = truncated_files = 0
    for record in files:
        if not isinstance(record, dict):
            raise InspectionReportError("Invalid inspector file record")
        name = record.get("path")
        if not isinstance(name, str):
            raise InspectionReportError("Inspector record lacks an input path")
        path = PurePosixPath(name)
        if (path.is_absolute() or path.as_posix() != name or ".." in path.parts
                or "\\" in name or name not in supplied or name in seen):
            raise InspectionReportError("Inspector file identity is invalid or duplicated")
        seen.add(name)
        if record.get("kind") != KINDS[supplied[name].suffix.lower()]:
            raise InspectionReportError("Inspector input kind disagrees with its file extension")
        if _integer(record.get("bytes"), "file bytes") != (task.root / supplied[name]).stat().st_size:
            raise InspectionReportError("Inspector file size disagrees with the supplied input")
        status = record.get("status")
        if status not in {"ok", "error", "skipped"}:
            raise InspectionReportError("Inspector file status is invalid")
        if status == "ok":
            ok_files += 1
        elif status == "skipped":
            skipped_files += 1
        else:
            # Error messages can contain input values: retain class names only.
            error_type = record.get("error_type", "unspecified_reader_error")
            if not isinstance(error_type, str) or not error_type.isidentifier() or len(error_type) > 80:
                error_type = "unspecified_reader_error"
            errors[error_type] += 1
        if record.get("truncated") is True:
            truncated_files += 1
    return {
        "eligible_files": eligible,
        "inspected_files": inspected,
        "schema_file_count": ok_files,
        "omitted_files": omitted,
        "coverage_fraction": round(inspected / eligible, 6) if eligible else None,
        "skipped_files": skipped_files,
        "reader_error_files": sum(errors.values()),
        "reader_error_types": dict(sorted(errors.items())),
        "sample_truncated_files": truncated_files,
        "report_truncated": report["truncated"],
    }


def _base_row(unit: Path) -> dict:
    return {
        "unit": redact_markers(unit.name)[:160],
        "category": "unknown",
        "input_files": None,
        "schema_file_count": 0,
        "elapsed_seconds": 0.0,
        "inspect_exit": None,
        "timed_out": False,
        "status": "not_reached",
        "error_reason": "Overall inspection deadline exhausted",
    }


def run_probe(units_dir: Path, out: Path) -> tuple[dict, int]:
    started = time.monotonic()
    deadline = started + OVERALL_SECONDS
    # Refuse host execution before enumerating inputs or creating any files.
    validate_runtime()
    from agenthon_agent.inspection import build_inspection_code

    if units_dir.is_symlink() or not units_dir.is_dir():
        raise ValueError("Public units directory must be an existing regular directory")
    if out.exists() or out.is_symlink():
        raise ValueError("Evidence path must be fresh")
    units = [unit for unit in sorted(units_dir.iterdir())
             if unit.is_dir() and (unit / "instruction.md").is_file()]
    if not units:
        raise ValueError("No public task instructions found")
    code = build_inspection_code()
    records = []
    for unit in units:
        row = _base_row(unit)
        if deadline - time.monotonic() <= 2:
            records.append(row)
            continue
        unit_started = time.monotonic()
        try:
            task = load_task(unit)
            row["category"] = redact_markers(task.category)[:160]
            row["input_files"] = len(task.files)
            # Each stage (including the largest public unit) is removed before
            # proceeding, so /tmp holds only this task and its empty output.
            with tempfile.TemporaryDirectory(prefix="public-inspection-") as directory:
                scratch = Path(directory)
                staged, output = scratch / "task", scratch / "output"
                task.stage(staged)
                output.mkdir()
                remaining = deadline - time.monotonic()
                if remaining <= 2:
                    records.append(row)
                    continue
                result = execute_python(code, staged, output, min(CHILD_SECONDS, remaining - 2))
                row["inspect_exit"] = result.exit_code
                row["timed_out"] = result.timed_out
                if any(output.iterdir()):
                    raise InspectionReportError("Trusted inspection unexpectedly wrote output files")
                if result.timed_out or result.exit_code != 0:
                    row.update(status="failed", error_reason=(
                        "Inspector timed out" if result.timed_out else
                        f"Inspector exited with code {result.exit_code}; raw diagnostics deliberately excluded"))
                else:
                    row.update(_report_metrics(result.stdout, task))
                    row.update(status=("completed_with_file_errors" if row["reader_error_files"] else "completed"),
                               error_reason=("One or more input readers reported errors; financial correctness unevaluated"
                                             if row["reader_error_files"] else ""))
        except InspectionReportError as exc:
            row.update(status="failed", error_reason=redact_markers(str(exc))[:240])
        except Exception as exc:
            # Exception messages may include task values or filesystem details.
            row.update(status="failed", error_reason=f"Inspection setup/execution failed ({type(exc).__name__})")
        finally:
            row["elapsed_seconds"] = round(time.monotonic() - unit_started, 4)
        records.append(row)

    counts = Counter(row["status"] for row in records)
    failed = counts["failed"] + counts["not_reached"]
    summary = {
        "mode": "public_input_inspection_only",
        "house_model": "not_called",
        "financial_correctness": "not_evaluated",
        "overall_deadline_seconds": OVERALL_SECONDS,
        "per_child_limit_seconds": CHILD_SECONDS,
        "elapsed_seconds": round(time.monotonic() - started, 4),
        "selected_units": len(records),
        "status_counts": dict(sorted(counts.items())),
        "eligible_files": sum(row.get("eligible_files", 0) for row in records),
        "inspected_files": sum(row.get("inspected_files", 0) for row in records),
        "omitted_files": sum(row.get("omitted_files", 0) for row in records),
        "reader_error_files": sum(row.get("reader_error_files", 0) for row in records),
        "valid_execution_and_reports": failed == 0,
        "coverage_note": "The bounded first inspection can omit eligible files and truncate samples; neither is a financial verdict.",
        "records": records,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, allow_nan=False)
        handle.write("\n")
    return summary, 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--units-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary, code = run_probe(args.units_dir, args.out)
    except (ExecutionError, ValueError, OSError) as exc:
        # Known preflight messages are authored and do not include task values.
        reason = str(exc) if isinstance(exc, ExecutionError) else type(exc).__name__
        print(json.dumps({"mode": "public_input_inspection_only", "status": "refused",
                          "error_reason": redact_markers(reason)[:240]}), file=sys.stderr)
        return 2
    print(json.dumps({key: value for key, value in summary.items() if key != "records"}, allow_nan=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
