#!/usr/bin/env python3
"""Opt-in real-browser smoke for the GUISkinDose GUI (never runs in CI).

Requires the dev extra and a downloaded Chromium::

    uv run --no-sync python -m playwright install chromium
    uv run --no-sync python scripts/browser_gui_smoke.py [--calculate]

Starts the GUI through the headless seam on an ephemeral loopback port, opens
the token bootstrap URL in headless Chromium, waits for the upload tab, loads
the bundled Siemens example, and fails on any page or console error. Pass
``--calculate`` to also run the dose calculation with a bounded wait.

The launch URL and token are never printed. Output is PASS/FAIL lines with
booleans and value-free labels only. Per ``dev-docs/AGENT_PLAYBOOK.md`` this is
a manual smoke: no workflow runs it, and it is not collected by pytest.
"""

from __future__ import annotations

import argparse
import re
from typing import Any
from urllib.parse import quote

_SIEMENS_EXAMPLE = "siemens_axiom_artis.dcm"
_TOKEN_RE = re.compile(r"([?&]token=)[^&\s]+")
_TIMEOUT_MS = 30_000
_CALCULATE_TIMEOUT_MS = 60_000
_MENU_SETTLE_MS = 800


def _redact(text: str) -> str:
    """Replace any ``token=`` query value (defense in depth; the URL is never printed)."""
    return _TOKEN_RE.sub(r"\1<redacted>", text)


def _console_error_label(message_type: str) -> str | None:
    """Value-free label for a browser console message, or None when it is not an error."""
    return f"console:{message_type}" if message_type == "error" else None


def _launch_failure_message(exc: Exception) -> str:
    """Value-free browser-launch failure, including the missing-browser hint."""
    text = str(exc)
    if "Executable doesn't exist" in text or "playwright install" in text:
        return "Chromium is not installed for Playwright; run: python -m playwright install chromium"
    return f"browser launch failed ({type(exc).__name__})"


def _check(condition: bool, failures: list[str], message: str) -> None:
    """Record a PASS/FAIL line and collect failures."""
    print(("PASS" if condition else "FAIL") + f": {message}")
    if not condition:
        failures.append(message)


def _finish(failures: list[str]) -> int:
    """Print the final banner and return the process exit code."""
    if failures:
        print(f"RESULT: FAIL ({len(failures)} failing check(s))")
        return 1
    print("RESULT: PASS - browser GUI smoke verified")
    return 0


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """CLI arguments (no paths or tokens)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calculate", action="store_true", help="also run the dose calculation")
    return parser.parse_args(argv)


def _initial_ui_visible(page: Any) -> bool:
    """True when the header and upload tab rendered."""
    from playwright.sync_api import Error

    try:
        page.get_by_text("GUISkinDose").first.wait_for(timeout=_TIMEOUT_MS)
        page.get_by_text("1 · Upload").first.wait_for(timeout=_TIMEOUT_MS)
    except Error:
        return False
    return True


def _dismiss_onboarding(page: Any) -> None:
    """Dismiss the first-run dialog when it appears; absence is fine."""
    from playwright.sync_api import Error

    got_it = page.get_by_role("button", name="Got it").first
    try:
        got_it.wait_for(state="visible", timeout=5000)
    except Error:
        return
    got_it.click()
    page.wait_for_timeout(300)


def _load_example(page: Any) -> bool:
    """Open the bundled-example select and load the Siemens example."""
    from playwright.sync_api import Error

    try:
        page.get_by_role("combobox", name="Bundled example").click()
        # Quasar's menu transition makes the option visible before it is stable.
        page.wait_for_timeout(_MENU_SETTLE_MS)
        page.get_by_text(_SIEMENS_EXAMPLE, exact=True).click()
        page.get_by_text(re.compile(r"^OK:")).first.wait_for(timeout=_TIMEOUT_MS)
        page.get_by_text(re.compile(r"^[1-9]\d* EVENTS$")).first.wait_for(timeout=_TIMEOUT_MS)
    except Error:
        return False
    return True


def _calculate(page: Any) -> bool:
    """Click the first Run Calculation button and wait for a numeric PSD readout."""
    from playwright.sync_api import Error

    try:
        page.get_by_role("button", name=re.compile("Run Calculation")).first.click()
        page.get_by_text(re.compile(r"PSD: \d")).first.wait_for(timeout=_CALCULATE_TIMEOUT_MS)
    except Error:
        return False
    return True


def _run_browser(port: int, token: str, *, calculate: bool, failures: list[str]) -> None:
    """Drive one headless Chromium session against the live GUI."""
    from playwright.sync_api import Error, sync_playwright

    errors: list[str] = []

    def record_console(message: Any) -> None:
        label = _console_error_label(message.type)
        if label is not None:
            errors.append(label)

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(headless=True)
        except Error as exc:
            _check(False, failures, _redact(_launch_failure_message(exc)))
            return
        try:
            try:
                page = browser.new_page()
            except Error as exc:
                _check(False, failures, f"new browser page ({type(exc).__name__})")
                return
            page.on("console", record_console)
            page.on("pageerror", lambda _exception: errors.append("pageerror"))
            url = f"http://127.0.0.1:{port}/?token={quote(token, safe='')}"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=_TIMEOUT_MS)
            except Error as exc:
                # Never print the exception text: it can contain the token URL.
                _check(False, failures, f"initial page load ({type(exc).__name__})")
                return
            if not _initial_ui_visible(page):
                _check(False, failures, "initial GUISkinDose UI")
                return
            _check(True, failures, "initial GUISkinDose UI")
            _dismiss_onboarding(page)
            _check(_load_example(page), failures, "bundled example loads")
            if calculate:
                _check(_calculate(page), failures, "dose calculation completes")
            labels = ",".join(sorted(set(errors))) or "none"
            _check(not errors, failures, f"no page or console errors ({labels})")
        finally:
            try:
                browser.close()
            except Error as exc:
                _check(False, failures, f"close browser ({type(exc).__name__})")


def main(argv: list[str] | None = None) -> int:
    """Start the GUI, run the browser smoke, stop the server, and report."""
    args = _parse_args(argv)
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401 - availability probe
    except ImportError:
        print("FAIL: Playwright is not installed (run: uv sync --extra dev)")
        return 1
    from guiskindose.gui.server import start_gui_server

    failures: list[str] = []
    try:
        handle = start_gui_server(port=0, open_browser=False, announce_token=False)
    except Exception as exc:  # value-free: exception text can carry the token
        print(f"FAIL: GUI server did not start ({type(exc).__name__})")
        return 1
    try:
        _run_browser(handle.port, handle.token, calculate=args.calculate, failures=failures)
    finally:
        _check(handle.stop(timeout=30), failures, "GUI server stopped")
    return _finish(failures)


if __name__ == "__main__":
    raise SystemExit(main())
