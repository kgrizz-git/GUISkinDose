"""Human-mesh ``calculate_dose`` smoke: shipped meshes, scaling, and finite PSD.

Uses the fast Siemens AXIOM-Artis example on the cylinder-resolution settings so
the whole file stays well under the 15 s budget (measured ~1 s).
"""

from __future__ import annotations

import math
from typing import Any

import pytest

from guiskindose import get_path_to_example_rdsr_files, load_settings_example_json
from guiskindose.main import main
from guiskindose.phantom_mesh_names import resolve_human_mesh_stl_path
from guiskindose.settings import PyskindoseSettings

_RDSR = get_path_to_example_rdsr_files() / "siemens_axiom_artis.dcm"
_ARMS_DOWN = "adult_male_arms_down"


def _settings(mesh: str, scales: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> PyskindoseSettings:
    base = load_settings_example_json()
    base["mode"] = "calculate_dose"
    base["phantom"]["model"] = "human"
    base["phantom"]["human_mesh"] = mesh
    base["phantom"]["scale_lat"], base["phantom"]["scale_ap"], base["phantom"]["scale_lon"] = scales
    base["plot"]["plot_dosemap"] = False
    base["plot"]["notebook_mode"] = False
    return PyskindoseSettings(settings=base, output_format="dict")


def _dose(mesh: str, scales: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> dict[str, Any]:
    result = main(file_path=str(_RDSR), settings=_settings(mesh, scales))
    assert isinstance(result, dict)
    return result


def test_arms_down_mesh_is_shipped() -> None:
    assert resolve_human_mesh_stl_path(_ARMS_DOWN).is_file()


@pytest.mark.parametrize("mesh", ["hudfrid", _ARMS_DOWN])
def test_human_mesh_calculate_dose_is_finite(mesh: str) -> None:
    result = _dose(mesh)

    assert math.isfinite(float(result["psd"]))
    assert float(result["psd"]) > 0
    assert len(result["dose_map"]) > 0


def test_meshes_have_distinct_resolution() -> None:
    """Different shipped meshes produce different skin-cell counts."""
    assert len(_dose("hudfrid")["dose_map"]) != len(_dose(_ARMS_DOWN)["dose_map"])


def test_directional_scaling_changes_geometry_and_dose() -> None:
    baseline = _dose("hudfrid")
    scaled = _dose("hudfrid", (1.2, 0.8, 1.1))

    assert len(scaled["dose_map"]) != len(baseline["dose_map"])
    assert float(scaled["psd"]) != pytest.approx(float(baseline["psd"]))
    assert math.isfinite(float(scaled["psd"]))
    assert float(scaled["psd"]) > 0
