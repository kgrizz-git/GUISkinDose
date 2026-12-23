"""End-to-end CLI runs through ``python -m guiskindose`` with bundled example inputs."""

from __future__ import annotations

import json
import math
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

from guiskindose import (
    get_path_to_example_kerma_meter_file,
    get_path_to_example_rdsr_files,
    get_path_to_example_tabular_files,
    load_settings_example_json,
)

_RDSR = get_path_to_example_rdsr_files() / "siemens_axiom_artis.dcm"
_OLDER_BIPLANE = get_path_to_example_tabular_files() / "radimetrics_example_older_export_biplane.csv"
_NEWER_SINGLE = get_path_to_example_tabular_files() / "radimetrics_example_newer_export_single_tube.csv"
_CAL = get_path_to_example_kerma_meter_file()
_LEAK_WORDS = ("calibration_factors_example", "radimetrics_example", "siemens_axiom", "DEMO-ROOM", "/Users/")


def _write_settings(path: Path, **top: Any) -> Path:
    base = load_settings_example_json()
    base["mode"] = "calculate_dose"
    base["phantom"]["model"] = "cylinder"
    base["plot"]["plot_dosemap"] = False
    base["plot"]["notebook_mode"] = False
    km = top.pop("km", None)
    base.update(top)
    if km:
        base["kerma_meter_correction"].update(km)
    path.write_text(json.dumps(base), encoding="utf-8")
    return path


def _run_cli(*args: str, cwd: Path | None = None, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "guiskindose", *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
        timeout=timeout,
    )


def _run(*args: str, cwd: Path | None = None) -> tuple[dict[str, Any], str]:
    proc = _run_cli(*args, cwd=cwd)
    assert proc.returncode == 0, proc.stderr[-300:]
    return json.loads(proc.stdout.strip().splitlines()[-1]), proc.stderr


def _tubes(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["tube"]: row for row in result["tube_summary"]}


def test_settings_file_and_output_format_flags_are_honoured(tmp_path: Path) -> None:
    """--settings is read (the default k_tab mode gives the measured-table PSD) and --output-format prints JSON."""
    settings = _write_settings(tmp_path / "s.json")
    result, _ = _run("-f", str(_RDSR), "-s", str(settings), "--output-format", "json")
    assert result["psd"] == pytest.approx(1.1773, abs=1e-3)
    assert set(result["events"]["k_tab_statuses"]) == {"exact"}


def test_k_tab_modes_through_the_settings_file(tmp_path: Path) -> None:
    estimate, _ = _run(
        "-f",
        str(_RDSR),
        "-s",
        str(_write_settings(tmp_path / "e.json", k_tab_mode="estimate")),
        "--output-format",
        "json",
    )
    assert estimate["psd"] == pytest.approx(1.3020, abs=1e-3)
    assert set(estimate["events"]["k_tab_statuses"]) == {"estimated"}


def test_legacy_estimate_k_tab_key_maps_with_a_deprecation_warning(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "legacy.json")
    data = json.loads(settings.read_text(encoding="utf-8"))
    data.pop("k_tab_mode")
    data["estimate_k_tab"] = True
    settings.write_text(json.dumps(data), encoding="utf-8")
    result, stderr = _run("-f", str(_RDSR), "-s", str(settings), "--output-format", "json")
    assert result["psd"] == pytest.approx(1.3020, abs=1e-3)
    assert "estimate_k_tab is deprecated" in stderr


def test_example_calibration_file_and_calibration_date_select_the_period(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "cal.json", km={"enable": True, "file": str(_CAL)})
    common = [
        "-f",
        str(_OLDER_BIPLANE),
        "-s",
        str(settings),
        "--input-schema",
        "radimetrics",
        "--kerma-meter-explicit-label",
        "DEMO-ROOM-2",
    ]
    old, _ = _run(*common, "--kerma-meter-calibration-date", "1901-06-01")
    new, stderr = _run(*common, "--kerma-meter-calibration-date", "1902-06-01")
    assert _tubes(old)["A"]["applied_cf"] == pytest.approx(0.98)
    assert _tubes(new)["A"]["applied_cf"] == pytest.approx(1.03)
    assert _tubes(new)["B"]["cf_source"] == "file"
    assert not any(word in stderr for word in _LEAK_WORDS)


def test_missing_factors_log_a_count_only_warning_without_labels(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "on.json", km={"enable": True})
    result, stderr = _run("-f", str(_RDSR), "-s", str(settings), "--output-format", "json")
    assert _tubes(result)["single"]["cf_source"] == "default"
    assert "1 detected (equipment, tube) pair(s) have no factor" in stderr
    assert not any(word in stderr for word in _LEAK_WORDS)


def test_radimetrics_examples_report_per_tube_summaries(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "rad.json", km={"enable": True})
    older, _ = _run("-f", str(_OLDER_BIPLANE), "-s", str(settings), "--input-schema", "radimetrics")
    newer, _ = _run("-f", str(_NEWER_SINGLE), "-s", str(settings), "--input-schema", "radimetrics")
    assert set(_tubes(older)) == {"A", "B"}
    assert [_tubes(older)[t]["events"] for t in ("A", "B")] == [4, 4]
    assert set(_tubes(newer)) == {"single"}
    assert _tubes(newer)["single"]["events"] == 5


def test_multi_exam_csv_prints_structured_json_without_file_names(tmp_path: Path) -> None:
    import shutil

    source = Path(__file__).resolve().parents[1] / "fixtures" / "tabular_inputs" / "normalized_events_multistudy.csv"
    csv_path = tmp_path / "patient_name_secret.csv"
    shutil.copy(source, csv_path)
    settings = _write_settings(tmp_path / "multi.json")
    proc = subprocess.run(
        [sys.executable, "-m", "guiskindose", "-f", str(csv_path), "-s", str(settings), "--input-schema", "normalized"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr[-300:]
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    assert len(result["exams"]) >= 2
    assert "aggregate_psd" in result
    assert "patient_name_secret" not in proc.stdout + proc.stderr
    assert str(tmp_path) not in proc.stdout + proc.stderr
    assert "source_file" not in proc.stdout


def test_multi_file_run_honours_the_aggregate_flag(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "agg.json")
    proc = subprocess.run(
        [sys.executable, "-m", "guiskindose", "-f", str(_RDSR), str(_RDSR), "-s", str(settings), "--aggregate"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr[-300:]
    assert float(proc.stdout.strip().splitlines()[-1]) > 0


def _noncid_dosetrack_csv(tmp_path: Path) -> Path:
    import csv

    source = Path(__file__).resolve().parents[1] / "fixtures" / "tabular_inputs" / "dosetrack_events.csv"
    rows = list(csv.reader(source.read_text(encoding="utf-8").splitlines()))
    column = rows[0].index("Plane Code")
    for index, row in enumerate(rows[1:], 1):
        row[column] = "1" if index % 2 else "2"
    path = tmp_path / "dosetrack_noncid.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle, lineterminator="\n").writerows(rows)
    return path


def test_dosetrack_ambiguous_plane_codes_need_a_map_and_the_map_reaches_the_preview(tmp_path: Path) -> None:
    csv_path = _noncid_dosetrack_csv(tmp_path)
    args = [
        sys.executable,
        "-m",
        "guiskindose",
        "-f",
        str(csv_path),
        "--input-schema",
        "dosetrack",
        "--input-preview-only",
    ]
    without = subprocess.run(args, capture_output=True, text=True, check=False)
    assert without.returncode != 0
    assert "Operation failed" in without.stderr
    assert str(tmp_path) not in without.stderr
    with_map = subprocess.run(
        [*args, "--plane-code-map", "1:Plane A,2:Plane B"], capture_output=True, text=True, check=False
    )
    assert with_map.returncode == 0, with_map.stderr[-300:]
    assert "Events loaded: 5" in with_map.stdout


def test_swap_lat_lon_flag_changes_psd_on_radimetrics(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "swap.json")
    common = [
        "-f",
        str(_NEWER_SINGLE),
        "-s",
        str(settings),
        "--input-schema",
        "radimetrics",
        "--output-format",
        "json",
    ]
    baseline, _ = _run(*common)
    swapped, stderr = _run(*common, "--swap-lat-lon")
    assert swapped["psd"] != baseline["psd"]
    assert swapped["psd"] > 0
    assert not any(word in stderr for word in _LEAK_WORDS)


def test_dosetrack_plane_code_map_gives_tubes_in_a_full_run(tmp_path: Path) -> None:
    settings = _write_settings(tmp_path / "dt.json")
    result, _ = _run(
        "-f", str(_noncid_dosetrack_csv(tmp_path)), "--input-schema", "dosetrack", "-s", str(settings),
        "--plane-code-map", "1:Plane A,2:Plane B", "--output-format", "json",
    )  # fmt: skip
    assert {row["tube"]: row["events"] for row in result["tube_summary"]} == {"A": 3, "B": 2}


# ── export formats and every bundled RDSR through the CLI ────────────────

_REPO = Path(__file__).resolve().parents[2]
_EXPORT_SUFFIXES = {"pdf": ".pdf", "docx": ".docx", "xlsx": ".xlsx", "html": ".html"}


def _export_parses(path: Path, export_format: str) -> bool:
    """Structural magic/reader check; image content is deliberately not asserted."""
    if export_format == "pdf":
        return path.read_bytes().startswith(b"%PDF-")
    if export_format in {"docx", "xlsx"}:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
        return "word/document.xml" in names if export_format == "docx" else "xl/workbook.xml" in names
    head = path.read_bytes()[:1000].lower()
    return b"<!doctype html" in head or b"<html" in head


def _assert_no_local_paths(path: Path, *roots: Path) -> None:
    """No root path may appear in the export; never print the marker itself."""
    markers = [(root, str(root).encode()) for root in roots if str(root)]
    found: set[Path] = set()
    suffix = path.suffix.lower()
    if suffix in {".docx", ".xlsx"}:
        with zipfile.ZipFile(path) as archive:
            for member in archive.namelist():
                payload = member.encode() + archive.read(member)
                found.update(root for root, marker in markers if marker in payload)
    else:
        raw = path.read_bytes()
        found.update(root for root, marker in markers if marker in raw)
        if suffix == ".pdf":
            import pypdf

            reader = pypdf.PdfReader(path)
            decoded_parts = [page.extract_text() or "" for page in reader.pages]
            decoded_parts.append(str(reader.metadata or {}))
            decoded = "\n".join(decoded_parts).encode("utf-8")
            found.update(root for root, marker in markers if marker in decoded)
    assert not found, f"export contains {len(found)} local path marker(s)"


def test_pdf_local_path_check_reads_compressed_text(tmp_path: Path) -> None:
    from reportlab.pdfgen import canvas

    root = tmp_path / "review-root"
    root.mkdir()
    report = tmp_path / "compressed.pdf"
    pdf = canvas.Canvas(str(report), pageCompression=1)
    pdf.drawString(72, 720, f"source: {root}")
    pdf.save()

    assert str(root).encode() not in report.read_bytes()
    with pytest.raises(AssertionError, match="local path marker"):
        _assert_no_local_paths(report, root)


@pytest.mark.parametrize("export_format", sorted(_EXPORT_SUFFIXES))
def test_export_formats_through_the_cli(tmp_path: Path, export_format: str) -> None:
    """Each rich-report format is written, parses, and carries no local path.

    Kaleido may render two PNGs or record "image unavailable" depending on the
    runner's browser; neither the images nor their absence are asserted.
    """
    settings = _write_settings(tmp_path / "export.json")
    destination = tmp_path / f"report{_EXPORT_SUFFIXES[export_format]}"

    proc = _run_cli(
        "-f",
        str(_RDSR),
        "-s",
        str(settings),
        "--export-format",
        export_format,
        "--export-path",
        str(destination),
        cwd=tmp_path,
    )

    assert proc.returncode == 0, proc.stderr[-500:]
    assert destination.is_file()
    assert destination.stat().st_size > 0
    assert _export_parses(destination, export_format), export_format
    _assert_no_local_paths(destination, tmp_path, _REPO)


# Measured 2026-12-21 with settings_example.json, cylinder phantom, default offsets.
_RDSR_EXPECTATIONS: dict[str, dict[str, Any]] = {
    "siemens_axiom_artis.dcm": {"psd": 1.1773171411019483, "events": 21, "k_tab": {"exact"}},
    "siemens_axiom_example_procedure.dcm": {"psd": 12.721090618623858, "events": 24, "k_tab": {"exact"}},
    "philips_allura_clarity_u601.dcm": {"psd": 1.094050089457444, "events": 29, "k_tab": {"clamped", "exact"}},
    "fake_scanner.dcm": {"psd": 1.3020214659058027, "events": 21, "k_tab": {"fallback"}},
}


@pytest.mark.parametrize("name", sorted(_RDSR_EXPECTATIONS))
def test_bundled_rdsr_examples_run_through_the_cli(tmp_path: Path, name: str) -> None:
    expected = _RDSR_EXPECTATIONS[name]
    settings = _write_settings(tmp_path / "rdsr.json")
    result, stderr = _run(
        "-f",
        str(get_path_to_example_rdsr_files() / name),
        "-s",
        str(settings),
        "--output-format",
        "json",
        cwd=tmp_path,
    )

    assert result["events"]["number_of_events"] == expected["events"]
    assert set(result["events"]["k_tab_statuses"]) == expected["k_tab"]
    assert math.isfinite(result["psd"])
    assert result["psd"] >= 0
    assert result["psd"] == pytest.approx(expected["psd"], abs=1e-6)
    if name == "fake_scanner.dcm":
        assert "fallback k_tab_val" in stderr
    if name == "philips_allura_clarity_u601.dcm":
        assert "clamped to the nearest edge" in stderr


def test_philips_u104_is_a_known_all_miss_case(tmp_path: Path) -> None:
    """Default offsets make every u104 event miss; recorded, not claimed as desired.

    Follow-up in the plan: confirm whether the default offsets are correct or
    whether the Philips frame needs tuned offsets.
    """
    settings = _write_settings(tmp_path / "u104.json")
    result, stderr = _run(
        "-f",
        str(get_path_to_example_rdsr_files() / "philips_allura_clarity_u104.dcm"),
        "-s",
        str(settings),
        "--output-format",
        "json",
        cwd=tmp_path,
    )

    assert result["events"]["number_of_events"] == 25
    assert result["psd"] == 0.0
    assert "All 25 events missed the patient phantom" in stderr
