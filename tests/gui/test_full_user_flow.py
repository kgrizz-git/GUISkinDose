"""One full User-simulation flow: load → calculate → results → export.

Complements the handler-level tests: this drives the real widgets with the
Siemens AXIOM-Artis example (a positive-PSD case) and a real dose calculation,
then captures the Export tab's JSON save path into a temp directory.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from pathlib import Path

import pytest
from nicegui.testing import User

import guiskindose.gui.app as gui_app
from guiskindose.gui.state import state
from guiskindose.gui.tabs import export as export_tab

pytest.importorskip("nicegui")

pytestmark = pytest.mark.nicegui_main_file("tests/gui/nicegui_main.py")

_SIEMENS_EXAMPLE = "siemens_axiom_artis.dcm"
_CALCULATE_TAB = "6 · Calculate"
_EXPORT_TAB = "8 · Export"


async def _wait_for(predicate: Callable[[], bool], timeout: float = 20.0) -> None:
    """Yield to the event loop until ``predicate`` is true (or fail)."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        if predicate():
            return
        await asyncio.sleep(0.1)
    raise AssertionError("condition not met before timeout")


@pytest.mark.asyncio
async def test_load_calculate_results_and_export(user: User, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(gui_app, "is_onboarding_dismissed", lambda: True)
    monkeypatch.setattr(gui_app, "is_intended_use_acknowledged", lambda: True)

    await user.open("/")
    user.find(marker="example-select").click()
    await user.should_see(_SIEMENS_EXAMPLE, retries=20)
    user.find(_SIEMENS_EXAMPLE).click()
    await user.should_see("EVENTS", retries=50)

    # Pre-calculation prompts are separate flows; suppress them for this run.
    state.below_floor_prompt_suppressed = True
    state.rotational_prompt_suppressed = True
    state.kerma_meter_enable = False

    user.find(_CALCULATE_TAB).click()
    await user.should_see("Run Dose Calculation", retries=30)
    user.find("▶  Run Calculation").click()

    await _wait_for(lambda: state.calculation_done)
    assert state.psd is not None
    assert state.psd > 0
    await user.should_see(f"PSD: {state.psd:.2f} mGy", retries=30)

    saved = tmp_path / "gui_results.json"

    async def fake_save_path(_default_name: str, _extension: str) -> str:
        return str(saved)

    monkeypatch.setattr(export_tab, "_get_save_path", fake_save_path)
    user.find(_EXPORT_TAB).click()
    await user.should_see("Download JSON", retries=30)
    user.find("Download JSON").click()

    await _wait_for(saved.exists)
    payload = json.loads(saved.read_text(encoding="utf-8"))
    assert payload["psd"] > 0
    assert "intended_use" in payload
