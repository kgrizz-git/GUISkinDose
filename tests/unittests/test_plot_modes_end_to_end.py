"""End-to-end plot-mode contracts through ``main()``.

Geometry plot modes render for side effect and return nothing. This file
captures the rendered ``go.Figure`` by patching ``go.Figure.show`` (the same
approach as ``test_plotly_config_no_cloud_sharing.py``), asserts the figure
structure including the procedure slider, and covers the structured-output
failure plus the real ``MODE_PLOT_DOSEMAP`` and ``plot.plot_dosemap`` paths.
"""

from __future__ import annotations

import sys
from typing import Any

import plotly.graph_objects as go
import pytest

from guiskindose import constants as c
from guiskindose import get_path_to_example_rdsr_files, load_settings_example_json
from guiskindose.main import main
from guiskindose.settings import PyskindoseSettings

_RDSR = get_path_to_example_rdsr_files() / "siemens_axiom_artis.dcm"
_EVENTS = 21
_GEOMETRY_MODES = [c.MODE_PLOT_SETUP, c.MODE_PLOT_EVENT, c.MODE_PLOT_PROCEDURE]
analyze_module = sys.modules["guiskindose.analyze_data"]


def _settings(mode: str, output_format: str = "html", *, plot_dosemap: bool = False) -> PyskindoseSettings:
    base = load_settings_example_json()
    base["mode"] = mode
    base["phantom"]["model"] = "cylinder"
    base["plot"]["plot_dosemap"] = plot_dosemap
    base["plot"]["notebook_mode"] = False
    return PyskindoseSettings(settings=base, output_format=output_format)


@pytest.fixture
def captured(monkeypatch: pytest.MonkeyPatch) -> tuple[list[go.Figure], list[dict[str, Any]]]:
    figures: list[go.Figure] = []
    configs: list[dict[str, Any]] = []

    def capture(self: go.Figure, *args: Any, **kwargs: Any) -> None:
        figures.append(self)
        configs.append(kwargs.get("config", {}))

    monkeypatch.setattr(go.Figure, "show", capture)
    return figures, configs


@pytest.mark.parametrize("mode", _GEOMETRY_MODES)
def test_geometry_modes_render_one_figure_and_return_none(
    mode: str, captured: tuple[list[go.Figure], list[dict[str, Any]]]
) -> None:
    figures, configs = captured

    assert main(file_path=str(_RDSR), settings=_settings(mode)) is None

    assert len(figures) == 1
    figure = figures[0]
    assert figure.data, "geometry figure has no traces"
    assert len(configs) == 1
    assert configs[0].get("showSendToCloud") is False
    if mode == c.MODE_PLOT_PROCEDURE:
        assert len(figure.layout.sliders) == 1
        assert len(figure.layout.sliders[0].steps) == _EVENTS
    else:
        assert not figure.layout.sliders


@pytest.mark.parametrize("mode", _GEOMETRY_MODES)
def test_geometry_modes_raise_for_dict_output(
    mode: str, captured: tuple[list[go.Figure], list[dict[str, Any]]]
) -> None:
    settings = _settings(mode, "dict")
    rdsr = str(_RDSR)
    with pytest.raises(RuntimeError, match="Dose calculation did not produce output"):
        main(file_path=rdsr, settings=settings)
    # The geometry render still happened before the structured-output failure.
    assert captured[0]


def test_geometry_mode_raises_for_json_output(captured: tuple[list[go.Figure], list[dict[str, Any]]]) -> None:
    settings = _settings(c.MODE_PLOT_SETUP, "json")
    rdsr = str(_RDSR)
    with pytest.raises(RuntimeError, match="Dose calculation did not produce output"):
        main(file_path=rdsr, settings=settings)
    assert captured[0]


def test_plot_dosemap_mode_returns_dose_output_in_dict(
    captured: tuple[list[go.Figure], list[dict[str, Any]]],
) -> None:
    result = main(file_path=str(_RDSR), settings=_settings(c.MODE_PLOT_DOSEMAP, "dict"))

    assert isinstance(result, dict)
    assert float(result["psd"]) > 0
    assert result["dose_map"]
    # dict output returns before the dose-map plot is created.
    assert captured[0] == []


def test_plot_dosemap_mode_renders_dose_map_in_html(
    captured: tuple[list[go.Figure], list[dict[str, Any]]],
) -> None:
    figures, configs = captured

    assert main(file_path=str(_RDSR), settings=_settings(c.MODE_PLOT_DOSEMAP, "html", plot_dosemap=True)) is None

    assert len(figures) == 1
    assert figures[0].data
    assert len(configs) == 1
    assert configs[0].get("showSendToCloud") is False


def test_plot_dosemap_boolean_controls_html_dose_map(
    captured: tuple[list[go.Figure], list[dict[str, Any]]],
) -> None:
    figures, configs = captured

    main(file_path=str(_RDSR), settings=_settings(c.MODE_CALCULATE_DOSE, plot_dosemap=False))
    assert figures == []

    main(file_path=str(_RDSR), settings=_settings(c.MODE_CALCULATE_DOSE, plot_dosemap=True))
    assert len(figures) == 1
    assert figures[0].data
    assert len(configs) == 1
    assert configs[0].get("showSendToCloud") is False


def test_plot_dosemap_boolean_is_skipped_for_dict_output(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(analyze_module, "create_dose_map_plot", lambda **kwargs: calls.append(kwargs))

    result = main(file_path=str(_RDSR), settings=_settings(c.MODE_CALCULATE_DOSE, "dict", plot_dosemap=True))

    assert isinstance(result, dict)
    assert calls == []
