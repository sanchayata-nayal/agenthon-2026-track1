"""Synthetic input-only tests; never execute the standalone probe source."""
import ast
import json
from pathlib import Path
import zipfile

import pytest

from agenthon_agent import inspection


SYNTHETIC_UUID = "12345678-1234-1234-1234-123456789abc"


def _summary(files=None):
    files = [] if files is None else files
    return {"version": 1, "files": files, "eligible_files": len(files),
            "inspected_files": len(files), "omitted_files": 0,
            "truncated": False, "budget_chars": 12000}


def test_standalone_source_is_authored_and_syntax_valid():
    source = inspection.build_inspection_code()
    tree = ast.parse(source)
    assert "def inspect_inputs(" in source
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    assert not any(isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec", "compile", "__import__"}
                   for node in calls)
    assert len(source.encode("utf-8")) < 1024**2


def test_csv_headers_three_rows_and_uuid_redaction(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("date,id,value\n2026-01-01," + SYNTHETIC_UUID + ",1\n2026-01-02,b,2\n2026-01-03,c,3\n2026-01-04,d,4\n", encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    record = result["files"][0]
    assert record["kind"] == "csv"
    assert record["detail"]["headers"] == ["date", "id", "value"]
    assert len(record["detail"]["rows"]) == 3
    assert SYNTHETIC_UUID not in inspection._dump(result)
    assert "[identifier redacted]" in inspection._dump(result)
    assert record["truncated"]


def test_tsv_keeps_tsv_header_and_values(tmp_path):
    path = tmp_path / "data.tsv"
    path.write_text("id\tprice\na\t3.2\nb\t4.1\n", encoding="utf-8")
    detail = inspection._csv_detail(path, "price")
    assert detail["headers"] == ["id", "price"]
    assert detail["sample_columns"] == ["price", "id"]
    assert detail["rows"] == [["3.2", "a"], ["4.1", "b"]]


def test_small_json_parameters_preserve_values_and_bound_arrays(tmp_path):
    path = tmp_path / "params.json"
    path.write_text(json.dumps({"seed": 2026, "names": ["a", "b", "c", "d"], "nested": {"id": SYNTHETIC_UUID}}), encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    structure = result["files"][0]["detail"]["structure"]
    assert structure["values"]["seed"] == 2026
    assert structure["values"]["names"]["length"] == 4
    assert structure["values"]["names"]["items"] == ["a", "b", "c"]
    assert SYNTHETIC_UUID not in inspection._dump(result)


def test_oversized_json_is_never_partially_parsed(monkeypatch, tmp_path):
    path = tmp_path / "large.json"
    path.write_text('"' + "a" * (inspection.MAX_READ_BYTES + 10) + '"', encoding="utf-8")
    def refuse_parse(*args, **kwargs):
        raise AssertionError("Oversized JSON must not be parsed")
    monkeypatch.setattr(inspection.json, "loads", refuse_parse)
    detail = inspection._json_detail(path)
    assert detail["truncated"]
    assert "128 KiB" in detail["reason"]
    assert len(detail["preview"]) <= 1200


def test_nonfinite_input_does_not_abort_serialization(tmp_path):
    (tmp_path / "params.json").write_text('{"big":1e999,"undefined":NaN}', encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    assert result["files"][0]["status"] == "ok"
    encoded = inspection._dump(result)
    assert "nonfinite" in encoded
    cleaned = inspection._clean({"a": float("nan"), "b": float("inf"), "c": float("-inf")})
    json.dumps(cleaned, allow_nan=False)


def test_reader_failure_has_class_only_evidence_field(tmp_path):
    (tmp_path / "broken.json").write_text('{"unclosed":', encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    assert result["files"][0]["status"] == "error"
    assert result["files"][0]["error_type"] == "JSONDecodeError"
    assert len(result["files"][0]["error"]) <= 240


def test_python_template_is_text_and_complete_when_small(tmp_path):
    code = "raise AssertionError('Task code must never be imported')\n"
    (tmp_path / "template.py").write_bytes(code.encode("utf-8"))
    (tmp_path / "data.csv").write_text("x\n1\n", encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    assert result["files"][0]["kind"] == "python"
    assert result["files"][0]["detail"]["source"] == code
    assert result["files"][0]["detail"]["executed"] is False


def test_oversized_template_and_total_budget_are_bounded(tmp_path):
    (tmp_path / "template.py").write_text("# synthetic template line\n" * 1000, encoding="utf-8")
    for index in range(16):
        (tmp_path / f"data{index:02}.json").write_text(json.dumps({str(key): "b" * 150 for key in range(24)}), encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    assert len(result["files"]) <= 12
    assert result["eligible_files"] == 17
    assert result["omitted_files"] > 0
    assert result["truncated"]
    assert len(inspection._dump(result)) <= 12000
    assert len(inspection.format_inspection(inspection._dump(result))) <= 12000


def test_graders_controls_and_hidden_files_are_excluded(tmp_path):
    for dirname in ("checks", "reference_data", ".hidden"):
        directory = tmp_path / dirname
        directory.mkdir()
        (directory / "secret.py").write_text("raise AssertionError('never import')", encoding="utf-8")
    for filename in ("instruction.md", "AGENTS.md", "answer_key.json", "oracle_values.csv", "test_outputs.py", "verifier.py"):
        (tmp_path / filename).write_text("excluded synthetic material", encoding="utf-8")
    (tmp_path / "input.csv").write_text("x\n1\n", encoding="utf-8")
    result = inspection.inspect_inputs(tmp_path)
    assert result["eligible_files"] == 1
    assert result["files"][0]["path"] == "input.csv"


def test_parquet_pqt_metadata_and_synthetic_sample(tmp_path):
    arrow = pytest.importorskip("pyarrow")
    parquet = pytest.importorskip("pyarrow.parquet")
    path = tmp_path / "stock_chars.pqt"
    parquet.write_table(arrow.table({"id": ["a", "b", "c", "d"], "value": [1.0, 2.0, None, 4.0]}), path)
    result = inspection.inspect_inputs(tmp_path)
    record = result["files"][0]
    assert record["kind"] == "parquet"
    assert record["status"] == "ok"
    assert record["detail"]["rows"] == 4
    assert record["detail"]["columns"] == 2
    assert len(record["detail"]["sample_rows"]) == 3
    assert {field["name"] for field in record["detail"]["schema"]} == {"id", "value"}


def test_parquet_sample_skips_large_selected_column_chunks(monkeypatch, tmp_path):
    arrow = pytest.importorskip("pyarrow")
    parquet = pytest.importorskip("pyarrow.parquet")
    path = tmp_path / "data.parquet"
    parquet.write_table(arrow.table({"x": [1, 2, 3]}), path)
    monkeypatch.setattr(inspection, "MAX_PARQUET_SAMPLE_BYTES", 0)
    detail = inspection._parquet_detail(path, "")
    assert detail["rows"] == 3
    assert detail["sample_rows"] == []
    assert "8 MiB" in detail["sample_skipped"]


def test_xlsx_sheet_and_header_metadata_from_synthetic_workbook(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    workbook = openpyxl.Workbook()
    workbook.active.title = "Inputs"
    workbook.active.append(["date", "amount"])
    workbook.active.append(["2026-01-01", 10])
    path = tmp_path / "data.xlsx"
    workbook.save(path)
    workbook.close()
    result = inspection.inspect_inputs(tmp_path)
    detail = result["files"][0]["detail"]
    assert result["files"][0]["status"] == "ok"
    assert detail["sheet_count"] == 1
    assert detail["sheets"][0]["name"] == "Inputs"
    assert detail["sheets"][0]["headers"][:2] == ["date", "amount"]


def test_html_is_bounded_redacted_source_text(tmp_path):
    (tmp_path / "input.html").write_text("<script>neverRun()</script>" + SYNTHETIC_UUID + "x" * 3000, encoding="utf-8")
    detail = inspection.inspect_inputs(tmp_path)["files"][0]["detail"]
    assert detail["executed"] is False
    assert len(detail["preview"]) <= 1800
    assert SYNTHETIC_UUID not in detail["preview"]
    assert detail["truncated"]


def test_zip_metadata_never_extracts_members(tmp_path):
    path = tmp_path / "data.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("../../outside.txt", "synthetic bytes")
    detail = inspection.inspect_inputs(tmp_path)["files"][0]["detail"]
    assert detail["member_count"] == 1
    assert detail["expanded_bytes"] == len("synthetic bytes")
    assert not (tmp_path / "outside.txt").exists()


@pytest.mark.parametrize("value", ["invalid json", "[]", "{}", "NaN", "x" * 13000, None])
def test_formatter_returns_friendly_bounded_fallback(value):
    text = inspection.format_inspection(value)
    assert "unavailable or malformed" in text
    assert len(text) <= 12000


def test_formatter_redacts_even_supplied_summary_values():
    value = _summary([{"path": "input.csv", "detail": {"id": SYNTHETIC_UUID}}])
    text = inspection.format_inspection(json.dumps(value))
    assert SYNTHETIC_UUID not in text
    assert "[identifier redacted]" in text


def test_parser_rejects_inconsistent_coverage_and_file_cap():
    value = _summary()
    value["omitted_files"] = 1
    with pytest.raises(ValueError, match="coverage"):
        inspection.parse_inspection(json.dumps(value))
    with pytest.raises(ValueError, match="file list"):
        inspection.parse_inspection(json.dumps(_summary([{}] * 13)))


def test_empty_directory_summary_still_valid(tmp_path):
    value = inspection.inspect_inputs(tmp_path)
    assert value["eligible_files"] == 0
    assert inspection.parse_inspection(inspection._dump(value)) == value
