"""Static guards for the ``gui-cross-os`` CI job (no runners needed)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

CI_WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"

_SUBSET = (
    "tests/gui/test_gui_smoke.py",
    "tests/gui/test_gui_helpers.py",
    "tests/gui/test_export_open_path.py",
    "tests/gui/test_save_dialog_errors.py",
    "tests/unittests/test_path_safety.py",
)


def _jobs() -> dict[str, Any]:
    return yaml.safe_load(CI_WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _step(job: dict[str, Any], name: str) -> dict[str, Any]:
    return next(step for step in job["steps"] if step.get("name") == name)


def test_gui_cross_os_is_gated_behind_privacy() -> None:
    job = _jobs()["gui-cross-os"]

    assert job["needs"] == ["schedule-gate", "privacy-gates"]
    assert job["if"] == "needs.schedule-gate.outputs.should_run == 'true'"


def test_gui_cross_os_macos_stays_on_schedule_and_dispatch() -> None:
    """Billing policy: macOS is not added to PR/main runs."""
    matrix = _jobs()["gui-cross-os"]["strategy"]["matrix"]["os"]

    assert isinstance(matrix, str)
    assert "macos-latest" in matrix
    assert "windows-latest" in matrix
    assert "github.event_name == 'schedule'" in matrix
    assert "github.event_name == 'workflow_dispatch'" in matrix


def test_gui_cross_os_runs_the_documented_subset() -> None:
    job = _jobs()["gui-cross-os"]
    subset = _step(job, "GUI subset (all OSes)")["run"]

    for name in _SUBSET:
        assert name in subset
    assert "tests/gui/test_webview2_check.py" not in subset

    webview2 = _step(job, "WebView2 probe tests (Windows only)")
    assert webview2["if"] == "matrix.os == 'windows-latest'"
    assert "tests/gui/test_webview2_check.py" in webview2["run"]


def test_gui_cross_os_is_reported_by_the_tracking_jobs() -> None:
    jobs = _jobs()

    for tracker in ("ci-issue-notify", "ci-issue-close"):
        assert "gui-cross-os" in jobs[tracker]["needs"]

    summary = _step(jobs["ci-issue-notify"], "Compose failure summary")
    assert summary["env"]["GUI_CROSS_OS"] == "${{ needs.gui-cross-os.result }}"
    assert "gui-cross-os:$GUI_CROSS_OS" in summary["run"]
