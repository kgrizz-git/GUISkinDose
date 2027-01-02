"""Regression: SID / DSIRP changes must recompute geometry and per-event k_isq.

Critical bug hunt 2026-01-02: ``check_new_geometry`` omitted source distances, so an
SID-only change reused the prior hits/``k_isq``. Independently,
``perform_calculations_for_new_geometries`` passed ``DSIRP[0]`` into
``calculate_k_isq`` even when later events had a different SID, silently wrong-scaling
IRP kerma by ``(DSIRP[0]/DSIRP[event])**2``.
"""

from __future__ import annotations

import numpy as np
import pytest

from guiskindose import load_settings_example_json
from guiskindose.beam_class import Beam
from guiskindose.calculate_dose.calculate_dose import calculate_dose
from guiskindose.corrections import calculate_k_isq
from guiskindose.geom_calc import check_new_geometry
from guiskindose.helpers.calculate_rotation_matrices import calculate_rotation_matrices
from guiskindose.helpers.read_and_normalize_rdsr_data import read_and_normalise_rdsr_data
from guiskindose.phantom_class import Phantom
from guiskindose.settings import PyskindoseSettings

_SIEMENS = "src/guiskindose/example_data/RDSR/siemens_axiom_artis.dcm"
_SID_DELTA_CM = 20.0


def _settings() -> PyskindoseSettings:
    settings = PyskindoseSettings(settings=load_settings_example_json())
    settings.mode = "calculate_dose"
    settings.phantom.model = "plane"
    return settings


def _two_event_frame(*, sid_delta_cm: float, angle_delta_deg: float = 0.0):
    settings = _settings()
    frame = read_and_normalise_rdsr_data(_SIEMENS, settings).iloc[:2].copy().reset_index(drop=True)
    for col in ("Tx", "Ty", "Tz", "FS_lat", "FS_long", "Ap1", "Ap2", "Ap3", "At1", "At2", "At3"):
        frame.loc[1, col] = frame.loc[0, col]
    frame = frame.drop(columns=[col for col in ("Rx", "Ry", "Rz") if col in frame.columns])
    frame.loc[1, "DSI"] = float(frame.loc[0, "DSI"]) + sid_delta_cm
    frame.loc[1, "DSD"] = float(frame.loc[0, "DSD"]) + sid_delta_cm
    frame.loc[1, "DID"] = float(frame.loc[1, "DSD"]) - float(frame.loc[1, "DSI"])
    frame.loc[1, "DSIRP"] = float(frame.loc[1, "DSI"]) - 15.0
    if angle_delta_deg:
        frame.loc[1, "Ap1"] = float(frame.loc[0, "Ap1"]) + angle_delta_deg
    frame.loc[0, "K_IRP"] = 50.0
    frame.loc[1, "K_IRP"] = 50.0
    return calculate_rotation_matrices(frame)


def _run_dose(frame):
    settings = _settings()
    dim = settings.phantom.dimension
    table = Phantom(phantom_model="table", phantom_dim=dim)
    pad = Phantom(phantom_model="pad", phantom_dim=dim)
    return calculate_dose(normalized_data=frame.copy(), settings=settings, table=table, pad=pad)


def test_check_new_geometry_detects_sid_only_change() -> None:
    frame = _two_event_frame(sid_delta_cm=_SID_DELTA_CM)
    assert check_new_geometry(frame) == [True, True]


def test_check_new_geometry_still_false_when_sid_unchanged() -> None:
    frame = _two_event_frame(sid_delta_cm=0.0)
    assert check_new_geometry(frame) == [True, False]


def test_sid_only_change_recomputation_matches_angle_changed_path() -> None:
    """SID-only must recompute; PSD stays near the same-SID path that also changes angle."""
    sid_only = _two_event_frame(sid_delta_cm=_SID_DELTA_CM)
    with_angle = _two_event_frame(sid_delta_cm=_SID_DELTA_CM, angle_delta_deg=1.0)
    assert check_new_geometry(sid_only) == [True, True]
    _patient, out_sid, _ = _run_dose(sid_only)
    _patient, out_angle, _ = _run_dose(with_angle)
    psd_sid = float(np.max(out_sid["dose_map"]))
    psd_angle = float(np.max(out_angle["dose_map"]))
    assert psd_sid > 0.0 and psd_angle > 0.0
    assert psd_sid == pytest.approx(psd_angle, rel=0.05)


def test_k_isq_uses_current_event_dsirp_not_row_zero() -> None:
    """Event-1 k_isq must match dref=DSIRP[1], not the (DSIRP[0]/DSIRP[1])**2 wrong scale."""
    frame = _two_event_frame(sid_delta_cm=_SID_DELTA_CM, angle_delta_deg=1.0)
    patient, output, _ = _run_dose(frame)
    hits1 = np.asarray(output["hits"][1], dtype=bool)
    assert hits1.any()
    beam = Beam(data_norm=frame, event=1, plot_setup=False)
    cells = patient.r[hits1]
    d0 = float(frame.DSIRP.iloc[0])
    d1 = float(frame.DSIRP.iloc[1])
    assert d0 != d1
    expected = calculate_k_isq(source=beam.r[0, :], cells=cells, dref=d1)
    wrong = calculate_k_isq(source=beam.r[0, :], cells=cells, dref=d0)
    actual = np.asarray(output["k_isq"][1], dtype=float)
    assert actual == pytest.approx(expected, rel=1e-9, abs=1e-9)
    assert actual != pytest.approx(wrong, rel=1e-3)
    assert float(np.mean(actual) / np.mean(wrong)) == pytest.approx((d1 / d0) ** 2, rel=1e-9)
