"""Tests for the pure helpers in ``scripts/smoke_dist_cli.py``.

The script itself creates hermetic venvs and installs built artifacts, so it is
omitted from coverage like ``verify_distribution.py``. Parsing, leak labelling,
and artifact selection are pure and tested here.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts import smoke_dist_cli


def test_last_json_line_skips_noise() -> None:
    assert smoke_dist_cli._last_json_line('progress\n\n{"psd": 1.5}\n') == {"psd": 1.5}


def test_last_json_line_rejects_non_object() -> None:
    with pytest.raises(ValueError):
        smoke_dist_cli._last_json_line("[1, 2, 3]")


def test_last_json_line_rejects_empty_output() -> None:
    with pytest.raises(ValueError):
        smoke_dist_cli._last_json_line("\n")


def test_leak_labels_reports_labels_not_values(tmp_path: Path) -> None:
    home = str(tmp_path / "home")
    labels = smoke_dist_cli._leak_labels(f"failed at {home}/work/x", {"home": home})

    assert set(labels) == {"abs_path_shape", "home"}
    assert home not in " ".join(labels)


def test_leak_labels_ignores_clean_output() -> None:
    assert smoke_dist_cli._leak_labels("PSD 1.1773 mGy", {"home": str(Path("/").joinpath("home", "runner"))}) == []


def test_single_artifact_requires_exactly_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert smoke_dist_cli._single_artifact(tmp_path, "*.whl", "wheel") is None
    assert "found 0" in capsys.readouterr().out

    (tmp_path / "a.whl").write_text("x", encoding="utf-8")
    assert smoke_dist_cli._single_artifact(tmp_path, "*.whl", "wheel") == tmp_path / "a.whl"

    (tmp_path / "b.whl").write_text("x", encoding="utf-8")
    assert smoke_dist_cli._single_artifact(tmp_path, "*.whl", "wheel") is None
    out = capsys.readouterr().out
    assert "a.whl" in out
    assert "b.whl" in out


def test_validated_dist_dir_resolves_caller_cwd_and_rejects_scratch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scratch = tmp_path / "scratch"
    inside = scratch / "input"
    inside.mkdir(parents=True)
    outside = tmp_path / "dist"
    outside.mkdir()
    monkeypatch.setattr(smoke_dist_cli, "SMOKE_DIR", scratch)

    assert smoke_dist_cli._validated_dist_dir(inside) is None
    assert "outside the smoke scratch" in capsys.readouterr().out
    monkeypatch.chdir(tmp_path)
    assert smoke_dist_cli._validated_dist_dir(Path("dist")) == outside.resolve()


def test_main_rejects_scratch_dist_without_deleting_input(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scratch = tmp_path / "scratch"
    inside = scratch / "input"
    inside.mkdir(parents=True)
    kept = inside / "kept.txt"
    kept.write_text("keep", encoding="utf-8")
    monkeypatch.setattr(smoke_dist_cli, "SMOKE_DIR", scratch)
    monkeypatch.setattr(smoke_dist_cli.shutil, "which", lambda _name: "/usr/bin/uv")

    assert smoke_dist_cli.main(["--dist", str(inside)]) == 1
    assert kept.read_text(encoding="utf-8") == "keep"
    assert "outside the smoke scratch" in capsys.readouterr().out


def test_run_timeout_is_value_free(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd=["/secret/absolute/command"], timeout=1)

    monkeypatch.setattr(smoke_dist_cli.subprocess, "run", boom)

    result = smoke_dist_cli._run(["/secret/absolute/command"], cwd=tmp_path, timeout=1)

    assert result.returncode == 124
    assert "/secret" not in result.stderr


def test_clean_env_strips_checkout_and_secret_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "secret")
    monkeypatch.setenv("PYTHONPATH", "/checkout")
    monkeypatch.setenv("VIRTUAL_ENV", "/env")
    monkeypatch.setenv("GSD_KEEP", "yes")

    env = smoke_dist_cli._clean_env()

    assert "GITHUB_TOKEN" not in env
    assert "PYTHONPATH" not in env
    assert "VIRTUAL_ENV" not in env
    assert env["GSD_KEEP"] == "yes"


def test_safe_redacts_repo_and_home_paths() -> None:
    text = f"failed at {smoke_dist_cli.REPO}/tmp/x and {Path.home()}/notes.txt"
    redacted = smoke_dist_cli._safe(text)

    assert str(smoke_dist_cli.REPO) not in redacted
    assert str(Path.home()) not in redacted
    assert "<repo>" in redacted
    assert "<home>" in redacted
