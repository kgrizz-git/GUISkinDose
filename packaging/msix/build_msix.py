"""Build the Windows Light GUISkinDose MSIX package for the Microsoft Store spike.

The package is intentionally unsigned: Microsoft Store submissions accept unsigned
MSIX/AppX packages and Microsoft re-signs them after certification. The script
stages the frozen PyInstaller onedir with the manifest and logo assets under
``tmp/msix`` and invokes the Windows SDK ``makeappx.exe``.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PATH = ROOT / "packaging" / "msix" / "AppxManifest.xml.template"
DEFAULT_ASSETS_DIR = ROOT / "packaging" / "msix" / "assets"
PYPROJECT_PATH = ROOT / "pyproject.toml"
REQUIRED_ASSETS = (
    "StoreLogo.png",
    "Square44x44Logo.png",
    "Square71x71Logo.png",
    "Square150x150Logo.png",
    "Square310x310Logo.png",
    "Wide310x150Logo.png",
)
APP_EXE_NAME = "GUISkinDose.exe"
RESERVED_MSIX_PAYLOAD_NAMES = frozenset({"[content_types].xml"})
RESERVED_MSIX_RELS_DIR = "_rels"
DEAD_DOCX_TEMPLATE_DIR = "default-docx-template"


def _ignore_reserved_msix_payloads(directory: str, names: list[str]) -> list[str]:
    """Skip payloads that collide with OPC package metadata that MakeAppx manages.

    MakeAppx rejects a payload file named ``[Content_Types].xml`` and OPC relationship parts
    under ``_rels/`` anywhere in the package (0x8007007b). python-docx ships an unpacked build
    template under ``docx/templates/default-docx-template``; it is unused at runtime because
    ``Document()`` reads ``default.docx``.
    """
    current = Path(directory)
    dead_docx_template = current.name == "templates" and current.parent.name == "docx"
    ignored: list[str] = []
    for name in names:
        lower = name.lower()
        if (
            lower in RESERVED_MSIX_PAYLOAD_NAMES
            or lower == RESERVED_MSIX_RELS_DIR
            or (dead_docx_template and name == DEAD_DOCX_TEMPLATE_DIR)
        ):
            ignored.append(name)
    return ignored


def read_project_version(pyproject: Path = PYPROJECT_PATH) -> str:
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        version = data["project"]["version"]
    except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError) as exc:
        raise ValueError("Could not read project.version from pyproject.toml") from exc
    if not isinstance(version, str):
        raise ValueError("project.version must be a string")
    return version


def msix_version(version: str) -> str:
    """Map X.Y.Z to X.Y.Z.0; the fourth Store version field must be 0."""
    match = re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version)
    if match is None:
        raise ValueError("Package version must be a numeric X.Y.Z version")
    parts = [int(part) for part in match.groups()]
    if parts[0] == 0 or any(part > 65535 for part in parts):
        raise ValueError("Package version parts must be 1..65535")
    return f"{parts[0]}.{parts[1]}.{parts[2]}.0"


def render_manifest(
    *,
    identity_name: str,
    identity_publisher: str,
    publisher_display_name: str,
    version: str,
    template_path: Path = TEMPLATE_PATH,
) -> str:
    fields = {
        "IDENTITY_NAME": identity_name.strip(),
        "IDENTITY_PUBLISHER": identity_publisher.strip(),
        "PUBLISHER_DISPLAY_NAME": publisher_display_name.strip(),
        "VERSION": msix_version(version.strip()),
    }
    for key, value in fields.items():
        if not value or "{{" in value or "}}" in value:
            raise ValueError(f"Missing or invalid manifest field: {key}")
    manifest = template_path.read_text(encoding="utf-8")
    for key, value in fields.items():
        manifest = manifest.replace("{{" + key + "}}", escape(value, {'"': "&quot;"}))
    if "{{" in manifest or "}}" in manifest:
        raise ValueError("Unresolved manifest placeholder remains")
    return manifest


def find_makeappx(explicit: str | None = None) -> Path:
    if explicit:
        candidate = Path(explicit)
        if candidate.is_file():
            return candidate
        raise FileNotFoundError("Requested makeappx.exe was not found")
    env_value = os.environ.get("MAKEAPPX")
    if env_value:
        candidate = Path(env_value)
        if candidate.is_file():
            return candidate
    located = shutil.which("makeappx")
    if located:
        return Path(located)
    kits = Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Windows Kits" / "10" / "bin"
    if kits.is_dir():
        candidates = sorted(kits.glob("*/x64/makeappx.exe"), reverse=True)
        if candidates:
            return candidates[0]
    raise FileNotFoundError("makeappx.exe was not found; pass --makeappx or set MAKEAPPX")


def stage_package(
    *,
    app_dir: Path,
    out_dir: Path,
    manifest: str,
    assets_dir: Path = DEFAULT_ASSETS_DIR,
) -> Path:
    app_dir = app_dir.resolve()
    if not app_dir.is_dir() or not (app_dir / APP_EXE_NAME).is_file():
        raise ValueError(f"App directory must contain {APP_EXE_NAME}")
    missing = [name for name in REQUIRED_ASSETS if not (assets_dir / name).is_file()]
    if missing:
        raise ValueError("Missing MSIX logo assets: " + ", ".join(missing))
    stage = out_dir / "stage"
    if stage.exists():
        shutil.rmtree(stage)
    package_app = stage / "GUISkinDose"
    package_assets = stage / "Assets"
    package_assets.mkdir(parents=True)
    shutil.copytree(app_dir, package_app, ignore=_ignore_reserved_msix_payloads)
    for name in REQUIRED_ASSETS:
        shutil.copy2(assets_dir / name, package_assets / name)
    (stage / "AppxManifest.xml").write_text(manifest, encoding="utf-8")
    return stage


def _makeappx_failure_detail(
    completed: subprocess.CompletedProcess[str],
    masks: tuple[tuple[Path, str], ...],
) -> str:
    combined = "\n".join(part for part in (completed.stdout, completed.stderr) if part)
    lines = [line.strip() for line in combined.splitlines() if line.strip()]
    sanitized: list[str] = []
    for line in lines:
        for path, label in masks:
            raw = str(path)
            slashed = raw.replace("\\", "/")
            variants = {raw, slashed, f"\\\\?\\{raw}", f"\\\\?\\{slashed}"}
            for variant in variants:
                line = line.replace(variant, label)
        sanitized.append(line)
    error_markers = ("error:", "error ", "failed", "0x")
    error_lines = [line for line in sanitized if any(marker in line.lower() for marker in error_markers)][-4:]
    selected: list[str] = []
    for line in [*error_lines, *sanitized[-12:]]:
        if line not in selected:
            selected.append(line)
    return "\n".join(selected[-16:]) or "makeappx failed"


def build_package(
    *,
    app_dir: Path,
    out_dir: Path,
    identity_name: str,
    identity_publisher: str,
    publisher_display_name: str,
    version: str,
    assets_dir: Path = DEFAULT_ASSETS_DIR,
    makeappx: Path | None = None,
    stage_only: bool = False,
) -> tuple[Path, Path | None]:
    manifest = render_manifest(
        identity_name=identity_name,
        identity_publisher=identity_publisher,
        publisher_display_name=publisher_display_name,
        version=version,
    )
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    stage = stage_package(app_dir=app_dir, out_dir=out_dir, manifest=manifest, assets_dir=assets_dir)
    if stage_only:
        return stage, None
    tool = find_makeappx(str(makeappx) if makeappx else None)
    output = out_dir / f"GUISkinDose-{version}-x64.msix"
    command = [str(tool), "pack", "/v", "/o", "/d", str(stage), "/p", str(output)]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        detail = _makeappx_failure_detail(completed, ((stage, "<stage>"), (out_dir, "<out>"), (ROOT, "<repo>")))
        raise RuntimeError(f"makeappx pack failed (exit {completed.returncode}): {detail}")
    if not output.is_file():
        raise RuntimeError("makeappx pack did not produce the expected .msix file")
    return stage, output


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return path.name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-dir", type=Path, required=True, help="Frozen PyInstaller GUI onedir")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "tmp" / "msix")
    parser.add_argument("--assets-dir", type=Path, default=DEFAULT_ASSETS_DIR)
    parser.add_argument("--version", default=None, help="X.Y.Z version (default: pyproject.toml)")
    parser.add_argument("--identity-name", default=os.environ.get("MSIX_IDENTITY_NAME", ""))
    parser.add_argument("--identity-publisher", default=os.environ.get("MSIX_IDENTITY_PUBLISHER", ""))
    parser.add_argument("--publisher-display-name", default=os.environ.get("MSIX_PUBLISHER_DISPLAY_NAME", ""))
    parser.add_argument("--makeappx", default=None, help="Path to makeappx.exe")
    parser.add_argument("--stage-only", action="store_true", help="Stage files and manifest without packing")
    args = parser.parse_args(argv)
    try:
        version = args.version or read_project_version()
        stage, output = build_package(
            app_dir=args.app_dir,
            out_dir=args.out_dir,
            identity_name=args.identity_name,
            identity_publisher=args.identity_publisher,
            publisher_display_name=args.publisher_display_name,
            version=version,
            assets_dir=args.assets_dir,
            makeappx=Path(args.makeappx) if args.makeappx else None,
            stage_only=args.stage_only,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Stage: {_display(stage)}")
    if output is not None:
        print(f"MSIX: {_display(output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
