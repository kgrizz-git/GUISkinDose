"""Tests for value-safe HoundDog required/advisory behavior."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import run_hounddog_advisory


def test_missing_hounddog_is_not_clean_when_receipt_requires_it(monkeypatch) -> None:
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: None)

    assert run_hounddog_advisory.main(["--require-installed"]) == 2


def test_missing_hounddog_remains_nonblocking_for_manual_advisory(monkeypatch) -> None:
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: None)

    assert run_hounddog_advisory.main([]) == 0


def test_missing_scan_root_keeps_required_mode_fail_closed(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path / "missing")]) == 2


def test_completed_scan_with_findings_requires_triage(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    def fake_run(command, **_kwargs):
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"format_version": 1, "dataflows": [{}]}), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)

    assert run_hounddog_advisory.main(["--scan-root", str(tmp_path)]) == 1


def test_nonzero_scanner_exit_is_not_clean_in_required_mode(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    def fake_run(command, **_kwargs):
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"dataflows": []}), encoding="utf-8")
        return SimpleNamespace(returncode=4)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)

    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)]) == 2


def _informational_flow() -> dict[str, object]:
    """Minimal shape of a genuinely non-risky HoundDog 5.5.0 result."""
    return {
        "severity": "info",
        "scanner_severity": "info",
        "is_risky": False,
        "is_uncertain": False,
        "is_ignored": False,
        "data_elements": [{"is_risky": False, "is_uncertain": False, "is_ignored": False}],
    }


def test_explicitly_nonrisk_informational_flow_does_not_block_required_scan(monkeypatch, tmp_path):
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    def fake_run(command, **_kwargs):
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"format_version": 1, "dataflows": [_informational_flow()]}))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)

    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)]) == 0


@pytest.mark.parametrize(
    "overrides",
    [
        {"is_risky": True},
        {"is_risky": 0},
        {"is_uncertain": True},
        {"is_ignored": True},
        {"severity": "high"},
        {"scanner_severity": "low"},
        {"data_elements": [{"is_risky": True, "is_uncertain": False, "is_ignored": False}]},
        {"data_elements": [{"is_risky": False, "is_uncertain": True, "is_ignored": False}]},
        {"data_elements": [{"is_risky": False, "is_uncertain": False, "is_ignored": True}]},
        {"data_elements": [{}]},
        {"data_elements": []},
        {"data_elements": None},
    ],
)
def test_risky_uncertain_ignored_or_unclassified_flow_requires_triage(overrides):
    flow = _informational_flow() | overrides
    assert (
        run_hounddog_advisory._report_outcome(
            0, {"format_version": 1, "dataflows": [_informational_flow(), flow]}, require_installed=True
        )
        == 1
    )


@pytest.mark.parametrize("missing", ["is_risky", "is_uncertain", "severity", "scanner_severity", "data_elements"])
def test_incomplete_flow_remains_blocking(missing):
    flow = _informational_flow()
    del flow[missing]
    assert (
        run_hounddog_advisory._report_outcome(0, {"format_version": 1, "dataflows": [flow]}, require_installed=True)
        == 1
    )


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"format_version": 1, "dataflows": None},
        {"format_version": 1, "dataflows": {}},
        {"format_version": 2, "dataflows": []},
        {"format_version": 1},
        {"dataflows": []},
        {"format_version": True, "dataflows": []},
    ],
)
def test_invalid_or_unsupported_report_cannot_pass_required_scan(payload):
    assert run_hounddog_advisory._report_outcome(0, payload, require_installed=True) == 2


def test_explicit_risk_exit_is_blocking_even_without_report_in_manual_mode(monkeypatch, tmp_path):
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")
    monkeypatch.setattr(
        run_hounddog_advisory.subprocess, "run", lambda *_args, **_kwargs: SimpleNamespace(returncode=3)
    )
    assert run_hounddog_advisory.main(["--scan-root", str(tmp_path)]) == 1
    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)]) == 1


def test_scan_enforces_local_mode_and_all_risks_without_inheriting_api_key(monkeypatch, tmp_path):
    monkeypatch.setenv("HOUNDDOG_API_KEY", "synthetic-test-value")
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    def fake_run(command, **kwargs):
        assert "--local" in command
        assert "--no-error-reports" in command
        assert "--no-git" in command
        assert command[command.index("--fail-severity-threshold") + 1] == "info"
        assert "HOUNDDOG_API_KEY" not in kwargs["env"]
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"format_version": 1, "dataflows": []}), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)
    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)]) == 0
