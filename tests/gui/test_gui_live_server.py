"""Live HTTP server smoke: the real NiceGUI server behind the loopback token.

Unlike the user-simulation tests, this starts the real ASGI server through the
Chunk 2 seam, so the loopback token/cookie and static-asset routes are exercised
over a socket. Help pages are read from disk, not served over HTTP, so they are
not fetched here.
"""

from __future__ import annotations

import contextlib
import http.client
from urllib.parse import quote

import pytest
from nicegui import Client, core
from nicegui.app.app_config import AppConfig

import guiskindose.gui.app as gui_app
from guiskindose.gui.loopback_security import configure_loopback_security
from guiskindose.gui.server import GuiServerHandle, start_gui_server

pytest.importorskip("nicegui")

pytestmark = pytest.mark.nicegui_main_file("tests/gui/nicegui_main.py")

_REAL_ADD_MIDDLEWARE = gui_app.app.add_middleware
_STATIC_ASSET = "/guiskindose-static/guiskindose_icon.svg"
_MISSING = object()


def _get(port: int, path: str, cookie: str = "") -> tuple[int, str, str, bytes]:
    """One loopback GET; returns (status, Set-Cookie, Content-Type, body)."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        headers = {"Cookie": cookie} if cookie else {}
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        return (
            response.status,
            response.getheader("Set-Cookie") or "",
            response.getheader("Content-Type") or "",
            response.read(),
        )
    finally:
        connection.close()


@pytest.fixture
def live_server(monkeypatch: pytest.MonkeyPatch):
    """Start the real server and restore every NiceGUI global it touches.

    ``tests/gui/conftest.py`` no-ops ``add_middleware`` for the simulation suite;
    this test re-installs the original. NiceGUI has no public reset for the
    process-global app/server state the seam mutates, so the fixture snapshots
    the internals a started server changes and restores them afterwards. These
    are pinned NiceGUI 4.x internals; re-check them on a NiceGUI major upgrade.
    """
    saved = {
        "middleware": list(gui_app.app.user_middleware),
        "stack": gui_app.app.middleware_stack,
        "disconnect": list(gui_app.app._disconnect_handlers),
        "shutdown": list(gui_app.app._shutdown_handlers),
        "state": gui_app.app._state,
        "loop": core.loop,
        "root": getattr(core, "root", None),
        "config": {name: getattr(gui_app.app.config, name, _MISSING) for name in AppConfig.__slots__},
        "clients": dict(Client.instances),
    }
    monkeypatch.setattr(gui_app.app, "add_middleware", _REAL_ADD_MIDDLEWARE)
    gui_app.app.middleware_stack = None
    # NiceGUI's pytest detection forces screen-test mode, which reads this port
    # instead of the ui.run(port=...) argument.
    port = gui_app._resolve_port(0)
    monkeypatch.setenv("NICEGUI_SCREEN_TEST_PORT", str(port))
    handle: GuiServerHandle | None = None
    try:
        handle = start_gui_server(port=port, open_browser=False, announce_token=False, timeout=30)
        yield handle
    finally:
        stopped = handle.stop(timeout=30) if handle is not None else True
        try:
            gui_app.app.user_middleware[:] = saved["middleware"]
            gui_app.app.middleware_stack = saved["stack"]
            gui_app.app._disconnect_handlers[:] = saved["disconnect"]
            gui_app.app._shutdown_handlers[:] = saved["shutdown"]
            gui_app.app._state = saved["state"]
            core.loop = saved["loop"]
            core.root = saved["root"]
            for name, value in saved["config"].items():
                if value is _MISSING:
                    with contextlib.suppress(AttributeError):
                        delattr(gui_app.app.config, name)
                else:
                    setattr(gui_app.app.config, name, value)
            Client.instances.clear()
            Client.instances.update(saved["clients"])
            configure_loopback_security(None)
        finally:
            if handle is not None:
                assert stopped, "GUI server thread did not stop"


def test_live_server_serves_token_gated_assets(live_server: GuiServerHandle) -> None:
    assert live_server.port > 0

    status, _set_cookie, _content_type, _body = _get(live_server.port, "/")
    assert status == 403

    status, set_cookie, _content_type, _body = _get(
        live_server.port, f"/?token={quote(live_server.token, safe='')}"
    )
    assert status == 302
    cookie = set_cookie.split(";", 1)[0]
    assert cookie.startswith("guiskindose_session=")

    status, _set_cookie, _content_type, body = _get(live_server.port, "/", cookie)
    assert status == 200
    assert b"GUISkinDose" in body

    status, _set_cookie, content_type, body = _get(live_server.port, _STATIC_ASSET, cookie)
    assert status == 200
    assert content_type.startswith("image/svg")
    assert b"<svg" in body[:500]
