"""Tests for GUI helper functions."""

from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest
from stl import mesh as stl_mesh

from guiskindose.gui import helpers
from guiskindose.gui.state import AppState


@pytest.fixture(autouse=True)
def _clear_mesh_extent_cache() -> None:
    helpers._MESH_EXTENT_CACHE.clear()
    helpers._MESH_TORSO_WIDTH_CACHE.clear()


def test_get_mesh_baseline_extents_caches_successful_read(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "sample.stl").write_text("solid placeholder\nendsolid placeholder\n")
    monkeypatch.setattr(helpers, "_PHANTOM_DATA_DIR", tmp_path)

    class FakeMesh:
        vectors = np.array(
            [
                [[0.0, 2.0, -3.0], [10.0, 5.0, 1.0], [4.0, 8.0, 7.0]],
                [[-2.0, 3.0, -1.0], [5.0, 11.0, 2.0], [1.0, 6.0, 9.0]],
            ]
        )

    calls = 0

    def fake_from_file(_path: str) -> FakeMesh:
        nonlocal calls
        calls += 1
        return FakeMesh()

    # The Results tab may still render a placeholder on an IO worker. Exercise
    # a real STL read in the same process while the helper's loader is mocked.
    preview_path = tmp_path / "preview.stl"
    preview_path.write_text(
        "solid synthetic\n"
        "facet normal 0 0 1\n"
        "outer loop\n"
        "vertex 0 0 0\n"
        "vertex 1 0 0\n"
        "vertex 0 1 0\n"
        "endloop\n"
        "endfacet\n"
        "endsolid synthetic\n",
        encoding="ascii",
    )

    # Patch the helper's imported module binding, not the shared numpy-stl
    # class that Phantom._load_human_mesh uses on a background worker.
    monkeypatch.setattr(helpers, "stl_mesh", SimpleNamespace(Mesh=SimpleNamespace(from_file=fake_from_file)))

    assert helpers.get_mesh_baseline_extents("sample") == (12.0, 9.0, 12.0)
    assert helpers.get_mesh_baseline_torso_width("sample") == pytest.approx(5.0)
    assert helpers.get_mesh_baseline_extents("sample") == (12.0, 9.0, 12.0)
    assert calls == 1
    preview_mesh = stl_mesh.Mesh.from_file(str(preview_path))
    assert preview_mesh.normals.shape == (1, 3)
    np.testing.assert_allclose(preview_mesh.vectors, [[[0, 0, 0], [1, 0, 0], [0, 1, 0]]])
    assert calls == 1


@pytest.mark.parametrize("mesh_name", ["nonsense", ""])
def test_get_mesh_baseline_extents_caches_unknown_or_empty_mesh(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    mesh_name: str,
) -> None:
    monkeypatch.setattr(helpers, "_PHANTOM_DATA_DIR", tmp_path)

    assert helpers.get_mesh_baseline_extents(mesh_name) == (0.0, 0.0, 0.0)
    assert helpers._MESH_EXTENT_CACHE[mesh_name] == (0.0, 0.0, 0.0)
    assert helpers.get_mesh_baseline_torso_width(mesh_name) == pytest.approx(0.0)


def test_get_mesh_baseline_extents_handles_corrupt_stl(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "broken.stl").write_text("not an stl")
    monkeypatch.setattr(helpers, "_PHANTOM_DATA_DIR", tmp_path)
    messages: list[str] = []

    class _Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            messages.append(record.getMessage())

    handler = _Capture(level=logging.WARNING)
    helpers._gui_logger.addHandler(handler)
    try:
        assert helpers.get_mesh_baseline_extents("broken") == (0.0, 0.0, 0.0)
    finally:
        helpers._gui_logger.removeHandler(handler)

    assert helpers._MESH_EXTENT_CACHE["broken"] == (0.0, 0.0, 0.0)
    assert helpers._MESH_TORSO_WIDTH_CACHE["broken"] == pytest.approx(0.0)
    text = "\n".join(messages)
    # Trailing paren dropped so the assertion tolerates the value-free
    # " at <path>:<lineno> in <func>" location suffix safe_error_event adds.
    assert "phantom_mesh_measurement failed (error_type=ValueError" in text
    assert "not an stl" not in text


@pytest.mark.parametrize(
    "mesh_name",
    [
        "adult_female",
        "adult_male",
        "hudfrid",
        "junior_female",
        "junior_male",
        "senior_female",
        "senior_male",
    ],
)
def test_get_mesh_baseline_extents_returns_positive_axis_ordered_values(mesh_name: str) -> None:
    extents = helpers.get_mesh_baseline_extents(mesh_name)

    assert len(extents) == 3
    assert all(extent > 0.0 for extent in extents)
    assert extents == helpers._MESH_EXTENT_CACHE[mesh_name]


@pytest.mark.parametrize(
    ("mesh_name", "expected_width_cm"),
    [
        ("adult_female", 36.4560),
        ("adult_male", 35.5347),
        ("hudfrid", 35.3116),
        ("junior_female", 26.7856),
        ("junior_male", 27.1393),
        ("senior_female", 36.8931),
        ("senior_male", 36.1996),
    ],
)
def test_get_mesh_baseline_torso_width_excludes_t_pose_arms(mesh_name: str, expected_width_cm: float) -> None:
    torso_width = helpers.get_mesh_baseline_torso_width(mesh_name)

    assert torso_width == pytest.approx(expected_width_cm, abs=0.0001)
    assert torso_width < helpers.get_mesh_baseline_extents(mesh_name)[0]


def test_run_calculation_returns_sanitized_error() -> None:
    st = AppState()
    st.rdsr_df = pd.DataFrame({"kVp": [80], "mAs": [1.0]})

    sensitive_msg = "SECRET_PATIENT_DATA_12345"
    messages: list[str] = []

    class _Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            messages.append(record.getMessage())

    handler = _Capture(level=logging.ERROR)
    helpers._gui_logger.addHandler(handler)
    try:
        with patch(
            "guiskindose.analyze_data.analyze_data",
            side_effect=ValueError(sensitive_msg),
        ):
            ok, message = helpers.run_calculation(st)
    finally:
        helpers._gui_logger.removeHandler(handler)

    assert ok is False
    assert message == "Calculation failed. No source details were written to diagnostics."
    diagnostic_text = "\n".join(messages)
    assert "dose_calculation failed (error_type=ValueError" in diagnostic_text
    assert sensitive_msg not in message
    assert sensitive_msg not in diagnostic_text
