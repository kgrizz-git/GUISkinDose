#!/usr/bin/env python3
"""Check whether the temporary docutils audit suppression can be removed.

The project keeps two docutils advisories suppressed in ``[tool.uv.audit] ignore`` because
Sphinx's Python 3.11/3.12 releases constrain ``docutils<0.23``. This script copies
``pyproject.toml`` and ``uv.lock`` into a temporary directory, runs ``uv lock --upgrade``
there (never touching the checkout), and reports whether every resolved ``docutils``
version is >= 0.23.1 and whether the two tracked suppressions are still present.

It writes value-free ``key=value`` lines to stdout and to ``$GITHUB_OUTPUT`` when set:
``probe_ok``, ``bump_available``, ``suppression_present``, ``current_versions``,
``upgraded_versions``, and ``probe_error`` (an error class or stable code, never a path).
Exit 0 when the probe completed (even if no bump is available); exit 1 when it failed.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
PYPROJECT_FILENAME = "pyproject.toml"
LOCK_FILENAME = "uv.lock"
FIXED_DOCUTILS = (0, 23, 1)
DOCUTILS_IGNORES = ("GHSA-c3cf-rq9c-2hg9", "GHSA-v94f-35v7-v735")
_SECRET_ENV_SUFFIXES = ("_TOKEN", "_SECRET", "_PASSWORD", "_KEY", "_CREDENTIALS")
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?$")


def _clean_env() -> dict[str, str]:
    """Environment without CI/cloud credentials; uv keeps its cache and PATH settings."""
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().endswith(_SECRET_ENV_SUFFIXES)
    }


def docutils_versions(lock_text: str) -> list[str]:
    """Return the sorted unique docutils versions recorded in a uv.lock document."""
    data = tomllib.loads(lock_text)
    versions = {
        str(package["version"])
        for package in data.get("package", [])
        if package.get("name") == "docutils" and "version" in package
    }
    return sorted(versions)


def is_fixed_version(version: str) -> bool:
    """True when *version* is at least 0.23.1 (the first release fixing both advisories)."""
    match = _VERSION_RE.fullmatch(version)
    if match is None:
        return False
    parts = tuple(int(part or 0) for part in match.groups())
    return parts >= FIXED_DOCUTILS


def all_docutils_fixed(versions: list[str]) -> bool:
    """True when every resolved docutils entry is at or above the fixed floor."""
    return bool(versions) and all(is_fixed_version(version) for version in versions)


def suppression_present(pyproject_text: str) -> bool:
    """True when both temporary docutils GHSA IDs are still in [tool.uv.audit].ignore."""
    data = tomllib.loads(pyproject_text)
    ignore = set(data.get("tool", {}).get("uv", {}).get("audit", {}).get("ignore", []))
    return all(advisory in ignore for advisory in DOCUTILS_IGNORES)


def probe_docutils_bump(
    pyproject_path: Path,
    lock_path: Path,
    *,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, str]:
    """Run an isolated ``uv lock --upgrade`` and report bumpability as value-free strings."""
    report = {
        "probe_ok": "false",
        "bump_available": "false",
        "suppression_present": "false",
        "current_versions": "",
        "upgraded_versions": "",
        "probe_error": "",
    }
    try:
        current = docutils_versions(lock_path.read_text(encoding="utf-8"))
        report["current_versions"] = ",".join(current)
        report["suppression_present"] = "true" if suppression_present(
            pyproject_path.read_text(encoding="utf-8")
        ) else "false"
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as exc:
        report["probe_error"] = type(exc).__name__
        return report
    uv = shutil.which("uv")
    if uv is None:
        report["probe_error"] = "uv_missing"
        return report
    try:
        with tempfile.TemporaryDirectory(prefix="docutils-bump-") as temporary:
            workdir = Path(temporary)
            shutil.copy2(pyproject_path, workdir / PYPROJECT_FILENAME)
            shutil.copy2(lock_path, workdir / LOCK_FILENAME)
            proc = runner(
                [uv, "lock", "--upgrade"],
                cwd=workdir,
                env=_clean_env(),
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
            if proc.returncode != 0:
                report["probe_error"] = f"uv_lock_exit_{proc.returncode}"
                return report
            upgraded = docutils_versions((workdir / LOCK_FILENAME).read_text(encoding="utf-8"))
    except subprocess.TimeoutExpired:
        report["probe_error"] = "TimeoutExpired"
        return report
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as exc:
        report["probe_error"] = type(exc).__name__
        return report
    report["probe_ok"] = "true"
    report["upgraded_versions"] = ",".join(upgraded)
    report["bump_available"] = (
        "true" if (all_docutils_fixed(upgraded) or all_docutils_fixed(current)) else "false"
    )
    return report


def _write_outputs(report: dict[str, str]) -> None:
    """Print the report and append it to $GITHUB_OUTPUT when running in Actions."""
    lines = [f"{key}={value}" for key, value in report.items()]
    print("\n".join(lines))
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


def main() -> int:
    """Run the probe for the checkout and return 0 when the probe completed."""
    report = probe_docutils_bump(REPO / PYPROJECT_FILENAME, REPO / LOCK_FILENAME)
    _write_outputs(report)
    return 0 if report["probe_ok"] == "true" else 1


if __name__ == "__main__":
    raise SystemExit(main())
