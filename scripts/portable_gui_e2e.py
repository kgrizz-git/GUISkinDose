"""Frozen portable GUI end-to-end driver (scheduled/release-only Playwright flow).

Runs a built frozen GUISkinDose executable in its headless browser-server E2E
mode, drives the real UI with Playwright Chromium (load bundled example,
calculate, view Results, export JSON), and writes a value-free report.

Requires the dev extra (Playwright). Never prints or reports the launch token,
launch URL, paths, PSD value, downloaded export, or response bodies.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts import browser_gui_steps as steps  # noqa: E402
from scripts import gui_process_helpers as proc_helpers  # noqa: E402
from scripts.path_guard import confined_path  # noqa: E402

OWNED_SUBDIR = "guiskindose-guie2e"
REPORT_NAME = "portable_gui_e2e_report.json"
SCHEMA_VERSION = 1
E2E_TOKEN_ENV = "GUISKINDOSE_E2E_TOKEN"
NO_FILE_LOG_ENV = "GUISKINDOSE_NO_FILE_LOG"
_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{43,128}$")
_KNOWN_PAGE_ERRORS = frozenset({"Resize must be passed a displayed plot div element."})

SERVER_STARTUP_TIMEOUT_S = 120.0
SHUTDOWN_TIMEOUT_S = 15.0
UI_TIMEOUT_MS = 30_000
CALCULATION_TIMEOUT_MS = 180_000
DOWNLOAD_TIMEOUT_MS = 30_000
PSD_TOLERANCE_REL = 1e-4
PSD_TOLERANCE_ABS = 0.011

CHECK_NAMES = (
    "server_listened",
    "initial_ui_visible",
    "example_loaded",
    "calculation_completed",
    "results_view_visible",
    "json_downloaded",
    "export_payload_valid",
    "export_psd_matches_display",
    "no_console_errors",
    "no_unexpected_page_errors",
    "no_external_requests",
    "server_stayed_alive",
    "server_stopped",
)


def generate_token() -> str:
    """Return a fresh URL-safe 256-bit launch token."""
    return secrets.token_urlsafe(32)


def is_valid_token(token: object) -> bool:
    """True for a URL-safe ASCII token accepted by the frozen E2E server."""
    return isinstance(token, str) and _TOKEN_RE.fullmatch(token) is not None


def build_child_env(base: Mapping[str, str], token: str, home: Path) -> dict[str, str]:
    """Build a per-child env carrying the token and isolated home; does not mutate base."""
    env = dict(base)
    env.pop(E2E_TOKEN_ENV, None)
    env[E2E_TOKEN_ENV] = token
    env[NO_FILE_LOG_ENV] = "1"
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env["LOCALAPPDATA"] = str(home / "AppData" / "Local")
    env["APPDATA"] = str(home / "AppData" / "Roaming")
    env["XDG_DATA_HOME"] = str(home / ".local" / "share")
    env["XDG_STATE_HOME"] = str(home / ".local" / "state")
    env["XDG_CONFIG_HOME"] = str(home / ".config")
    env["XDG_CACHE_HOME"] = str(home / ".cache")
    return env


def prepare_home(root: Path) -> Path:
    """Create the isolated temporary home used by the frozen child."""
    home = root / "home"
    (home / "AppData" / "Local").mkdir(parents=True, exist_ok=True)
    (home / "AppData" / "Roaming").mkdir(parents=True, exist_ok=True)
    return home


def new_report(edition: str) -> dict[str, Any]:
    """Build the value-free report skeleton."""
    return {
        "schema_version": SCHEMA_VERSION,
        "passed": False,
        "exit_code": 1,
        "edition": edition,
        "platform": sys.platform,
        "event_count": 0,
        "known_runtime_error_count": 0,
        "graceful_shutdown_exercised": False,
        "checks": dict.fromkeys(CHECK_NAMES, False),
        "timings": {},
    }


def record_error(report: dict[str, Any], stage: str, error_type: str, location: str | None = None) -> None:
    """Attach a value-free first-error record (never exception text or paths)."""
    if "error" not in report:
        report["error"] = {"stage": stage, "error_type": error_type, "location": location}


def record_exception(report: dict[str, Any], stage: str, exc: BaseException) -> None:
    """Record only the exception class name for *exc*."""
    record_error(report, stage, type(exc).__name__)


def validate_export_payload(payload: object, displayed_psd: float) -> dict[str, bool]:
    """Check exported JSON payload has positive PSD, dose map, notice, and matching PSD."""
    invalid = {"export_payload_valid": False, "export_psd_matches_display": False}
    if not isinstance(payload, dict):
        return invalid
    psd = payload.get("psd")
    if isinstance(psd, bool) or not isinstance(psd, (int, float)):
        return invalid
    psd_value = float(psd)
    if not math.isfinite(psd_value) or psd_value <= 0:
        return invalid
    dose_map = payload.get("dose_map")
    dose_ok = isinstance(dose_map, (list, dict)) and len(dose_map) > 0
    valid = bool(dose_ok and payload.get("intended_use"))
    matches = bool(
        valid
        and math.isclose(
            psd_value,
            float(displayed_psd),
            rel_tol=PSD_TOLERANCE_REL,
            abs_tol=PSD_TOLERANCE_ABS,
        )
    )
    return {"export_payload_valid": valid, "export_psd_matches_display": matches}


def _owned_report_dir(out_dir: Path) -> Path:
    """Return the confined owned report subdirectory under *out_dir*."""
    out_root = Path(out_dir).resolve()
    return confined_path(out_root / OWNED_SUBDIR, roots=(out_root,))


def atomic_write_report(out_dir: Path, report: dict[str, Any]) -> Path:
    """Write the report atomically inside the driver's owned subdirectory."""
    owned = _owned_report_dir(out_dir)
    owned.mkdir(parents=True, exist_ok=True)
    target = owned / REPORT_NAME
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=owned,
            prefix=f".{REPORT_NAME}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(json.dumps(report, indent=2) + "\n")
        temporary.replace(target)
    except BaseException:
        if temporary is not None:
            with contextlib.suppress(OSError):
                temporary.unlink()
        raise
    return target


def _route_request(route: Any, external: list[int]) -> None:
    parsed = urlsplit(route.request.url)
    if parsed.scheme in ("http", "https") and parsed.hostname not in ("127.0.0.1", "localhost"):
        external.append(1)
        route.abort()
        return
    route.continue_()


def _record_console(message: Any, errors: list[str]) -> None:
    label = steps.console_error_label(message.type)
    if label is not None:
        errors.append(label)


def _record_page_error(exc: object, errors: list[str], known: list[int]) -> None:
    """Classify a browser pageerror; only the exact known NiceGUI resize noise is counted."""
    message = getattr(exc, "message", None)
    if isinstance(message, str) and message in _KNOWN_PAGE_ERRORS:
        known.append(1)
        return
    errors.append("pageerror")


def _fail_prompt(report: dict[str, Any], label: str) -> None:
    record_error(report, "calculate", "UnexpectedPrompt", location=label)


def _check_export(page: Any, report: dict[str, Any], displayed_psd: float, download_dir: Path) -> None:
    checks = report["checks"]
    download = steps.export_json_download(page, timeout_ms=DOWNLOAD_TIMEOUT_MS)
    if download is None:
        record_error(report, "export", "DownloadMissing")
        return
    checks["json_downloaded"] = True
    download_path = download_dir / "export.json"
    try:
        download.save_as(str(download_path))
        payload = json.loads(download_path.read_text(encoding="utf-8"))
    except Exception as exc:
        record_exception(report, "export", exc)
        return
    finally:
        with contextlib.suppress(OSError):
            download_path.unlink(missing_ok=True)
    results = validate_export_payload(payload, displayed_psd)
    checks.update(results)
    if not all(results.values()):
        failed = next(name for name, ok in results.items() if not ok)
        record_error(report, "export", "ExportValidationFailed", location=failed)


def _check_results(page: Any, report: dict[str, Any]) -> bool:
    checks = report["checks"]
    if not steps.open_tab(page, "7 · Results", timeout_ms=UI_TIMEOUT_MS):
        record_error(report, "results", "ResultsTabUnavailable")
        return False
    if not steps.results_view_visible(page, timeout_ms=UI_TIMEOUT_MS):
        record_error(report, "results", "ResultsViewMissing")
        return False
    checks["results_view_visible"] = True
    return True


def _load_and_calculate(page: Any, report: dict[str, Any]) -> float | None:
    """Run initial UI, example load, and calculation checks; return displayed PSD."""
    checks = report["checks"]
    if not steps.initial_ui_visible(page, timeout_ms=UI_TIMEOUT_MS):
        record_error(report, "ui", "InitialUiMissing")
        return None
    checks["initial_ui_visible"] = True
    steps.dismiss_onboarding(page)
    if not steps.load_bundled_example(page, timeout_ms=UI_TIMEOUT_MS):
        record_error(report, "load", "ExampleLoadFailed")
        return None
    checks["example_loaded"] = True
    event_count = steps.positive_event_count(page)
    if not event_count:
        record_error(report, "load", "EventCountMissing")
        return None
    report["event_count"] = event_count
    if not steps.open_tab(page, "6 · Calculate", timeout_ms=UI_TIMEOUT_MS):
        record_error(report, "calculate", "CalculateTabUnavailable")
        return None
    prompt = steps.visible_prompt_label(page)
    if prompt is not None:
        _fail_prompt(report, prompt)
        return None
    if not steps.start_calculation(page):
        record_error(report, "calculate", "CalculateButtonMissing")
        return None
    outcome, value = steps.wait_for_calculation(page, timeout_ms=CALCULATION_TIMEOUT_MS)
    if outcome == "prompt":
        _fail_prompt(report, value or "unknown")
        return None
    if outcome != "psd":
        record_error(report, "calculate", "CalculationTimeout")
        return None
    displayed_psd = steps.parse_displayed_psd(value)
    if displayed_psd is None or displayed_psd <= 0:
        record_error(report, "calculate", "PsdMissingOrInvalid")
        return None
    checks["calculation_completed"] = True
    return displayed_psd


def _run_ui_flow(page: Any, report: dict[str, Any], download_dir: Path) -> None:
    """Drive initial UI, example load, calculate, Results, and Export checks."""
    displayed_psd = _load_and_calculate(page, report)
    if displayed_psd is None:
        return
    if not _check_results(page, report):
        return
    if not steps.open_tab(page, "8 · Export", timeout_ms=UI_TIMEOUT_MS):
        record_error(report, "export", "ExportTabUnavailable")
        return
    _check_export(page, report, displayed_psd, download_dir)


def _record_browser_checks(
    report: dict[str, Any], errors: list[str], known_errors: list[int], external: list[int]
) -> None:
    checks = report["checks"]
    checks["no_console_errors"] = "console:error" not in errors
    checks["no_unexpected_page_errors"] = "pageerror" not in errors
    checks["no_external_requests"] = not external
    report["known_runtime_error_count"] = len(known_errors)
    if not checks["no_console_errors"]:
        record_error(report, "browser", "ConsoleError")
    if not checks["no_unexpected_page_errors"]:
        record_error(report, "browser", "PageError")
    if not checks["no_external_requests"]:
        record_error(report, "browser", "ExternalRequest")


def _drive_browser(port: int, token: str, report: dict[str, Any], download_dir: Path) -> None:
    """Open headless Chromium against the frozen loopback server and run the flow."""
    from playwright.sync_api import sync_playwright

    errors: list[str] = []
    known_errors: list[int] = []
    external: list[int] = []
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(headless=True)
        except Exception as exc:
            record_exception(report, "browser_launch", exc)
            return
        try:
            context = browser.new_context(
                viewport={"width": 1440, "height": 900},
                accept_downloads=True,
            )
            context.route("**/*", lambda route: _route_request(route, external))
            page = context.new_page()
            page.on("console", lambda message: _record_console(message, errors))
            page.on("pageerror", lambda exc: _record_page_error(exc, errors, known_errors))
            url = f"http://127.0.0.1:{port}/?token={quote(token, safe='')}"
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=UI_TIMEOUT_MS)
            except Exception as exc:
                record_exception(report, "page_load", exc)
            else:
                _run_ui_flow(page, report, download_dir)
            _record_browser_checks(report, errors, known_errors, external)
        finally:
            with contextlib.suppress(Exception):
                browser.close()


def _record_shutdown(child: Any, survivors: int, report: dict[str, Any]) -> None:
    """Record whether the server stopped; where SIGTERM exists it must also exit cleanly.

    Windows has no SIGTERM: ``Popen.terminate`` ends the process outright, so its
    exit code says nothing and the report marks graceful shutdown as not exercised.
    """
    graceful_exercised = sys.platform != "win32"
    report["graceful_shutdown_exercised"] = graceful_exercised
    if survivors:
        record_error(report, "shutdown", "ServerNotStopped")
        return
    if graceful_exercised and child.returncode != 0:
        record_error(report, "shutdown", "UngracefulShutdown")
        return
    report["checks"]["server_stopped"] = True


def _launch_and_wait(exe: Path, token: str, home: Path, port: int, output: Path, report: dict[str, Any]) -> Any:
    env = build_child_env(os.environ, token, home)
    try:
        with open(output, "wb") as console:
            child = subprocess.Popen(
                [str(exe), "--gui-e2e-server", str(port)],
                stdout=console,
                stderr=subprocess.STDOUT,
                env=env,
            )
    except OSError as exc:
        record_exception(report, "launch", exc)
        return None
    return child


def _run_frozen(exe: Path, report: dict[str, Any], work_root: Path) -> None:
    checks = report["checks"]
    # Popen looks up a bare name on PATH, so launch the same absolute file that is checked.
    exe = exe.resolve()
    if not exe.is_file():
        record_error(report, "preflight", "ExecutableMissing")
        return
    port = proc_helpers.free_loopback_port()
    if proc_helpers.port_open("127.0.0.1", port):
        record_error(report, "preflight", "LoopbackPortInUse")
        return
    token = generate_token()
    home = prepare_home(work_root)
    download_dir = work_root / "downloads"
    download_dir.mkdir()
    started = time.monotonic()
    child = _launch_and_wait(exe, token, home, port, work_root / "child-output.log", report)
    if child is None:
        return
    known: list[Any] = []
    try:
        if not proc_helpers.wait_for_owned_listener(child, port, SERVER_STARTUP_TIMEOUT_S):
            record_error(report, "server_start", "ServerNotListening")
            return
        checks["server_listened"] = True
        known = proc_helpers.descendants(child.pid)
        report["timings"]["startup_seconds"] = round(time.monotonic() - started, 2)
        _drive_browser(port, token, report, download_dir)
    finally:
        alive_before_termination = child.poll() is None
        checks["server_stayed_alive"] = alive_before_termination
        if not alive_before_termination:
            record_error(report, "server", "ServerExitedEarly")
        survivors = proc_helpers.terminate_tree(child, timeout=SHUTDOWN_TIMEOUT_S, known=known)
        _record_shutdown(child, survivors, report)


def _playwright_available() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True, help="frozen portable executable")
    parser.add_argument("--edition", choices=("light", "full"), required=True)
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="report output directory inside the checkout or CI temp directory",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the frozen GUI E2E and write the value-free report."""
    args = _parse_args(argv)
    out_dir = confined_path(args.out)
    _owned_report_dir(out_dir)
    started = time.perf_counter()
    report = new_report(args.edition)
    code = 1
    try:
        if not _playwright_available():
            print("FAIL: Playwright is not installed (run: uv sync --extra dev)")
            record_error(report, "preflight", "ImportError")
        else:
            with tempfile.TemporaryDirectory(prefix="guiskindose-guie2e-") as temporary:
                _run_frozen(args.exe, report, Path(temporary))
            code = 0 if all(report["checks"].values()) and "error" not in report else 1
    except Exception as exc:
        record_exception(report, "driver", exc)
        code = 1
    report["passed"] = code == 0 and all(report["checks"].values()) and "error" not in report
    report["exit_code"] = code
    report["timings"]["total_seconds"] = round(time.perf_counter() - started, 2)
    try:
        atomic_write_report(out_dir, report)
    except OSError as exc:
        print(f"FAIL: could not write E2E report ({type(exc).__name__})")
        return 1
    if report["passed"]:
        print("RESULT: PASS - frozen portable GUI E2E verified")
        return 0
    print("RESULT: FAIL - frozen portable GUI E2E failed")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
