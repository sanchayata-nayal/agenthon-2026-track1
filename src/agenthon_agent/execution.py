"""Fail-closed execution of generated Python inside a hardened Linux container.

The outer runner must use a read-only root filesystem, UID 65534, and a private
noexec/nosuid/nodev /tmp tmpfs. This module adds Landlock filesystem confinement,
seccomp syscall filtering, resource limits, and a wall-clock deadline. It is not
a replacement for that outer container. No generated code runs on Windows.
"""

from __future__ import annotations

import ctypes
import errno
import math
import os
from pathlib import Path
import platform
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass


class ExecutionError(RuntimeError):
    """The execution environment could not safely launch generated code."""


@dataclass(frozen=True)
class ExecutionResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool


_LOG_LIMIT = 64 * 1024  # Per stream; drain excess bytes without retaining them.
_CODE_LIMIT = 1024 * 1024
_MEMORY_LIMIT = 2 * 1024**3
_FILE_LIMIT = 64 * 1024**2
_SCRATCH_ROOT = Path("/tmp")


class _BoundedCapture:
    def __init__(self, limit: int = _LOG_LIMIT):
        self.limit = limit
        self.data = bytearray()
        self.truncated = False

    def append(self, chunk: bytes) -> None:
        remaining = max(0, self.limit - len(self.data))
        self.data.extend(chunk[:remaining])
        self.truncated |= len(chunk) > remaining

    def text(self) -> str:
        result = self.data.decode("utf-8", errors="replace")
        if self.truncated:
            result += "\n[log truncated]"
        return result


def _validate_outer_container() -> None:
    # This check deliberately precedes all process creation and staging writes.
    if sys.platform != "linux":
        raise ExecutionError("Generated code requires the hardened Linux Docker runner; host execution is refused.")
    if platform.machine().lower() not in {"x86_64", "amd64"}:
        raise ExecutionError("The execution sandbox requires Linux/amd64.")
    if os.environ.get("AGENTHON_CONTAINER") != "1":
        raise ExecutionError("The explicit AGENTHON_CONTAINER=1 container marker is missing.")
    if os.getuid() != 65534:
        raise ExecutionError("The generated-code sandbox requires container UID 65534.")
    if not (Path("/.dockerenv").is_file() or Path("/run/.containerenv").is_file()):
        raise ExecutionError("A Docker/Podman container marker is required.")
    if sum(1 for _ in Path("/proc/self/task").iterdir()) != 1:
        raise ExecutionError("The launcher must remain single-threaded for safe pre-exec sandbox initialization.")
    if not os.statvfs("/").f_flag & os.ST_RDONLY:
        raise ExecutionError("The outer container root filesystem must be read-only.")
    scratch_flags = os.statvfs(_SCRATCH_ROOT).f_flag
    required_flags = os.ST_NOEXEC | os.ST_NOSUID | os.ST_NODEV
    if scratch_flags & required_flags != required_flags:
        raise ExecutionError("/tmp must be a private noexec,nosuid,nodev tmpfs in the outer container.")
    # statvfs flags alone do not distinguish a bind mount from a tmpfs.
    mounts = Path("/proc/self/mountinfo").read_text(encoding="utf-8")
    if not any(line.split(" - ", 1)[0].split()[4] == "/tmp"
               and line.split(" - ", 1)[1].split()[0] == "tmpfs"
               for line in mounts.splitlines() if " - " in line):
        raise ExecutionError("/tmp must be mounted as a dedicated tmpfs.")


def _reject_symlinks(directory: Path, label: str) -> None:
    if directory.is_symlink():
        raise ExecutionError(f"{label} must not be a symbolic link.")
    for parent in directory.parents:
        if parent.is_symlink():
            raise ExecutionError(f"{label} must not traverse a symbolic link.")
    if not directory.is_dir():
        raise ExecutionError(f"{label} must be an existing directory.")
    for current, directories, files in os.walk(directory, followlinks=False):
        for name in directories + files:
            path = Path(current) / name
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode) or not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise ExecutionError(f"{label} contains a symbolic link or special file.")


def _validate_paths(task_dir: Path, output_dir: Path) -> tuple[Path, Path]:
    task_dir = Path(task_dir).absolute()
    output_dir = Path(output_dir).absolute()
    _reject_symlinks(task_dir, "Task input")
    _reject_symlinks(output_dir, "Output")
    task_dir, output_dir = task_dir.resolve(), output_dir.resolve()
    scratch = _SCRATCH_ROOT.resolve()
    if task_dir == scratch or not task_dir.is_relative_to(scratch):
        raise ExecutionError("Task input must be a sanitized private staging directory under /tmp.")
    if task_dir == output_dir or task_dir.is_relative_to(output_dir) or output_dir.is_relative_to(task_dir):
        raise ExecutionError("Task input and output directories must be separate and must not contain each other.")
    if output_dir == scratch or output_dir == Path(output_dir.anchor):
        raise ExecutionError("The output directory must not expose the filesystem root or all of /tmp.")
    return task_dir, output_dir


def _child_environment(task_dir: Path, output_dir: Path, work_dir: Path) -> dict[str, str]:
    # An allowlist also removes arbitrary credentials, not just MODEL_* tokens.
    return {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TZ": "UTC",
        "HOME": str(work_dir),
        "TMPDIR": str(work_dir),
        "XDG_CACHE_HOME": str(work_dir / "cache"),
        "MPLCONFIGDIR": str(work_dir / "matplotlib"),
        "NUMBA_CACHE_DIR": str(work_dir / "numba"),
        "TASK_DIR": str(task_dir),
        "OUTPUT_DIR": str(output_dir),
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
        "NUMBA_NUM_THREADS": "1",
        "POLARS_MAX_THREADS": "1",
        "ARROW_NUM_THREADS": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "MPLBACKEND": "Agg",
    }


# Landlock UAPI constants: https://docs.kernel.org/userspace-api/landlock.html
_LL_CREATE = 444
_LL_ADD_RULE = 445
_LL_RESTRICT = 446
_LL_VERSION = 1
_LL_PATH_BENEATH = 1
_LL_EXECUTE = 1 << 0
_LL_WRITE_FILE = 1 << 1
_LL_READ_FILE = 1 << 2
_LL_READ_DIR = 1 << 3
_LL_REMOVE_DIR = 1 << 4
_LL_REMOVE_FILE = 1 << 5
_LL_MAKE_DIR = 1 << 7
_LL_MAKE_REG = 1 << 8
_LL_MAKE_SYM = 1 << 12
_LL_REFER = 1 << 13
_LL_TRUNCATE = 1 << 14


def validate_runtime() -> None:
    """Check outer confinement and kernel/library support before spending model calls.

    This query does not change the calling process's security policy. Actual
    restrictions are still installed and checked in every generated child.
    """
    _validate_outer_container()
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    version = libc.syscall(ctypes.c_long(_LL_CREATE), None, ctypes.c_size_t(0), ctypes.c_uint(_LL_VERSION))
    if version < 3:
        raise ExecutionError("Landlock ABI >=3 is required; do not spend a model request in this runtime.")
    try:
        lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
        for symbol in ("seccomp_init", "seccomp_load", "seccomp_rule_add_array", "seccomp_syscall_resolve_name"):
            getattr(lib, symbol)
    except (OSError, AttributeError) as exc:
        raise ExecutionError("libseccomp is required; no unsafe fallback is available.") from exc


class _RulesetAttr(ctypes.Structure):
    _fields_ = [("handled_access_fs", ctypes.c_uint64)]


class _PathBeneathAttr(ctypes.Structure):
    _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


def _landlock(libc: ctypes.CDLL, task_dir: Path, output_dir: Path, work_dir: Path) -> None:
    libc.syscall.restype = ctypes.c_long
    version = libc.syscall(ctypes.c_long(_LL_CREATE), None, ctypes.c_size_t(0), ctypes.c_uint(_LL_VERSION))
    if version < 3:
        raise ExecutionError("Landlock ABI >=3 is required; generated code was not executed.")
    # Handle every filesystem permission supported through this known ABI.
    # ABI 4 adds network rules; seccomp blocks network syscalls instead.
    # ABI 5 adds device ioctl; ABI 6 adds scope controls (not fs permissions).
    handled = (1 << 15) - 1
    if version >= 5:
        handled |= 1 << 15
    attr = _RulesetAttr(handled)
    ruleset = libc.syscall(ctypes.c_long(_LL_CREATE), ctypes.byref(attr), ctypes.sizeof(attr), 0)
    if ruleset < 0:
        raise ExecutionError(f"Landlock ruleset creation failed (errno {ctypes.get_errno()}).")
    read = _LL_READ_FILE | _LL_READ_DIR
    write = (read | _LL_WRITE_FILE | _LL_REMOVE_DIR | _LL_REMOVE_FILE | _LL_MAKE_DIR
             | _LL_MAKE_REG | _LL_MAKE_SYM | _LL_REFER | _LL_TRUNCATE)

    def allow(path: Path, access: int) -> None:
        if not path.exists():
            return
        fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        try:
            if not stat.S_ISDIR(os.fstat(fd).st_mode):
                access &= _LL_READ_FILE | _LL_WRITE_FILE | _LL_EXECUTE | _LL_TRUNCATE
            rule = _PathBeneathAttr(access, fd)
            if libc.syscall(ctypes.c_long(_LL_ADD_RULE), ruleset, _LL_PATH_BENEATH,
                            ctypes.byref(rule), 0) != 0:
                raise ExecutionError(f"Landlock path rule failed (errno {ctypes.get_errno()}).")
        finally:
            os.close(fd)

    try:
        # In particular, neither /proc, /input, /opt/agent nor global /tmp is readable.
        for path in ("/usr", "/lib", "/lib64"):
            allow(Path(path), read | _LL_EXECUTE)
        for path in ("/etc/localtime", "/etc/ld.so.cache", "/etc/ld.so.conf", "/etc/ld.so.conf.d",
                     "/etc/nsswitch.conf", "/etc/passwd", "/etc/group"):
            allow(Path(path), read)
        allow(Path("/dev/null"), _LL_READ_FILE | _LL_WRITE_FILE)
        allow(Path("/dev/urandom"), _LL_READ_FILE)
        allow(task_dir, read)
        allow(output_dir, write)
        allow(work_dir, write)
        if libc.syscall(ctypes.c_long(_LL_RESTRICT), ruleset, 0) != 0:
            raise ExecutionError(f"Landlock restriction failed (errno {ctypes.get_errno()}).")
    finally:
        os.close(ruleset)


class _ScmpArgCmp(ctypes.Structure):
    _fields_ = [("arg", ctypes.c_uint), ("op", ctypes.c_uint),
                ("datum_a", ctypes.c_uint64), ("datum_b", ctypes.c_uint64)]


def _seccomp() -> None:
    # Explicit soname avoids invoking ldconfig via ctypes.util.find_library.
    try:
        lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    except OSError as exc:
        raise ExecutionError("libseccomp is required; no unsafe fallback is available.") from exc
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
                                          ctypes.c_uint, ctypes.POINTER(_ScmpArgCmp)]
    lib.seccomp_rule_add_array.restype = ctypes.c_int
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_load.restype = ctypes.c_int
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    # Default-deny protects against alternative signaling/IPC syscalls and new
    # kernel APIs, in addition to socket, ptrace and process_vm_* calls.
    context = lib.seccomp_init(0x00050000 | errno.EPERM)  # SCMP_ACT_ERRNO
    if not context:
        raise ExecutionError("Seccomp context creation failed.")

    def rule(name: str, action: int, comparison: _ScmpArgCmp | None = None) -> None:
        syscall = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        if syscall < 0:
            raise ExecutionError(f"Required seccomp syscall is unavailable: {name}.")
        count = 0 if comparison is None else 1
        pointer = None if comparison is None else ctypes.pointer(comparison)
        if lib.seccomp_rule_add_array(context, action, syscall, count, pointer) != 0:
            raise ExecutionError(f"Seccomp rule installation failed: {name}.")

    try:
        allowed = 0x7FFF0000  # SCMP_ACT_ALLOW
        for name in (
            "read", "write", "readv", "writev", "pread64", "pwrite64", "preadv", "pwritev",
            "preadv2", "pwritev2", "close", "close_range", "lseek", "open", "openat", "openat2",
            "access", "faccessat", "faccessat2", "stat", "lstat", "fstat", "newfstatat", "statx",
            "statfs", "fstatfs", "readlink", "readlinkat", "getdents", "getdents64",
            "dup", "dup2", "dup3", "pipe", "pipe2", "flock", "fsync", "fdatasync", "fallocate",
            "ftruncate", "truncate", "unlink", "unlinkat", "rename", "renameat", "renameat2",
            "mkdir", "mkdirat", "rmdir", "umask", "chdir", "fchdir", "getcwd", "copy_file_range",
            "sendfile", "mmap", "mprotect", "munmap", "mremap", "madvise", "mincore", "brk",
            "msync", "membarrier", "memfd_create", "sched_yield", "futex", "set_robust_list", "rseq",
            "getrandom", "getpid", "gettid", "getppid", "getuid", "geteuid", "getgid", "getegid",
            "getresuid", "getresgid", "getgroups", "getpgid", "getpgrp", "getsid", "getpriority",
            "getrlimit", "setrlimit", "getrusage", "times", "clock_gettime", "clock_getres",
            "clock_nanosleep", "nanosleep", "gettimeofday", "time", "sched_getaffinity",
            "sched_getparam", "sched_getscheduler", "sched_getattr", "sched_get_priority_max",
            "sched_get_priority_min", "sysinfo", "uname", "getcpu", "prctl", "arch_prctl",
            "set_tid_address", "rt_sigaction", "rt_sigprocmask", "rt_sigpending", "rt_sigreturn",
            "rt_sigsuspend", "rt_sigtimedwait", "sigaltstack", "alarm", "setitimer", "getitimer",
            "timer_create", "timer_delete", "timer_getoverrun", "timer_gettime", "timer_settime",
            "eventfd", "eventfd2", "epoll_create", "epoll_create1", "epoll_ctl", "epoll_wait",
            "epoll_pwait", "epoll_pwait2", "select", "pselect6", "poll", "ppoll", "restart_syscall",
            "execve", "execveat", "exit", "exit_group", "wait4", "waitid",
        ):
            rule(name, allowed)
        # Avoid F_SETOWN/F_SETOWN_EX/F_SETSIG, which can signal another process.
        for command in (0, 1, 2, 3, 4, 5, 6, 7, 36, 37, 38, 1030, 1032):
            rule("fcntl", allowed, _ScmpArgCmp(1, 4, command, 0))  # SCMP_CMP_EQ
        # A nonzero target PID could otherwise change the parent's limits.
        rule("prlimit64", allowed, _ScmpArgCmp(0, 4, 0, 0))
        # CPython's fopen first tries ioctl(FIOCLEX) to set close-on-exec.
        # EACCES makes it fall back to the allowed fcntl(F_SETFD); EPERM aborts
        # opening the script. Keep ioctl denied, including this request.
        rule("ioctl", 0x00050000 | errno.EACCES, _ScmpArgCmp(1, 4, 0x5451, 0))
        # glibc falls back to clone for pthreads if clone3 returns ENOSYS.
        rule("clone3", 0x00050000 | errno.ENOSYS)
        # Permit threads, but reject clone calls which create separate processes.
        rule("clone", allowed, _ScmpArgCmp(0, 7, 0x00010000, 0x00010000))  # SCMP_CMP_MASKED_EQ
        if lib.seccomp_load(context) != 0:
            raise ExecutionError("Seccomp filter activation failed.")
    finally:
        lib.seccomp_release(context)


def _apply_sandbox_child(task_dir: Path, output_dir: Path, work_dir: Path, timeout_seconds: float) -> None:
    # This callback runs only in the child between fork and exec. Any failure
    # aborts exec, before generated Python can run. The parent uses no worker threads.
    import resource

    def limit(which: int, soft: int, hard: int | None = None) -> None:
        _, current_hard = resource.getrlimit(which)
        hard = soft if hard is None else hard
        if current_hard != resource.RLIM_INFINITY:
            hard = min(hard, current_hard)
        resource.setrlimit(which, (min(soft, hard), hard))

    limit(resource.RLIMIT_CORE, 0)
    limit(resource.RLIMIT_AS, _MEMORY_LIMIT)
    limit(resource.RLIMIT_FSIZE, _FILE_LIMIT)
    limit(resource.RLIMIT_NOFILE, 64)
    limit(resource.RLIMIT_NPROC, 64)
    limit(resource.RLIMIT_CPU, max(1, math.ceil(timeout_seconds)), max(2, math.ceil(timeout_seconds) + 1))
    os.umask(0o077)
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise ExecutionError("Could not set no_new_privileges.")
    if libc.prctl(4, 0, 0, 0, 0) != 0:  # PR_SET_DUMPABLE: block same-UID introspection.
        raise ExecutionError("Could not disable child process dumpability.")
    _landlock(libc, task_dir, output_dir, work_dir)
    _seccomp()


def _sandbox_child(task_dir: Path, output_dir: Path, work_dir: Path, timeout_seconds: float) -> None:
    try:
        _apply_sandbox_child(task_dir, output_dir, work_dir, timeout_seconds)
    except BaseException as exc:
        # Popen normally hides the preexec exception. Preserve a bounded message
        # in private scratch so unsupported kernels/policies can be diagnosed.
        try:
            message = f"{type(exc).__name__}: {exc}".encode("utf-8", errors="replace")[:2048]
            fd = os.open(work_dir / "startup-error.txt", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                os.write(fd, message)
            finally:
                os.close(fd)
        except BaseException:
            pass
        raise


def _kill_process_group(process: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _collect_output(process: subprocess.Popen[bytes], timeout_seconds: float) -> ExecutionResult:
    captures = {"stdout": _BoundedCapture(), "stderr": _BoundedCapture()}
    deadline = time.monotonic() + timeout_seconds
    timed_out = False
    selector = selectors.DefaultSelector()
    assert process.stdout is not None and process.stderr is not None
    try:
        for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, name)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                _kill_process_group(process)
                break
            for key, _ in selector.select(min(remaining, 0.1)):
                try:
                    chunk = os.read(key.fileobj.fileno(), 65536)
                except BlockingIOError:
                    continue
                if chunk:
                    captures[key.data].append(chunk)
                else:
                    selector.unregister(key.fileobj)
        if timed_out:
            process.wait(timeout=2)
            # Drain remaining pipe data after the killed group has closed its fds.
            for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
                while True:
                    try:
                        chunk = os.read(stream.fileno(), 65536)
                    except BlockingIOError:
                        break
                    if not chunk:
                        break
                    captures[name].append(chunk)
        else:
            try:
                process.wait(timeout=max(0.001, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                timed_out = True
                _kill_process_group(process)
                process.wait(timeout=2)
        return ExecutionResult(process.returncode, captures["stdout"].text(), captures["stderr"].text(), timed_out)
    except BaseException:
        _kill_process_group(process)
        process.wait(timeout=2)
        raise
    finally:
        selector.close()
        process.stdout.close()
        process.stderr.close()


def execute_python(code: str, task_dir: Path, output_dir: Path, timeout_seconds: float) -> ExecutionResult:
    """Execute one generated script with private temporary files and bounded logs.

    TASK_DIR contains sanitized input, OUTPUT_DIR is also the working directory.
    Only this output and the child's own scratch directory are writable. The
    generated process receives no model credentials or inherited proxy settings.
    Infrastructure failures raise ExecutionError; script failures return a result.
    """
    validate_runtime()
    if not isinstance(code, str) or not code.strip():
        raise ExecutionError("Generated code must be a nonempty Python string.")
    if len(code.encode("utf-8")) > _CODE_LIMIT:
        raise ExecutionError("Generated code exceeds the 1 MiB size limit.")
    if not math.isfinite(timeout_seconds) or not 0 < timeout_seconds <= 600:
        raise ExecutionError("Execution timeout must be positive and at most 600 seconds.")
    task_dir, output_dir = _validate_paths(task_dir, output_dir)
    try:
        with tempfile.TemporaryDirectory(prefix="agenthon-exec-", dir=_SCRATCH_ROOT) as scratch:
            work_dir = Path(scratch)
            script = work_dir / "solution.py"
            script.write_text(code, encoding="utf-8")
            try:
                process = subprocess.Popen(
                    [sys.executable, "-I", "-B", str(script)],
                    cwd=output_dir,
                    env=_child_environment(task_dir, output_dir, work_dir),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    shell=False,
                    close_fds=True,
                    start_new_session=True,
                    preexec_fn=lambda: _sandbox_child(task_dir, output_dir, work_dir, timeout_seconds),
                )
            except (OSError, subprocess.SubprocessError) as exc:
                diagnostic_path = work_dir / "startup-error.txt"
                diagnostic = (diagnostic_path.read_text(encoding="utf-8", errors="replace")[:2048]
                              if diagnostic_path.is_file() else "No child initialization diagnostic was available.")
                raise ExecutionError(f"Sandbox startup failed; generated execution was refused or stopped. {diagnostic}") from exc
            return _collect_output(process, timeout_seconds)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ExecutionError("Sandbox startup or process management failed; generated execution was refused or stopped.") from exc


_TRUSTED_SYNTHETIC_PROBE = r'''
import ctypes
import errno
import json
import os
from pathlib import Path
import resource
import socket
import subprocess

import numpy as np
import pandas as pd
import scipy
import scipy.stats
import pyarrow
import numba
import sklearn
import statsmodels
import arch
import polars
import matplotlib
import openpyxl
import plotly
import plotly.graph_objects as go

task = Path(os.environ["TASK_DIR"])
output = Path(os.environ["OUTPUT_DIR"])
assert task.joinpath("instruction.md").read_text() == "trusted synthetic sandbox probe"
assert not any(key.startswith("MODEL_") or "proxy" in key.lower() for key in os.environ)

def blocked(operation):
    try:
        operation()
    except PermissionError:
        return True
    raise AssertionError("An operation that must be blocked unexpectedly succeeded")

assert blocked(lambda: task.joinpath("instruction.md").write_text("mutation"))
assert blocked(lambda: Path(PARENT_PRIVATE_PATH).read_text())
assert blocked(lambda: Path("/proc/self/environ").read_bytes())
assert blocked(lambda: list(Path("/tmp").iterdir()))
assert blocked(lambda: socket.socket())
assert blocked(lambda: subprocess.run(["/usr/bin/true"], check=True))
assert blocked(lambda: os.chmod(PARENT_PRIVATE_PATH, 0))
assert blocked(lambda: resource.prlimit(os.getppid(), resource.RLIMIT_NOFILE))
libc = ctypes.CDLL(None, use_errno=True)
assert libc.kill(os.getppid(), 0) == -1 and ctypes.get_errno() == errno.EPERM

@numba.njit
def square(value):
    return value * value

assert square(3) == 9
assert float(np.mean([1, 2, 3])) == 2.0
assert len(pd.DataFrame({"x": [1, 2]})) == 2
pd.DataFrame({"x": [1, 2]}).to_parquet(output / "sandbox_probe.parquet", index=False)
assert pd.read_parquet(output / "sandbox_probe.parquet")["x"].tolist() == [1, 2]
assert abs(scipy.stats.norm.cdf(0) - 0.5) < 1e-12
assert polars.DataFrame({"x": [1, 2]}).height == 2
chart = go.Figure(go.Scatter(x=[1, 2], y=[2, 3])).to_html(include_plotlyjs=True, full_html=True)
assert 'Plotly.newPlot' in chart and '<html>' in chart
assert 'src="https://cdn.plot.ly/' not in chart
assert len(chart.encode('utf-8')) < 64 * 1024**2
versions = {module.__name__: module.__version__ for module in
            (np, pd, scipy, pyarrow, numba, sklearn, statsmodels, arch, polars, matplotlib, openpyxl, plotly)}
output.joinpath("sandbox_probe.json").write_text(json.dumps({"synthetic_only": True, "versions": versions}))
print(json.dumps({"synthetic_only": True, "filesystem_network_process_checks": "passed", "versions": versions}))
'''


def _trusted_self_test() -> None:
    """Fixed synthetic diagnostics; this is never a House/practice-task score."""
    import json
    from dataclasses import asdict

    validate_runtime()
    with tempfile.TemporaryDirectory(prefix="agenthon-probe-", dir=_SCRATCH_ROOT) as directory:
        base = Path(directory)
        task, output = base / "input", Path("/app/output")
        task.mkdir()
        task.joinpath("instruction.md").write_text("trusted synthetic sandbox probe", encoding="utf-8")
        private = base / "parent-private-sentinel.txt"
        private.write_text("synthetic, not a credential", encoding="utf-8")
        code = f"PARENT_PRIVATE_PATH = {str(private)!r}\n" + _TRUSTED_SYNTHETIC_PROBE
        probe = execute_python(code, task, output, 60)
        print(json.dumps({"probe": asdict(probe)}))
        if probe.exit_code != 0 or probe.timed_out:
            raise ExecutionError("The trusted synthetic sandbox probe failed; inspect its diagnostic above.")
        logs = execute_python("import sys\nprint('x' * 100000)\nprint('e' * 100000, file=sys.stderr)", task, output, 5)
        if logs.exit_code != 0 or not logs.stdout.endswith("[log truncated]") or not logs.stderr.endswith("[log truncated]"):
            raise ExecutionError("The bounded-log synthetic probe failed.")
        timeout = execute_python("while True:\n    pass\n", task, output, 0.2)
        if not timeout.timed_out:
            raise ExecutionError("The timeout synthetic probe failed.")
        print(json.dumps({"synthetic_only": True, "bounded_logs": "passed", "timeout_cleanup": "passed"}))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Trusted synthetic Linux container sandbox diagnostic")
    parser.add_argument("--self-test", action="store_true", required=True)
    parser.parse_args()
    try:
        _trusted_self_test()
    except ExecutionError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
