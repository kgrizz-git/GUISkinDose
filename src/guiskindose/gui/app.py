"""GUISkinDose — NiceGUI app entry point.

Run with:
    python src/guiskindose/main.py --mode gui
or directly:
    .venv/Scripts/python -m guiskindose --mode gui
    .venv/Scripts/python -m guiskindose --mode gui --native
"""

from __future__ import annotations

import asyncio
import logging
import os
import socket
import sys
import threading
import time
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from textwrap import dedent
from typing import Any, cast

# Fix for colorama atexit error on Windows during shutdown
os.environ["COLORAMA_DISABLE"] = "1"

from nicegui import Client, app, ui

from guiskindose import __version__
from guiskindose.debug import configure_logging, dprint
from guiskindose.privacy import opaque_exam_label, safe_error_event

from .dose_severity import PSD_PENDING_TEXT, build_psd_readout, reset_psd_label
from .loopback_security import (
    DEFAULT_GUI_PORT,
    TOKEN_QUERY_PARAM,
    LoopbackSecurityConfig,
    LoopbackSecurityMiddleware,
    configure_loopback_security,
    generate_launch_token,
    launch_config_for_token,
    probe_own_server,
)
from .native_geometry import register_native_geometry_tracking
from .notifications import install_notification_defaults
from .onboarding import (
    acknowledge_intended_use,
    dismiss_onboarding,
    is_intended_use_acknowledged,
    is_onboarding_dismissed,
)
from .page_context import PageContext
from .state import state
from .styles import MODERN_CSS
from .tabs import calculate as calculate_tab
from .tabs import corrections as corrections_tab
from .tabs import data as data_tab
from .tabs import export as export_tab
from .tabs import geometry as geometry_tab
from .tabs import results as results_tab
from .tabs import settings as settings_tab
from .tabs import upload as upload_tab
from .tabs._kerma_meter_dialog import maybe_prompt_after_load
from .ui_copy import copy_text
from .window_prefs import (
    NativeWindowPrefs,
    ScreenBounds,
    default_normal_bounds,
    load_native_window_prefs,
    primary_screen,
    save_native_window_prefs,
    validate_prefs,
)

logger = logging.getLogger(__name__)

# Shown in the header; follows the package version so a release bumps it in one place.
GUI_VERSION = __version__

_STATIC_DIR = Path(__file__).resolve().parent / "static"
_STATIC_URL = "/guiskindose-static"
_ICON_SVG = _STATIC_DIR / "guiskindose_icon.svg"
_ICON_ICO = _STATIC_DIR / "guiskindose_icon.ico"


def app_icon_path(native: bool) -> Path:
    """Icon for the browser tab (SVG) or the native window and taskbar (ICO).

    NiceGUI hands the native favicon to Windows ``LoadImageW``, which reads only
    ``.ico``; pywebview's GTK and Qt backends take the same file as ``icon``.
    """
    return _ICON_ICO if native else _ICON_SVG


def material_symbols_stylesheet_href() -> str:
    """Local URL of the bundled Material Symbols stylesheet.

    The font is vendored under ``gui/static/fonts/`` (see NOTICE there) so
    page loads make no third-party requests.
    """
    return f"{_STATIC_URL}/fonts/material-symbols-outlined.css"


class _StaticFilesRegistration:
    """Process-local idempotence guard for ``register_gui_static_files()``."""

    __slots__ = ("registered",)

    def __init__(self) -> None:
        self.registered = False


_static_files_registration = _StaticFilesRegistration()


def register_gui_static_files() -> None:
    """Serve package-bundled GUI assets (icon font) over the local server.

    Idempotent: repeated ``run_gui()`` calls in one process (REPL, dev
    reloads) must not stack duplicate static routes.
    """
    if _static_files_registration.registered:
        return
    app.add_static_files(_STATIC_URL, _STATIC_DIR)
    _static_files_registration.registered = True


def _update_nav_classes(nav_buttons: list[tuple[ui.button, str]]) -> None:
    """Synchronize drawer navigation styling with the active workflow tab."""
    for button, target in nav_buttons:
        if state.active_tab == target:
            button.classes(add="active", remove="text-grey-4")
        else:
            button.classes(remove="active", add="text-grey-4")


def _on_tab_changed(ctx: PageContext, nav_buttons: list[tuple[ui.button, str]], tab_name: str) -> None:
    """Persist a tab selection and refresh previews that depend on it."""
    state.active_tab = tab_name
    _update_nav_classes(nav_buttons)
    if tab_name == "geometry":
        ctx.refresh_geometry_tab()
        ctx.refresh_geometry_preview()
    elif tab_name == "settings":
        ctx.refresh_phantom_preview()


def _add_navigation_button(
    nav_buttons: list[tuple[ui.button, str]], tab_selector: Callable[[str], None], label: str, target: str
) -> None:
    """Add a drawer button that selects one fixed workflow tab."""
    button = ui.button(label, on_click=lambda: tab_selector(target)).props("flat align=left dense no-caps").classes(
        "nav-item full-width text-left py-2 text-grey-4"
    )
    nav_buttons.append((button, target))


def _restore_loaded_state(ctx: PageContext) -> None:
    """Restore labels and active UI content after a previously loaded exam."""
    if state.rdsr_df is None:
        return
    dprint("GUI", "Restoring UI state from loaded data")
    n_exams = len(state.loaded_exams)
    if n_exams <= 1:
        ctx.file_label.set_text(opaque_exam_label(0).upper() if n_exams == 1 else "No file loaded")
    else:
        ctx.file_label.set_text(f"{n_exams} FILES")
    ctx.events_label.set_text(f"{len(state.rdsr_df)} EVENTS")
    ctx.refresh_event_table()
    ctx.refresh_exams_table()
    if state.active_tab:
        ctx.tabs.set_value(state.active_tab)


def _show_onboarding_dialog() -> None:
    """Schedule the one-time onboarding dialog unless the user already dismissed it."""
    if is_onboarding_dismissed() and is_intended_use_acknowledged():
        return
    with (
        ui.dialog().props("persistent") as dialog,
        ui.card().classes("modern-card w-full max-w-md max-h-[85vh] p-6 no-wrap"),
    ):
        with ui.row().classes("w-full justify-between items-center q-mb-sm"):
            ui.label("Welcome to GUISkinDose").classes("text-h5")

        # Outside the scroller so the whole notice is always visible above the fold.
        ui.label(copy_text("onboarding.intended_use")).classes(
            "w-full text-sm text-orange-4 q-pa-sm rounded-borders"
        ).style("border: 1px solid currentColor")

        # Quasar scroll areas need an explicit height; keep it bounded so the
        # checkbox and "Got it" stay on screen in short windows.
        with ui.scroll_area().classes("w-full").style("height: min(16rem, 30vh)"):
            ui.markdown(
                dedent(
                    f"""
                    GUISkinDose estimates peak skin dose from fluoroscopic X-ray procedures.

                    **1. Upload** — Drag-and-drop a DICOM RDSR (`.dcm`) file, or import
                    CSV/TSV/XLSX data.

                    **2. Settings** — Choose a phantom model and set patient offsets
                    (defaults usually work).

                    **3. Corrections** — Review the patient-support transmission mode and,
                    if you have calibration factors for your dose meter, the kerma-meter
                    correction.

                    **4. Geometry** — Preview beam geometry before calculating.

                    **5. Calculate** — Run the dose calculation.

                    **6. Results** — View the 3D dose map and peak skin dose (PSD).

                    **7. Export** — Download results as JSON, HTML, or PNG.

                    **Privacy** — {copy_text("onboarding.privacy_notice")}
                    """
                ).strip()
            )
        dont_show = ui.checkbox("Don't show this again").classes("q-mt-md")

        def on_ok() -> None:
            acknowledge_intended_use()
            if dont_show.value:
                dismiss_onboarding()
            dialog.close()

        with ui.row().classes("justify-end q-mt-md w-full"):
            ui.button("Got it", on_click=on_ok).classes("modern-btn-primary text-white")

    ui.timer(0.1, dialog.open, once=True)


def sync_sidebar_psd(ctx: PageContext) -> None:
    """Return the sidebar PSD readout to "PSD: —" once results were invalidated.

    ``reset_results()`` clears ``state.psd`` but cannot reach the page's widgets, so
    this runs on a short timer and resets the readout whenever no calculation is
    current and it still shows a value. A timer is the simplest shared hook: every
    path that resets results (Settings, Corrections, dialogs) gets the same clean-up
    without needing the page context.

    Parameters
    ----------
    ctx : PageContext
        Page widgets, including the sidebar PSD readout.
    """
    if not state.calculation_done and state.psd is None and ctx.psd_readout.value.text != PSD_PENDING_TEXT:
        reset_psd_label(ctx.psd_readout)


# ── page ───────────────────────────────────────────────────────────────────
@ui.page("/")
def index():
    """Render the main single-page application GUI."""
    dprint("GUI", f"Rendering index page (v{GUI_VERSION})")

    install_notification_defaults()

    ui.colors(primary="#2563EB", secondary="#2563EB", accent="#831843", positive="#064E3B")
    ui.add_head_html(f"<style>{MODERN_CSS}</style>")
    ui.add_head_html(
        f'<link rel="stylesheet" href="{material_symbols_stylesheet_href()}" />'
    )
    ui.dark_mode(True)

    with ui.header().classes("items-center justify-between px-6 py-2 modern-header"):
        with ui.row().classes("items-center gap-3"):
            ui.label("GUISkinDose").classes("text-h6 font-bold text-white")
            ui.label(f"v{GUI_VERSION}").style(
                "color: #F8FAFC; font-weight: bold; font-size: 10px; opacity: 0.3; margin-top: 4px;"
            )
        with ui.row().classes("items-center gap-6"):
            ui.button(icon="menu", on_click=lambda: left_drawer.toggle()).props(
                "flat round color=white"
            ).classes("icon-outlined")

    nav_buttons: list[tuple[ui.button, str]] = []

    def tab_selector(target: str) -> None:
        """Select a tab after NiceGUI finishes creating its tab container."""
        tabs.set_value(target)

    with ui.left_drawer(fixed=True).classes("q-pa-md") as left_drawer:
        ui.label("Status").classes("text-caption text-grey-6 q-mb-xs")
        with ui.column().classes("gap-0 q-mb-sm"):
            file_label = ui.label("No file loaded").classes("text-caption")
            events_label = ui.label("0 events").classes("text-caption")
            # The sidebar is a whole-run status readout, so a multi-exam run
            # bands this on the aggregate PSD (helpers.run_calculation puts the
            # aggregate there); a single-exam run bands on that exam's PSD.
            psd_readout = build_psd_readout(
                PSD_PENDING_TEXT,
                label_classes="text-h6 font-bold",
                row_classes="items-center gap-1 q-mt-xs",
            )
        ui.separator().classes("q-my-sm bg-zinc-800")
        ui.label("Navigation").classes("text-caption text-grey-6 q-mb-0")

        _add_navigation_button(nav_buttons, tab_selector, "1 · Upload", "upload")
        _add_navigation_button(nav_buttons, tab_selector, "2 · Data Table", "data")
        _add_navigation_button(nav_buttons, tab_selector, "3 · Settings", "settings")
        _add_navigation_button(nav_buttons, tab_selector, "4 · Corrections", "corrections")
        _add_navigation_button(nav_buttons, tab_selector, "5 · Geometry", "geometry")
        _add_navigation_button(nav_buttons, tab_selector, "6 · Calculate", "calculate")
        _add_navigation_button(nav_buttons, tab_selector, "7 · Results", "results")
        _add_navigation_button(nav_buttons, tab_selector, "8 · Export", "export")
        ui.separator().classes("q-my-md bg-zinc-800")
        run_btn_drawer = ui.button("Run Calculation", icon="play_arrow").classes(
            "full-width modern-btn icon-outlined"
        )

    with ui.tabs().classes("w-full").on(
        "update:model-value", lambda e: _on_tab_changed(ctx, nav_buttons, e.args)
    ) as tabs:
        ui.tab("upload", label="1 · Upload")
        ui.tab("data", label="2 · Data Table")
        ui.tab("settings", label="3 · Settings")
        ui.tab("corrections", label="4 · Corrections")
        ui.tab("geometry", label="5 · Geometry")
        ui.tab("calculate", label="6 · Calculate")
        ui.tab("results", label="7 · Results")
        ui.tab("export", label="8 · Export")

    ctx = PageContext(
        tabs=tabs,
        file_label=file_label,
        events_label=events_label,
        psd_readout=psd_readout,
        run_btn_drawer=run_btn_drawer,
    )

    with ui.tab_panels(tabs, value="upload").classes("w-full bg-transparent"):
        upload_tab.build(ctx)
        data_tab.build(ctx)
        settings_tab.build(ctx)
        corrections_tab.build(ctx)
        geometry_tab.build(ctx)
        calculate_tab.build(ctx)
        results_tab.build(ctx)
        export_tab.build(ctx)

    _restore_loaded_state(ctx)
    _show_onboarding_dialog()
    # Central sidebar sync: any path that calls reset_results() (Settings, Corrections, dialogs)
    # also clears the sidebar PSD, without each path needing the page context.
    ui.timer(0.3, lambda: sync_sidebar_psd(ctx))
    # Load-time kerma-meter check: fires after any change of the loaded events
    # (rebuild_rdsr_df bumps input_revision) or of the enable switch.
    ui.timer(0.5, maybe_prompt_after_load)


# ── native window geometry ───────────────────────────────────────────────────


def _detect_native_screens() -> list[ScreenBounds]:
    screens: list[ScreenBounds] = []
    if sys.platform == "darwin":
        try:
            import AppKit  # pyright: ignore[reportMissingImports]  # optional gui-native dep (pyobjc)

            ns_screen = cast(Any, AppKit).NSScreen
            main_screen = ns_screen.mainScreen()
            screens = [
                ScreenBounds(
                    int(s.frame().origin.x),
                    int(s.frame().origin.y),
                    int(s.frame().size.width),
                    int(s.frame().size.height),
                    is_primary=(s == main_screen),
                )
                for s in ns_screen.screens()
            ]
        except Exception as exc:
            safe_error_event(logger, "appkit_screen_detection", exc, level=logging.DEBUG)
    try:
        if not screens:
            import webview  # pyright: ignore[reportMissingImports]  # optional gui-native dep (pywebview)

            screens = [
                ScreenBounds(
                    s.x,
                    s.y,
                    s.width,
                    s.height,
                    is_primary=bool(getattr(s, "is_primary", False)),
                )
                for s in webview.screens()
            ]
    except Exception as exc:
        safe_error_event(logger, "native_screen_detection", exc, level=logging.DEBUG)
    if not screens:
        try:
            import tkinter as tk

            root = tk.Tk()
            root.withdraw()
            sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
            root.destroy()
            screens = [ScreenBounds(0, 0, sw, sh, is_primary=True)]
        except Exception as exc:
            safe_error_event(logger, "tk_screen_detection", exc, level=logging.DEBUG)
    return screens


def _detect_macos_visible_primary_bounds() -> ScreenBounds | None:
    if sys.platform != "darwin":
        return None
    try:
        import AppKit  # pyright: ignore[reportMissingImports]  # optional gui-native dep (pyobjc)

        ns_screen = cast(Any, AppKit).NSScreen
        screens = list(ns_screen.screens())
        if not screens:
            return None
        main_screen = ns_screen.mainScreen()
        target = main_screen or max(screens, key=lambda s: s.frame().size.width * s.frame().size.height)
        visible = target.visibleFrame()
        return ScreenBounds(
            int(visible.origin.x),
            int(visible.origin.y),
            int(visible.size.width),
            int(visible.size.height),
            is_primary=True,
        )
    except Exception as exc:
        safe_error_event(logger, "appkit_visible_frame", exc, level=logging.DEBUG)
        return None


def _resolve_native_window_prefs(screens: list[ScreenBounds]) -> NativeWindowPrefs:
    raw = load_native_window_prefs()
    if raw is not None:
        return validate_prefs(raw, screens)
    prefs = default_normal_bounds(screens)
    prefs.maximized = True
    return prefs


def _normalize_macos_maximized_startup(
    prefs: NativeWindowPrefs,
    screens: list[ScreenBounds],
) -> NativeWindowPrefs:
    if sys.platform != "darwin" or not prefs.maximized:
        return prefs

    visible = _detect_macos_visible_primary_bounds()
    if visible is not None:
        return NativeWindowPrefs(
            maximized=False,
            width=int(visible.width),
            height=int(visible.height),
            x=int(visible.x),
            y=int(visible.y),
        )

    primary = primary_screen(screens)
    if primary is None:
        fallback = default_normal_bounds(screens)
        return NativeWindowPrefs(
            maximized=False,
            width=fallback.width,
            height=fallback.height,
            x=fallback.x,
            y=fallback.y,
        )

    width = int(primary.width * 0.9)
    height = int(primary.height * 0.9)
    x = int(primary.x + (primary.width - width) // 2)
    y = int(primary.y + (primary.height - height) // 2)
    return NativeWindowPrefs(
        maximized=False,
        width=width,
        height=height,
        x=x,
        y=y,
    )

def _register_native_focus_handler() -> None:
    """Bring the native window forward when a client connects."""

    @app.on_connect
    def _handle_native_focus():
        try:
            if app.native.main_window is not None:
                set_on_top = getattr(app.native.main_window, "set_on_top", None)
                if callable(set_on_top):
                    set_on_top(True)
        except Exception as exc:
            safe_error_event(logger, "native_window_focus", exc, level=logging.DEBUG)


def _register_browser_shutdown_handler(
    shutdown_tasks: list[asyncio.Task[None]],
) -> None:
    """Shut down the server when the last browser client disconnects."""

    @app.on_disconnect
    def _shutdown_when_last_window_closes() -> None:
        async def _shutdown_if_idle() -> None:
            await asyncio.sleep(4.0)
            if not any(c.has_socket_connection for c in Client.instances.values()):
                dprint("GUI", "Last browser window closed; shutting down server.")
                app.shutdown()

        shutdown_tasks.append(asyncio.create_task(_shutdown_if_idle()))


def _configure_native_window() -> tuple[int, int]:
    """Resolve prefs, apply window_args, and start geometry tracking."""
    screens = _detect_native_screens()
    prefs = _resolve_native_window_prefs(screens)
    original_maximized = prefs.maximized
    prefs = _normalize_macos_maximized_startup(prefs, screens)
    app.native.window_args.update(
        width=prefs.width,
        height=prefs.height,
        x=prefs.x,
        y=prefs.y,
    )
    app.native.start_args["icon"] = str(app_icon_path(native=True))
    if prefs.maximized:
        app.native.window_args["maximized"] = True
    elif original_maximized and sys.platform == "darwin":
        save_native_window_prefs(prefs)
    register_native_geometry_tracking(screens, prefs)
    return prefs.width, prefs.height


def _resolve_bind_host(host: str | None) -> str:
    """Return the GUI bind host, refusing anything but the IPv4 loopback.

    Only the literal ``127.0.0.1`` is accepted (``localhost`` is normalized
    to it so binding never depends on the resolver). Anything else raises:
    the unauthenticated GUI must not serve off-host.
    """
    bind_host = host or "127.0.0.1"
    if bind_host == "localhost":
        bind_host = "127.0.0.1"
    if bind_host != "127.0.0.1":
        raise ValueError("non_loopback_gui_binding_refused")
    return bind_host


# ── entry point ────────────────────────────────────────────────────────────


def _wait_for_port(host: str, port: int, *, timeout: float = 20.0) -> bool:
    """Return True once ``host:port`` accepts a connection (best effort)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def _open_browser_when_ready(url: str, host: str = "127.0.0.1", port: int = 8765) -> None:
    """Open the launch URL once the server accepts connections (best effort).

    Runs on a daemon thread so slow startups don't block: the browser opens
    only after a successful loopback connect, never before. If the server
    never comes up (e.g. unit tests with a stubbed ``ui.run``), the thread
    exits silently without opening anything.
    """

    def _wait_and_open() -> None:
        if not _wait_for_port(host, port):
            return
        if not probe_own_server(host, port):
            print(
                f"Port {port} is not serving this GUI; open the console "
                f"launch URL manually once it is: {url}"
            )
            return
        try:
            webbrowser.open(url)
        except Exception as exc:
            safe_error_event(logger, "browser_auto_open", exc, level=logging.DEBUG)
            print(f"Open the GUI manually: {url}")

    thread = threading.Thread(target=_wait_and_open, name="guiskindose-browser-open", daemon=True)
    thread.start()


# Default-port fallback: try the next few ports before asking the OS, so a
# busy 8765 (another local app) still launches on a predictable port.
_DEFAULT_PORT_FALLBACK_SPAN = 10


def _loopback_port_is_free(port: int) -> bool:
    """Return True if ``127.0.0.1:port`` can be bound right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def _os_assigned_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _resolve_port(port: int | None) -> int:
    """Return the effective loopback port.

    ``None`` prefers the default (bookmarks, docs, muscle memory survive);
    if it is busy, the next few ports are tried, then an OS-assigned one.
    ``0`` asks the OS for a free port, printed in the console launch URL;
    anything else must be a valid TCP port and is used as-is (an explicit
    choice fails loudly rather than silently moving). Probing binds and
    releases a socket, so a (tiny, loopback-only) bind race remains —
    documented, not hidden. Fallback never widens exposure: the bind host
    stays 127.0.0.1 and the token/Host/Origin controls follow the port.
    """
    if port is None:
        for candidate in range(DEFAULT_GUI_PORT, DEFAULT_GUI_PORT + _DEFAULT_PORT_FALLBACK_SPAN):
            if _loopback_port_is_free(candidate):
                if candidate != DEFAULT_GUI_PORT:
                    print(f"Port {DEFAULT_GUI_PORT} is in use; using port {candidate} instead.")
                return candidate
        fallback = _os_assigned_loopback_port()
        last = DEFAULT_GUI_PORT + _DEFAULT_PORT_FALLBACK_SPAN - 1
        print(f"Ports {DEFAULT_GUI_PORT}-{last} are in use; using port {fallback} instead.")
        return fallback
    if port == 0:
        return _os_assigned_loopback_port()
    if not 1 <= port <= 65535:
        raise ValueError("gui_port_out_of_range")
    return port


@dataclass
class _GuiLaunch:
    """GUI state prepared before ``ui.run`` blocks."""

    native: bool
    host: str
    port: int
    token: str | None = field(repr=False)
    window_size: tuple[int, int] | None
    # Held for the server lifetime so disconnect-scheduled tasks are not GC'd (python:S7502).
    browser_shutdown_tasks: list[asyncio.Task[None]] = field(default_factory=list)


def _launch_security(
    native: bool, port: int, explicit_token: str | None
) -> tuple[str | None, LoopbackSecurityConfig]:
    """Return the active launch token (browser modes only) and security config."""
    if native:
        if explicit_token is not None:
            raise ValueError("explicit_launch_token_requires_browser_mode")
        return None, LoopbackSecurityConfig.for_port(port, require_token=False)
    if explicit_token is None:
        return generate_launch_token(port)
    return explicit_token, launch_config_for_token(port, explicit_token)


def _prepare_gui(
    native: bool,
    host: str | None,
    port: int | None,
    *,
    open_browser: bool,
    announce_token: bool,
    launch_token: str | None = None,
) -> _GuiLaunch | None:
    """Resolve the port and token, register middleware, and return launch state.

    Returns None when a native window cannot start (WebView2 unusable).
    ``announce_token`` prints the launch URL; headless checks pass False so the
    credential never reaches CI output. ``open_browser`` only schedules the
    best-effort auto-open. ``launch_token`` is an internal explicit-token seam
    for the frozen E2E server; normal browser launches generate their own.
    """
    configure_logging()
    dprint("GUI", f"Starting run_gui, native={native}")

    if native:
        # Windows: no usable WebView2 means pywebview would fall back to MSHTML and
        # open a broken window. Stop before the server starts, with a message.
        from .webview2 import native_window_runtime_ready

        if not native_window_runtime_ready():
            return None
        _register_native_focus_handler()

    logging.getLogger("nicegui").setLevel(logging.ERROR)

    browser_shutdown_tasks: list[asyncio.Task[None]] = []
    if not native:
        _register_browser_shutdown_handler(browser_shutdown_tasks)

    window_size: tuple[int, int] | None = None
    if native:
        window_size = _configure_native_window()

    bind_host = _resolve_bind_host(host)
    bind_port = _resolve_port(port)

    register_gui_static_files()
    active_token, security_config = _launch_security(native, bind_port, launch_token)
    configure_loopback_security(security_config)
    from guiskindose.gui.upload_body_limit_middleware import UploadBodyLimitMiddleware

    app.add_middleware(UploadBodyLimitMiddleware)
    app.add_middleware(LoopbackSecurityMiddleware)

    if active_token is not None:
        # The auto-opened browser must carry the launch token; ui.run's
        # show=True would open the bare URL (403), so open it ourselves.
        bootstrap_url = f"http://127.0.0.1:{bind_port}/?{TOKEN_QUERY_PARAM}={active_token}"
        if announce_token:
            print(f"GUISkinDose GUI: open {bootstrap_url}")
            print(
                "This launch URL is the only key: anyone on this machine with it "
                "gains full access. It stays valid until the server restarts."
            )
        if open_browser:
            _open_browser_when_ready(bootstrap_url, port=bind_port)

    return _GuiLaunch(
        native=native,
        host=bind_host,
        port=bind_port,
        token=active_token,
        window_size=window_size,
        browser_shutdown_tasks=browser_shutdown_tasks,
    )


def _serve_gui(launch: _GuiLaunch) -> None:
    """Run the NiceGUI server for one prepared launch (blocks)."""
    try:
        ui.run(
            title="GUISkinDose",
            native=launch.native,
            host=launch.host,
            window_size=launch.window_size,
            reload=False,
            port=launch.port,
            show=launch.native,
            favicon=app_icon_path(launch.native),
            reconnect_timeout=30.0,
        )
    except KeyboardInterrupt:
        dprint("GUI", "Interrupted (Ctrl+C); shutting down.")


def run_gui(
    native: bool = False,
    host: str | None = None,
    port: int | None = None,
    *,
    open_browser: bool = True,
) -> None:
    """Launch the GUISkinDose NiceGUI app.

    Always binds to 127.0.0.1 (localhost only): the GUI has no authentication
    and loads PHI-derived RDSR data into a single process-global, shared state,
    so it refuses to serve off-host. Loopback-only is still not an
    authentication boundary, so browser mode additionally requires a
    per-launch token (printed once to the console; bootstraps a session
    cookie) and enforces strict Host/Origin checks — see
    ``gui/loopback_security.py``. Native mode keeps Host/Origin enforcement
    without the token (the embedded window is the trusted client).

    ``open_browser=False`` keeps the launch URL printed but skips the
    best-effort browser auto-open. Headless callers that must not print the
    token use ``gui.server.start_gui_server`` instead.
    """
    launch = _prepare_gui(native, host, port, open_browser=open_browser, announce_token=True)
    if launch is None:
        return
    _serve_gui(launch)


if __name__ == "__main__":
    run_gui()
