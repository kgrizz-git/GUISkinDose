"""Tests for ``scripts/check_docutils_bump.py``."""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import check_docutils_bump as bump

_BOTH_IGNORES = """\
[tool.uv.audit]
ignore = ["GHSA-c3cf-rq9c-2hg9", "GHSA-v94f-35v7-v735"]
"""


def _lock(*versions: str) -> str:
    chunks = []
    for version in versions:
        chunks.append(f'[[package]]\nname = "docutils"\nversion = "{version}"\n')
    return "\n".join(chunks)


def _prepare(tmp_path: Path, current: str = "0.22.4", ignores: str = _BOTH_IGNORES) -> tuple[Path, Path]:
    pyproject = tmp_path / "pyproject.toml"
    lock = tmp_path / "uv.lock"
    pyproject.write_text(ignores, encoding="utf-8")
    lock.write_text(_lock(current), encoding="utf-8")
    return pyproject, lock


def test_docutils_versions_reads_all_entries() -> None:
    assert bump.docutils_versions(_lock("0.22.4", "0.23.2", "0.22.4")) == ["0.22.4", "0.23.2"]
    assert bump.docutils_versions(_lock()) == []


@pytest.mark.parametrize(
    ("version", "fixed"),
    [
        ("0.22.4", False),
        ("0.23.0", False),
        ("0.23.1", True),
        ("0.23.2", True),
        ("0.24", True),
        ("0.24.0rc1", False),
        ("0.23.1.post1", False),
        ("bogus", False),
    ],
)
def test_is_fixed_version(version: str, fixed: bool) -> None:
    assert bump.is_fixed_version(version) is fixed


def test_all_docutils_fixed_requires_every_entry() -> None:
    assert bump.all_docutils_fixed(["0.23.1"]) is True
    assert bump.all_docutils_fixed(["0.22.4", "0.23.2"]) is False
    assert bump.all_docutils_fixed([]) is False


def test_suppression_present_tracks_any_remaining_id() -> None:
    assert bump.suppression_present(_BOTH_IGNORES) is True
    assert bump.suppression_present('[tool.uv.audit]\nignore = ["GHSA-c3cf-rq9c-2hg9"]\n') is True
    assert bump.suppression_present('[tool.uv.audit]\nignore = ["GHSA-v94f-35v7-v735"]\n') is True
    assert bump.suppression_present("[tool.uv.audit]\nignore = []\n") is False


def test_probe_detects_remaining_unfixed_marker(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pyproject, lock = _prepare(tmp_path)
    monkeypatch.setattr(bump.shutil, "which", lambda _name: "/usr/bin/uv")

    def runner(_command: list[str], **kwargs: object) -> SimpleNamespace:
        workdir = Path(str(kwargs["cwd"]))
        (workdir / "uv.lock").write_text(_lock("0.22.4", "0.23.2"), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    report = bump.probe_docutils_bump(pyproject, lock, runner=runner)

    assert report["probe_ok"] == "true"
    assert report["bump_available"] == "false"
    assert report["suppression_present"] == "true"
    assert report["current_versions"] == "0.22.4"
    assert report["upgraded_versions"] == "0.22.4,0.23.2"
    assert report["probe_error"] == ""


def test_probe_detects_full_upgrade(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pyproject, lock = _prepare(tmp_path)
    monkeypatch.setattr(bump.shutil, "which", lambda _name: "/usr/bin/uv")

    def runner(_command: list[str], **kwargs: object) -> SimpleNamespace:
        workdir = Path(str(kwargs["cwd"]))
        (workdir / "uv.lock").write_text(_lock("0.23.2"), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    report = bump.probe_docutils_bump(pyproject, lock, runner=runner)

    assert report["probe_ok"] == "true"
    assert report["bump_available"] == "true"
    assert report["upgraded_versions"] == "0.23.2"


def test_probe_stays_available_when_current_lock_is_already_fixed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pyproject, lock = _prepare(tmp_path, current="0.23.2")
    monkeypatch.setattr(bump.shutil, "which", lambda _name: "/usr/bin/uv")

    def runner(_command: list[str], **kwargs: object) -> SimpleNamespace:
        workdir = Path(str(kwargs["cwd"]))
        (workdir / "uv.lock").write_text(_lock("0.23.2"), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    report = bump.probe_docutils_bump(pyproject, lock, runner=runner)

    assert report["probe_ok"] == "true"
    assert report["bump_available"] == "true"
    assert report["suppression_present"] == "true"


def test_probe_handles_resolver_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pyproject, lock = _prepare(tmp_path)
    monkeypatch.setattr(bump.shutil, "which", lambda _name: "/usr/bin/uv")

    report = bump.probe_docutils_bump(
        pyproject, lock, runner=lambda *_args, **_kwargs: SimpleNamespace(returncode=2)
    )

    assert report["probe_ok"] == "false"
    assert report["bump_available"] == "false"
    assert report["probe_error"] == "uv_lock_exit_2"


def test_probe_handles_missing_uv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pyproject, lock = _prepare(tmp_path)
    monkeypatch.setattr(bump.shutil, "which", lambda _name: None)

    report = bump.probe_docutils_bump(pyproject, lock)

    assert report["probe_ok"] == "false"
    assert report["probe_error"] == "uv_missing"


def test_probe_handles_timeout(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pyproject, lock = _prepare(tmp_path)
    monkeypatch.setattr(bump.shutil, "which", lambda _name: "/usr/bin/uv")

    def runner(_command: list[str], **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd="uv", timeout=1)

    report = bump.probe_docutils_bump(pyproject, lock, runner=runner)

    assert report["probe_ok"] == "false"
    assert report["probe_error"] == "TimeoutExpired"


def test_write_outputs_appends_github_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "github-output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    bump._write_outputs({"probe_ok": "true", "bump_available": "false"})

    assert output.read_text(encoding="utf-8") == "probe_ok=true\nbump_available=false\n"
    printed = capsys.readouterr().out
    assert "probe_ok=true" in printed
    assert "bump_available=false" in printed
