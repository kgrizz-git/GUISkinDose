"""Tests for the frozen portable GUI E2E driver's pure helpers.

No browser or frozen app is launched here; the scheduled/release workflow owns
that run. These tests pin the value-free report, token handoff, and export
payload checks.
"""

from __future__ import annotations

import json
import math
import types
from pathlib import Path
from typing import Any

import pytest

from scripts import browser_gui_steps as steps
from scripts import portable_gui_e2e as e2e


def test_generate_token_is_valid_and_unique() -> None:
    first = e2e.generate_token()
    second = e2e.generate_token()
    assert e2e.is_valid_token(first) is True
    assert e2e.is_valid_token(second) is True
    assert first != second
    assert len(first) >= 43
    assert first.isascii()


@pytest.mark.parametrize("bad", [None, "", "short", "bad token", "tök" + "a" * 45, "a" * 129])
def test_is_valid_token_rejects_malformed_values(bad: object) -> None:
    assert e2e.is_valid_token(bad) is False


def test_build_child_env_isolated_token_and_home(tmp_path: Path) -> None:
    base = {"PATH": "/usr/bin", e2e.E2E_TOKEN_ENV: "stale", "OTHER": "keep", "XDG_DATA_HOME": "/host/data"}
    home = tmp_path / "home"
    token = e2e.generate_token()

    env = e2e.build_child_env(base, token, home)

    assert env[e2e.E2E_TOKEN_ENV] == token
    assert env[e2e.NO_FILE_LOG_ENV] == "1"
    assert env["HOME"] == str(home)
    assert env["USERPROFILE"] == str(home)
    assert env["LOCALAPPDATA"] == str(home / "AppData" / "Local")
    assert env["APPDATA"] == str(home / "AppData" / "Roaming")
    for name in ("XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        assert Path(env[name]).is_relative_to(home)
    assert env["OTHER"] == "keep"
    assert base[e2e.E2E_TOKEN_ENV] == "stale"


def test_prepare_home_creates_windows_tree(tmp_path: Path) -> None:
    home = e2e.prepare_home(tmp_path)

    assert home == tmp_path / "home"
    assert (home / "AppData" / "Local").is_dir()
    assert (home / "AppData" / "Roaming").is_dir()


def _valid_payload() -> dict[str, Any]:
    return {"psd": 12.721, "dose_map": [[0, 1.0]], "intended_use": "notice"}


def test_validate_export_payload_accepts_matching_values() -> None:
    result = e2e.validate_export_payload(_valid_payload(), 12.72)

    assert result == {"export_payload_valid": True, "export_psd_matches_display": True}


@pytest.mark.parametrize(
    "mutate",
    [
        lambda p: p.pop("psd"),
        lambda p: p.update(psd=-1),
        lambda p: p.update(psd=float("nan")),
        lambda p: p.update(psd=True),
        lambda p: p.update(dose_map=[]),
        lambda p: p.update(intended_use=""),
    ],
)
def test_validate_export_payload_rejects_invalid_shape(mutate: Any) -> None:
    payload = _valid_payload()
    mutate(payload)

    assert e2e.validate_export_payload(payload, 12.72) == {
        "export_payload_valid": False,
        "export_psd_matches_display": False,
    }


def test_validate_export_payload_rejects_mismatched_display() -> None:
    result = e2e.validate_export_payload(_valid_payload(), 99.0)

    assert result == {"export_payload_valid": True, "export_psd_matches_display": False}


def test_record_page_error_only_counts_exact_known_nicegui_resize_message() -> None:
    errors: list[str] = []
    known: list[int] = []
    known_exc = types.SimpleNamespace(message="Resize must be passed a displayed plot div element.")
    other_exc = types.SimpleNamespace(message="some other error")

    e2e._record_page_error(known_exc, errors, known)
    e2e._record_page_error(other_exc, errors, known)

    assert errors == ["pageerror"]
    assert known == [1]


def test_atomic_write_report_uses_owned_subdir_without_leftovers(tmp_path: Path) -> None:
    report = e2e.new_report("light")
    report["checks"]["server_listened"] = True

    target = e2e.atomic_write_report(tmp_path, report)

    assert target == tmp_path / e2e.OWNED_SUBDIR / e2e.REPORT_NAME
    assert json.loads(target.read_text(encoding="utf-8"))["schema_version"] == e2e.SCHEMA_VERSION
    assert sorted(path.name for path in target.parent.iterdir()) == [e2e.REPORT_NAME]


def test_atomic_write_report_refuses_symlinked_owned_subdir(tmp_path: Path) -> None:
    from scripts.path_guard import REFUSED_PATH_MESSAGE

    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = allowed / e2e.OWNED_SUBDIR
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):  # pragma: no cover - platform without symlink support
        pytest.skip("symlinks are unavailable")

    report = e2e.new_report("light")
    with pytest.raises(SystemExit) as exc:
        e2e.atomic_write_report(allowed, report)

    assert exc.value.code == REFUSED_PATH_MESSAGE
    assert not (outside / e2e.REPORT_NAME).exists()


def test_record_exception_is_value_free() -> None:
    report = e2e.new_report("full")
    e2e.record_exception(report, "launch", RuntimeError("/secret/path token=abc"))

    encoded = json.dumps(report)
    assert report["error"] == {"stage": "launch", "error_type": "RuntimeError", "location": None}
    assert "/secret" not in encoded
    assert "token" not in encoded
    assert "abc" not in encoded


def test_main_missing_executable_writes_value_free_failed_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(e2e, "_playwright_available", lambda: True)
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (tmp_path.resolve(),))
    missing = tmp_path / "does-not-exist-GUISkinDose"
    out_dir = tmp_path / "out"

    code = e2e.main(["--exe", str(missing), "--edition", "light", "--out", str(out_dir)])

    assert code == 1
    assert capsys.readouterr().out == "RESULT: FAIL - frozen portable GUI E2E failed\n"
    report_path = out_dir / e2e.OWNED_SUBDIR / e2e.REPORT_NAME
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["passed"] is False
    assert report["exit_code"] == 1
    assert report["error"] == {"stage": "preflight", "error_type": "ExecutableMissing", "location": None}
    assert str(tmp_path) not in report_path.read_text(encoding="utf-8")


def test_main_missing_playwright_prints_hint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(e2e, "_playwright_available", lambda: False)
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (tmp_path.resolve(),))
    out_dir = tmp_path / "out"

    code = e2e.main(["--exe", str(tmp_path / "missing"), "--edition", "full", "--out", str(out_dir)])

    assert code == 1
    assert "Playwright is not installed" in capsys.readouterr().out
    report = json.loads((out_dir / e2e.OWNED_SUBDIR / e2e.REPORT_NAME).read_text(encoding="utf-8"))
    assert report["error"]["error_type"] == "ImportError"


def test_main_refuses_out_dir_outside_allowed_roots(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.path_guard import REFUSED_PATH_MESSAGE

    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside"
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (allowed.resolve(),))

    with pytest.raises(SystemExit) as exc:
        e2e.main(["--exe", str(tmp_path / "missing"), "--edition", "light", "--out", str(outside)])

    assert exc.value.code == REFUSED_PATH_MESSAGE
    assert not outside.exists()
    assert capsys.readouterr().out == ""


def test_shared_steps_parse_displayed_psd_and_prompt_labels() -> None:
    assert steps.parse_displayed_psd("PSD: 12.72 mGy") == 12.72
    assert steps.parse_displayed_psd("PSD: —") is None
    assert steps.PROMPT_LABELS["Events below the 25 kV HVL floor"] == "below_floor"
    assert math.isclose(steps.parse_displayed_psd("PSD: 0.00 mGy") or 0.0, 0.0)


@pytest.mark.parametrize(
    ("platform", "returncode", "survivors", "stopped", "error_type"),
    [
        ("linux", 0, 0, True, None),
        ("linux", 1, 0, False, "UngracefulShutdown"),
        ("darwin", -9, 0, False, "UngracefulShutdown"),
        ("linux", 0, 1, False, "ServerNotStopped"),
        ("win32", 1, 0, True, None),
        ("win32", 1, 1, False, "ServerNotStopped"),
    ],
)
def test_record_shutdown_requires_clean_exit_where_sigterm_exists(
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    returncode: int,
    survivors: int,
    stopped: bool,
    error_type: str | None,
) -> None:
    monkeypatch.setattr(e2e.sys, "platform", platform)
    report = e2e.new_report("light")

    e2e._record_shutdown(types.SimpleNamespace(returncode=returncode), survivors, report)

    assert report["checks"]["server_stopped"] is stopped
    assert report["graceful_shutdown_exercised"] is (platform != "win32")
    assert report.get("error", {}).get("error_type") == error_type


def test_relative_executable_is_launched_by_absolute_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    exe = tmp_path / "GUISkinDose"
    exe.write_bytes(b"")
    work = tmp_path / "work"
    work.mkdir()
    launched: list[Path] = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(e2e, "_launch_and_wait", lambda path, *_args: launched.append(path))

    e2e._run_frozen(Path("GUISkinDose"), e2e.new_report("light"), work)

    assert launched == [exe.resolve()]


def test_run_calculation_reports_failure_when_page_closes(monkeypatch: pytest.MonkeyPatch) -> None:
    error = pytest.importorskip("playwright.sync_api").Error

    def closed(*_args: Any, **_kwargs: Any) -> tuple[str, str | None]:
        raise error("closed")

    monkeypatch.setattr(steps, "start_calculation", lambda _page: True)
    monkeypatch.setattr(steps, "wait_for_calculation", closed)

    assert steps.run_calculation(object()) is False
