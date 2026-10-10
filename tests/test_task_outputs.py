"""Bounded input staging and basic deliverable validation, without graders."""

import os
import stat
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from agenthon_agent import outputs, task
from agenthon_agent.outputs import OutputError, validate_outputs
from agenthon_agent.task import TaskError, load_task


MARKER = "12345678-1234-1234-1234-123456789abc"


class TaskOutputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="agenthon-task-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.input = self.root / "input"
        self.input.mkdir()
        (self.input / "instruction.md").write_text("Produce requested results.json. " + MARKER, encoding="utf-8")
        self.output = self.root / "output"
        self.output.mkdir()

    def test_task_excludes_graders_controls_and_hidden_files_and_redacts_context(self):
        (self.input / "data.csv").write_text("id,value\n" + MARKER + ",2\n", encoding="utf-8")
        for relative in ("checks/test_outputs.py", "reference/answer.csv", "solution/solution.py", "dev/run.py",
                         ".secret", "oracle_output.csv", "answer_key.csv", "AGENTS.md", "manifest.json"):
            path = self.input / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("EXCLUDED-GRADER-CONTENT", encoding="utf-8")
        loaded = load_task(self.input)
        self.assertEqual(loaded.files, (Path("data.csv"),))
        context = loaded.context()
        self.assertIn("data.csv", context)
        self.assertIn("[identifier redacted]", context)
        self.assertNotIn("EXCLUDED-GRADER-CONTENT", context)
        self.assertNotIn(MARKER, context)
        destination = self.root / "staged"
        loaded.stage(destination)
        self.assertEqual({path.name for path in destination.iterdir()}, {"instruction.md", "data.csv"})
        self.assertNotIn(MARKER, (destination / "instruction.md").read_text(encoding="utf-8"))
        # Preserve data bytes for the financial computation; only prose/context is redacted.
        self.assertEqual((destination / "data.csv").read_bytes(), (self.input / "data.csv").read_bytes())

    def test_uuid_in_supplied_filename_is_redacted_from_model_context(self):
        (self.input / (MARKER + ".csv")).write_text("value\n2\n", encoding="utf-8")
        self.assertNotIn(MARKER, load_task(self.input).context())

    def test_task_metadata_reads_declared_timeout_and_category(self):
        (self.input / "card.toml").write_text('[metadata]\ncategory="rates"\n[agent]\ntimeout_sec=120\n', encoding="utf-8")
        loaded = load_task(self.input)
        self.assertEqual(loaded.category, "rates")
        self.assertEqual(loaded.timeout_seconds, 120)
        self.assertNotIn(Path("card.toml"), loaded.files)

    def test_context_explains_actual_legacy_input_path_translation(self):
        data = self.input / "environment" / "data"
        data.mkdir(parents=True)
        (data / "synthetic.csv").write_text("price\n2\n", encoding="utf-8")
        (self.input / "instruction.md").write_text("Read /app/data/synthetic.csv.", encoding="utf-8")
        loaded = load_task(self.input)
        self.assertIn("TASK_DIR/environment/data", loaded.context())
        self.assertIn("environment/data/synthetic.csv", loaded.context())
        staged = self.root / "staged"
        loaded.stage(staged)
        self.assertEqual((staged / "environment/data/synthetic.csv").read_text(), "price\n2\n")
        self.assertFalse((staged / "data").exists())  # No duplicate copies or expanded scratch use.

    def test_oversized_task_staging_is_rejected_before_copy(self):
        with (self.input / "large.bin").open("wb") as stream:
            stream.truncate(task.MAX_STAGE_BYTES + 1)
        with self.assertRaisesRegex(TaskError, "staging limit"):
            load_task(self.input)

    def test_oversized_instruction_and_invalid_timeout_are_rejected(self):
        (self.input / "instruction.md").write_bytes(b"x" * (128 * 1024 + 1))
        with self.assertRaisesRegex(TaskError, "instruction.md"):
            load_task(self.input)
        (self.input / "instruction.md").write_text("Valid instructions.", encoding="utf-8")
        (self.input / "card.toml").write_text("[agent]\ntimeout_sec=-1\n", encoding="utf-8")
        with self.assertRaisesRegex(TaskError, "timeout"):
            load_task(self.input)

    def test_valid_output_names_are_sorted_and_nested_files_are_allowed(self):
        (self.output / "results.json").write_text('{"value":2}', encoding="utf-8")
        (self.output / "tables").mkdir()
        (self.output / "tables" / "prices.csv").write_text("price\n2\n", encoding="utf-8")
        self.assertEqual(validate_outputs(self.output), ["results.json", "tables/prices.csv"])

    def test_empty_output_is_rejected(self):
        with self.assertRaisesRegex(OutputError, "No deliverables"):
            validate_outputs(self.output)

    def test_malformed_and_nonfinite_json_are_rejected(self):
        for content in ('{"incomplete":', '{"x":NaN}', '{"x":Infinity}', '{"x":-Infinity}', '{"x":1e999}'):
            with self.subTest(content=content):
                (self.output / "results.json").write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(OutputError, "Malformed JSON"):
                    validate_outputs(self.output)

    def test_deeply_nested_json_is_reported_as_invalid_output(self):
        (self.output / "results.json").write_text("[" * 2000 + "0" + "]" * 2000, encoding="utf-8")
        with self.assertRaises(OutputError):
            validate_outputs(self.output)

    def test_verifier_owned_reward_and_report_names_are_rejected(self):
        for filename in outputs.RESERVED:
            path = self.output / filename
            path.write_text("{}", encoding="utf-8")
            with self.subTest(filename=filename), self.assertRaisesRegex(OutputError, "verifier"):
                validate_outputs(self.output)
            path.unlink()

    def test_case_collisions_are_rejected_even_on_case_insensitive_hosts(self):
        upper = self.output / "Prices.csv"
        lower = self.output / "prices.csv"
        upper.write_text("1", encoding="utf-8")
        lower.write_text("2", encoding="utf-8")
        with patch.object(type(self.output), "rglob", return_value=[upper, lower]):
            with self.assertRaisesRegex(OutputError, "collide"):
                validate_outputs(self.output)

    def test_non_nfc_filename_is_rejected(self):
        (self.output / "e\u0301.csv").write_text("1", encoding="utf-8")
        with self.assertRaisesRegex(OutputError, "non-NFC"):
            validate_outputs(self.output)

    def test_symbolic_link_metadata_is_rejected_without_needing_windows_link_privilege(self):
        path = self.output / "link.csv"
        path.write_text("1", encoding="utf-8")
        with patch.object(type(path), "lstat", return_value=SimpleNamespace(st_mode=stat.S_IFLNK)):
            with self.assertRaisesRegex(OutputError, "links"):
                validate_outputs(self.output)

    def test_hardlinks_are_rejected_where_supported(self):
        source = self.output / "source.csv"
        source.write_text("1", encoding="utf-8")
        try:
            os.link(source, self.output / "linked.csv")
        except OSError:
            self.skipTest("This filesystem does not support creating test hard links")
        with self.assertRaisesRegex(OutputError, "Hard links"):
            validate_outputs(self.output)

    def test_special_permission_metadata_is_rejected(self):
        path = self.output / "setuid.csv"
        path.write_text("1", encoding="utf-8")
        with patch.object(type(path), "lstat", return_value=SimpleNamespace(st_mode=stat.S_IFREG | stat.S_ISUID)):
            with self.assertRaisesRegex(OutputError, "permission"):
                validate_outputs(self.output)

    def test_file_size_and_file_count_limits_are_enforced(self):
        oversized = self.output / "large.csv"
        oversized.write_bytes(b"x" * 9)
        with patch.object(outputs, "MAX_BYTES", 8):
            with self.assertRaisesRegex(OutputError, "size limit"):
                validate_outputs(self.output)
        oversized.unlink()
        for index in range(257):
            (self.output / f"file-{index}.csv").write_text("1", encoding="utf-8")
        with self.assertRaisesRegex(OutputError, "file count"):
            validate_outputs(self.output)

    def test_excessive_output_directory_depth_is_rejected(self):
        directory = self.output.joinpath(*("a" for _ in range(8)))
        directory.mkdir(parents=True)
        (directory / "result.csv").write_text("1", encoding="utf-8")
        with self.assertRaisesRegex(OutputError, "depth"):
            validate_outputs(self.output)


if __name__ == "__main__":
    unittest.main()
