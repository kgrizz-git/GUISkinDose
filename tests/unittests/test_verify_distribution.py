"""Tests for the pure helpers in ``scripts/verify_distribution.py``.

``verify_distribution.py`` itself orchestrates ``uv build``, hermetic venvs and
subprocess runs, so it is omitted from coverage. Its fixture creation, path
sanitization, and failure reporting are pure enough to test directly and are
kept path-free in their output.
"""

from __future__ import annotations

import sqlite3
import subprocess
from pathlib import Path

import pytest

from scripts import verify_distribution


def test_legacy_db_mirrors_packaged_tables(tmp_path: Path) -> None:
    """The generated fixture has every legacy table with the packaged row counts."""
    from guiskindose.correction_data import get_table

    db = tmp_path / "legacy.db"
    verify_distribution._legacy_db(db)

    connection = sqlite3.connect(db)
    try:
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for name in verify_distribution.LEGACY_TABLES:
            assert name in names
            # ``name`` comes from the fixed LEGACY_TABLES tuple, never user input.
            count = connection.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            assert count == len(get_table(name))
    finally:
        connection.close()


def test_legacy_db_is_not_written_to_a_tracked_path() -> None:
    """The proof fixture lives under the gitignored ``tmp/`` tree, never in tests/."""
    assert verify_distribution.PROOF_DIR.is_relative_to(verify_distribution.REPO / "tmp")
    assert not verify_distribution.PROOF_DIR.is_relative_to(verify_distribution.REPO / "tests")


def test_run_timeout_is_value_free(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd=["/secret/absolute/command"], timeout=1)

    monkeypatch.setattr(verify_distribution.subprocess, "run", boom)

    with pytest.raises(SystemExit):
        verify_distribution._run(tmp_path / "python", tmp_path / "snippet.py", tmp_path, {})
    captured = capsys.readouterr()
    assert "timed out" in captured.out
    assert "/secret" not in captured.out
    assert "/secret" not in captured.err


def test_existing_file_resolves_relative_to_caller_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    database = tmp_path / "local.db"
    database.write_text("fixture", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert verify_distribution._existing_file("local.db") == database.resolve()


def test_override_inside_proof_dir_is_rejected(tmp_path: Path) -> None:
    assert verify_distribution._override_inside_proof_dir(verify_distribution.PROOF_DIR / "custom.db") is True
    assert verify_distribution._override_inside_proof_dir(tmp_path / "custom.db") is False


def test_clean_env_strips_secrets_and_virtualenv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "secret")
    monkeypatch.setenv("SONAR_TOKEN", "secret")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setenv("VIRTUAL_ENV", "/env")
    monkeypatch.setenv("PYTHONPATH", "/checkout")
    monkeypatch.setenv("GSD_KEEP", "yes")

    env = verify_distribution._clean_env({"PROOF_MODE": "packaged"})

    assert "GITHUB_TOKEN" not in env
    assert "SONAR_TOKEN" not in env
    assert "AWS_SECRET_ACCESS_KEY" not in env
    assert "VIRTUAL_ENV" not in env
    assert "PYTHONPATH" not in env
    assert env["GSD_KEEP"] == "yes"
    assert env["PROOF_MODE"] == "packaged"


def test_venv_python_uses_platform_executable_name(tmp_path: Path) -> None:
    """Windows venvs expose ``python.exe``; POSIX venvs expose ``python``."""
    assert verify_distribution._venv_python(tmp_path, windows=True) == tmp_path / "python.exe"
    assert verify_distribution._venv_python(tmp_path, windows=False) == tmp_path / "python"


def test_safe_redacts_repo_and_home_paths() -> None:
    """Failure text loses the checkout and home prefixes before it can be printed."""
    text = f"failed at {verify_distribution.REPO}/tmp/x and {Path.home()}/notes.txt"
    redacted = verify_distribution._safe(text)

    assert "<repo>" in redacted
    assert "<home>" in redacted
    assert str(verify_distribution.REPO) not in redacted
    assert str(Path.home()) not in redacted


def test_safe_keeps_relative_text() -> None:
    """A repo-relative message is not mangled."""
    assert verify_distribution._safe("dist/guiskindose-1.2.0-py3-none-any.whl") == (
        "dist/guiskindose-1.2.0-py3-none-any.whl"
    )


def test_check_collects_only_failures(capsys: pytest.CaptureFixture[str]) -> None:
    failures: list[str] = []
    verify_distribution._check(True, failures, "ok")
    verify_distribution._check(False, failures, "bad")

    assert failures == ["bad"]
    out = capsys.readouterr().out
    assert "PASS: ok" in out
    assert "FAIL: bad" in out


def test_report_result_counts_failures(capsys: pytest.CaptureFixture[str]) -> None:
    assert verify_distribution._report_result([]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    assert verify_distribution._report_result(["a", "b"]) == 1
    assert "RESULT: FAIL (2 failing check(s))" in capsys.readouterr().out
