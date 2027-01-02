"""Tests for the Windows Light MSIX spike manifest, packager, and logo assets."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BUILD_SCRIPT = ROOT / "packaging" / "msix" / "build_msix.py"
ICON_SCRIPT = ROOT / "packaging" / "msix" / "generate_msix_icons.py"
ASSETS_DIR = ROOT / "packaging" / "msix" / "assets"
WORKFLOW = ROOT / ".github" / "workflows" / "msix-spike.yml"
ASSET_SIZES = {
    "StoreLogo.png": (50, 50),
    "Square44x44Logo.png": (44, 44),
    "Square71x71Logo.png": (71, 71),
    "Square150x150Logo.png": (150, 150),
    "Square310x310Logo.png": (310, 310),
    "Wide310x150Logo.png": (310, 150),
}


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def build_msix() -> Any:
    return _load_module("guiskindose_msix_build", BUILD_SCRIPT)


@pytest.fixture(scope="module")
def msix_icons() -> Any:
    return _load_module("guiskindose_msix_icons", ICON_SCRIPT)


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def test_msix_version_maps_semver_and_rejects_invalid(build_msix: Any) -> None:
    assert build_msix.msix_version("1.2.0") == "1.2.0.0"
    assert build_msix.msix_version("12.20.30") == "12.20.30.0"
    for invalid in ("0.1.0", "1.2", "1.2.0.0", "70000.1.1", "1.2.0-rc1"):
        with pytest.raises(ValueError, match="version"):
            build_msix.msix_version(invalid)


def test_render_manifest_fills_and_escapes_identity(build_msix: Any) -> None:
    manifest = build_msix.render_manifest(
        identity_name="KevinGrizzard.GUISkinDose",
        identity_publisher="CN=Example & Co",
        publisher_display_name="Kevin <Grizzard>",
        version="1.2.0",
    )
    assert "{{" not in manifest
    root = ET.fromstring(manifest)
    identity = next(child for child in root if _local_name(child.tag) == "Identity")
    assert identity.attrib["Name"] == "KevinGrizzard.GUISkinDose"
    assert identity.attrib["Publisher"] == "CN=Example & Co"
    assert identity.attrib["Version"] == "1.2.0.0"
    assert identity.attrib["ProcessorArchitecture"] == "x64"
    publisher_display = next(el for el in root.iter() if _local_name(el.tag) == "PublisherDisplayName")
    assert publisher_display.text == "Kevin <Grizzard>"
    application = next(el for el in root.iter() if _local_name(el.tag) == "Application")
    assert application.attrib["Executable"] == "GUISkinDose\\GUISkinDose.exe"
    capability = next(el for el in root.iter() if _local_name(el.tag) == "Capability")
    assert capability.attrib["Name"] == "runFullTrust"


def test_stage_package_copies_app_and_logo_assets(build_msix: Any, tmp_path: Path) -> None:
    app_dir = tmp_path / "dist" / "GUISkinDose"
    app_dir.mkdir(parents=True)
    (app_dir / "GUISkinDose.exe").write_bytes(b"fake exe")
    (app_dir / "nested.txt").write_text("payload", encoding="utf-8")
    docx_template = app_dir / "_internal" / "docx" / "templates" / "default-docx-template"
    (docx_template / "_rels").mkdir(parents=True)
    (docx_template / "[Content_Types].xml").write_text("<Types />", encoding="utf-8")
    (docx_template / "_rels" / ".rels").write_text("<Relationships />", encoding="utf-8")
    (docx_template.parent / "default.docx").write_bytes(b"docx")
    other_pkg = app_dir / "_internal" / "other_pkg"
    (other_pkg / "_rels").mkdir(parents=True)
    (other_pkg / "_rels" / "other.rels").write_text("<Relationships />", encoding="utf-8")
    (other_pkg / "normal.txt").write_text("keep", encoding="utf-8")
    out_dir = tmp_path / "msix"
    manifest = "<Package />"

    stage = build_msix.stage_package(app_dir=app_dir, out_dir=out_dir, manifest=manifest)

    assert stage == out_dir / "stage"
    assert (stage / "AppxManifest.xml").read_text(encoding="utf-8") == manifest
    assert (stage / "GUISkinDose" / "GUISkinDose.exe").read_bytes() == b"fake exe"
    assert (stage / "GUISkinDose" / "nested.txt").read_text(encoding="utf-8") == "payload"
    assert not (stage / "GUISkinDose" / "_internal" / "docx" / "templates" / "default-docx-template").exists()
    assert (stage / "GUISkinDose" / "_internal" / "docx" / "templates" / "default.docx").is_file()
    assert not (stage / "GUISkinDose" / "_internal" / "other_pkg" / "_rels").exists()
    assert (stage / "GUISkinDose" / "_internal" / "other_pkg" / "normal.txt").read_text(encoding="utf-8") == "keep"
    for name in ASSET_SIZES:
        assert (stage / "Assets" / name).is_file()


def test_stage_package_rejects_missing_executable_or_assets(build_msix: Any, tmp_path: Path) -> None:
    empty_app = tmp_path / "empty"
    empty_app.mkdir()
    with pytest.raises(ValueError, match=r"GUISkinDose\.exe"):
        build_msix.stage_package(app_dir=empty_app, out_dir=tmp_path / "out", manifest="<Package />")

    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "GUISkinDose.exe").write_bytes(b"fake")
    empty_assets = tmp_path / "assets"
    empty_assets.mkdir()
    with pytest.raises(ValueError, match="Missing MSIX logo assets"):
        build_msix.stage_package(
            app_dir=app_dir,
            out_dir=tmp_path / "out",
            manifest="<Package />",
            assets_dir=empty_assets,
        )


def test_build_package_invokes_makeappx_with_stage_and_output(
    build_msix: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "GUISkinDose.exe").write_bytes(b"fake")
    out_dir = tmp_path / "out"
    fake_tool = tmp_path / "makeappx.exe"
    fake_tool.write_bytes(b"fake")
    seen: list[list[str]] = []

    def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append(command)
        output = Path(command[command.index("/p") + 1])
        output.write_bytes(b"msix")
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(build_msix, "find_makeappx", lambda explicit=None: fake_tool)
    monkeypatch.setattr(build_msix.subprocess, "run", fake_run)

    stage, output = build_msix.build_package(
        app_dir=app_dir,
        out_dir=out_dir,
        identity_name="KevinGrizzard.GUISkinDose",
        identity_publisher="CN=example",
        publisher_display_name="Kevin Grizzard",
        version="1.2.0",
    )

    assert stage == out_dir / "stage"
    assert output == out_dir / "GUISkinDose-1.2.0-x64.msix"
    assert output.is_file()
    assert len(seen) == 1
    assert seen[0][0] == str(fake_tool)
    assert seen[0][1:6] == ["pack", "/v", "/o", "/d", str(stage)]
    assert "/p" in seen[0]


def test_build_package_reports_sanitized_makeappx_failure(
    build_msix: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "GUISkinDose.exe").write_bytes(b"fake")
    out_dir = tmp_path / "out"
    fake_tool = tmp_path / "makeappx.exe"
    fake_tool.write_bytes(b"fake")

    def fail_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            command,
            1,
            stdout=f'MakeAppx : error: For file "{out_dir / "stage" / "bad.txt"}" - 0x8007007b',
            stderr="",
        )

    monkeypatch.setattr(build_msix, "find_makeappx", lambda explicit=None: fake_tool)
    monkeypatch.setattr(build_msix.subprocess, "run", fail_run)
    with pytest.raises(RuntimeError, match=r"<stage>.*bad\.txt"):
        build_msix.build_package(
            app_dir=app_dir,
            out_dir=out_dir,
            identity_name="KevinGrizzard.GUISkinDose",
            identity_publisher="CN=example",
            publisher_display_name="Kevin Grizzard",
            version="1.2.0",
        )


def test_build_package_keeps_early_makeappx_error_line(
    build_msix: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "GUISkinDose.exe").write_bytes(b"fake")
    out_dir = tmp_path / "out"
    fake_tool = tmp_path / "makeappx.exe"
    fake_tool.write_bytes(b"fake")
    verbose_tail = "\n".join(f"verbose line {index}" for index in range(20))

    def fail_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            command,
            1,
            stdout=f'MakeAppx : error: For file "{out_dir / "stage" / "bad.txt"}" - 0x8007007b\n{verbose_tail}',
            stderr="",
        )

    monkeypatch.setattr(build_msix, "find_makeappx", lambda explicit=None: fake_tool)
    monkeypatch.setattr(build_msix.subprocess, "run", fail_run)
    with pytest.raises(RuntimeError) as excinfo:
        build_msix.build_package(
            app_dir=app_dir,
            out_dir=out_dir,
            identity_name="KevinGrizzard.GUISkinDose",
            identity_publisher="CN=example",
            publisher_display_name="Kevin Grizzard",
            version="1.2.0",
        )
    detail = str(excinfo.value)
    assert "bad.txt" in detail
    assert "0x8007007b" in detail


def test_msix_workflow_installs_signed_copy_and_runs_installed_checks() -> None:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    job = workflow["jobs"]["windows-light-msix"]
    names = [step.get("name") for step in job["steps"]]
    required_steps = (
        "Build unsigned MSIX",
        "Sign test copy and install MSIX",
        "Installed MSIX self-check",
        "Installed MSIX headless GUI check",
        "Installed MSIX package-activation smoke",
        "Installed MSIX AppData redirection probe",
        "Installed MSIX frozen GUI E2E",
        "Uninstall test MSIX and verify cleanup",
        "Windows App Certification Kit (triaged gate)",
        "Cleanup MSIX and trust settings after WACK",
        "Upload installed-MSIX test reports",
    )
    for name in required_steps:
        assert name in names
    text = json.dumps(job, sort_keys=True)
    assert "--extra dev --extra gui-native --group portable" in text
    assert "Add-AppxPackage" in text
    assert "Remove-AppxPackage" in text
    assert "Invoke-CommandInDesktopPackage" in text
    assert "scripts/portable_gui_e2e.py" in text
    assert "PLAYWRIGHT_BROWSERS_PATH" in text
    assert "GUISKINDOSE_E2E_TOKEN" not in text
    assert "continue-on-error" not in text
    assert "MSIX_INSTALLED_EXE" not in text
    assert "MSIX_CERT_THUMBPRINT" in text
    assert "Remove-ItemProperty" in text
    assert "wack-summary.txt" in text
    uninstall = next(step for step in job["steps"] if step.get("name") == "Uninstall test MSIX and verify cleanup")
    assert uninstall["if"] == "always()"
    upload = next(step for step in job["steps"] if step.get("name") == "Upload installed-MSIX test reports")
    assert upload["if"] == "always()"


def test_msix_icon_specs_and_committed_assets(msix_icons: Any) -> None:
    art = msix_icons.build_art(msix_icons._load_store_generator())
    assert set(art) == set(ASSET_SIZES)
    for name, (width, height) in ASSET_SIZES.items():
        svg = art[name]
        assert f'width="{width}" height="{height}"' in svg
        assert f'viewBox="0 0 {width} {height}"' in svg
        with Image.open(ASSETS_DIR / name) as image:
            assert image.format == "PNG"
            assert image.size == (width, height)
            assert image.mode == "RGB"
