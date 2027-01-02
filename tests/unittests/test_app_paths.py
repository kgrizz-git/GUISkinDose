"""Unit tests for per-user application-data directory selection."""

from __future__ import annotations

from pathlib import Path

import pytest

from guiskindose import app_paths


def test_windows_config_dir_uses_localappdata(tmp_path: Path) -> None:
    home = tmp_path / "home"
    local = tmp_path / "local"

    resolved = app_paths.user_config_dir(
        platform="win32",
        environ={"LOCALAPPDATA": str(local)},
        home=home,
    )

    assert resolved == local / "GUISkinDose"
    assert not resolved.exists()


def test_windows_localappdata_does_not_resolve_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    local = tmp_path / "local"

    def fail_home() -> Path:
        raise RuntimeError("home lookup should not be needed")

    monkeypatch.setattr(app_paths.Path, "home", classmethod(lambda _cls: fail_home()))
    resolved = app_paths.user_config_dir(platform="win32", environ={"LOCALAPPDATA": str(local)})
    assert resolved == local / "GUISkinDose"


@pytest.mark.parametrize("environ", [{}, {"LOCALAPPDATA": ""}, {"LOCALAPPDATA": "   "}])
def test_windows_config_dir_falls_back_to_home_without_localappdata(
    tmp_path: Path, environ: dict[str, str]
) -> None:
    home = tmp_path / "home"

    assert app_paths.user_config_dir(platform="win32", environ=environ, home=home) == home / ".guiskindose"


@pytest.mark.parametrize("platform", ["darwin", "linux"])
def test_posix_config_dir_unchanged_even_with_localappdata(tmp_path: Path, platform: str) -> None:
    home = tmp_path / "home"
    local = tmp_path / "local"

    resolved = app_paths.user_config_dir(
        platform=platform,
        environ={"LOCALAPPDATA": str(local)},
        home=home,
    )

    assert resolved == home / ".guiskindose"
