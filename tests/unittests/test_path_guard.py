"""Maintainer-script path guard: allowed roots, refusal sentence, and rebuild."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.path_guard import REFUSED_PATH_MESSAGE, allowed_path_roots, confined_path


def test_confined_path_is_rebuilt_under_the_allowed_root(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    target = allowed / "out" / "pack.zip"
    target.parent.mkdir(parents=True)
    assert confined_path(target, roots=(allowed,)) == target.resolve()
    assert confined_path(allowed, roots=(allowed,)) == allowed.resolve()


def test_confined_path_refuses_a_path_outside_every_root(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside.zip"
    outside.write_bytes(b"x")
    with pytest.raises(SystemExit) as exc:
        confined_path(outside, roots=(allowed,))
    assert exc.value.code == REFUSED_PATH_MESSAGE
    # The refusal is a fixed sentence: no path and no argument text.
    assert str(tmp_path) not in REFUSED_PATH_MESSAGE


def test_confined_path_refuses_a_symlink_that_resolves_outside(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside.zip"
    outside.write_bytes(b"x")
    link = allowed / "link.zip"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):  # pragma: no cover - platform without symlink support
        pytest.skip("symlinks are unavailable")
    with pytest.raises(SystemExit) as exc:
        confined_path(link, roots=(allowed,))
    assert exc.value.code == REFUSED_PATH_MESSAGE


def test_confined_path_refuses_empty_text(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        confined_path("  ", roots=(tmp_path,))
    assert exc.value.code == REFUSED_PATH_MESSAGE


def test_confined_path_keeps_surrounding_whitespace_in_a_filename(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    target = allowed / " padded.zip "
    target.write_bytes(b"x")
    assert confined_path(str(target), roots=(allowed,)) == target.resolve()


def test_allowed_roots_are_the_repository_and_runner_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts.path_guard import REPO_ROOT

    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    roots = allowed_path_roots()
    assert REPO_ROOT.resolve() in roots
    assert tmp_path.resolve() in roots


def test_allowed_roots_skip_a_missing_runner_temp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.path_guard import REPO_ROOT

    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path / "absent"))
    assert allowed_path_roots() == (REPO_ROOT.resolve(),)
