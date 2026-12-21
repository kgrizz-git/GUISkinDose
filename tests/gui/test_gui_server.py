"""Tests for the headless GUI server seam (no real server started)."""

from __future__ import annotations

import threading
import types

import pytest

import guiskindose.gui.server as server


def test_handle_exposes_token_and_stops_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    finished = threading.Event()
    thread = threading.Thread(target=finished.wait, args=(5,))
    thread.start()
    shutdowns: list[int] = []

    def fake_shutdown() -> None:
        shutdowns.append(1)
        finished.set()

    monkeypatch.setattr(server.app, "shutdown", fake_shutdown)
    handle = server.GuiServerHandle(port=1234, token="secret", thread=thread)

    assert handle.port == 1234
    assert handle.token == "secret"
    assert handle.stop(timeout=5) is True
    assert shutdowns == [1]
    # Idempotent: an already stopped handle does not ask again.
    assert handle.stop() is True
    assert shutdowns == [1]


def test_handle_wait_until_listening_polls_the_bound_port(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, int, float]] = []
    monkeypatch.setattr(
        server, "_wait_for_port", lambda host, port, timeout: seen.append((host, port, timeout)) or True
    )
    handle = server.GuiServerHandle(port=4321, token="t", thread=threading.Thread(target=lambda: None))

    assert handle.wait_until_listening(timeout=3) is True
    assert seen == [("127.0.0.1", 4321, 3)]


def _fake_launch() -> types.SimpleNamespace:
    return types.SimpleNamespace(port=5555, token="tok")


def test_start_gui_server_returns_a_handle(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_serve_gui", lambda launch: None)
    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", lambda self, timeout=30.0: True)

    handle = server.start_gui_server(port=0)

    assert handle.port == 5555
    assert handle.token == "tok"


def test_start_gui_server_stops_when_not_listening(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_serve_gui", lambda launch: None)
    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", lambda self, timeout=30.0: False)
    stopped: list[float] = []
    monkeypatch.setattr(
        server.GuiServerHandle, "stop", lambda self, timeout=30.0: stopped.append(timeout) or True
    )

    with pytest.raises(TimeoutError):
        server.start_gui_server(port=0, timeout=1)

    assert stopped == [1]
