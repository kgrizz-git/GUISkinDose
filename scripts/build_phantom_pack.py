#!/usr/bin/env python3
"""Build, verify, or inspect the maintainer phantom pack zip (writes under tmp/ only)."""

from __future__ import annotations

import argparse
import hashlib
import sys
import tomllib
import zipfile
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PHANTOM_DATA = REPO_ROOT / "src" / "guiskindose" / "phantom_data"
# Run from a fresh clone without installing: import guiskindose from the checkout.
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.path_guard import confined_path  # noqa: E402

# The zip is byte-reproducible so a re-dispatch can compare a rebuilt asset with
# the one already on the release. Every entry gets the ZIP epoch, a fixed unix
# mode, and an explicit deflate level instead of the build machine's clock,
# file mtimes, umask, and archive default.
_ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)
_ZIP_FILE_MODE = 0o644
_ZIP_COMPRESSLEVEL = 9


def _load_version() -> str:
    """Read the wheel version from ``pyproject.toml`` (no import of ``guiskindose``)."""
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = data.get("project", {}).get("version")
    if not isinstance(version, str) or not version:
        raise SystemExit("pyproject.toml is missing [project].version")
    return version


def _pack_stl_paths() -> list[Path]:
    """Return the shipped STLs that belong in the pack: everything outside the Light starter set, minus legacy _reduced_1000t previews."""
    from guiskindose.edition import light_phantom_stl_names

    light_names = set(light_phantom_stl_names())
    paths: list[Path] = []
    for stl in sorted(PHANTOM_DATA.glob("*.stl")):
        if stl.name in light_names:
            continue
        if stl.name.endswith("_reduced_1000t.stl"):
            continue
        paths.append(stl)
    return paths


def build_pack_manifest(paths: list[Path], *, app_version: str) -> dict:
    """Build the format-1 manifest for *paths*, with each file's byte count and SHA-256, sorted by stem."""
    files = []
    for path in paths:
        data = path.read_bytes()
        files.append(
            {
                "stem": path.stem,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    files.sort(key=lambda item: item["stem"])
    return {
        "format": 1,
        "pack_version": app_version,
        "app_versions": [app_version],
        "files": files,
    }


def write_pack_zip(manifest: dict, paths: list[Path], out_zip: Path) -> None:
    """Write the canonical manifest and the STLs, named by stem, into a deflated zip at *out_zip*.

    Entry metadata is fixed, so the same inputs and Python build produce the
    same bytes on any machine; only the entry contents and their order matter.
    """
    from guiskindose.phantom_pack import canonical_manifest_bytes

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w") as zf:
        _write_member(zf, "manifest.json", canonical_manifest_bytes(manifest))
        for path in paths:
            _write_member(zf, f"{path.stem}.stl", path.read_bytes())


def _write_member(zf: zipfile.ZipFile, arcname: str, body: bytes) -> None:
    """Write one deflated member with fixed timestamps and permissions."""
    info = zipfile.ZipInfo(arcname, date_time=_ZIP_EPOCH)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = _ZIP_FILE_MODE << 16
    zf.writestr(info, body, compresslevel=_ZIP_COMPRESSLEVEL)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build or verify the phantom pack zip.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="Verify EXPECTED_PHANTOM_PACK_SHA256 matches a freshly built manifest.",
    )
    mode.add_argument(
        "--verify",
        type=Path,
        default=None,
        help="Verify an existing pack zip's manifest against the committed pin.",
    )
    mode.add_argument(
        "--manifest-sha256",
        type=Path,
        default=None,
        help="Print an existing pack zip's canonical manifest digest.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "tmp" / "phantom_pack.zip",
        help="Zip output path (default: tmp/phantom_pack.zip).",
    )
    return parser.parse_args(argv)


def verify_pack_zip(pack_path: Path, *, app_version: str) -> int:
    """Verify an existing zip with the installer's full validation, without writing to the library."""
    from guiskindose.phantom_pack import PhantomPackError, PhantomPackPinMismatchError
    from guiskindose.phantom_pack_install import validate_phantom_pack
    from guiskindose.phantom_pack_pin import EXPECTED_PHANTOM_PACK_SHA256

    if not EXPECTED_PHANTOM_PACK_SHA256:
        print("EXPECTED_PHANTOM_PACK_SHA256 is empty; verify refused.", file=sys.stderr)
        return 1
    try:
        with pack_path.open("rb") as source:
            validate_phantom_pack(
                source,
                expected_manifest_sha256=EXPECTED_PHANTOM_PACK_SHA256,
                app_version=app_version,
            )
    except PhantomPackPinMismatchError:
        print("Phantom pack manifest pin mismatch.", file=sys.stderr)
        return 1
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error, RuntimeError, PhantomPackError):
        print("Phantom pack zip could not be verified.", file=sys.stderr)
        return 1
    print("Phantom pack zip verifies against the committed manifest pin.")
    return 0


def read_pack_manifest_sha256(pack_path: Path) -> str | None:
    """Return the canonical manifest digest of an existing zip, or ``None`` when it cannot be read."""
    from guiskindose.phantom_pack import PhantomPackError
    from guiskindose.phantom_pack_install import read_pack_manifest_sha256 as read_digest

    try:
        with pack_path.open("rb") as source:
            return read_digest(source)
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error, RuntimeError, PhantomPackError):
        return None


def print_pack_manifest_sha256(pack_path: Path) -> int:
    """Print the manifest digest of *pack_path* without printing a path, or return 1."""
    digest = read_pack_manifest_sha256(pack_path)
    if digest is None:
        print("Phantom pack manifest could not be read.", file=sys.stderr)
        return 1
    print(digest)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Build the pack zip, or check/verify it against the committed manifest pin.

    Every path argument is confined to the checkout or the CI temp directory
    before it reaches a read or write, and a refusal exits with a fixed sentence.
    """
    args = _parse_args(argv)
    app_version = _load_version()
    if args.verify is not None:
        return verify_pack_zip(confined_path(args.verify), app_version=app_version)
    if args.manifest_sha256 is not None:
        return print_pack_manifest_sha256(confined_path(args.manifest_sha256))
    paths = _pack_stl_paths()
    from guiskindose.phantom_pack import canonical_manifest_bytes, validate_manifest_for_install

    manifest = build_pack_manifest(paths, app_version=app_version)
    validate_manifest_for_install(manifest, app_version=app_version)
    digest = hashlib.sha256(canonical_manifest_bytes(manifest)).hexdigest()
    if args.check:
        from guiskindose.phantom_pack_pin import EXPECTED_PHANTOM_PACK_SHA256

        if not EXPECTED_PHANTOM_PACK_SHA256:
            print("EXPECTED_PHANTOM_PACK_SHA256 is empty; pin check refused.", file=sys.stderr)
            return 1
        if digest != EXPECTED_PHANTOM_PACK_SHA256:
            print("Phantom pack manifest pin mismatch.", file=sys.stderr)
            return 1
        print("Phantom pack manifest pin OK.")
        return 0
    write_pack_zip(manifest, paths, confined_path(args.output))
    print(f"Wrote pack ({len(paths)} meshes); manifest sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
