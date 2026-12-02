"""Patient-offset and table-origin handler helpers for the GUI.

Extracted from helpers.py to keep file sizes under the CI line cap. Covers global
offset reset/sync on load, preview offset resolution, and table-origin staging.
"""

from __future__ import annotations

from .page_context import PageContext
from .state import AppState, reset_results, state


def reset_global_offsets_on_new_load(app_state: AppState) -> None:
    """Zero global patient offsets and coordinate flags before a fresh file load."""
    app_state.d_lon = 0.0
    app_state.d_ver = 0.0
    app_state.d_lat = 0.0
    app_state.swap_lat_lon = False
    app_state.flip_ap1 = False
    app_state.flip_ap2 = False


def restore_globals_from_exam_meta(app_state: AppState, meta0: dict) -> None:
    """Restore global offset and coordinate flags from the sole remaining exam meta."""
    app_state.normalization_method = str(meta0.get("normalization_method", "Unknown"))
    app_state.swap_lat_lon = bool(meta0.get("swap_lat_lon", False))
    app_state.flip_ap1 = bool(meta0.get("flip_ap1", False))
    app_state.flip_ap2 = bool(meta0.get("flip_ap2", False))
    app_state.d_lon = float(meta0.get("d_lon", 0.0))
    app_state.d_ver = float(meta0.get("d_ver", 0.0))
    app_state.d_lat = float(meta0.get("d_lat", 0.0))


def sync_single_exam_globals_from_meta(app_state: AppState) -> None:
    """Mirror staged per-exam geometry into globals for single-exam calculation.

    Called only when a run-config pending slot is consumed on load (see
    ``exam_loaders``). This is the reverse of
    ``run_state._sync_single_exam_couplings``, which runs after
    ``apply_run_state`` and copies globals into ``meta[0]`` so user edits win
    until the next import. End-to-end: document globals at import → staged
    per-exam meta at load → globals on user edit.

    Does not touch ``normalization_method`` (display fields are set separately
    on the load path).
    """
    if len(app_state.loaded_exam_meta) != 1:
        return
    meta0 = app_state.loaded_exam_meta[0]
    app_state.swap_lat_lon = bool(meta0.get("swap_lat_lon", False))
    app_state.flip_ap1 = bool(meta0.get("flip_ap1", False))
    app_state.flip_ap2 = bool(meta0.get("flip_ap2", False))
    app_state.d_lon = float(meta0.get("d_lon", 0.0))
    app_state.d_ver = float(meta0.get("d_ver", 0.0))
    app_state.d_lat = float(meta0.get("d_lat", 0.0))


def sync_global_patient_offset_to_single_exam_meta(app_state: AppState) -> None:
    """Mirror global patient offset into meta[0] when only one exam is loaded."""
    if len(app_state.loaded_exams) == 1 and app_state.loaded_exam_meta:
        m = app_state.loaded_exam_meta[0]
        m["d_lon"] = app_state.d_lon
        m["d_ver"] = app_state.d_ver
        m["d_lat"] = app_state.d_lat


def offset_seeds_for_new_exams() -> tuple[float, float, float]:
    """Return the patient offset for an exam this load creates.

    Offsets belong to each exam. The default is ``(0, 0, 0)``. A newly added
    exam uses that default whether the session was empty or already held other
    exams, and whether the file contains one study or several. Slider positions
    from before any exam was loaded are not copied forward, and neither are
    offsets already stored on other exams. Callers that consume a staged
    run-config entry ignore this seed and use the entry. Re-parse of a matched
    exam keeps the offset stored on that exam instead of this default.
    """
    return (0.0, 0.0, 0.0)


def reconcile_single_exam_offsets_after_load(
    app_state: AppState, *, from_staged_entry: bool
) -> None:
    """Keep single-exam globals and ``meta[0]`` patient offsets in lockstep after load.

    Fresh loads zero the globals via ``reset_global_offsets_on_new_load``.
    A new exam's meta already starts at zero. This copy keeps a lone exam's
    meta equal to the globals the single-exam calculation reads.

    - Staged pending slot: meta wins → copy into globals.
    - Multi→single re-parse collapse (caller sets ``from_staged_entry``): meta
      wins → copy into globals. Per-exam offsets lived only in meta while the
      session was multi-exam; globals were left at 0 and must not wipe the
      matched preserved offset after the sheet/schema collapses to one exam.
    - Ordinary single-exam load or re-parse: globals win → copy into meta.
      Re-parse does not reset globals, so a lone exam keeps the offset the
      slider is showing.
    - Multi-exam loads: no-op. New exams stay at the default. A re-parse keeps
      each matched exam's stored offset, and multi-exam calculation reads meta.
    """
    if len(app_state.loaded_exam_meta) != 1:
        return
    if from_staged_entry:
        sync_single_exam_globals_from_meta(app_state)
    else:
        sync_global_patient_offset_to_single_exam_meta(app_state)


def reconcile_offsets_after_tabular_load(
    app_state: AppState,
    *,
    replace_existing: bool,
    prior_exams_for_path: int,
    from_staged_entry: bool,
    prefer_meta: bool,
) -> None:
    """Keep globals and meta in step when a tabular load leaves one exam.

    Staged entries, multi→single collapses, and a lone re-parse that lands on a
    different known study keep meta as authority: multi-exam sessions store
    offsets only in meta, while globals stay at 0. An ordinary single-exam
    re-parse of the same study keeps the slider globals as authority.
    """
    if app_state.is_multi_exam:
        return
    collapsed_to_single = replace_existing and prior_exams_for_path > 1
    reconcile_single_exam_offsets_after_load(
        app_state, from_staged_entry=from_staged_entry or collapsed_to_single or prefer_meta
    )


def active_exam_index_for_offsets(app_state: AppState) -> int:
    """0-based exam index used for Geometry patient-offset read/write."""
    if app_state.is_multi_exam and app_state.active_exam_index is not None:
        return app_state.active_exam_index
    return 0


def read_patient_offset_value(
    app_state: AppState,
    attr: str,
    active_index: int | None = None,
) -> float:
    """Read one patient-offset axis from per-exam meta (multi) or globals (single)."""
    idx = active_index if active_index is not None else active_exam_index_for_offsets(app_state)
    if app_state.is_multi_exam and idx < len(app_state.loaded_exam_meta):
        return float(app_state.loaded_exam_meta[idx].get(attr, 0.0))
    return float(getattr(app_state, attr))


def bump_per_exam_offsets_version(app_state: AppState) -> None:
    """Invalidate Calculate/Settings summaries that depend on per-exam offset meta."""
    app_state.per_exam_offsets_version += 1


def apply_patient_offset_slider_tick(app_state: AppState, attr: str, value: float) -> None:
    """Geometry slider tick: write meta[active] in multi-exam, globals + meta[0] in single."""
    if app_state.is_multi_exam:
        idx = active_exam_index_for_offsets(app_state)
        if idx < len(app_state.loaded_exam_meta):
            app_state.loaded_exam_meta[idx][attr] = float(value)
    else:
        setattr(app_state, attr, float(value))
        sync_global_patient_offset_to_single_exam_meta(app_state)
    bump_per_exam_offsets_version(app_state)


def reset_patient_offset_for_active(app_state: AppState) -> None:
    """Zero patient offset for the active exam (multi) or globals + meta[0] (single)."""
    if app_state.is_multi_exam:
        idx = active_exam_index_for_offsets(app_state)
        if idx < len(app_state.loaded_exam_meta):
            m = app_state.loaded_exam_meta[idx]
            m["d_lon"] = 0.0
            m["d_ver"] = 0.0
            m["d_lat"] = 0.0
    else:
        app_state.d_lon = 0.0
        app_state.d_ver = 0.0
        app_state.d_lat = 0.0
        sync_global_patient_offset_to_single_exam_meta(app_state)
    bump_per_exam_offsets_version(app_state)


def on_global_patient_offset_scrub(_ctx: PageContext) -> None:
    """Sync global patient offset changes to single-exam state during a slider scrub."""
    sync_global_patient_offset_to_single_exam_meta(state)
    bump_per_exam_offsets_version(state)


def on_global_patient_offset_change(ctx: PageContext) -> None:
    """Handle completion of a global patient offset change, resetting stale results."""
    on_global_patient_offset_scrub(ctx)
    reset_results()
    ctx.refresh_per_exam()
    ctx.refresh_geometry_preview()
    ctx.refresh_phantom_preview()


def any_table_origin_override(app_state: AppState) -> bool:
    """Check if any loaded exam has a manual table origin override."""
    return any(m.get("table_origin_override") is not None for m in app_state.loaded_exam_meta)
