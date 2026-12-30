"""Static guards for the weekly docutils suppression-bump monitor in ci-latest.yml."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

CI_LATEST = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci-latest.yml"
NODE = shutil.which("node")


def _run_issue_script(env: dict[str, str], issues: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is needed for the GitHub-script reproduction")
    job = _jobs()["docutils-bump-issue"]
    script = job["steps"][0]["with"]["script"]
    harness = r"""
const fs = require('fs');
const {script, fixture} = JSON.parse(fs.readFileSync(0, 'utf8'));
const calls = [];
Object.assign(process.env, fixture.env);
const context = {repo: {owner: 'synthetic-owner', repo: 'synthetic-repo'},
  serverUrl: 'https://github.com', runId: 42};
const github = {rest: {issues: {
  update: async args => { calls.push({operation: 'update', ...args}); },
  create: async args => { calls.push({operation: 'create', ...args}); return {data: {number: 99}}; },
  listForRepo: () => {},
}}, paginate: async () => fixture.issues};
const core = {info: () => {}};
const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
new AsyncFunction('github', 'context', 'core', script)(github, context, core)
  .then(() => process.stdout.write(JSON.stringify({calls})))
  .catch(error => process.stdout.write(JSON.stringify({calls, error: error.message})));
"""
    result = subprocess.run(
        [NODE, "-e", harness],
        input=json.dumps({"script": script, "fixture": {"env": env, "issues": issues or []}}),
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return json.loads(result.stdout)


def _jobs() -> dict[str, Any]:
    return yaml.safe_load(CI_LATEST.read_text(encoding="utf-8"))["jobs"]


def _step(job: dict[str, Any], name: str) -> dict[str, Any]:
    return next(step for step in job["steps"] if step.get("name") == name)


def test_probe_job_has_no_issue_write_and_no_checkout_token() -> None:
    probe = _jobs()["docutils-bump-probe"]

    assert probe["if"] == "github.ref == 'refs/heads/main'"
    assert probe["permissions"] == {"contents": "read"}
    checkout = next(step for step in probe["steps"] if str(step.get("uses", "")).startswith("actions/checkout@"))
    assert checkout["with"]["persist-credentials"] is False
    for key in ("probe_ok", "bump_available", "suppression_present", "probe_error"):
        assert f"steps.probe.outputs.{key}" in probe["outputs"][key]


def test_probe_runs_value_free_script() -> None:
    probe = _jobs()["docutils-bump-probe"]
    step = _step(probe, "Probe whether docutils can be bumped")

    assert step["run"] == "python scripts/check_docutils_bump.py"
    assert step["id"] == "probe"
    assert step.get("continue-on-error") is True


def test_issue_job_is_metadata_only_and_opens_or_closes_issue() -> None:
    issue = _jobs()["docutils-bump-issue"]

    assert issue["needs"] == "docutils-bump-probe"
    assert issue["if"] == "!cancelled() && github.ref == 'refs/heads/main'"
    assert issue["permissions"] == {"contents": "read", "issues": "write"}
    assert len(issue["steps"]) == 1
    step = issue["steps"][0]
    assert "actions/github-script@" in step["uses"]
    assert "persist-credentials" not in step
    for key in (
        "PROBE_OK",
        "BUMP_AVAILABLE",
        "SUPPRESSION_PRESENT",
        "CURRENT_VERSIONS",
        "UPGRADED_VERSIONS",
        "PROBE_ERROR",
    ):
        assert "needs.docutils-bump-probe.outputs." in step["env"][key]
    script = step["with"]["script"]
    assert "<!-- docutils-suppression-bump-available -->" in script
    assert "<!-- docutils-suppression-bump-probe-failure -->" in script
    assert "Remove temporary docutils audit suppression" in script
    assert "GHSA-c3cf-rq9c-2hg9" in script
    assert "GHSA-v94f-35v7-v735" in script
    assert "never edits files" in script


def _env(**overrides: str) -> dict[str, str]:
    base = {
        "PROBE_OK": "true",
        "BUMP_AVAILABLE": "false",
        "SUPPRESSION_PRESENT": "true",
        "CURRENT_VERSIONS": "0.22.4",
        "UPGRADED_VERSIONS": "0.22.4,0.23.2",
        "PROBE_ERROR": "",
    }
    base.update(overrides)
    return base


def test_issue_script_opens_bump_issue_when_available() -> None:
    result = _run_issue_script(
        _env(BUMP_AVAILABLE="true", UPGRADED_VERSIONS="0.23.2"),
    )

    assert "error" not in result
    assert len(result["calls"]) == 1
    call = result["calls"][0]
    assert call["operation"] == "create"
    assert call["labels"] == ["dependencies"]
    assert "0.22.4" in call["body"]
    assert "0.23.2" in call["body"]
    assert "GHSA-c3cf-rq9c-2hg9" in call["body"]


def test_issue_script_closes_bump_issue_when_not_available() -> None:
    issue = {
        "number": 12,
        "user": {"login": "github-actions[bot]"},
        "body": "<!-- docutils-suppression-bump-available --> stale",
    }
    result = _run_issue_script(_env(), issues=[issue])

    assert result["calls"] == [{
        "operation": "update",
        "owner": "synthetic-owner",
        "repo": "synthetic-repo",
        "issue_number": 12,
        "state": "closed",
        "state_reason": "completed",
    }]


def test_issue_script_closes_bump_issue_when_suppression_absent() -> None:
    issue = {
        "number": 12,
        "user": {"login": "github-actions[bot]"},
        "body": "<!-- docutils-suppression-bump-available --> stale",
    }
    result = _run_issue_script(_env(BUMP_AVAILABLE="true", SUPPRESSION_PRESENT="false"), issues=[issue])

    assert len(result["calls"]) == 1
    assert result["calls"][0]["state"] == "closed"


def test_issue_script_updates_first_and_closes_duplicates() -> None:
    bot = {"login": "github-actions[bot]"}
    issues = [
        {"number": 12, "user": bot, "body": "<!-- docutils-suppression-bump-available --> old"},
        {"number": 13, "user": bot, "body": "<!-- docutils-suppression-bump-available --> duplicate"},
    ]
    result = _run_issue_script(_env(BUMP_AVAILABLE="true", UPGRADED_VERSIONS="0.23.2"), issues=issues)

    assert [call["operation"] for call in result["calls"]] == ["update", "update"]
    assert result["calls"][0]["issue_number"] == 12
    assert "body" in result["calls"][0]
    assert result["calls"][1]["issue_number"] == 13
    assert result["calls"][1]["state"] == "closed"


def test_issue_script_closes_failure_issue_after_successful_probe() -> None:
    issue = {
        "number": 14,
        "user": {"login": "github-actions[bot]"},
        "body": "<!-- docutils-suppression-bump-probe-failure --> old failure",
    }
    result = _run_issue_script(_env(), issues=[issue])

    assert result["calls"] == [{
        "operation": "update",
        "owner": "synthetic-owner",
        "repo": "synthetic-repo",
        "issue_number": 14,
        "state": "closed",
        "state_reason": "completed",
    }]


def test_issue_script_reports_probe_failure_without_paths_or_details() -> None:
    result = _run_issue_script(
        _env(PROBE_OK="false", PROBE_ERROR="TimeoutExpired", CURRENT_VERSIONS="/secret/path"),
    )

    assert "error" not in result
    assert len(result["calls"]) == 1
    call = result["calls"][0]
    assert call["operation"] == "create"
    assert "TimeoutExpired" in call["body"]
    assert "/secret/path" not in call["body"]
