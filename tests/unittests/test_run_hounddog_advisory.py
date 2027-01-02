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


def test_nonzero_scanner_exit_is_not_clean_in_required_mode(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    def fake_run(command, **_kwargs):
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"dataflows": []}), encoding="utf-8")
        return SimpleNamespace(returncode=4)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)

    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert "5.5.0" in captured.out
    assert "LOCAL_PII_MODELS.md" in captured.out
    assert "SHA256SUMS" in captured.out


REPO_ROOT = Path(__file__).resolve().parents[2]
AUTH_PATH = "scripts/check_action_pins.py"


def _informational_flow() -> dict[str, object]:
    """Reduced metadata for the one reviewed 5.5.0 auth flow (no source values)."""
    flags = {"is_risky": False, "is_uncertain": False, "is_ignored": False}
    return {
        **flags,
        "fingerprint": "v1:93f7b200ac9634be0bf19d542531e2fa8b9311ae090b21665901ba70629e3cb8",
        "scope": "main",
        "data_sink_id": "http",
        "data_sink_ids": ["http"],
        "severity": "info",
        "scanner_severity": "info",
        "code_segment": {"rel_file_path": AUTH_PATH, "line_start": 229, "line_end": 229},
        "data_elements": [
            {
                **flags,
                "fingerprint": fingerprint,
                "data_element_id": "auth-token",
                "code_segment": {"rel_file_path": AUTH_PATH, "line_start": 97, "line_end": 97},
            }
            for fingerprint in (
                "v1:357340ba1ef119e2b0f543fd6dc03b491eb1f9c4bbd9bae5b3b3f48d2befc8ad",
                "v1:5230b394d155f0c20bc047c00f841d5a14a9ed007564a7d96b80e903b8bb9e23",
            )
        ],
    }


def _copy_reviewed_source(tmp_path):
    source = tmp_path / AUTH_PATH
    source.parent.mkdir()
    source.write_bytes((REPO_ROOT / AUTH_PATH).read_bytes())
    return source


def _run_with_flows(monkeypatch, tmp_path, flows):
    monkeypatch.setattr(run_hounddog_advisory.shutil, "which", lambda _name: "hounddog")

    def fake_run(command, **_kwargs):
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"format_version": 1, "dataflows": flows}), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)
    return run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)])


def test_only_reviewed_auth_information_does_not_block_required_scan(monkeypatch, tmp_path):
    _copy_reviewed_source(tmp_path)
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow()]) == 0


@pytest.mark.parametrize(
    "sink,element",
    [
        ("files", "email"),
        ("files", "phone-number"),
        ("sqlite", "email"),
        ("http", "phone-number"),
        ("files", "auth-token"),
        ("logs", "email"),
    ],
)
def test_other_informational_flows_still_require_triage(monkeypatch, tmp_path, sink, element):
    _copy_reviewed_source(tmp_path)
    other = _informational_flow()
    other["fingerprint"] = "v1:synthetic-other-flow"
    other["data_sink_id"] = sink
    other["data_sink_ids"] = [sink]
    other["code_segment"] = {"rel_file_path": "src/synthetic.py", "line_start": 10, "line_end": 10}
    other["data_elements"] = [
        {
            "data_element_id": element,
            "fingerprint": "v1:synthetic-other-element",
            "is_risky": False,
            "is_uncertain": False,
            "is_ignored": False,
            "code_segment": {"rel_file_path": "src/synthetic.py", "line_start": 2, "line_end": 2},
        }
    ]
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow(), other]) == 1


def test_reviewed_flow_fails_if_source_changed(monkeypatch, tmp_path):
    source = _copy_reviewed_source(tmp_path)
    source.write_bytes(source.read_bytes().replace(b"https://api.github.com", b"https://example.invalid"))
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow()]) == 1


def test_reviewed_flow_fails_if_source_missing(monkeypatch, tmp_path):
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow()]) == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"fingerprint": "v1:changed-flow"},
        {"scope": "another-scope"},
        {"data_sink_id": "files"},
        {"data_sink_ids": ["http", "files"]},
        {"code_segment": {"rel_file_path": "src/synthetic.py", "line_start": 229, "line_end": 229}},
        {"code_segment": {"rel_file_path": AUTH_PATH, "line_start": 230, "line_end": 230}},
    ],
)
def test_reviewed_flow_requires_exact_metadata(monkeypatch, tmp_path, overrides):
    _copy_reviewed_source(tmp_path)
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow() | overrides]) == 1


def test_duplicate_reviewed_flow_requires_triage(monkeypatch, tmp_path):
    _copy_reviewed_source(tmp_path)
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow(), _informational_flow()]) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("fingerprint", "v1:changed-element"),
        ("data_element_id", "email"),
        ("code_segment", {"rel_file_path": "src/synthetic.py", "line_start": 97, "line_end": 97}),
        ("is_risky", True),
        ("is_uncertain", True),
        ("is_ignored", True),
    ],
)
def test_reviewed_flow_requires_exact_element_identity(monkeypatch, tmp_path, field, value):
    _copy_reviewed_source(tmp_path)
    flow = _informational_flow()
    elements = flow["data_elements"]
    assert isinstance(elements, list)
    assert isinstance(elements[0], dict)
    elements[0][field] = value
    assert _run_with_flows(monkeypatch, tmp_path, [flow]) == 1


@pytest.mark.parametrize("line_ending", [b"\n", b"\r\n"], ids=["lf", "crlf"])
def test_reviewed_flow_accepts_checkout_line_endings(monkeypatch, tmp_path, line_ending):
    source = _copy_reviewed_source(tmp_path)
    # Normalize first: Git may already have checked out the source as CRLF.
    content = source.read_bytes().replace(b"\r\n", b"\n")
    source.write_bytes(content.replace(b"\n", line_ending))
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow()]) == 0


def test_reviewed_flow_rejects_double_carriage_returns(monkeypatch, tmp_path):
    source = _copy_reviewed_source(tmp_path)
    content = source.read_bytes().replace(b"\r\n", b"\n")
    source.write_bytes(content.replace(b"\n", b"\r\r\n"))
    assert _run_with_flows(monkeypatch, tmp_path, [_informational_flow()]) == 1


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
            0,
            {"format_version": 1, "dataflows": [_informational_flow(), flow]},
            scan_root=REPO_ROOT,
            require_installed=True,
        )
        == 1
    )


@pytest.mark.parametrize("missing", ["is_risky", "is_uncertain", "severity", "scanner_severity", "data_elements"])
def test_incomplete_flow_remains_blocking(missing):
    flow = _informational_flow()
    del flow[missing]
    assert (
        run_hounddog_advisory._report_outcome(
            0, {"format_version": 1, "dataflows": [flow]}, scan_root=REPO_ROOT, require_installed=True
        )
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
    assert run_hounddog_advisory._report_outcome(0, payload, scan_root=REPO_ROOT, require_installed=True) == 2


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
        assert kwargs["env"].get("HOUNDDOG_DISABLE_AUTOUPDATE") == "1"
        report_path = Path(command[command.index("--output-path") + 1])
        report_path.write_text(json.dumps({"format_version": 1, "dataflows": []}), encoding="utf-8")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_hounddog_advisory.subprocess, "run", fake_run)
    assert run_hounddog_advisory.main(["--require-installed", "--scan-root", str(tmp_path)]) == 0
