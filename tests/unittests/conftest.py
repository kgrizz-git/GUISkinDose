"""Pytest configuration for unit tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


@pytest.fixture(autouse=True)
def _isolate_new_gui_config_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep load_gui_config() from reading real user GUI config files.

    Reads check the current path first, then the previous ``~/.guiskindose`` path
    (used as a Windows fallback), then the legacy ``~/.mypyskindose`` path. Tests
    that only patch one fallback would otherwise leak to developer files. Tests
    that need a path present re-patch ``new_config_path`` / ``previous_config_path`` /
    ``config_path``.
    """
    from guiskindose.gui import window_prefs

    monkeypatch.setattr(
        window_prefs,
        "new_config_path",
        lambda: tmp_path / "missing-guiskindose" / "gui.json",
    )
    monkeypatch.setattr(
        window_prefs,
        "previous_config_path",
        lambda: tmp_path / "missing-previous-guiskindose" / "gui.json",
    )
    monkeypatch.setattr(
        window_prefs,
        "config_path",
        lambda: tmp_path / "missing-legacy-config" / "gui.json",
    )
