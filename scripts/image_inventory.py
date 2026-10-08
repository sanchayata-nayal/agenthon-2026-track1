"""Read-only, offline inventory for a trusted Linux release container.

This does not import the scientific libraries, run task code, inspect environment
variables, fetch licenses, or make a legal compatibility determination. It records
the versions and license metadata/notices already installed in the image.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path, PurePosixPath
import platform
import subprocess
import sys


MAX_PYTHON_PACKAGES = 256
MAX_OS_PACKAGES = 2048
MAX_NOTICE_PATHS = 1024
MAX_PACKAGE_NOTICES = 64
MAX_METADATA_CHARS = 1000


def bounded_text(value: str | None) -> dict[str, str | bool]:
    """Keep oversized free-text license headers from inflating the evidence."""
    text = (value or "").strip()
    return {"value": text[:MAX_METADATA_CHARS], "truncated": len(text) > MAX_METADATA_CHARS}


def python_packages() -> list[dict]:
    """Inspect installed distribution records without importing package code."""
    distributions = list(importlib.metadata.distributions())
    if len(distributions) > MAX_PYTHON_PACKAGES:
        raise RuntimeError("Python distribution count exceeds the inventory bound.")
    packages = []
    for distribution in distributions:
        metadata = distribution.metadata
        notices = []
        for entry in distribution.files or ():
            relative = PurePosixPath(str(entry))
            name = relative.name.lower()
            if name.startswith(("license", "licence", "copying", "copyright", "notice")):
                path = Path(distribution.locate_file(entry))
                if path.is_file():
                    notices.append(str(path))
        notices = sorted(set(notices))
        if len(notices) > MAX_PACKAGE_NOTICES:
            raise RuntimeError("Package notice count exceeds the inventory bound.")
        classifiers = [value for value in metadata.get_all("Classifier", ())
                       if value.startswith("License ::")]
        if len(classifiers) > 16:
            raise RuntimeError("Package license classifier count exceeds the inventory bound.")
        packages.append({
            "name": metadata["Name"],
            "version": distribution.version,
            "license_expression": bounded_text(metadata.get("License-Expression")),
            "license_header": bounded_text(metadata.get("License")),
            "license_classifiers": [bounded_text(value) for value in classifiers],
            "notice_paths": notices,
        })
    return sorted(packages, key=lambda item: item["name"].casefold())


def os_packages() -> list[dict[str, str]]:
    """Read dpkg's local package database; no installation or update is invoked."""
    result = subprocess.run(
        ["dpkg-query", "--show", "--showformat=${binary:Package}\t${Version}\t${Architecture}\n"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10, check=True,
    )
    if len(result.stdout) > 1024 * 1024:
        raise RuntimeError("OS package inventory exceeds the output bound.")
    lines = result.stdout.splitlines()
    if len(lines) > MAX_OS_PACKAGES:
        raise RuntimeError("OS package count exceeds the inventory bound.")
    packages = []
    for line in lines:
        name, version, architecture = line.split("\t")
        packages.append({"name": name, "version": version, "architecture": architecture})
    return sorted(packages, key=lambda item: item["name"])


def participant_license() -> dict[str, str | int]:
    """Require the approved participant notice to travel inside the image."""
    path = Path("/opt/agent/LICENSE")
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 128 * 1024:
        raise RuntimeError("A nonempty regular /opt/agent/LICENSE is required in the release image.")
    data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def participant_files() -> list[dict]:
    """Inventory our immutable files and refuse accidental extra build contents."""
    root = Path("/opt/agent")
    records = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise RuntimeError("Participant image files must not include links.")
        if path.is_dir():
            continue
        relative = path.relative_to(root).as_posix()
        allowed = relative in {"LICENSE", "requirements-runtime.lock"} or (
            relative.startswith("src/agenthon_agent/") and path.suffix == ".py")
        if not allowed or not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
            raise RuntimeError("Unexpected participant image content or oversized source file.")
        data = path.read_bytes()
        records.append({"path": relative, "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest()})
        if len(records) > 128:
            raise RuntimeError("Participant file count exceeds the inventory bound.")
    return records


def inventory() -> dict:
    """Return bounded version/notice evidence; absence of metadata stays visible."""
    if sys.platform != "linux":
        raise RuntimeError("Run this trusted inventory in the Linux release image.")
    notices = sorted(str(path) for path in Path("/usr/share/doc").glob("*/copyright") if path.is_file())
    if len(notices) > MAX_NOTICE_PATHS:
        raise RuntimeError("OS notice path count exceeds the inventory bound.")
    release = Path("/etc/os-release")
    if release.stat().st_size > 16 * 1024:
        raise RuntimeError("OS release metadata exceeds the inventory bound.")
    return {
        "inventory_kind": "existing offline metadata; not a legal compatibility audit",
        "python_version": platform.python_version(),
        "architecture": platform.machine(),
        "kernel_release": platform.release(),
        "os_release": release.read_text(),
        "participant_license": participant_license(),
        "participant_files": participant_files(),
        "python_packages": python_packages(),
        "os_packages": os_packages(),
        "os_notice_paths": notices,
        "notice_contents_copied": False,
        "environment_inspected": False,
        "network_access": False,
    }


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2, ensure_ascii=True))
