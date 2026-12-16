"""GUI helper functions: build settings objects, run calculations, etc.

Public API is re-exported here for backward compatibility. Implementation lives in
focused modules (``settings_builder``, ``exam_loaders``, ``exam_transforms``,
``offset_handlers``) to stay under the CI per-file line cap.
"""

from __future__ import annotations

import datetime
import decimal
import logging
import numbers
from collections.abc import Callable
from math import isclose
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import numpy as np
import pandas as pd
from stl import mesh as stl_mesh

from guiskindose.mesh_measurement_cache import (
    _MESH_EXTENT_CACHE,
    _MESH_TORSO_WIDTH_CACHE,
)
from guiskindose.phantom_mesh_names import (
    DEMO_HUMAN_MESHES,
    DEMO_MESH_SECTION_KEY,
    DEMO_MESH_SECTION_LABEL,
    GUI_HIDDEN_HUMAN_MESHES,
    human_mesh_display_label,
    resolve_human_mesh_stem,
    sort_clinical_mesh_stems,
)
from guiskindose.privacy import safe_error_event

if TYPE_CHECKING:
    from guiskindose.equipment_profiles.capture import CapturedCoordinates
    from guiskindose.settings.normalization_settings import NormalizationSettings

from .exam_loaders import get_excel_sheets, load_rdsr, load_tabular
from .exam_transforms import (
    EXAM_COLUMN,
    EXAM_INDEX_COLUMN,
    _table_origin_override_note,
    apply_exam_transforms,
    clear_multi_exam_state,
    commit_table_origin_transform,
    exam_supports_table_origin,
    exam_supports_transforms,
    rebuild_rdsr_df,
)
from .geometry_preview import (
    adjust_active_exam_index_after_remove,
    clamp_active_exam_index,
    clamp_geometry_event_index,
    composite_preview_after_exam_mode_change,
    effective_patient_offset_for_preview,
    exam_select_value,
    geometry_preview_caption,
    on_exams_loaded,
    preview_event_count,
    procedure_live_preview_paused,
    rdsr_df_for_geometry_preview,
    resolve_composite_for_render,
)
from .offset_handlers import (
    active_exam_index_for_offsets,
    any_table_origin_override,
    apply_patient_offset_slider_tick,
    bump_per_exam_offsets_version,
    on_global_patient_offset_change,
    on_global_patient_offset_scrub,
    read_patient_offset_value,
    reconcile_single_exam_offsets_after_load,
    reset_global_offsets_on_new_load,
    reset_patient_offset_for_active,
    restore_globals_from_exam_meta,
    sync_global_patient_offset_to_single_exam_meta,
)
from .settings_builder import (
    build_settings,
    fallback_normalization_exam_count,
    format_input_scanner_label,
    format_normalization_profile_label,
    prepare_calculation_authority,
    refresh_normalization_warnings,
)
from .state import AppState
from .table_origins import detected_table_origin, effective_table_origin, stage_table_origin_axis

_PHANTOM_DATA_DIR = Path(__file__).parent.parent / "phantom_data"
_FUN_MESH_MANIFEST_PATH = Path(__file__).resolve().parents[3] / "scripts" / "phantom_gen" / "fun_mesh_manifest.json"

_TORSO_WIDTH_Z_FRACTION_RANGE = (0.20, 0.65)
_ZERO_LONGITUDINAL_SPAN_TOLERANCE_CM = 1e-9
_gui_logger = logging.getLogger("guiskindose.gui.helpers")

# Demo / hidden mesh sets and section sentinel live in ``phantom_mesh_names``
# (canonical stems after the 2026-07-23 naming migration).

__all__ = [
    "DEMO_HUMAN_MESHES",
    "DEMO_MESH_SECTION_KEY",
    "DEMO_MESH_SECTION_LABEL",
    "EXAM_COLUMN",
    "EXAM_INDEX_COLUMN",
    "GUI_HIDDEN_HUMAN_MESHES",
    "active_exam_index_for_offsets",
    "adjust_active_exam_index_after_remove",
    "any_table_origin_override",
    "apply_exam_transforms",
    "apply_patient_offset_slider_tick",
    "below_floor_event_count",
    "build_settings",
    "bump_per_exam_offsets_version",
    "canonicalize_human_mesh_selection",
    "clamp_active_exam_index",
    "clamp_geometry_event_index",
    "clear_multi_exam_state",
    "commit_table_origin_transform",
    "composite_preview_after_exam_mode_change",
    "detected_table_origin",
    "effective_patient_offset_for_preview",
    "effective_table_origin",
    "event_count_from_state",
    "exam_select_value",
    "exam_supports_table_origin",
    "exam_supports_transforms",
    "fallback_normalization_exam_count",
    "format_input_scanner_label",
    "format_normalization_profile_label",
    "geometry_preview_caption",
    "get_example_rdsr_files",
    "get_example_tabular_files",
    "get_excel_sheets",
    "get_human_mesh_names",
    "get_human_mesh_options",
    "get_mesh_baseline_extents",
    "get_mesh_baseline_torso_width",
    "load_rdsr",
    "load_tabular",
    "on_exams_loaded",
    "on_global_patient_offset_change",
    "on_global_patient_offset_scrub",
    "preview_event_count",
    "procedure_live_preview_paused",
    "rdsr_df_for_geometry_preview",
    "read_patient_offset_value",
    "rebuild_rdsr_df",
    "reconcile_single_exam_offsets_after_load",
    "refresh_normalization_warnings",
    "reset_global_offsets_on_new_load",
    "reset_patient_offset_for_active",
    "resolve_composite_for_render",
    "resolve_human_mesh_stem",
    "restore_globals_from_exam_meta",
    "run_calculation",
    "stage_table_origin_axis",
    "sync_global_patient_offset_to_single_exam_meta",
    "to_json_safe_records",
]


class _CalcWarningCollector(logging.Handler):
    """Collects WARNING+ log messages emitted during a dose calculation so the GUI
    can surface them (e.g. how many events had their HVL snapped to the grid)."""

    def __init__(self) -> None:
        """Create a WARNING-level handler that stores messages in-memory."""
        super().__init__(level=logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        """Append the formatted log message to the capture list."""
        self.messages.append(record.getMessage())


_INT64_MIN = -(2**63)
_UINT64_MAX = 2**64 - 1


def _bounded_int(value: int) -> int | str:
    """Keep ints the JSON serializer can represent (signed/unsigned 64-bit); oversized values become text."""
    if _INT64_MIN <= value <= _UINT64_MAX:
        return value
    return str(value)


def _json_safe_value(value: object) -> object:
    """Coerce one table cell to a JSON-serializable scalar.

    NiceGUI tables serialize rows with meteorjson (an orjson-compatible fork), which rejects non-native
    scalars that pandas happily carries (pydicom ``DSfloat``/``DSdecimal``/
    ``PersonName``, numpy scalars, ``pd.NA``/``NaT``, ``bytes``, ...).
    Numbers stay numbers so sortable columns keep sorting; anything else
    becomes text (or ``None`` for missing values).
    """
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return _bounded_int(int(value))
    if isinstance(value, float):
        # Normalizes float subclasses the serializer rejects (e.g. DSfloat).
        # NaN passes through; meteorjson renders it as null.
        return float(value)
    if isinstance(value, str):
        return str(value)
    if isinstance(value, numbers.Integral):
        return _bounded_int(int(value))
    if isinstance(value, numbers.Real):
        return float(value)
    if isinstance(value, decimal.Decimal):
        try:
            return float(value)
        except (ArithmeticError, TypeError, ValueError):
            return str(value)
    if isinstance(value, datetime.datetime | datetime.date | datetime.time):
        # The serializer handles only the exact builtin types; subclasses such as
        # pd.Timestamp go through isoformat instead.
        if type(value) in (datetime.datetime, datetime.date, datetime.time):
            return value
        isoformat = getattr(value, "isoformat", None)
        if callable(isoformat):
            try:
                return isoformat()
            except (TypeError, ValueError):
                pass
        return str(value)
    if isinstance(value, bytes | bytearray):
        return bytes(value).decode("utf-8", errors="replace")
    if isinstance(value, np.generic):
        try:
            return _json_safe_value(value.item())
        except (TypeError, ValueError):
            return str(value)
    try:
        return str(value)
    except Exception:  # pragma: no cover - str() on an object never raises in practice
        return None


def to_json_safe_records(dataframe: pd.DataFrame) -> list[dict[str, object]]:
    """Convert a DataFrame to JSON-serializable row dicts for NiceGUI tables.

    Use at the GUI boundary instead of ``DataFrame.to_dict("records")`` when
    the frame may carry pydicom natives or numpy scalars (e.g. the RAW
    pre-normalization view), which crash socket serialization otherwise.
    """
    return [
        {
            column if isinstance(column, str) else str(column): _json_safe_value(value)
            for column, value in row.items()
        }
        for row in dataframe.to_dict("records")
    ]


def _capture_calculation_kwargs(
    contexts: list[CapturedCoordinates | None] | None,
    baselines: list[NormalizationSettings | None] | None,
    *,
    multi: bool,
) -> dict[str, Any]:
    """Leave baseline call signatures intact; pass capture authority only when present."""
    if contexts is None:
        return {}
    if multi:
        return {"equipment_capture_contexts": contexts, "per_exam_baselines": baselines}
    return {"equipment_capture_context": contexts[0]}


def run_calculation(state: AppState, progress_cb=None) -> tuple[bool, str]:
    """Run the full dose calculation. Returns (success, message).

    progress_cb: optional callable(fraction: float, label: str) for UI updates.
    """
    restore_tqdm: Callable[[], None] | None = None
    try:
        from guiskindose.analyze_data import analyze_data
        from guiskindose.debug import dprint

        settings = build_settings(state, mode="calculate_dose", output_format="dict")
        if state.kerma_meter_in_memory_table is not None:
            settings.kerma_meter_correction.in_memory_table = state.kerma_meter_in_memory_table
        settings.kerma_meter_correction.unresolved_equipment_labels = dict(state.kerma_meter_unresolved_labels)
        settings.kerma_meter_correction.calibration_periods = dict(state.kerma_meter_periods)
        settings.kerma_meter_correction.periods_acknowledged = set(state.kerma_meter_periods_acknowledged)

        # Captured-coordinate authority minted at load: with any capture present
        # the live session is stripped (captured calculation never resolves
        # live) and null exams get private baselines. Stale captures — frames
        # edited after load — refuse loudly inside analyze_* before any dose,
        # and are retained, never cleared into a silent baseline fallback.
        settings, capture_contexts, capture_baselines = prepare_calculation_authority(state, settings)

        # Don't log state.file_name — it can carry PHI (patient name/MRN).
        dprint("CALCULATION", "Starting calculation")
        dprint("CALCULATION", f"Phantom: {state.phantom_model}, Offsets: {state.d_lon}, {state.d_ver}, {state.d_lat}")
        dprint("CALCULATION", f"Normalization: {state.normalization_method}")

        # Patch tqdm so we can forward progress to the UI; restored below so a
        # later run never stacks on (and re-fires) this run's callback.
        if progress_cb is not None:
            restore_tqdm = _patch_tqdm(progress_cb, total=event_count_from_state(state))

        if state.rdsr_df is None:
            return False, "No RDSR data loaded."

        # Capture WARNING+ logs from the core calc (e.g. HVL lookups snapped for
        # out-of-range events) so they can be surfaced in the GUI, not just the
        # console. analyze_data runs on this (worker) thread, so a temporary
        # handler on the guiskindose logger collects its records.
        state.calc_warnings = []
        _collector = _CalcWarningCollector()
        _calc_logger = logging.getLogger("guiskindose")
        _calc_logger.addHandler(_collector)
        try:
            if state.is_multi_exam:
                from guiskindose.analyze_data import analyze_multiple_exams

                # Per-exam patient offsets (Phase 2.3). Each exam's offset is stored in
                # its loaded_exam_meta entry (defaulting to the global offset at load
                # time, editable in the upload tab). Fall back to the global offset for
                # any exam whose meta is missing a value.
                per_exam_offsets = [
                    [
                        float(m.get("d_lon", state.d_lon)),
                        float(m.get("d_ver", state.d_ver)),
                        float(m.get("d_lat", state.d_lat)),
                    ]
                    for m in state.loaded_exam_meta
                ]

                # Audit note (Phase 2.5): a manual table-origin override materially
                # changes the dose map, so record it per exam (lands in
                # ExamResult.warnings → export) for any exam with an active override.
                per_exam_extra_warnings = [
                    _table_origin_override_note(m) for m in state.loaded_exam_meta
                ]

                # analyze_multiple_exams internally handles logging and tqdm patch
                multi_authority = _capture_calculation_kwargs(capture_contexts, capture_baselines, multi=True)
                multi_result = analyze_multiple_exams(
                    exams=state.loaded_exams,
                    settings=settings,
                    per_exam_offsets=per_exam_offsets,
                    per_exam_extra_warnings=per_exam_extra_warnings,
                    **multi_authority,
                )

                state.dosemap_fig = None
                state.multi_exam_result = multi_result
                state.calculation_done = True
                state.calc_run_id += 1
                # Multi-exam: state.psd is the AGGREGATE, not any single exam,
                # and the sidebar PSD readout bands on whatever lands here. That
                # is the intended semantic — the sidebar is a whole-run status
                # readout — so a multi-exam sidebar colour is never per-exam.
                state.psd = float(multi_result.aggregate_psd)
                # sum of air kerma across exams
                state.air_kerma = sum(float(e.output.air_kerma) for e in multi_result.exams)

                # Prefer explicit orchestrator run warnings (failed-exam exclusions)
                # over the opaque privacy-safe logger twin from safe_error_event.
                opaque_prefix = "multi_exam_analysis failed"
                state.calc_warnings = [
                    message for message in _collector.messages if not message.startswith(opaque_prefix)
                ]
                state.calc_warnings.extend(list(multi_result.warnings))

                n_ok = len(multi_result.exams)
                n_total = multi_result.exams_attempted or len(state.loaded_exams)
                n_excluded = multi_result.exams_excluded
                if n_excluded <= 0 and n_total > n_ok:
                    n_excluded = n_total - n_ok
                if n_excluded > 0:
                    return True, (
                        f"Aggregate PSD = {multi_result.aggregate_psd:.2f} mGy from {n_ok} of {n_total} exams "
                        f"({n_excluded} excluded — see warnings)"
                    )
                return True, (
                    f"Aggregate PSD = {multi_result.aggregate_psd:.2f} mGy across {n_ok} exams"
                )
            else:
                # analyze_data internally calls calculate_rotation_matrices.
                # Drop the display-only exam tag if present (defensive — single-exam
                # frames don't carry it, but never let it reach the calculation).
                calc_df = state.rdsr_df.drop(
                    columns=[EXAM_COLUMN, EXAM_INDEX_COLUMN], errors="ignore"
                ).copy()
                single_authority = _capture_calculation_kwargs(capture_contexts, capture_baselines, multi=False)
                output = analyze_data(
                    normalized_data=calc_df,
                    settings=settings,
                    **single_authority,
                )

                state.calc_warnings = list(_collector.messages)

                if not isinstance(output, dict):
                    return False, "Unexpected calculation output format."

                state.dosemap_fig = None
                state.output = output
                state.calculation_done = True
                state.calc_run_id += 1
                state.psd = float(output["psd"])
                state.air_kerma = float(output["air_kerma"])
                return True, f"PSD = {output['psd']:.2f} mGy"
        finally:
            _calc_logger.removeHandler(_collector)
    except Exception as exc:
        safe_error_event(_gui_logger, "dose_calculation", exc)
        return False, "Calculation failed. No source details were written to diagnostics."
    finally:
        if restore_tqdm is not None:
            restore_tqdm()


def event_count_from_state(state: AppState) -> int:
    """Return the number of loaded events in *state*, or 0."""
    if state.rdsr_df is None:
        return 0
    return len(state.rdsr_df)


def below_floor_event_count(state: AppState) -> int:
    """Total events across all loaded exams with kVp below the HVL table floor.

    Drives the pre-calc prompt: the floor policy is applied per exam inside
    ``calculate_dose``, so this mirrors that by summing each exam's normalized
    frame. Returns 0 when nothing is loaded.
    """
    from guiskindose.geom_calc import count_below_floor_events

    total = 0
    for exam in state.loaded_exams:
        df = getattr(exam, "normalized_data", None)
        if df is not None:
            total += len(count_below_floor_events(df))
    return total


def rotational_survey(state: AppState) -> dict[str, object]:
    """Classify loaded events for the rotational pre-calc prompt.

    Uses loaded exams when present (``state.rdsr_df`` is their
    concatenation — counting both would double-count); falls back to
    ``rdsr_df`` only when no exam frames exist. Returns counts plus a
    privacy-safe unresolved list of ``(exam, index, classification,
    reasons)`` tuples — indices and reason codes only, no event values.
    Pure classification — no dose math, no identifier handling.
    """
    from guiskindose.rotational_acquisition import classify_rotational_event

    frames: list[tuple[str, Any]] = []
    exam_frames: list[tuple[str, Any]] = [
        (f"Exam {i + 1}", getattr(exam, "normalized_data", None))
        for i, exam in enumerate(state.loaded_exams)
    ]
    exam_frames = [(label, df) for label, df in exam_frames if df is not None]
    if exam_frames:
        frames = exam_frames
    elif state.rdsr_df is not None:
        frames = [("Exam 1", state.rdsr_df)]
    # NOTE: indices below are pre-policy source positions. The dose loop may
    # drop rows (e.g. below-floor kVp skip), so the handling ledger's
    # post-policy event_index can differ; match rows by exam + classification
    # + angles, never by bare index, across the two.
    survey: dict[str, object] = {
        "rotational": 0,
        "positioner_motion": 0,
        "unknown": 0,
        "total": 0,
        "unresolved": [],
    }
    unresolved = survey["unresolved"]
    assert isinstance(unresolved, list)
    for label, frame in frames:
        frame_df = cast("pd.DataFrame", frame)
        for index, (_, row) in enumerate(frame_df.iterrows()):
            try:
                result = classify_rotational_event(dict(row))
                classification = result.classification
            except Exception:
                classification = "unknown"
                result = None
            survey["total"] = int(cast(int, survey["total"])) + 1
            if classification in survey:
                survey[classification] = int(cast(int, survey[classification])) + 1
            else:
                survey["unknown"] = int(cast(int, survey["unknown"])) + 1
            needs_attention = classification in ("positioner_motion", "unknown") or (
                classification == "rotational"
                and (result is None or not result.usable_endpoints)
            )
            if needs_attention:
                unresolved.append(
                    (
                        label,
                        index,
                        classification,
                        list(result.reason_codes) if result is not None else ["unclassified"],
                    )
                )
    return survey


def _patch_tqdm(progress_cb, total: int) -> Callable[[], None]:
    """Monkey-patch tqdm so dose calculation progress reaches the UI.

    The dose loop advances the bar one unit per finished event, with
    rotational-envelope events reporting fractional per-candidate progress in
    between. Completed events render as ``Event k / total``; while an envelope
    event is mid-flight the bar sits between integers and the label gains a
    ``(rotational poses NN%)`` suffix. The fraction forwarded to
    *progress_cb* is ``n / total`` clamped to ``[0, 1]``.

    Returns a callable that reinstates the original ``tqdm.update``; callers
    must invoke it when the run ends, or each later run wraps the previous
    run's hook and fires its stale callback too. A no-op if patching failed.
    """
    try:
        import tqdm as tqdm_module

        original_update = tqdm_module.tqdm.update

        def new_update(self, n=1):
            """tqdm update hook that forwards fractional progress to *progress_cb*."""
            original_update(self, n)
            if total > 0:
                position = self.n
                if isclose(position, round(position), rel_tol=0.0, abs_tol=1e-9):
                    label = f"Event {round(position)} / {total}"
                else:
                    completed = int(position)
                    percent = int((position - completed) * 100)
                    label = f"Event {completed} / {total} (rotational poses {percent}%)"
                progress_cb(min(max(position / total, 0.0), 1.0), label)

        tqdm_module.tqdm.update = new_update  # type: ignore[method-assign]
    except Exception as exc:
        safe_error_event(_gui_logger, "progress_hook", exc, level=logging.DEBUG)
        return lambda: None

    def restore() -> None:
        # Only unwind our own hook: if another patch was layered on top since,
        # clobbering it would strip that run's hook or reinstall a stale one.
        if tqdm_module.tqdm.update is new_update:
            tqdm_module.tqdm.update = original_update  # type: ignore[method-assign]

    return restore


def get_example_rdsr_files() -> list[Path]:
    """Return list of bundled example RDSR .dcm files."""
    from guiskindose import get_path_to_example_rdsr_files

    rdsr_dir = get_path_to_example_rdsr_files()
    return sorted(rdsr_dir.glob("*.dcm"))


def get_example_tabular_files() -> list[Path]:
    """Return list of bundled synthetic tabular example .csv files."""
    from guiskindose import get_path_to_example_tabular_files

    return sorted(get_path_to_example_tabular_files().glob("*.csv"))


def get_human_mesh_names(
    *,
    phantom_data_dir: Path | None = None,
    user_library_dir: Path | None = None,
) -> list[str]:
    """Return installed human mesh names (full-resolution clinical stems only)."""
    from guiskindose.phantom_library import default_user_library_dir, installed_full_clinical_stems
    from guiskindose.phantom_mesh_names import package_phantom_data_dir

    shipped = (phantom_data_dir or package_phantom_data_dir()).resolve()
    library = user_library_dir if user_library_dir is not None else default_user_library_dir()
    return installed_full_clinical_stems(shipped_dir=shipped, user_library_dir=library)


def mesh_stem_is_installed(
    stem: str,
    *,
    phantom_data_dir: Path | None = None,
    user_library_dir: Path | None = None,
) -> bool:
    """True when *stem* resolves to an STL in the shipped tree or user library."""
    from guiskindose.phantom_library import (
        default_user_library_dir,
        shipped_mesh_stl_path,
        user_library_mesh_stl_path,
    )
    from guiskindose.phantom_mesh_names import package_phantom_data_dir, resolve_human_mesh_stem

    try:
        canonical = resolve_human_mesh_stem(stem)
    except ValueError:
        return False
    shipped_dir = (phantom_data_dir or package_phantom_data_dir()).resolve()
    library_dir = user_library_dir if user_library_dir is not None else default_user_library_dir()
    from guiskindose.phantom_mesh_names import DEMO_HUMAN_MESHES

    if canonical in DEMO_HUMAN_MESHES:
        return shipped_mesh_stl_path(canonical, shipped_dir=shipped_dir) is not None
    if shipped_mesh_stl_path(canonical, shipped_dir=shipped_dir) is not None:
        return True
    if library_dir is None:
        return False
    return user_library_mesh_stl_path(canonical, user_library_dir=library_dir.resolve()) is not None


def get_human_mesh_options(
    *,
    include_demos: bool | None = None,
    phantom_data_dir: Path | None = None,
    user_library_dir: Path | None = None,
) -> dict[str, str]:
    """Return NiceGUI ``ui.select`` options as ``{stem: display_label}``.

    Dict **keys** are the bound values (canonical file stems under ``phantom_data/``).
    Dict **values** are display labels. Insertion order follows the naming-plan
    clinical sort key, then an optional non-selectable Demo section sentinel,
    then demo stems when enabled. ``GUI_HIDDEN_HUMAN_MESHES`` are never listed.

    ``include_demos`` defaults to ``show_demo_phantoms_enabled()`` (env /
    repo-local JSON / home ``gui.json``; default off). Do not invert to
    label→stem — that would bind
    the label string into ``state.human_mesh`` and break STL paths.
    """
    from guiskindose.phantom_mesh_names import _CLINICAL_SORT_ORDER, _PREVIEW_REDUCED_SUFFIXES

    from .ui_copy import copy_text
    from .window_prefs import show_demo_phantoms_enabled

    if include_demos is None:
        include_demos = show_demo_phantoms_enabled()

    catalog_stems = [
        stem
        for stem in _CLINICAL_SORT_ORDER
        if not any(stem.endswith(suffix) for suffix in _PREVIEW_REDUCED_SUFFIXES)
    ]
    clinical = sort_clinical_mesh_stems(catalog_stems)
    not_installed_suffix = copy_text("settings.phantom_catalog.not_installed_suffix")
    options: dict[str, str] = {}
    for stem in clinical:
        label = human_mesh_display_label(stem)
        if not mesh_stem_is_installed(stem, phantom_data_dir=phantom_data_dir, user_library_dir=user_library_dir):
            label = f"{label}{not_installed_suffix}"
        options[stem] = label
    demos = []
    if include_demos:
        for stem in sorted(DEMO_HUMAN_MESHES):
            if mesh_stem_is_installed(stem, phantom_data_dir=phantom_data_dir, user_library_dir=user_library_dir):
                demos.append(stem)
    if demos:
        options[DEMO_MESH_SECTION_KEY] = DEMO_MESH_SECTION_LABEL
        for stem in demos:
            options[stem] = human_mesh_display_label(stem)
    return options


def canonicalize_human_mesh_selection(stem: str, mesh_options: dict[str, str]) -> str:
    """Map a saved/legacy stem to a selectable canonical option key.

    Resolves aliases first. When the saved stem is missing from ``mesh_options``,
    never return an uninstalled clinical mesh: prefer ``hudfrid`` or ``adult_male``
    when installed, else the first installed clinical entry, else the first option.
    """
    canonical = resolve_human_mesh_stem(stem or "")
    if (
        canonical in mesh_options
        and canonical != DEMO_MESH_SECTION_KEY
        and mesh_stem_is_installed(canonical)
    ):
        return canonical
    for preferred in ("hudfrid", "adult_male"):
        if preferred in mesh_options and mesh_stem_is_installed(preferred):
            return preferred
    for key in mesh_options:
        if key != DEMO_MESH_SECTION_KEY and mesh_stem_is_installed(key):
            return key
    return next((k for k in mesh_options if k != DEMO_MESH_SECTION_KEY), "hudfrid")


def _fun_manifest_torso_override(mesh_name: str) -> tuple[tuple[float, float] | None, float | None]:
    """Optional ``torso_z_fraction_range`` / ``baseline_torso_width_cm`` from the fun manifest."""
    if not _FUN_MESH_MANIFEST_PATH.is_file():
        return None, None
    try:
        import json

        data = json.loads(_FUN_MESH_MANIFEST_PATH.read_text(encoding="utf-8"))
        entry = data.get("meshes", {}).get(resolve_human_mesh_stem(mesh_name), {})
        if not entry:
            entry = data.get("meshes", {}).get(mesh_name, {})
    except Exception:
        return None, None
    band = entry.get("torso_z_fraction_range")
    band_tuple: tuple[float, float] | None = None
    if isinstance(band, (list, tuple)) and len(band) == 2:
        band_tuple = (float(band[0]), float(band[1]))
    width = entry.get("baseline_torso_width_cm")
    width_val = float(width) if width is not None else None
    return band_tuple, width_val


def _cache_mesh_baseline_measurements(mesh_name: str) -> None:
    """Load and cache full extents plus the below-arms torso-width measurement."""
    mesh_name = resolve_human_mesh_stem(mesh_name)
    if mesh_name in _MESH_EXTENT_CACHE and mesh_name in _MESH_TORSO_WIDTH_CACHE:
        return

    from guiskindose.phantom_mesh_names import HumanMeshNotInstalledError, resolve_human_mesh_stl_path

    try:
        phantom_path = resolve_human_mesh_stl_path(mesh_name, phantom_data_dir=_PHANTOM_DATA_DIR)
    except (ValueError, OSError, HumanMeshNotInstalledError):
        phantom_path = None
    if phantom_path is None or not phantom_path.exists():
        _MESH_EXTENT_CACHE[mesh_name] = (0.0, 0.0, 0.0)
        _MESH_TORSO_WIDTH_CACHE[mesh_name] = 0.0
        return

    try:
        mesh_data = stl_mesh.Mesh.from_file(str(phantom_path))
        verts = mesh_data.vectors.reshape(-1, 3)
        if verts.size == 0:
            raise ValueError("STL contains no triangles")
        extents = (
            float(verts[:, 0].max() - verts[:, 0].min()),
            float(verts[:, 1].max() - verts[:, 1].min()),
            float(verts[:, 2].max() - verts[:, 2].min()),
        )
        z_min = float(verts[:, 2].min())
        z_span = extents[2]
        if isclose(z_span, 0.0, abs_tol=_ZERO_LONGITUDINAL_SPAN_TOLERANCE_CM):
            raise ValueError("STL has no longitudinal extent")

        band_override, width_override = _fun_manifest_torso_override(mesh_name)
        if width_override is not None and width_override > 0.0:
            torso_width = float(width_override)
        else:
            band_start, band_end = band_override or _TORSO_WIDTH_Z_FRACTION_RANGE
            torso_low = z_min + z_span * band_start
            torso_high = z_min + z_span * band_end
            torso_points = verts[(verts[:, 2] >= torso_low) & (verts[:, 2] <= torso_high), 0]
            if torso_points.size == 0:
                raise ValueError("STL has no vertices in the torso-width band")
            torso_width = float(torso_points.max() - torso_points.min())
    except Exception as exc:
        safe_error_event(_gui_logger, "phantom_mesh_measurement", exc, level=logging.WARNING)
        extents = (0.0, 0.0, 0.0)
        torso_width = 0.0

    _MESH_EXTENT_CACHE[mesh_name] = extents
    _MESH_TORSO_WIDTH_CACHE[mesh_name] = torso_width


def get_mesh_baseline_extents(mesh_name: str) -> tuple[float, float, float]:
    """Return (left-right, AP, superior-inferior) extents in cm for the unscaled mesh.

    Each extent is ``max - min`` along axis 0/1/2 of the STL vertex array,
    matching the column order used by ``_apply_human_scale`` in
    ``phantom_class.py`` and the archived PATIENT_SIZE_SCALING_PLAN.

    Corrupt or unreadable STLs return ``(0.0, 0.0, 0.0)`` so the GUI can render
    ``—`` without retrying a broken read on every refresh.
    """
    _cache_mesh_baseline_measurements(mesh_name)
    return _MESH_EXTENT_CACHE[mesh_name]


def get_mesh_baseline_torso_width(mesh_name: str) -> float:
    """Return the unscaled left-right torso width in cm, excluding T-pose arms.

    The width is the maximum lateral span in the 20–65% head-foot band,
    measured from the feet toward the head. This spans the torso while omitting
    the shoulder/arm region of shipped T-pose meshes. It is a display metric;
    ``scale_lat`` still scales the entire mesh along its lateral axis.
    """
    _cache_mesh_baseline_measurements(mesh_name)
    return _MESH_TORSO_WIDTH_CACHE[mesh_name]
