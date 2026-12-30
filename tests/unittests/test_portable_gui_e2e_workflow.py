"""Static guard tests for the scheduled/release frozen portable GUI E2E wiring."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
SPIKE = REPO / ".github/workflows/portable-spike.yml"
WIN_LINUX_RELEASE = REPO / ".github/workflows/portable-windows-linux-release.yml"
MACOS_RELEASE = REPO / ".github/workflows/portable-macos-release.yml"
E2E_SCRIPT = REPO / "scripts/portable_gui_e2e.py"


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _on(wf: dict) -> dict:
    return wf.get(True) or wf["on"]


def _job_text(wf: dict, name: str) -> str:
    return json.dumps(wf["jobs"][name], sort_keys=True)


def test_spike_triggers_are_scheduled_tag_and_explicit_dispatch_only() -> None:
    wf = _load(SPIKE)
    on = _on(wf)
    assert "pull_request" not in on
    assert "workflow_dispatch" in on
    inputs = on["workflow_dispatch"]["inputs"]
    assert inputs["gui_e2e"]["type"] == "boolean"
    assert inputs["gui_e2e"]["default"] is False
    assert [entry["cron"] for entry in on["schedule"]] == ["23 7 * * 3"]
    assert on["push"]["tags"] == ["v[0-9]*"]
    assert any("scripts/portable_gui_e2e.py" in item for item in on["push"]["paths"])
    concurrency = wf["concurrency"]
    assert "github.event_name" in concurrency["group"]
    assert concurrency["cancel-in-progress"] == "${{ github.event_name != 'schedule' }}"


@pytest.mark.parametrize(
    ("job", "build_job", "artifact_prefix"),
    [
        ("windows-gui-e2e", "windows-edition", "guiskindose-"),
        ("macos-gui-e2e", "macos-edition", "guiskindose-"),
        ("linux-gui-e2e", "linux-edition", "guiskindose-"),
    ],
)
def test_spike_gui_e2e_jobs_are_conditional_bounded_and_value_free(
    job: str, build_job: str, artifact_prefix: str
) -> None:
    wf = _load(SPIKE)
    spec = wf["jobs"][job]
    assert spec["needs"] == build_job
    assert spec["timeout-minutes"] == 45
    assert spec["permissions"] == {"contents": "read", "actions": "read"}
    assert spec["strategy"]["fail-fast"] is False
    assert spec["strategy"]["matrix"]["edition"] == ["light", "full"]
    assert " ".join(spec["if"].split()) == (
        "github.event_name == 'schedule' || "
        "(github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v')) || "
        "(github.event_name == 'workflow_dispatch' && inputs.gui_e2e)"
    )
    text = _job_text(wf, job)
    assert artifact_prefix in text
    assert re.search(r"actions/download-artifact@[0-9a-f]{40}", text)
    assert re.search(r"actions/cache@[0-9a-f]{40}", text)
    assert "uv sync --locked --extra dev" in text
    assert "PLAYWRIGHT_BROWSERS_PATH" in text
    assert "UV_PROJECT_ENVIRONMENT" in text
    assert "scripts/portable_gui_e2e.py" in text
    assert "Upload value-free E2E report" in text
    assert any(
        step.get("name") == "Upload value-free E2E report" and step.get("if") == "always()"
        for step in spec["steps"]
    )
    assert "GUISKINDOSE_E2E_TOKEN" not in text
    assert "continue-on-error" not in text


def test_linux_spike_e2e_installs_playwright_with_system_dependencies() -> None:
    text = _job_text(_load(SPIKE), "linux-gui-e2e")
    assert "playwright install --with-deps chromium" in text


def test_release_attach_jobs_run_e2e_before_attach_and_keep_reports() -> None:
    wf = _load(WIN_LINUX_RELEASE)
    for job in ("windows-light", "linux-light"):
        spec = wf["jobs"][job]
        names = [step.get("name") for step in spec["steps"]]
        assert names.index("Frozen GUI E2E before attach") < names.index("Attach to draft GitHub Release")
        assert not spec.get("environment")
        assert any(
            step.get("name") == "Upload value-free E2E report" and step.get("if") == "always()"
            for step in spec["steps"]
        )
        assert "continue-on-error" not in json.dumps(spec)


def test_release_published_jobs_verify_downloaded_light_assets_natively() -> None:
    wf = _load(WIN_LINUX_RELEASE)
    for job in ("verify-windows-gui-e2e", "verify-linux-gui-e2e"):
        spec = wf["jobs"][job]
        assert "github.event_name == 'release'" in spec["if"]
        assert spec["permissions"] == {"contents": "read", "actions": "read"}
        text = _job_text(wf, job)
        assert "gh release download" in text
        assert "scripts/portable_gui_e2e.py" in text
        assert "GUISKINDOSE_E2E_TOKEN" not in text


def test_workflows_never_reference_the_e2e_token_or_bypass_pins() -> None:
    for path in (SPIKE, WIN_LINUX_RELEASE, MACOS_RELEASE):
        text = path.read_text(encoding="utf-8")
        assert "GUISKINDOSE_E2E_TOKEN" not in text
        assert "continue-on-error" not in text
        assert "pull_request" not in _on(_load(path))


def test_e2e_driver_declares_value_free_report_and_known_runtime_allowlist() -> None:
    text = E2E_SCRIPT.read_text(encoding="utf-8")
    assert "portable_gui_e2e_report.json" in text
    assert "known_runtime_error_count" in text
    assert "Resize must be passed a displayed plot div element." in text
    assert "exit_code" in text
    assert "schema_version" in text


def test_playwright_cache_keys_are_separated_by_cpu_architecture() -> None:
    for path in (SPIKE, WIN_LINUX_RELEASE, MACOS_RELEASE):
        keys = re.findall(r"key: (.*-playwright-.*)", path.read_text(encoding="utf-8"))
        assert keys
        assert all("${{ runner.os }}-${{ runner.arch }}-playwright-" in key for key in keys)
