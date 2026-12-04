"""Unit tests for interactive offset reset, sync, and table-origin staging (Phase 0–2b)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

pytest.importorskip("nicegui")

from guiskindose import get_path_to_example_rdsr_files
from guiskindose.gui.exam_loaders import _append_multi_study_exams, _collect_preserved_flags
from guiskindose.gui.helpers import (
    apply_exam_transforms,
    build_settings,
    commit_table_origin_transform,
    detected_table_origin,
    effective_patient_offset_for_preview,
    effective_table_origin,
    load_rdsr,
    load_tabular,
    on_global_patient_offset_change,
    on_global_patient_offset_scrub,
    reset_global_offsets_on_new_load,
    restore_globals_from_exam_meta,
    stage_table_origin_axis,
    sync_global_patient_offset_to_single_exam_meta,
)
from guiskindose.gui.offset_handlers import apply_patient_offset_slider_tick
from guiskindose.gui.page_context import PageContext
from guiskindose.gui.state import AppState
from guiskindose.gui.tabs.geometry import geometry_vendor_notice
from guiskindose.input_adapters.models import InputAdapterResult, InputProvenance


def _minimal_ctx() -> PageContext:
    return PageContext(
        tabs=MagicMock(),
        file_label=MagicMock(),
        events_label=MagicMock(),
        psd_readout=MagicMock(),
        run_btn_drawer=MagicMock(),
    )


_EXAMPLE_RDSR = get_path_to_example_rdsr_files() / "siemens_axiom_artis.dcm"
_FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "tabular_inputs"


def test_load_rdsr_resets_global_patient_offset():
    st = AppState()
    st.d_lon = 12.0
    st.d_ver = 3.0
    st.d_lat = -4.0
    ok, _ = load_rdsr(_EXAMPLE_RDSR, st)
    assert ok
    assert st.d_lon == 0.0
    assert st.d_ver == 0.0
    assert st.d_lat == 0.0
    # Lone-exam meta must match the reset globals; otherwise a later second-file
    # append would apply the pre-load seed as a ghost multi-exam offset.
    assert st.loaded_exam_meta[0]["d_lon"] == 0.0
    assert st.loaded_exam_meta[0]["d_ver"] == 0.0
    assert st.loaded_exam_meta[0]["d_lat"] == 0.0


def test_load_tabular_resets_global_patient_offset():
    st = AppState()
    st.d_lon = 5.0
    st.input_schema = "normalized"
    ok, _ = load_tabular(_FIXTURES / "normalized_events.csv", st)
    assert ok
    assert st.d_lon == 0.0
    assert st.loaded_exam_meta[0]["d_lon"] == 0.0


def test_sequential_second_load_does_not_revive_pre_load_offset_seed():
    """A fresh load starts at 0. A second file stays at 0 and does not revive the old sliders."""
    st = AppState()
    st.d_lon = 12.0
    st.d_ver = 3.0
    st.d_lat = -4.0
    ok, _ = load_rdsr(_EXAMPLE_RDSR, st)
    assert ok
    assert st.d_lon == 0.0
    assert st.loaded_exam_meta[0]["d_lon"] == 0.0

    st.input_schema = "normalized"
    ok, _ = load_tabular(_FIXTURES / "normalized_events.csv", st)
    assert ok
    assert st.is_multi_exam
    assert st.loaded_exam_meta[0]["d_lon"] == 0.0
    assert st.loaded_exam_meta[0]["d_ver"] == 0.0
    assert st.loaded_exam_meta[0]["d_lat"] == 0.0
    assert st.loaded_exam_meta[1]["d_lon"] == 0.0
    assert st.loaded_exam_meta[1]["d_ver"] == 0.0
    assert st.loaded_exam_meta[1]["d_lat"] == 0.0


def test_appended_exam_starts_at_zero_and_keeps_existing_offset():
    """A newly added exam starts at 0. The exam already loaded keeps its own offset."""
    st = AppState()
    st.input_schema = "normalized"
    ok, _ = load_tabular(_FIXTURES / "normalized_events.csv", st)
    assert ok
    apply_patient_offset_slider_tick(st, "d_lon", 5.0)
    apply_patient_offset_slider_tick(st, "d_ver", 6.0)
    apply_patient_offset_slider_tick(st, "d_lat", 7.0)

    ok, _ = load_rdsr(_EXAMPLE_RDSR, st)
    assert ok
    assert st.is_multi_exam
    assert st.loaded_exam_meta[0]["d_lon"] == 5.0
    assert st.loaded_exam_meta[0]["d_ver"] == 6.0
    assert st.loaded_exam_meta[0]["d_lat"] == 7.0
    assert st.loaded_exam_meta[1]["d_lon"] == 0.0
    assert st.loaded_exam_meta[1]["d_ver"] == 0.0
    assert st.loaded_exam_meta[1]["d_lat"] == 0.0


def test_multi_exam_reparse_keeps_per_exam_offsets():
    """Re-parse keeps each exam's offset. It does not copy the shared slider value."""
    st = AppState()
    st.input_schema = "normalized"
    ok, _ = load_tabular(_FIXTURES / "normalized_events_multistudy.csv", st)
    assert ok
    assert len(st.loaded_exam_meta) == 2
    st.loaded_exam_meta[0]["d_lon"] = 8.0
    st.loaded_exam_meta[0]["d_ver"] = 1.0
    st.loaded_exam_meta[0]["d_lat"] = 2.0
    st.loaded_exam_meta[1]["d_lon"] = -3.0
    st.loaded_exam_meta[1]["d_ver"] = 4.0
    st.loaded_exam_meta[1]["d_lat"] = 0.5
    st.d_lon = 99.0

    ok, _ = load_tabular(_FIXTURES / "normalized_events_multistudy.csv", st, replace_existing=True)
    assert ok
    assert len(st.loaded_exam_meta) == 2
    assert st.loaded_exam_meta[0]["d_lon"] == 8.0
    assert st.loaded_exam_meta[0]["d_ver"] == 1.0
    assert st.loaded_exam_meta[0]["d_lat"] == 2.0
    assert st.loaded_exam_meta[1]["d_lon"] == -3.0
    assert st.loaded_exam_meta[1]["d_ver"] == 4.0
    assert st.loaded_exam_meta[1]["d_lat"] == 0.5


def test_multi_to_single_sheet_reparse_keeps_matched_offset_and_flags(tmp_path: Path):
    """Sheet collapse must not zero the survivor or borrow another study's flags."""
    from guiskindose.gui.helpers import apply_exam_transforms

    df = pd.read_csv(_FIXTURES / "normalized_events_multistudy.csv")
    xlsx = tmp_path / "multi_to_single.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Both", index=False)
        df[df["study_id"] == "A001"].to_excel(writer, sheet_name="A001Only", index=False)
        df[df["study_id"] == "A002"].to_excel(writer, sheet_name="A002Only", index=False)

    st = AppState()
    st.input_schema = "normalized"
    st.input_sheet_name = "Both"
    ok, _ = load_tabular(xlsx, st)
    assert ok
    assert st.is_multi_exam
    st.loaded_exam_meta[0]["d_lon"] = 8.0
    st.loaded_exam_meta[0]["flip_ap1"] = True
    apply_exam_transforms(st, 0)
    st.loaded_exam_meta[1]["d_lon"] = -3.0
    st.loaded_exam_meta[1]["flip_ap2"] = True
    apply_exam_transforms(st, 1)
    assert st.d_lon == 0.0

    st.input_sheet_name = "A002Only"
    ok, _ = load_tabular(xlsx, st, replace_existing=True)
    assert ok
    assert not st.is_multi_exam
    meta = st.loaded_exam_meta[0]
    assert meta.get("study_id") == "A002"
    assert meta["d_lon"] == -3.0
    assert st.d_lon == -3.0
    assert meta["flip_ap1"] is False
    assert meta["flip_ap2"] is True
    base_ap1 = float(meta["base_data"]["Ap1"].iloc[0])
    frame_ap1 = float(st.loaded_exams[0].normalized_data["Ap1"].iloc[0])
    assert frame_ap1 == pytest.approx(base_ap1)

    st2 = AppState()
    st2.input_schema = "normalized"
    st2.input_sheet_name = "Both"
    assert load_tabular(xlsx, st2)[0]
    st2.loaded_exam_meta[0]["d_lon"] = 8.0
    st2.loaded_exam_meta[0]["flip_ap1"] = True
    apply_exam_transforms(st2, 0)
    st2.loaded_exam_meta[1]["d_lon"] = -3.0
    st2.input_sheet_name = "A001Only"
    assert load_tabular(xlsx, st2, replace_existing=True)[0]
    meta0 = st2.loaded_exam_meta[0]
    assert meta0.get("study_id") == "A001"
    assert meta0["d_lon"] == 8.0
    assert st2.d_lon == 8.0
    assert meta0["flip_ap1"] is True
    base_ap1 = float(meta0["base_data"]["Ap1"].iloc[0])
    frame_ap1 = float(st2.loaded_exams[0].normalized_data["Ap1"].iloc[0])
    assert frame_ap1 == pytest.approx(-base_ap1)


def test_single_to_single_sheet_reparse_blanks_other_study_flags(tmp_path: Path):
    """A sheet change to another study must not borrow the first study's flips."""
    df = pd.read_csv(_FIXTURES / "normalized_events_multistudy.csv")
    xlsx = tmp_path / "single_study_sheets.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        df[df["study_id"] == "A001"].to_excel(writer, sheet_name="A001Only", index=False)
        df[df["study_id"] == "A002"].to_excel(writer, sheet_name="A002Only", index=False)

    st = AppState()
    st.input_schema = "normalized"
    st.input_sheet_name = "A001Only"
    assert load_tabular(xlsx, st)[0]
    meta = st.loaded_exam_meta[0]
    assert meta["study_id"] == "A001"
    st.d_lon = 8.0
    st.flip_ap1 = True
    meta["d_lon"] = 8.0
    meta["flip_ap1"] = True
    apply_exam_transforms(st, 0)

    st.input_sheet_name = "A002Only"
    assert load_tabular(xlsx, st, replace_existing=True)[0]

    meta = st.loaded_exam_meta[0]
    assert meta["study_id"] == "A002"
    assert meta["d_lon"] == 0.0
    assert st.d_lon == 0.0
    assert meta["flip_ap1"] is False
    assert st.flip_ap1 is False
    base_ap1 = float(meta["base_data"]["Ap1"].iloc[0])
    frame_ap1 = float(st.loaded_exams[0].normalized_data["Ap1"].iloc[0])
    assert frame_ap1 == pytest.approx(base_ap1)


def test_single_reparse_keeps_flags_from_legacy_idless_preserved_record(tmp_path: Path):
    """A session saved before single meta stored study ids keeps its flags."""
    df = pd.read_csv(_FIXTURES / "normalized_events_multistudy.csv")
    xlsx = tmp_path / "legacy_single_study.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        df[df["study_id"] == "A001"].to_excel(writer, sheet_name="A001Only", index=False)

    st = AppState()
    st.input_schema = "normalized"
    st.input_sheet_name = "A001Only"
    assert load_tabular(xlsx, st)[0]
    meta = st.loaded_exam_meta[0]
    meta["study_id"] = None  # what a session loaded before this fix stored
    meta["flip_ap1"] = True
    apply_exam_transforms(st, 0)

    assert load_tabular(xlsx, st, replace_existing=True)[0]

    meta = st.loaded_exam_meta[0]
    assert meta["study_id"] == "A001"
    assert meta["flip_ap1"] is True
    base_ap1 = float(meta["base_data"]["Ap1"].iloc[0])
    frame_ap1 = float(st.loaded_exams[0].normalized_data["Ap1"].iloc[0])
    assert frame_ap1 == pytest.approx(-base_ap1)


def test_multi_to_single_new_study_starts_blank(tmp_path: Path):
    """A collapse to a study absent from the preserved set starts with no flags."""
    df = pd.read_csv(_FIXTURES / "normalized_events_multistudy.csv")
    new_study = df[df["study_id"] == "A002"].copy()
    new_study["study_id"] = "A003"
    xlsx = tmp_path / "multi_to_new_single.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Both", index=False)
        new_study.to_excel(writer, sheet_name="A003Only", index=False)

    st = AppState()
    st.input_schema = "normalized"
    st.input_sheet_name = "Both"
    assert load_tabular(xlsx, st)[0]
    assert st.is_multi_exam
    st.loaded_exam_meta[0]["d_lon"] = 8.0
    st.loaded_exam_meta[0]["flip_ap1"] = True
    apply_exam_transforms(st, 0)
    st.loaded_exam_meta[1]["d_lon"] = -3.0
    st.loaded_exam_meta[1]["flip_ap2"] = True
    apply_exam_transforms(st, 1)

    st.input_sheet_name = "A003Only"
    assert load_tabular(xlsx, st, replace_existing=True)[0]

    assert not st.is_multi_exam
    meta = st.loaded_exam_meta[0]
    assert meta["study_id"] == "A003"
    assert meta["d_lon"] == 0.0
    assert st.d_lon == 0.0
    assert meta["flip_ap1"] is False
    assert meta["flip_ap2"] is False


def test_collect_preserved_flags_treats_null_offset_as_zero():
    """A null stored offset is 0. Re-parse must not raise on it."""
    st = AppState()
    st.loaded_exam_meta = [
        {
            "file_path": Path("reparse.csv"),
            "study_id": "A",
            "d_lon": None,
            "d_ver": None,
            "d_lat": None,
        }
    ]
    flags = _collect_preserved_flags(st, Path("reparse.csv"), True)
    assert flags[0]["d_lon"] == 0.0
    assert flags[0]["d_ver"] == 0.0
    assert flags[0]["d_lat"] == 0.0


def test_load_tabular_replace_existing_preserves_global_patient_offset():
    st = AppState()
    st.input_schema = "normalized"
    load_tabular(_FIXTURES / "normalized_events.csv", st)
    st.d_lon = 8.0
    st.d_ver = 1.0
    st.d_lat = 2.0
    ok, _ = load_tabular(_FIXTURES / "normalized_events.csv", st, replace_existing=True)
    assert ok
    assert st.d_lon == 8.0
    assert st.d_ver == 1.0
    assert st.d_lat == 2.0


def test_multi_study_reparse_only_preserves_matching_study_id_flags():
    """Reordered mixed-ID reparses must never borrow another study's flags."""
    provenance = InputProvenance(
        source_type="csv", schema_name="generic_rdsr_like", original_filename="reparse.csv",
        header_row_index=0, detected_encoding="utf-8", detected_delimiter=",", sheet_name=None,
        column_map={}, unit_conversions={},
    )

    def exam(study_id: str | None) -> InputAdapterResult:
        frame = pd.DataFrame({"Tx": [1.0], "Ty": [2.0], "Tz": [3.0], "Ap1": [4.0], "Ap2": [5.0]})
        return InputAdapterResult(frame, None, provenance, study_id=study_id)

    def flags(
        study_id: str | None,
        offsets: tuple[float, float, float] = (0.0, 0.0, 0.0),
        **enabled: bool,
    ) -> dict:
        d_lon, d_ver, d_lat = offsets
        return {
            "study_id": study_id,
            "swap_lat_lon": False,
            "flip_ap1": False,
            "flip_ap2": False,
            "flip_tx": False,
            "flip_ty": False,
            "flip_tz": False,
            "d_lon": d_lon,
            "d_ver": d_ver,
            "d_lat": d_lat,
            **enabled,
        }

    state = AppState()
    _append_multi_study_exams(
        [exam("B"), exam(None), exam("A"), exam("new")], state, Path("reparse.csv"),
        0.0, 0.0, 0.0,
        [
            flags(None, (1.0, 2.0, 3.0), flip_ap2=True),
            flags("A", (4.0, 5.0, 6.0), swap_lat_lon=True),
            flags("B", (7.0, 8.0, 9.0), flip_ap1=True),
        ],
    )

    restored = {meta["study_id"]: meta for meta in state.loaded_exam_meta}
    assert restored["A"]["swap_lat_lon"] is True
    assert (restored["A"]["d_lon"], restored["A"]["d_ver"], restored["A"]["d_lat"]) == (4.0, 5.0, 6.0)
    assert restored["B"]["flip_ap1"] is True
    assert (restored["B"]["d_lon"], restored["B"]["d_ver"], restored["B"]["d_lat"]) == (7.0, 8.0, 9.0)
    assert restored[None]["flip_ap2"] is True
    assert (restored[None]["d_lon"], restored[None]["d_ver"], restored[None]["d_lat"]) == (1.0, 2.0, 3.0)
    assert all(not restored["new"][name] for name in ("swap_lat_lon", "flip_ap1", "flip_ap2", "flip_tx", "flip_ty", "flip_tz"))
    assert (restored["new"]["d_lon"], restored["new"]["d_ver"], restored["new"]["d_lat"]) == (0.0, 0.0, 0.0)


def test_multi_study_reparse_blanks_idless_flags_when_cardinality_changes():
    """Reordered ID-less exams cannot be reliably matched after a count change."""
    provenance = InputProvenance(
        source_type="csv", schema_name="generic_rdsr_like", original_filename="reparse.csv",
        header_row_index=0, detected_encoding="utf-8", detected_delimiter=",", sheet_name=None,
        column_map={}, unit_conversions={},
    )

    def exam(study_id: str | None) -> InputAdapterResult:
        frame = pd.DataFrame({"Tx": [1.0], "Ty": [2.0], "Tz": [3.0], "Ap1": [4.0], "Ap2": [5.0]})
        return InputAdapterResult(frame, None, provenance, study_id=study_id)

    def flags(study_id: str | None, **enabled: bool) -> dict:
        return {
            "study_id": study_id,
            "swap_lat_lon": False,
            "flip_ap1": False,
            "flip_ap2": False,
            "flip_tx": False,
            "flip_ty": False,
            "flip_tz": False,
            **enabled,
        }

    state = AppState()
    _append_multi_study_exams(
        [exam(None), exam("A"), exam(None), exam(None)], state, Path("reparse.csv"),
        0.0, 0.0, 0.0,
        [flags(None, flip_ap1=True), flags("A", swap_lat_lon=True), flags(None, flip_ap2=True)],
    )

    assert state.loaded_exam_meta[1]["swap_lat_lon"] is True
    for index in (0, 2, 3):
        assert all(
            not state.loaded_exam_meta[index][name]
            for name in ("swap_lat_lon", "flip_ap1", "flip_ap2", "flip_tx", "flip_ty", "flip_tz")
        )


def test_new_load_resets_coordinate_flags_not_replace_existing():
    st = AppState()
    st.swap_lat_lon = True
    st.flip_ap1 = True
    st.input_schema = "normalized"
    load_tabular(_FIXTURES / "normalized_events.csv", st)
    assert st.swap_lat_lon is False
    assert st.flip_ap1 is False


def test_clear_all_exams_resets_global_patient_offset():
    st = AppState()
    st.d_lon = 9.0
    reset_global_offsets_on_new_load(st)
    assert st.d_lon == 0.0
    assert st.swap_lat_lon is False


def test_sync_global_patient_offset_to_single_exam_meta():
    st = AppState()
    st.d_lon, st.d_ver, st.d_lat = 1.0, 2.0, 3.0
    st.loaded_exams = [SimpleNamespace()]
    st.loaded_exam_meta = [{"d_lon": 0.0, "d_ver": 0.0, "d_lat": 0.0}]
    sync_global_patient_offset_to_single_exam_meta(st)
    assert st.loaded_exam_meta[0]["d_lon"] == 1.0
    assert st.loaded_exam_meta[0]["d_ver"] == 2.0
    assert st.loaded_exam_meta[0]["d_lat"] == 3.0


def test_sync_does_not_touch_meta_when_multi_exam():
    st = AppState()
    st.d_lon = 5.0
    st.loaded_exams = [SimpleNamespace(), SimpleNamespace()]
    st.loaded_exam_meta = [
        {"d_lon": 0.0, "d_ver": 0.0, "d_lat": 0.0},
        {"d_lon": 0.0, "d_ver": 0.0, "d_lat": 0.0},
    ]
    sync_global_patient_offset_to_single_exam_meta(st)
    assert st.loaded_exam_meta[0]["d_lon"] == 0.0


def test_build_settings_propagates_explicit_patient_offset():
    st = AppState()
    st.d_lon, st.d_ver, st.d_lat = 1.0, 2.0, 3.0
    settings = build_settings(st, patient_offset=(10.0, 20.0, 30.0))
    assert settings.phantom.patient_offset.d_lon == 10.0
    assert settings.phantom.patient_offset.d_ver == 20.0
    assert settings.phantom.patient_offset.d_lat == 30.0


def test_on_global_patient_offset_change_invokes_refresh_per_exam():
    st = AppState()
    st.loaded_exams = [SimpleNamespace()]
    st.loaded_exam_meta = [{"d_lon": 0.0, "d_ver": 0.0, "d_lat": 0.0}]
    ctx = _minimal_ctx()
    refreshed = {"called": False}

    def _refresh() -> None:
        refreshed["called"] = True

    ctx.refresh_per_exam = _refresh
    with patch("guiskindose.gui.offset_handlers.state", st):
        st.d_lon = 7.0
        on_global_patient_offset_change(ctx)
    assert refreshed["called"]
    assert st.loaded_exam_meta[0]["d_lon"] == 7.0
    assert st.calculation_done is False


def test_remove_exam_restores_global_patient_offset_from_meta():
    st = AppState()
    st.d_lon = 99.0
    meta0 = {
        "d_lon": 1.0,
        "d_ver": 2.0,
        "d_lat": 3.0,
        "swap_lat_lon": False,
        "normalization_method": "Fallback",
    }
    restore_globals_from_exam_meta(st, meta0)
    assert st.d_lon == 1.0
    assert st.d_ver == 2.0
    assert st.d_lat == 3.0
    assert st.normalization_method == "Fallback"


def test_stage_table_origin_axis_does_not_call_apply():
    meta = {"table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0}, "table_origin_override": None}
    with patch("guiskindose.gui.helpers.apply_exam_transforms") as mock_apply:
        stage_table_origin_axis(meta, "x", 5.0)
    mock_apply.assert_not_called()
    assert meta["table_origin_override"]["x"] == 5.0


def test_stage_table_origin_axis_invalid_axis_leaves_meta_unchanged():
    meta = {"table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0}, "table_origin_override": None}

    with pytest.raises(KeyError, match="Unknown table-origin axis"):
        stage_table_origin_axis(meta, "invalid", 5.0)

    assert meta == {"table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0}, "table_origin_override": None}


def test_stage_table_origin_axis_invalid_value_leaves_meta_unchanged():
    meta = {"table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0}, "table_origin_override": None}

    bad_value = cast(float, "not-a-number")
    with pytest.raises(ValueError):
        stage_table_origin_axis(meta, "x", bad_value)

    assert meta == {"table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0}, "table_origin_override": None}


def test_table_origin_display_uses_final_frame_after_manual_swap():
    meta = {
        "table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0},
        "table_origin_override": {"x": 5.0, "y": 2.0, "z": 7.0},
        "swap_lat_lon": True,
    }
    assert detected_table_origin(meta) == {"x": 3.0, "y": 2.0, "z": 1.0}
    assert effective_table_origin(meta) == {"x": 7.0, "y": 2.0, "z": 5.0}


def test_stage_table_origin_axis_inverse_maps_final_axis_after_manual_swap():
    meta = {
        "table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0},
        "table_origin_override": None,
        "swap_lat_lon": True,
    }
    stage_table_origin_axis(meta, "x", 9.0)
    assert meta["table_origin_override"] == {"x": 1.0, "y": 2.0, "z": 9.0}
    assert effective_table_origin(meta)["x"] == 9.0


def test_staged_final_x_changes_plotted_tx_after_manual_swap():
    st = AppState()
    base = pd.DataFrame({"kVp": [70.0], "Tx": [1.0], "Ty": [0.0], "Tz": [2.0]})
    st.loaded_exams = [SimpleNamespace(normalized_data=base.copy())]
    meta = {
        "base_data": base,
        "schema": "generic_rdsr_like",
        "table_origin_detected": {"x": 0.0, "y": 0.0, "z": 0.0},
        "table_origin_override": None,
        "swap_lat_lon": True,
        "flip_ap1": False,
        "flip_ap2": False,
    }
    st.loaded_exam_meta = [meta]
    stage_table_origin_axis(meta, "x", 10.0)
    commit_table_origin_transform(st, 0)

    df = st.loaded_exams[0].normalized_data
    assert float(df["Tx"].iloc[0]) == pytest.approx(12.0)
    assert float(df["Tz"].iloc[0]) == pytest.approx(1.0)


def test_geometry_vendor_notice_warns_when_ge_manual_swap_is_active():
    notice = geometry_vendor_notice(
        {
            "warnings": ["GE manufacturer detected."],
            "swap_lat_lon": True,
            "schema": "radimetrics",
            "source_type": "csv",
            "normalization_method": "Tabular",
        },
        manufacturer="GE Healthcare",
    )
    assert "GE handling is already normalized" in notice
    assert "may double-correct" in notice


def test_geometry_vendor_notice_warns_for_fallback_and_manual_swap():
    notice = geometry_vendor_notice(
        {
            "swap_lat_lon": True,
            "flip_tx": True,
            "schema": "generic_rdsr_like",
            "source_type": "csv",
            "normalization_method": "Fallback",
        }
    )
    assert "Default normalization in use" in notice
    assert "Manual Tx/Tz swap is active" in notice
    assert "Axis-direction flip reverses table motion" in notice


def test_geometry_vendor_notice_warns_for_philips_large_offset_risk():
    notice = geometry_vendor_notice(
        {"normalization_method": "Matched", "schema": "dicom_rdsr"},
        manufacturer="Philips Medical Systems",
    )
    assert "Philips large table offsets" in notice


def test_commit_table_origin_transform_rebuilds_rdsr_df():
    st = AppState()
    base = pd.DataFrame({"kVp": [70.0], "Tx": [1.0], "Ty": [0.0], "Tz": [0.0]})
    st.loaded_exams = [SimpleNamespace(normalized_data=base.copy())]
    st.loaded_exam_meta = [
        {
            "base_data": base,
            "schema": "generic_rdsr_like",
            "table_origin_detected": {"x": 0.0, "y": 0.0, "z": 0.0},
            "table_origin_override": {"x": 10.0, "y": 0.0, "z": 0.0},
            "swap_lat_lon": False,
            "flip_ap1": False,
            "flip_ap2": False,
        }
    ]
    commit_table_origin_transform(st, 0)
    assert st.rdsr_df is not None
    assert float(st.loaded_exams[0].normalized_data["Tx"].iloc[0]) == pytest.approx(11.0)


def test_effective_table_origin_uses_override():
    meta = {
        "table_origin_detected": {"x": 1.0, "y": 2.0, "z": 3.0},
        "table_origin_override": {"x": 5.0, "y": 2.0, "z": 3.0},
    }
    origin = effective_table_origin(meta)
    assert origin["x"] == 5.0
    assert origin["y"] == 2.0


def test_effective_patient_offset_for_preview_uses_globals():
    st = AppState()
    st.d_lon, st.d_ver, st.d_lat = 4.0, 5.0, 6.0
    assert effective_patient_offset_for_preview(st) == (4.0, 5.0, 6.0)


def test_on_global_patient_offset_scrub_syncs_meta():
    st = AppState()
    st.d_lon = 3.0
    st.loaded_exams = [SimpleNamespace()]
    st.loaded_exam_meta = [{"d_lon": 0.0, "d_ver": 0.0, "d_lat": 0.0}]
    ctx = _minimal_ctx()
    with patch("guiskindose.gui.offset_handlers.state", st):
        on_global_patient_offset_scrub(ctx)
    assert st.loaded_exam_meta[0]["d_lon"] == 3.0


def test_load_rdsr_stores_normalization_method_on_meta():
    st = AppState()
    ok, _ = load_rdsr(_EXAMPLE_RDSR, st)
    assert ok
    assert "normalization_method" in st.loaded_exam_meta[0]
    assert st.loaded_exam_meta[0]["normalization_method"] in ("Matched", "Fallback")
