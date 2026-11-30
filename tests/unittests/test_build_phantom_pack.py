"""Maintainer phantom pack builder and pin check."""

from __future__ import annotations

import io
import os
import stat
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path
from typing import IO, cast

import pytest

from guiskindose.phantom_pack import MAX_MANIFEST_BYTES, manifest_sha256
from guiskindose.phantom_pack_install import MAX_COMPRESSED_PACK_BYTES
from guiskindose.phantom_pack_pin import EXPECTED_PHANTOM_PACK_SHA256
from scripts.build_phantom_pack import _load_version, _pack_stl_paths, build_pack_manifest


def test_committed_pin_matches_builder_manifest_digest() -> None:
    paths = _pack_stl_paths()
    manifest = build_pack_manifest(paths, app_version=_load_version())
    digest = manifest_sha256(manifest)
    assert EXPECTED_PHANTOM_PACK_SHA256
    assert digest == EXPECTED_PHANTOM_PACK_SHA256


def test_build_script_check_mode_passes() -> None:
    root = Path(__file__).resolve().parents[2]
    completed = subprocess.run(
        [sys.executable, str(root / "scripts/build_phantom_pack.py"), "--check"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_is_allowed_pack_stem_rejects_unsafe_names() -> None:
    from guiskindose.phantom_pack import is_allowed_pack_stem

    assert not is_allowed_pack_stem("senior male")
    assert not is_allowed_pack_stem("manifest.json")


def test_verify_mode_accepts_the_committed_pin(tmp_path: Path, monkeypatch) -> None:
    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    assert verify_pack_zip(pack, app_version="1.1.1") == 0


def test_verify_mode_rejects_a_different_pin(tmp_path: Path, monkeypatch, capsys) -> None:
    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", "0" * 64)
    assert verify_pack_zip(pack, app_version="1.1.1") == 1
    assert "pin mismatch" in capsys.readouterr().err


def _pinned_pack(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    manifest_files: dict[str, bytes],
    pack_files: dict[str, bytes],
) -> tuple[Path, int]:
    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes

    manifest = manifest_for_files(manifest_files, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, pack_files))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    return pack, verify_pack_zip(pack, app_version="1.1.1")


def test_verify_mode_rejects_a_member_size_mismatch(tmp_path: Path, monkeypatch, capsys) -> None:
    from tests.unittests.phantom_pack_test_helpers import tiny_stl_body

    body = tiny_stl_body()
    _pack, status = _pinned_pack(
        tmp_path, monkeypatch, manifest_files={"senior_male": body + b"x"}, pack_files={"senior_male": body}
    )
    assert status == 1
    assert "could not be verified" in capsys.readouterr().err


def test_verify_mode_rejects_a_member_hash_mismatch(tmp_path: Path, monkeypatch, capsys) -> None:
    from tests.unittests.phantom_pack_test_helpers import tiny_stl_body

    body = tiny_stl_body()
    manifest_files = {"senior_male": b"solid u\nendsolid u\n"}
    _pack, status = _pinned_pack(
        tmp_path, monkeypatch, manifest_files=manifest_files, pack_files={"senior_male": body}
    )
    assert status == 1
    assert "could not be verified" in capsys.readouterr().err


def test_verify_mode_rejects_missing_and_extra_members(tmp_path: Path, monkeypatch, capsys) -> None:
    from tests.unittests.phantom_pack_test_helpers import tiny_stl_body

    body = tiny_stl_body()
    _pack, status = _pinned_pack(tmp_path, monkeypatch, manifest_files={"senior_male": body}, pack_files={})
    assert status == 1
    assert "could not be verified" in capsys.readouterr().err

    _pack, status = _pinned_pack(
        tmp_path,
        monkeypatch,
        manifest_files={"senior_male": body},
        pack_files={"senior_male": body, "adult_male": body},
    )
    assert status == 1
    assert "could not be verified" in capsys.readouterr().err


def test_verify_checks_the_pin_before_members(tmp_path: Path, monkeypatch, capsys) -> None:

    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    # The member does not match the manifest either, but a wrong pin must stop
    # the run before anything is decompressed.
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body + b"#" * 64}))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", "0" * 64)
    opened: list[str] = []
    original_open = zipfile.ZipFile.open

    def _tracking_open(self, name, *args, **kwargs):
        opened.append(name.filename if isinstance(name, zipfile.ZipInfo) else str(name))
        return original_open(self, name, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "open", _tracking_open)
    assert verify_pack_zip(pack, app_version="1.1.1") == 1
    err = capsys.readouterr().err
    assert "pin mismatch" in err
    assert "members" not in err
    assert "manifest.json" in opened
    assert "senior_male.stl" not in opened


def test_verify_mode_rejects_unsupported_compression(tmp_path: Path, monkeypatch, capsys) -> None:

    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}, compression=zipfile.ZIP_BZIP2))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    assert verify_pack_zip(pack, app_version="1.1.1") == 1
    assert "could not be verified" in capsys.readouterr().err


def test_verify_mode_rejects_a_symlink_member(tmp_path: Path, monkeypatch, capsys) -> None:

    from guiskindose.phantom_pack import canonical_manifest_bytes
    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("manifest.json", canonical_manifest_bytes(manifest))
        info = zipfile.ZipInfo("senior_male.stl", date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = (stat.S_IFLNK | 0o644) << 16
        zf.writestr(info, body)
    pack = tmp_path / "pack.zip"
    pack.write_bytes(buffer.getvalue())
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    assert verify_pack_zip(pack, app_version="1.1.1") == 1
    assert "could not be verified" in capsys.readouterr().err


def test_verify_mode_maps_decompression_errors(tmp_path: Path, monkeypatch, capsys) -> None:

    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    original_open = zipfile.ZipFile.open

    def _open(self, name, *args, **kwargs):
        target = name.filename if isinstance(name, zipfile.ZipInfo) else name
        if isinstance(target, str) and target.endswith(".stl"):
            raise zlib.error("corrupt deflate stream")
        return original_open(self, name, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "open", _open)
    assert verify_pack_zip(pack, app_version="1.1.1") == 1
    assert "could not be verified" in capsys.readouterr().err


def _zip_with_raw_manifest(raw: bytes, *, compression: int = zipfile.ZIP_DEFLATED) -> bytes:
    """Build a zip whose only member is a manifest.json with arbitrary bytes and metadata."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        info = zipfile.ZipInfo("manifest.json", date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = compression
        info.external_attr = 0o644 << 16
        zf.writestr(info, raw)
    return buffer.getvalue()


class _OversizedStream:
    """A seekable stream that reports more bytes than the pack cap and yields nothing."""

    def __init__(self) -> None:
        self._position = 0

    def seek(self, offset: int, whence: int = os.SEEK_SET) -> int:
        self._position = MAX_COMPRESSED_PACK_BYTES + 1 if whence == os.SEEK_END else 0
        return self._position

    def tell(self) -> int:
        return self._position

    def read(self, size: int = -1) -> bytes:
        del size
        return b""


def test_validate_returns_a_plan_without_a_library() -> None:

    from guiskindose.phantom_pack_install import validate_phantom_pack
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    plan = validate_phantom_pack(
        io.BytesIO(pack_zip_bytes(manifest, {"senior_male": body})),
        expected_manifest_sha256=manifest_sha256(manifest),
        app_version="1.1.1",
    )
    assert [stem for stem, _ in plan.to_install] == ["senior_male"]
    assert plan.skipped_shipped == 0


def test_validate_caps_the_manifest_member_read() -> None:

    from guiskindose.phantom_pack import PhantomPackError
    from guiskindose.phantom_pack_install import validate_phantom_pack

    raw = _zip_with_raw_manifest(
        b"{" * (MAX_MANIFEST_BYTES + 1),
        compression=zipfile.ZIP_STORED,
    )
    # Stored, so the ratio cap cannot fire first and the size cap is the reason;
    # the manifest parser, which would say the manifest is unsupported, is never
    # reached.
    source = io.BytesIO(raw)
    with pytest.raises(PhantomPackError, match="archive is not valid"):
        validate_phantom_pack(source, expected_manifest_sha256="0" * 64, app_version="1.1.1")


def test_validate_rejects_a_manifest_member_with_bad_metadata() -> None:

    from guiskindose.phantom_pack import PhantomPackError
    from guiskindose.phantom_pack_install import validate_phantom_pack

    raw = _zip_with_raw_manifest(b'{"format":1}', compression=zipfile.ZIP_BZIP2)
    source = io.BytesIO(raw)
    with pytest.raises(PhantomPackError, match="archive is not valid"):
        validate_phantom_pack(source, expected_manifest_sha256="0" * 64, app_version="1.1.1")


def _with_eocd_entry_count(raw: bytes, count: int) -> bytes:
    """Return an otherwise valid archive whose EOCD entry counts claim *count* members."""
    index = raw.rfind(b"PK\x05\x06")
    assert index >= 0
    patched = bytearray(raw)
    patched[index + 8 : index + 10] = count.to_bytes(2, "little")
    patched[index + 10 : index + 12] = count.to_bytes(2, "little")
    return bytes(patched)


def test_preflight_failures_never_open_the_archive(monkeypatch: pytest.MonkeyPatch) -> None:

    from guiskindose import phantom_pack_install as install_mod
    from guiskindose.phantom_pack import PhantomPackError
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    opened: list[object] = []

    def _spy(source: object) -> None:
        opened.append(source)
        raise AssertionError("the archive must not be opened")

    monkeypatch.setattr(install_mod, "_open_pack_zip", _spy)
    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    valid = pack_zip_bytes(manifest, {"senior_male": body})
    too_many_entries = _with_eocd_entry_count(valid, 129)
    pin = manifest_sha256(manifest)
    streams = (cast(IO[bytes], _OversizedStream()), io.BytesIO(too_many_entries))
    for stream in streams:
        with pytest.raises(PhantomPackError, match="archive is not valid"):
            install_mod.validate_phantom_pack(stream, expected_manifest_sha256=pin, app_version="1.1.1")
    assert opened == []


def test_validate_applies_the_installer_archive_stream_checks() -> None:

    from guiskindose.phantom_pack import PhantomPackError
    from guiskindose.phantom_pack_install import validate_phantom_pack
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pin = manifest_sha256(manifest)
    valid = pack_zip_bytes(manifest, {"senior_male": body})
    stream = io.BytesIO(valid + b"trailing")
    with pytest.raises(PhantomPackError, match="archive is not valid"):
        validate_phantom_pack(stream, expected_manifest_sha256=pin, app_version="1.1.1")


def test_verify_mode_rejects_trailing_data(tmp_path: Path, monkeypatch, capsys) -> None:
    from scripts.build_phantom_pack import verify_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}) + b"trailing")
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    assert verify_pack_zip(pack, app_version="1.1.1") == 1
    assert "could not be verified" in capsys.readouterr().err


def test_manifest_sha256_mode_reads_the_pack(tmp_path: Path, capsys) -> None:
    from scripts.build_phantom_pack import print_pack_manifest_sha256, read_pack_manifest_sha256
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version="1.1.1")
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}))
    digest = manifest_sha256(manifest)
    assert read_pack_manifest_sha256(pack) == digest
    assert print_pack_manifest_sha256(pack) == 0
    assert capsys.readouterr().out.strip() == digest
    assert read_pack_manifest_sha256(tmp_path / "missing.zip") is None


def test_manifest_sha256_mode_applies_the_archive_preflight(tmp_path: Path) -> None:
    from scripts.build_phantom_pack import read_pack_manifest_sha256

    pack = tmp_path / "pack.zip"
    # An oversized manifest is refused by the capped reader, and trailing data by
    # the archive preflight, instead of an unbounded zf.read().
    pack.write_bytes(
        _zip_with_raw_manifest(b"{" * (MAX_MANIFEST_BYTES + 1), compression=zipfile.ZIP_STORED)
    )
    valid = tmp_path / "valid.zip"
    # Build the control archive before the spy is installed: writestr() itself
    # calls open(..., "w") and would record an extra manifest.json.
    valid.write_bytes(_zip_with_raw_manifest(b'{"format":1}'))
    opened: list[str] = []
    original_open = zipfile.ZipFile.open

    def _spy_open(self, name, *args, **kwargs):
        opened.append(name.filename if isinstance(name, zipfile.ZipInfo) else name)
        return original_open(self, name, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patcher:
        patcher.setattr(zipfile.ZipFile, "open", _spy_open)
        assert read_pack_manifest_sha256(pack) is None
        # The header size is refused before the member body is ever opened.
        assert opened == []
        read_pack_manifest_sha256(valid)
        # The reader must open the manifest member exactly once for the digest.
        assert opened == ["manifest.json"]
    pack.write_bytes(_zip_with_raw_manifest(b'{"format":1}') + b"trailing")
    assert read_pack_manifest_sha256(pack) is None


def test_written_pack_is_byte_reproducible(tmp_path: Path) -> None:

    from scripts.build_phantom_pack import write_pack_zip
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, tiny_stl_body

    body = tiny_stl_body()
    sources = []
    for name, mtime in (("first", 1_000_000), ("second", 1_700_000_000)):
        directory = tmp_path / name
        directory.mkdir()
        stl = directory / "senior_male.stl"
        stl.write_bytes(body)
        stl.chmod(0o600 if name == "first" else 0o664)
        os.utime(stl, (mtime, mtime))
        sources.append(stl)
    manifest = manifest_for_files({"senior_male": body})
    outputs = [tmp_path / "first.zip", tmp_path / "second.zip"]
    for source, output in zip(sources, outputs, strict=True):
        write_pack_zip(manifest, [source], output)
    assert outputs[0].read_bytes() == outputs[1].read_bytes()
    with zipfile.ZipFile(outputs[0]) as zf:
        infos = zf.infolist()
    assert infos
    assert {info.date_time for info in infos} == {(1980, 1, 1, 0, 0, 0)}
    assert {info.external_attr for info in infos} == {0o644 << 16}
    assert [info.filename for info in infos] == ["manifest.json", "senior_male.stl"]


def test_main_refuses_a_verify_path_outside_the_allowed_roots(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.build_phantom_pack import main
    from scripts.path_guard import REFUSED_PATH_MESSAGE

    allowed = tmp_path / "allowed"
    allowed.mkdir()
    pack = tmp_path / "pack.zip"
    pack.write_bytes(b"not a pack")
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (allowed.resolve(),))
    with pytest.raises(SystemExit) as exc:
        main(["--verify", str(pack)])
    assert exc.value.code == REFUSED_PATH_MESSAGE
    assert capsys.readouterr().out == ""


def test_main_refuses_a_manifest_sha256_path_outside_the_allowed_roots(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts.build_phantom_pack import main
    from scripts.path_guard import REFUSED_PATH_MESSAGE

    allowed = tmp_path / "allowed"
    allowed.mkdir()
    pack = tmp_path / "pack.zip"
    pack.write_bytes(b"not a pack")
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (allowed.resolve(),))
    with pytest.raises(SystemExit) as exc:
        main(["--manifest-sha256", str(pack)])
    assert exc.value.code == REFUSED_PATH_MESSAGE


def test_main_refuses_an_output_path_outside_the_allowed_roots(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts.build_phantom_pack import main
    from scripts.path_guard import REFUSED_PATH_MESSAGE

    allowed = tmp_path / "allowed"
    allowed.mkdir()
    output = tmp_path / "pack.zip"
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (allowed.resolve(),))
    with pytest.raises(SystemExit) as exc:
        main(["--output", str(output)])
    assert exc.value.code == REFUSED_PATH_MESSAGE
    assert not output.exists()


def test_main_verifies_a_pack_inside_an_allowed_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.build_phantom_pack import _load_version, main
    from tests.unittests.phantom_pack_test_helpers import manifest_for_files, pack_zip_bytes, tiny_stl_body

    body = tiny_stl_body()
    manifest = manifest_for_files({"senior_male": body}, app_version=_load_version())
    pack = tmp_path / "pack.zip"
    pack.write_bytes(pack_zip_bytes(manifest, {"senior_male": body}))
    monkeypatch.setattr("guiskindose.phantom_pack_pin.EXPECTED_PHANTOM_PACK_SHA256", manifest_sha256(manifest))
    monkeypatch.setattr("scripts.path_guard.allowed_path_roots", lambda: (tmp_path.resolve(),))
    assert main(["--verify", str(pack)]) == 0
    assert "verifies against the committed manifest pin" in capsys.readouterr().out
