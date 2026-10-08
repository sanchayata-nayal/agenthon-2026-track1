"""Host-safe executor tests: never launch generated code or alter host limits."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agenthon_agent import execution


def test_windows_refuses_before_process_or_file_creation(monkeypatch, tmp_path):
    monkeypatch.setattr(execution.sys, "platform", "win32")
    popen = Mock(side_effect=AssertionError("No host process may be spawned"))
    staging = Mock(side_effect=AssertionError("No staging may occur"))
    monkeypatch.setattr(execution.subprocess, "Popen", popen)
    monkeypatch.setattr(execution.tempfile, "TemporaryDirectory", staging)
    with pytest.raises(execution.ExecutionError, match="host execution is refused"):
        execution.execute_python("raise AssertionError('must never run')", tmp_path, tmp_path, 1)
    popen.assert_not_called()
    staging.assert_not_called()


def test_linux_without_explicit_marker_refuses(monkeypatch):
    monkeypatch.setattr(execution.sys, "platform", "linux")
    monkeypatch.setattr(execution.platform, "machine", lambda: "x86_64")
    monkeypatch.delenv("AGENTHON_CONTAINER", raising=False)
    with pytest.raises(execution.ExecutionError, match="container marker is missing"):
        execution._validate_outer_container()


def test_child_environment_has_no_parent_secrets_or_proxies(monkeypatch, tmp_path):
    monkeypatch.setenv("MODEL_TOKEN", "test-only-secret")
    monkeypatch.setenv("MODEL_ENDPOINT", "https://model.invalid")
    monkeypatch.setenv("HTTPS_PROXY", "https://proxy.invalid")
    monkeypatch.setenv("unrelated_credentials", "test-only-secret")
    result = execution._child_environment(tmp_path / "input", tmp_path / "output", tmp_path / "scratch")
    assert not any(key.startswith("MODEL_") or "proxy" in key.lower() for key in result)
    assert "unrelated_credentials" not in result
    assert result["TASK_DIR"] == str(tmp_path / "input")
    assert result["OUTPUT_DIR"] == str(tmp_path / "output")
    assert result["OPENBLAS_NUM_THREADS"] == "1"


def test_log_capture_bounds_memory_and_marks_truncation():
    capture = execution._BoundedCapture(5)
    capture.append(b"abc")
    capture.append(b"defghi")
    capture.append(b"x" * 100000)
    assert len(capture.data) == 5
    assert capture.text() == "abcde\n[log truncated]"


def test_log_capture_replaces_invalid_utf8():
    capture = execution._BoundedCapture(5)
    capture.append(b"\xffa")
    assert capture.text() == "\ufffda"


def test_staged_input_and_separate_output_are_required(monkeypatch, tmp_path):
    scratch = tmp_path / "tmp"
    task = scratch / "task"
    output = tmp_path / "output"
    task.mkdir(parents=True)
    output.mkdir()
    (task / "instruction.md").write_text("Test input", encoding="utf-8")
    monkeypatch.setattr(execution, "_SCRATCH_ROOT", scratch)
    assert execution._validate_paths(task, output) == (task.resolve(), output.resolve())
    with pytest.raises(execution.ExecutionError, match="sanitized private staging"):
        execution._validate_paths(output, task)
    with pytest.raises(execution.ExecutionError, match="must be separate"):
        execution._validate_paths(task, task)


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf"), 601])
def test_invalid_deadline_never_spawns(monkeypatch, tmp_path, timeout):
    monkeypatch.setattr(execution, "validate_runtime", lambda: None)
    popen = Mock(side_effect=AssertionError("must not spawn"))
    monkeypatch.setattr(execution.subprocess, "Popen", popen)
    with pytest.raises(execution.ExecutionError, match="timeout"):
        execution.execute_python("print('test')", tmp_path, tmp_path, timeout)
    popen.assert_not_called()


def test_empty_or_oversized_code_never_spawns(monkeypatch, tmp_path):
    monkeypatch.setattr(execution, "validate_runtime", lambda: None)
    popen = Mock(side_effect=AssertionError("must not spawn"))
    monkeypatch.setattr(execution.subprocess, "Popen", popen)
    for code in (" ", "a" * (execution._CODE_LIMIT + 1)):
        with pytest.raises(execution.ExecutionError):
            execution.execute_python(code, tmp_path, tmp_path, 1)
    popen.assert_not_called()


def test_symlink_staging_is_rejected_when_platform_supports_it(tmp_path):
    target = tmp_path / "real"
    target.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Creating symlinks is unavailable for this Windows account")
    with pytest.raises(execution.ExecutionError, match="symbolic link"):
        execution._reject_symlinks(link, "Task input")


def test_seccomp_missing_fails_closed(monkeypatch):
    def missing(*args, **kwargs):
        raise OSError("test-only missing library")
    monkeypatch.setattr(execution.ctypes, "CDLL", missing)
    with pytest.raises(execution.ExecutionError, match="no unsafe fallback"):
        execution._seccomp()


def test_landlock_old_kernel_fails_closed(tmp_path):
    libc = Mock()
    libc.syscall.return_value = 2
    with pytest.raises(execution.ExecutionError, match="ABI >=3"):
        execution._landlock(libc, tmp_path, tmp_path, tmp_path)
    assert libc.syscall.call_count == 1


def test_execute_launch_parameters_with_fully_mocked_child(monkeypatch, tmp_path):
    task, output = tmp_path / "input", tmp_path / "output"
    task.mkdir()
    output.mkdir()
    monkeypatch.setattr(execution, "validate_runtime", lambda: None)
    monkeypatch.setattr(execution, "_SCRATCH_ROOT", tmp_path)
    process = Mock()
    popen = Mock(return_value=process)
    monkeypatch.setattr(execution.subprocess, "Popen", popen)
    expected = execution.ExecutionResult(0, "trusted mocked output", "", False)
    collector = Mock(return_value=expected)
    monkeypatch.setattr(execution, "_collect_output", collector)
    assert execution.execute_python("print('never executed')", task, output, 5) == expected
    arguments, settings = popen.call_args
    assert arguments[0][:3] == [execution.sys.executable, "-I", "-B"]
    assert settings["shell"] is False
    assert settings["close_fds"] is True
    assert settings["start_new_session"] is True
    assert settings["cwd"] == output.resolve()
    assert callable(settings["preexec_fn"])
    assert not execution.Path(arguments[0][3]).exists()  # Private staging was removed.
    collector.assert_called_once_with(process, 5)


def test_startup_failure_is_reported_and_staging_removed(monkeypatch, tmp_path):
    task, output = tmp_path / "input", tmp_path / "output"
    task.mkdir()
    output.mkdir()
    monkeypatch.setattr(execution, "validate_runtime", lambda: None)
    monkeypatch.setattr(execution, "_SCRATCH_ROOT", tmp_path)
    popen = Mock(side_effect=execution.subprocess.SubprocessError("test-only preexec failure"))
    monkeypatch.setattr(execution.subprocess, "Popen", popen)
    with pytest.raises(execution.ExecutionError, match="refused or stopped"):
        execution.execute_python("print('never executed')", task, output, 5)
    assert not list(tmp_path.glob("agenthon-exec-*"))


class _FakeSelector:
    def __init__(self):
        self.entries = {}

    def register(self, stream, events, name):
        self.entries[stream.fileno()] = SimpleNamespace(fileobj=stream, data=name)

    def unregister(self, stream):
        del self.entries[stream.fileno()]

    def get_map(self):
        return self.entries

    def select(self, timeout):
        return [(value, None) for value in self.entries.values()]

    def close(self):
        pass


def _mock_capture_process(monkeypatch, returncode):
    process = Mock(returncode=returncode)
    process.stdout.fileno.return_value = 10
    process.stderr.fileno.return_value = 11
    monkeypatch.setattr(execution.selectors, "DefaultSelector", _FakeSelector)
    monkeypatch.setattr(execution.os, "set_blocking", lambda *args: None)
    killer = Mock()
    monkeypatch.setattr(execution, "_kill_process_group", killer)
    return process, killer


def test_capture_drains_both_streams_without_real_process(monkeypatch):
    process, killer = _mock_capture_process(monkeypatch, 3)
    chunks = {10: iter([b"hello", b""]), 11: iter([b"diagnostic", b""])}
    monkeypatch.setattr(execution.os, "read", lambda fd, size: next(chunks[fd]))
    result = execution._collect_output(process, 5)
    assert result == execution.ExecutionResult(3, "hello", "diagnostic", False)
    killer.assert_not_called()
    process.stdout.close.assert_called_once()
    process.stderr.close.assert_called_once()


def test_capture_timeout_kills_group_without_real_process(monkeypatch):
    process, killer = _mock_capture_process(monkeypatch, -9)
    clock = iter([0.0, 2.0])
    monkeypatch.setattr(execution.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(execution.os, "read", lambda *args: b"")
    result = execution._collect_output(process, 1)
    assert result == execution.ExecutionResult(-9, "", "", True)
    killer.assert_called_once_with(process)
    process.wait.assert_called_once_with(timeout=2)
