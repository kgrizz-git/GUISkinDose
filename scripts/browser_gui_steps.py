"""Shared value-free Playwright steps for GUISkinDose GUI smoke scripts.

Used by the manual source-checkout ``browser_gui_smoke.py`` and the frozen
portable ``portable_gui_e2e.py``. Playwright is imported lazily inside
functions so pytest collection never requires a browser.
"""

from __future__ import annotations

import re
import time
from typing import Any

SIEMENS_EXAMPLE = "siemens_axiom_artis.dcm"
TIMEOUT_MS = 30_000
CALCULATE_TIMEOUT_MS = 60_000
MENU_SETTLE_MS = 800
TOKEN_QUERY_RE = re.compile(r"([?&]token=)[^&\s]+")
_PSD_RE = re.compile(r"PSD: \d")
_PSD_VALUE_RE = re.compile(r"PSD:\s*(\d+(?:\.\d+)?)\s*mGy")
_EVENT_COUNT_RE = re.compile(r"^([1-9]\d*) EVENTS$")
_CONSOLE_ERROR_LABEL = "console:error"
PROMPT_LABELS = {
    "Events below the 25 kV HVL floor": "below_floor",
    "Rotational or moving acquisitions detected": "rotational",
    "Collapse multiple equipment keys?": "label_collapse",
    "Kerma-meter correction factors": "kerma_meter",
}
KNOWN_PROMPT_HEADINGS = tuple(PROMPT_LABELS)


def redact_token(text: str) -> str:
    """Replace any ``token=`` query value (defense in depth; URL is never printed)."""
    return TOKEN_QUERY_RE.sub(r"\1<redacted>", text)


def console_error_label(message_type: str) -> str | None:
    """Value-free label for a browser console message, or None when not an error."""
    return _CONSOLE_ERROR_LABEL if message_type == "error" else None


def initial_ui_visible(page: Any, *, timeout_ms: int = TIMEOUT_MS) -> bool:
    """True when the header and upload tab rendered."""
    from playwright.sync_api import Error

    try:
        page.get_by_text("GUISkinDose").first.wait_for(timeout=timeout_ms)
        page.get_by_text("1 · Upload").first.wait_for(timeout=timeout_ms)
    except Error:
        return False
    return True


def dismiss_onboarding(page: Any) -> None:
    """Dismiss the first-run dialog when it appears; absence is fine."""
    from playwright.sync_api import Error

    got_it = page.get_by_role("button", name="Got it").first
    try:
        got_it.wait_for(state="visible", timeout=5000)
    except Error:
        return
    got_it.click()
    page.wait_for_timeout(300)


def load_bundled_example(page: Any, *, timeout_ms: int = TIMEOUT_MS) -> bool:
    """Open the bundled-example select and load the Siemens example."""
    from playwright.sync_api import Error

    try:
        page.get_by_role("combobox", name="Bundled example").click()
        # Quasar's menu transition makes the option visible before it is stable.
        page.wait_for_timeout(MENU_SETTLE_MS)
        page.get_by_text(SIEMENS_EXAMPLE, exact=True).click()
        page.get_by_text(re.compile(r"^OK:")).first.wait_for(timeout=timeout_ms)
        page.get_by_text(re.compile(r"^[1-9]\d* EVENTS$")).first.wait_for(timeout=timeout_ms)
    except Error:
        return False
    return True


def open_tab(page: Any, label: str, *, timeout_ms: int = TIMEOUT_MS) -> bool:
    """Open a sidebar/tab by its exact label; True when visible and clicked."""
    from playwright.sync_api import Error

    try:
        target = page.get_by_text(label, exact=True).first
        target.wait_for(timeout=timeout_ms)
        target.click()
    except Error:
        return False
    return True


def start_calculation(page: Any) -> bool:
    """Click the first Run Calculation button."""
    from playwright.sync_api import Error

    try:
        page.get_by_role("button", name=re.compile("Run Calculation")).first.click()
    except Error:
        return False
    return True


def visible_psd_text(page: Any) -> str | None:
    """Visible ``PSD: <number> ...`` readout text, if rendered."""
    try:
        locator = page.get_by_text(_PSD_RE).first
        if locator.is_visible():
            return str(locator.inner_text())
    except Exception:
        return None
    return None


def visible_prompt_label(page: Any) -> str | None:
    """Fixed code label for a visible known pre-calculation prompt, if any."""
    for heading, label in PROMPT_LABELS.items():
        try:
            if page.get_by_text(heading, exact=True).first.is_visible():
                return label
        except Exception:
            continue
    return None


def wait_for_calculation(page: Any, *, timeout_ms: int = CALCULATE_TIMEOUT_MS) -> tuple[str, str | None]:
    """Wait for PSD text or a known prompt; returns ("psd"|"prompt"|"timeout", value)."""
    deadline = time.monotonic() + timeout_ms / 1000.0
    while time.monotonic() < deadline:
        prompt = visible_prompt_label(page)
        if prompt is not None:
            return "prompt", prompt
        text = visible_psd_text(page)
        if text is not None:
            return "psd", text
        page.wait_for_timeout(200)
    return "timeout", None


def parse_displayed_psd(text: str | None) -> float | None:
    """Numeric PSD from the displayed readout text, or None."""
    if not text:
        return None
    match = _PSD_VALUE_RE.search(text)
    if match is None:
        return None
    return float(match.group(1))


def positive_event_count(page: Any) -> int | None:
    """Positive event count shown after example load, if present."""
    try:
        locator = page.get_by_text(_EVENT_COUNT_RE).first
        if not locator.is_visible():
            return None
        match = _EVENT_COUNT_RE.match(str(locator.inner_text()).strip())
        if match is None:
            return None
        return int(match.group(1))
    except Exception:
        return None


def run_calculation(page: Any, *, timeout_ms: int = CALCULATE_TIMEOUT_MS) -> bool:
    """Click the first Run Calculation button and wait for a numeric PSD readout."""
    from playwright.sync_api import Error

    if not start_calculation(page):
        return False
    try:
        state, _value = wait_for_calculation(page, timeout_ms=timeout_ms)
    except Error:
        # The page or browser closed mid-wait; report a failed step, not a traceback.
        return False
    return state == "psd"


def results_view_visible(page: Any, *, timeout_ms: int = TIMEOUT_MS) -> bool:
    """True when the Results view heading and PSD caption are rendered."""
    from playwright.sync_api import Error

    try:
        page.get_by_text("Results", exact=True).first.wait_for(timeout=timeout_ms)
        page.get_by_text("Peak Skin Dose", exact=True).first.wait_for(timeout=timeout_ms)
    except Error:
        return False
    return True


def known_prompt_visible(page: Any) -> str | None:
    """Return the visible heading of a known pre-calculation prompt, if any."""
    for heading in KNOWN_PROMPT_HEADINGS:
        try:
            if page.get_by_text(heading, exact=True).first.is_visible():
                return heading
        except Exception:
            continue
    return None


def export_json_download(page: Any, *, timeout_ms: int = TIMEOUT_MS) -> Any:
    """Click Download JSON and return Playwright's Download object (or None)."""
    from playwright.sync_api import Error

    try:
        with page.expect_download(timeout=timeout_ms) as download_info:
            page.get_by_role("button", name=re.compile("Download JSON")).first.click()
        return download_info.value
    except Error:
        return None
