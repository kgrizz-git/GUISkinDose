"""Tests for the pure helpers in ``scripts/browser_gui_smoke.py``.

The script launches a real browser and is opt-in manual only; these tests never
touch Playwright. They pin the value-free formatting and redaction rules.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import browser_gui_smoke as smoke


def test_redact_hides_token_values() -> None:
    assert (
        smoke._redact("open http://127.0.0.1:1/?token=secret&x=1")
        == "open http://127.0.0.1:1/?token=<redacted>&x=1"
    )
    assert smoke._redact("no token here") == "no token here"


def test_console_error_label_only_for_errors() -> None:
    assert smoke._console_error_label("error") == "console:error"
    assert smoke._console_error_label("warning") is None
    assert smoke._console_error_label("log") is None


def test_launch_failure_message_never_echoes_paths() -> None:
    secret = str(Path("/").joinpath("Users", "secret", "Chromium"))
    message = smoke._launch_failure_message(RuntimeError(f"Executable doesn't exist at {secret}"))

    assert "playwright install chromium" in message
    assert secret not in message


def test_launch_failure_message_is_generic_otherwise() -> None:
    assert smoke._launch_failure_message(RuntimeError("boom")) == "browser launch failed (RuntimeError)"


def test_parse_args_calculate_is_opt_in() -> None:
    assert smoke._parse_args(["--calculate"]).calculate is True
    assert smoke._parse_args([]).calculate is False


def test_finish_reports_failure_count(capsys: pytest.CaptureFixture[str]) -> None:
    assert smoke._finish([]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    assert smoke._finish(["a", "b"]) == 1
    assert "RESULT: FAIL (2 failing check(s))" in capsys.readouterr().out
