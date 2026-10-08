"""Orchestration tests using synthetic tasks and mocked execution only.

No generated solution is executed on the developer host or sent to a real model.
"""

import contextlib
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from agenthon_agent import agent
from agenthon_agent.execution import ExecutionError, ExecutionResult
from agenthon_agent.house import HouseError, HouseResponseError


MARKER = "12345678-1234-1234-1234-123456789abc"
SECRET = "synthetic-only-model-secret"


def answer(code="pass\n", deliverables=None):
    return json.dumps({"code": code, "deliverables": deliverables or ["results.json"]})


class MockHouse:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests_used = 0
        self.messages = []

    def complete(self, messages, timeout_seconds):
        self.requests_used += 1
        self.messages.append(json.loads(json.dumps(messages)))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


class AgentTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="agenthon-agent-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.task = self.root / "task"
        self.task.mkdir()
        (self.task / "instruction.md").write_text("Compute the requested output in results.json.", encoding="utf-8")
        self.output = self.root / "output"

    @contextlib.contextmanager
    def mock_container(self):
        # Replace this module's os binding, not global os.name: pathlib must keep
        # using the real developer platform. execute_python is always mocked.
        with patch.object(agent, "os", SimpleNamespace(name="posix", environ={
            "AGENTHON_CONTAINER": "1", "MODEL_TOKEN": SECRET,
        })), patch.object(agent, "validate_runtime", return_value=None):
            yield

    def write_success(self, code, task_dir, output_dir, timeout_seconds):
        self.assertEqual(code, "pass\n")
        self.assertTrue((task_dir / "instruction.md").is_file())
        self.assertGreater(timeout_seconds, 0)
        (output_dir / "results.json").write_text('{"value": 2}', encoding="utf-8")
        return ExecutionResult(0, "", "", False)

    def test_synthetic_success_checks_deliverables_without_running_code(self):
        model = MockHouse([answer()])
        with self.mock_container(), patch.object(agent, "execute_python", side_effect=self.write_success) as execute:
            result = agent.solve(self.task, self.output, client=model)
        self.assertTrue(result.completed)
        self.assertEqual(result.model_requests, 1)
        self.assertEqual(result.deliverables, ("results.json",))
        self.assertIn("correctness unverified", result.reason)
        execute.assert_called_once()

    def test_synthetic_execution_failure_is_repaired_with_redacted_diagnostic(self):
        model = MockHouse([answer(), answer()])
        attempts = 0

        def execute(code, task_dir, output_dir, timeout_seconds):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                return ExecutionResult(1, "", "ValueError: " + MARKER + " " + SECRET, False)
            return self.write_success(code, task_dir, output_dir, timeout_seconds)

        with self.mock_container(), patch.object(agent, "execute_python", side_effect=execute):
            result = agent.solve(self.task, self.output, client=model, max_requests=2)
        self.assertTrue(result.completed)
        self.assertEqual(result.model_requests, 2)
        diagnostic = model.messages[1][-1]["content"]
        self.assertIn("Execution failed", diagnostic)
        self.assertIn("[identifier redacted]", diagnostic)
        self.assertIn("[secret redacted]", diagnostic)
        self.assertNotIn(MARKER, diagnostic)
        self.assertNotIn(SECRET, diagnostic)

    def test_failed_repairs_stop_at_request_cap(self):
        model = MockHouse([answer(), answer()])
        with self.mock_container(), patch.object(agent, "execute_python", return_value=ExecutionResult(1, "", "bad input", False)) as execute:
            result = agent.solve(self.task, self.output, client=model, max_requests=2)
        self.assertFalse(result.completed)
        self.assertEqual(result.model_requests, 2)
        self.assertEqual(execute.call_count, 2)
        self.assertIn("bad input", result.reason)

    def test_incomplete_json_generation_is_repaired_before_execution(self):
        model = MockHouse(['{"code":"pass",', answer()])
        with self.mock_container(), patch.object(agent, "execute_python", side_effect=self.write_success) as execute:
            result = agent.solve(self.task, self.output, client=model, max_requests=2)
        self.assertTrue(result.completed)
        self.assertEqual(result.model_requests, 2)
        execute.assert_called_once()
        self.assertIn("complete JSON", model.messages[1][-1]["content"])

    def test_house_error_returns_failure_without_execution_or_hidden_retry(self):
        model = MockHouse([HouseError("House refused the request (HTTP 403)")])
        with self.mock_container(), patch.object(agent, "execute_python") as execute:
            result = agent.solve(self.task, self.output, client=model)
        self.assertFalse(result.completed)
        self.assertEqual(result.model_requests, 1)
        self.assertIn("403", result.reason)
        execute.assert_not_called()

    def test_truncated_house_response_gets_an_explicit_budgeted_shorter_retry(self):
        model = MockHouse([HouseResponseError("House response was truncated at the output-token limit"), answer()])
        with self.mock_container(), patch.object(agent, "execute_python", side_effect=self.write_success) as execute:
            result = agent.solve(self.task, self.output, client=model, max_requests=2)
        self.assertTrue(result.completed)
        self.assertEqual(result.model_requests, 2)
        self.assertIn("shorter complete JSON", model.messages[1][-1]["content"])
        execute.assert_called_once()

    def test_windows_fails_before_model_configuration_or_execution(self):
        with patch.object(agent, "os", SimpleNamespace(name="nt", environ={})), \
             patch.object(agent.HouseClient, "from_env") as configure, \
             patch.object(agent, "execute_python") as execute:
            with self.assertRaisesRegex(RuntimeError, "host execution is disabled"):
                agent.solve(self.task, self.output)
        configure.assert_not_called()
        execute.assert_not_called()

    def test_runtime_preflight_refuses_before_model_request_or_execution(self):
        with patch.object(agent, "os", SimpleNamespace(name="posix", environ={"AGENTHON_CONTAINER": "1"})), \
             patch.object(agent, "validate_runtime", side_effect=ExecutionError("Unsafe synthetic runtime")) as validate, \
             patch.object(agent.HouseClient, "from_env") as configure, \
             patch.object(agent, "execute_python") as execute:
            with self.assertRaisesRegex(ExecutionError, "Unsafe synthetic runtime"):
                agent.solve(self.task, self.output)
        validate.assert_called_once_with()
        configure.assert_not_called()
        execute.assert_not_called()

    def test_nonempty_output_and_overlapping_paths_fail_before_model_call(self):
        self.output.mkdir()
        (self.output / "leftover.csv").write_text("previous output", encoding="utf-8")
        model = MockHouse([])
        with self.mock_container(), patch.object(agent, "execute_python") as execute:
            with self.assertRaisesRegex(ValueError, "fresh empty"):
                agent.solve(self.task, self.output, client=model)
            with self.assertRaisesRegex(ValueError, "separate"):
                agent.solve(self.task, self.task / "nested", client=model)
        self.assertEqual(model.requests_used, 0)
        execute.assert_not_called()

    def test_mismatched_declared_files_trigger_repair(self):
        model = MockHouse([answer(deliverables=["wrong.json"]), answer()])
        with self.mock_container(), patch.object(agent, "execute_python", side_effect=self.write_success):
            result = agent.solve(self.task, self.output, client=model, max_requests=2)
        self.assertTrue(result.completed)
        self.assertIn("Declared files do not match", model.messages[1][-1]["content"])

    def test_expired_budget_does_not_call_model_or_executor(self):
        model = MockHouse([])
        with self.mock_container(), patch.object(agent, "execute_python") as execute:
            result = agent.solve(self.task, self.output, client=model, budget_seconds=1)
        self.assertFalse(result.completed)
        self.assertEqual(model.requests_used, 0)
        execute.assert_not_called()

    def test_parse_accepts_one_json_object_and_nested_relative_files(self):
        content = answer(deliverables=["nested/results.json"])
        self.assertEqual(agent.parse_solution("```json\n" + content + "\n```"), ("pass\n", ["nested/results.json"]))

    def test_parse_rejects_unsafe_declared_paths_and_duplicate_names(self):
        for filename in ("../escape.json", "/absolute.json", "a/../escape.json", "a\\b.json", "C:/drive.json",
                         "reward.json", "nested/pytest_report.json", ".", "./results.json", "a//results.json", "a/", ""):
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                agent.parse_solution(json.dumps({"code": "pass", "deliverables": [filename]}))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            agent.parse_solution(answer(deliverables=["a.csv", "a.csv"]))

    def test_parse_rejects_truncated_json_invalid_shapes_and_python_syntax(self):
        for content in ('{"code":"pass"', "[]", "[" * 2000 + "0" + "]" * 2000, '{"code":1,"deliverables":["x.csv"]}',
                        '{"code":"pass","deliverables":[]}', answer(code="def broken(:")):
            with self.subTest(content=content), self.assertRaises((ValueError, SyntaxError)):
                agent.parse_solution(content)

    def test_safe_diagnostics_redact_environment_secrets_and_uuid(self):
        with patch.object(agent, "os", SimpleNamespace(environ={"MODEL_TOKEN": SECRET, "HTTPS_PROXY": "synthetic-proxy-login"})):
            diagnostic = agent.safe_diagnostic(MARKER + " " + SECRET + " synthetic-proxy-login")
        self.assertEqual(diagnostic, "[identifier redacted] [secret redacted] [secret redacted]")


if __name__ == "__main__":
    unittest.main()
