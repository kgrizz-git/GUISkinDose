"""Headless GUI server seam: worker-thread startup with explicit shutdown.

Used by the frozen portable ``--gui-check`` and live-server tests. Native mode
(pywebview) stays on the main thread in :func:`guiskindose.gui.app.run_gui`;
this module refuses it because the window toolkit must own the main thread.

The launch token is a credential. It is returned on the handle only and must
never be logged, serialized, or written to a report.
"""

from __future__ import annotations

import contextlib
import threading
import time

from nicegui import app

from .app import _loopback_port_is_free, _prepare_gui, _serve_gui, _wait_for_port
from .loopback_security import is_valid_launch_token


class GuiServerHandle:
    """Handle for a browser-mode GUI server running in a worker thread."""

    def __init__(self, *, port: int, token: str, thread: threading.Thread) -> None:
        self.port = port
        self._token = token
        self._thread = thread
        self._stopped = False

    @property
    def token(self) -> str:
        """Launch token for the token-bootstrapped session cookie (never log it)."""
        return self._token

    @property
    def is_alive(self) -> bool:
        """True while the worker thread is still running."""
        return self._thread.is_alive()

    def wait_until_listening(self, timeout: float = 30.0) -> bool:
        """True once the loopback port accepts connections."""
        return _wait_for_port("127.0.0.1", self.port, timeout=timeout)

    def stop(self, timeout: float = 30.0) -> bool:
        """Ask NiceGUI to stop, join the worker, and return True when it exited.

        ``app.shutdown()`` is retried while the worker is still starting, so a
        failed launch is cleaned up too; the worker is a daemon as a last resort.
        """
        if not self._stopped:
            deadline = time.monotonic() + timeout
            while self._thread.is_alive() and time.monotonic() < deadline:
                with contextlib.suppress(Exception):
                    app.shutdown()
                self._thread.join(timeout=0.2)
            self._stopped = not self._thread.is_alive()
        return self._stopped


def start_gui_server(
    host: str | None = None,
    port: int | None = None,
    *,
    open_browser: bool = False,
    announce_token: bool = False,
    timeout: float = 30.0,
    launch_token: str | None = None,
) -> GuiServerHandle:
    """Start the browser-mode GUI in a worker thread and wait until it listens.

    This is the headless seam for ``--gui-check`` and live-server tests. The
    launch token is returned only on the handle and is never printed when
    ``announce_token`` is false. ``launch_token`` is an internal explicit-token
    seam for the frozen E2E server; normal callers leave it None. Raises
    TimeoutError after stopping a server that never listened.
    """
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    if launch_token is not None and not is_valid_launch_token(launch_token):
        raise ValueError("invalid launch token")
    launch = _prepare_gui(
        False,
        host,
        port,
        open_browser=open_browser,
        announce_token=announce_token,
        launch_token=launch_token,
    )
    if launch is None or launch.token is None:  # pragma: no cover - browser mode always prepares
        raise RuntimeError("browser-mode GUI did not produce a launch token")
    if not _loopback_port_is_free(launch.port):
        raise RuntimeError("GUI port is already in use")
    thread = threading.Thread(target=_serve_gui, args=(launch,), name="guiskindose-gui-server", daemon=True)
    thread.start()
    handle = GuiServerHandle(port=launch.port, token=launch.token, thread=thread)
    if not handle.wait_until_listening(timeout=timeout) or not handle.is_alive:
        if not handle.stop(timeout=timeout):
            raise TimeoutError("GUI server did not start listening and did not stop")
        raise TimeoutError("GUI server did not start listening")
    return handle
