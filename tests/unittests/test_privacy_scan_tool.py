"""Tests for the isolated privacy-scan tool project and its launcher."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from unittest import mock

import pytest
from packaging.requirements import Requirement
from packaging.version import Version

from scripts import phi_scan_tool, privacy_admission, privacy_scan_tool

ROOT = Path(__file__).resolve().parents[2]
PHI_TOOL_VERSION = "9.9.9"


def test_tool_environment_redirects_uv_settings(tmp_path: Path) -> None:
    env = privacy_scan_tool.tool_environment(
        {"UV_PYTHON": "3.14", "VIRTUAL_ENV": "/x", "UV_PROJECT_ENVIRONMENT": "/root/.venv", "KEEP": "1"},
        root=tmp_path,
    )
    assert "UV_PYTHON" not in env
    assert "VIRTUAL_ENV" not in env
    assert env["UV_PROJECT_ENVIRONMENT"] == str(tmp_path / "tools/privacy-scan/.venv")
    assert env["KEEP"] == "1"


def test_the_expected_uv_override_variables_are_named() -> None:
    """Keep the hardening identical across the three isolated tool launchers."""
    assert set(privacy_scan_tool._DROPPED_UV_PROJECT_VARS) == {
        "UV_NO_SYNC",
        "UV_FROZEN",
        "UV_LOCKED",
        "UV_ISOLATED",
        "UV_PROJECT",
        "UV_NO_PROJECT",
        "UV_WORKING_DIR",
    }


@pytest.mark.parametrize("name", privacy_scan_tool._DROPPED_UV_PROJECT_VARS)
def test_uv_variables_that_can_bypass_the_lock_are_dropped(tmp_path: Path, name: str) -> None:
    environment = privacy_scan_tool.tool_environment(
        {name: "ambient-value", "UV_CACHE_DIR": "/x/cache", "UV_OFFLINE": "1"}, root=tmp_path
    )
    assert name not in environment
    assert environment["UV_CACHE_DIR"] == "/x/cache"
    assert environment["UV_OFFLINE"] == "1"


def test_script_argv_uses_tool_project(tmp_path: Path) -> None:
    assert privacy_scan_tool.script_argv("s.py", ["--a"], root=tmp_path) == [
        "uv", "run", "--project", str(tmp_path / "tools/privacy-scan"), "--no-sync", "python", "s.py", "--a",
    ]


def _fake_synced_env(root: Path) -> Path:
    venv = root / "tools/privacy-scan/.venv"
    (venv / "lib/python3.14/site-packages/en_core_web_sm").mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = x\n", encoding="utf-8")
    return venv


def _fake_phi_tool_project(root: Path) -> Path:
    """A locked phi-scan project plus the inventory entry and resolver the comparison reads."""
    inventory = root / "dev-docs/privacy_tool_inventory.json"
    inventory.parent.mkdir(parents=True, exist_ok=True)
    inventory.write_text(
        json.dumps({"version": 1, "tools": [{"id": "phi-scan", "version": PHI_TOOL_VERSION}]}), encoding="utf-8"
    )
    project = root / "tools/phi-scan"
    project.mkdir(parents=True, exist_ok=True)
    (project / "pyproject.toml").write_text(
        f'[project]\nname = "x"\ndependencies = ["phi-scan=={PHI_TOOL_VERSION}"]\n', encoding="utf-8"
    )
    (project / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    scripts = root / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "phi_scan_tool.py").write_text("# resolver\n", encoding="utf-8")
    (scripts / "run_phi_scan.py").write_text("# runner\n", encoding="utf-8")
    return project


def _run_scanner_capture(scanner_id: str, tmp_path: Path) -> mock.Mock:
    rule = privacy_admission.ScannerRule(
        scanner_id=scanner_id, version="v", trigger_extensions=frozenset(), trigger_prefixes=(),
        input_extensions=frozenset(), input_prefixes=(), scope="all_matching", config_paths=(),
        diff_regex=None,
    )
    completed = mock.Mock(returncode=0, stdout="", stderr="")
    _fake_synced_env(tmp_path)
    if scanner_id == "phi-scan":
        _fake_phi_tool_project(tmp_path)
        _fake_phi_tool_project(tmp_path / "snap")  # the scanned revision carries the same tool lock
    with (
        mock.patch.object(privacy_admission, "git_path_directory", return_value=tmp_path / "cache"),
        mock.patch.object(privacy_admission.subprocess, "run", return_value=completed) as run,
        mock.patch.object(phi_scan_tool.shutil, "which", lambda name: "/bin/uv" if name == "uv" else None),
        mock.patch.dict("os.environ", {"UV_PYTHON": "3.14", "VIRTUAL_ENV": "/x"}),
    ):
        privacy_admission.run_scanner(tmp_path, tmp_path / "snap", rule, ["a.png"] if scanner_id == "image-ocr" else ["a.md"])
    return run


def test_run_scanner_presidio_uses_tool_project(tmp_path: Path) -> None:
    run = _run_scanner_capture("presidio", tmp_path)
    argv = run.call_args.args[0]
    assert argv[:5] == ["uv", "run", "--project", str(tmp_path / "tools/privacy-scan"), "--no-sync"]
    assert "--fail-on-findings" in argv
    env = run.call_args.kwargs["env"]
    assert env["UV_PROJECT_ENVIRONMENT"] == str(tmp_path / "tools/privacy-scan/.venv")
    assert "UV_PYTHON" not in env
    assert "UV_CACHE_DIR" in env


def test_run_scanner_image_ocr_uses_tool_project(tmp_path: Path) -> None:
    run = _run_scanner_capture("image-ocr", tmp_path)
    assert str(tmp_path / "tools/privacy-scan") in run.call_args.args[0]
    assert run.call_args.kwargs["env"]["UV_PROJECT_ENVIRONMENT"] == str(tmp_path / "tools/privacy-scan/.venv")


def test_run_scanner_phi_scan_uses_the_locked_tool_project(tmp_path: Path) -> None:
    run = _run_scanner_capture("phi-scan", tmp_path)
    argv = run.call_args.args[0]
    assert argv[:5] == ["/bin/uv", "run", "--locked", "--project", str(tmp_path / "tools/phi-scan")]
    assert argv[5:7] == ["phi-scan", "scan"]
    assert "--config" in argv
    env = run.call_args.kwargs["env"]
    assert env["UV_PROJECT_ENVIRONMENT"] == str(tmp_path / "tools/phi-scan/.venv")
    assert "UV_PYTHON" not in env
    assert "UV_CACHE_DIR" in env


def test_run_scanner_phi_scan_refuses_a_tool_lock_that_differs_from_the_scanned_revision(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rule = privacy_admission.ScannerRule(
        scanner_id="phi-scan", version="v", trigger_extensions=frozenset(), trigger_prefixes=(),
        input_extensions=frozenset(), input_prefixes=(), scope="all_matching", config_paths=(),
        diff_regex=None,
    )
    _fake_phi_tool_project(tmp_path)
    _fake_phi_tool_project(tmp_path / "snap")
    (tmp_path / "tools/phi-scan/uv.lock").write_text("version = 1\n# unstaged edit\n", encoding="utf-8")
    with (
        mock.patch.object(privacy_admission, "git_path_directory", return_value=tmp_path / "cache"),
        mock.patch.object(privacy_admission.subprocess, "run") as run,
        mock.patch.object(phi_scan_tool.shutil, "which", lambda name: "/bin/uv" if name == "uv" else None),
    ):
        assert privacy_admission.run_scanner(tmp_path, tmp_path / "snap", rule, ["a.md"]) == 1
    run.assert_not_called()
    assert "differs from the revision being scanned" in capsys.readouterr().err


def test_run_scanner_phi_scan_refuses_a_resolver_that_differs_from_the_scanned_revision(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The code that builds the scan is part of the receipt, not just the lock files."""
    rule = privacy_admission.ScannerRule(
        scanner_id="phi-scan", version="v", trigger_extensions=frozenset(), trigger_prefixes=(),
        input_extensions=frozenset(), input_prefixes=(), scope="all_matching", config_paths=(),
        diff_regex=None,
    )
    _fake_phi_tool_project(tmp_path)
    _fake_phi_tool_project(tmp_path / "snap")
    (tmp_path / "scripts/phi_scan_tool.py").write_text("# unstaged resolver edit\n", encoding="utf-8")
    with (
        mock.patch.object(privacy_admission, "git_path_directory", return_value=tmp_path / "cache"),
        mock.patch.object(privacy_admission.subprocess, "run") as run,
        mock.patch.object(phi_scan_tool.shutil, "which", lambda name: "/bin/uv" if name == "uv" else None),
    ):
        assert privacy_admission.run_scanner(tmp_path, tmp_path / "snap", rule, ["a.md"]) == 1
    run.assert_not_called()
    err = capsys.readouterr().err
    assert "resolver" in err
    assert str(tmp_path) not in err


def test_run_scanner_phi_scan_accepts_crlf_only_differences(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Windows core.autocrlf may give the worktree CRLF while the snapshot is LF."""
    rule = privacy_admission.ScannerRule(
        scanner_id="phi-scan", version="v", trigger_extensions=frozenset(), trigger_prefixes=(),
        input_extensions=frozenset(), input_prefixes=(), scope="all_matching", config_paths=(),
        diff_regex=None,
    )
    _fake_phi_tool_project(tmp_path)
    _fake_phi_tool_project(tmp_path / "snap")
    (tmp_path / "tools/phi-scan/uv.lock").write_bytes(b"version = 1\r\n")
    (tmp_path / "scripts/run_phi_scan.py").write_bytes(b"# runner\r\n")
    completed = mock.Mock(returncode=0, stdout="", stderr="")
    with (
        mock.patch.object(privacy_admission, "git_path_directory", return_value=tmp_path / "cache"),
        mock.patch.object(privacy_admission.subprocess, "run", return_value=completed) as run,
        mock.patch.object(phi_scan_tool.shutil, "which", lambda name: "/bin/uv" if name == "uv" else None),
    ):
        assert privacy_admission.run_scanner(tmp_path, tmp_path / "snap", rule, ["a.md"]) == 0
    run.assert_called_once()
    assert capsys.readouterr().err == ""


def _floors(path: Path) -> dict[str, Version]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    deps = list(data.get("project", {}).get("dependencies", []))
    floors: dict[str, Version] = {}
    for spec in deps:
        req = Requirement(spec)
        for item in req.specifier:
            if item.operator == ">=":
                floors[req.name.lower()] = Version(item.version)
    return floors


def test_tool_project_floors_not_below_root() -> None:
    root_floors = _floors(ROOT / "pyproject.toml")
    tool_floors = _floors(ROOT / "tools/privacy-scan/pyproject.toml")
    for name in ("pillow", "pypdf", "pydicom"):
        assert tool_floors[name] >= root_floors[name], name


def test_environment_missing_reflects_pyvenv_cfg(tmp_path: Path) -> None:
    assert privacy_scan_tool.environment_missing(tmp_path)
    venv = tmp_path / "tools/privacy-scan/.venv"
    venv.mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = x\n", encoding="utf-8")
    assert privacy_scan_tool.environment_missing(tmp_path)  # empty venv, no model
    (venv / "Lib/site-packages/en_core_web_sm").mkdir(parents=True)
    assert not privacy_scan_tool.environment_missing(tmp_path)


def test_environment_missing_accepts_posix_layout(tmp_path: Path) -> None:
    _fake_synced_env(tmp_path)
    assert not privacy_scan_tool.environment_missing(tmp_path)


def test_run_scanner_refuses_missing_env_without_paths(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rule = privacy_admission.ScannerRule(
        scanner_id="presidio", version="v", trigger_extensions=frozenset(), trigger_prefixes=(),
        input_extensions=frozenset(), input_prefixes=(), scope="all_matching", config_paths=(), diff_regex=None,
    )
    with mock.patch.object(privacy_admission.subprocess, "run") as run:
        code = privacy_admission.run_scanner(tmp_path, tmp_path / "snap", rule, ["a.md"])
    err = capsys.readouterr().err
    assert code == 1
    run.assert_not_called()
    assert f"macOS/Linux: {privacy_scan_tool.SYNC_COMMAND}" in err
    assert f"Windows (PowerShell): {privacy_scan_tool.WINDOWS_SYNC_COMMAND}" in err
    assert str(tmp_path) not in err
    assert not (tmp_path / "tools").exists()
