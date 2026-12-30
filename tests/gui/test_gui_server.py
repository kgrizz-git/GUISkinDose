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
    stop_event = threading.Event()
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_serve_gui", lambda launch: stop_event.wait(5))
    monkeypatch.setattr(server, "_loopback_port_is_free", lambda _port: True)
    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", lambda self, timeout=30.0: True)
    monkeypatch.setattr(server.app, "shutdown", stop_event.set)

    handle = server.start_gui_server(port=0)

    assert handle.port == 5555
    assert handle.token == "tok"
    assert handle.stop(timeout=5) is True


def test_start_gui_server_rejects_dead_worker_after_listening(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_serve_gui", lambda launch: None)
    monkeypatch.setattr(server, "_loopback_port_is_free", lambda _port: True)

    def wait_for_dead_worker(self: server.GuiServerHandle, timeout: float = 30.0) -> bool:
        self._thread.join(timeout=1)
        return True

    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", wait_for_dead_worker)

    with pytest.raises(TimeoutError, match="did not start listening"):
        server.start_gui_server(port=0, timeout=1)


def test_start_gui_server_stops_when_not_listening(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_serve_gui", lambda launch: None)
    monkeypatch.setattr(server, "_loopback_port_is_free", lambda _port: True)
    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", lambda self, timeout=30.0: False)
    stopped: list[float] = []
    monkeypatch.setattr(
        server.GuiServerHandle, "stop", lambda self, timeout=30.0: stopped.append(timeout) or True
    )

    with pytest.raises(TimeoutError):
        server.start_gui_server(port=0, timeout=1)

    assert stopped == [1]


def test_start_gui_server_rejects_nonpositive_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    def should_not_prepare(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("prepare must not run for a nonpositive timeout")

    monkeypatch.setattr(server, "_prepare_gui", should_not_prepare)

    with pytest.raises(ValueError, match="positive"):
        server.start_gui_server(timeout=0)


def test_start_gui_server_refuses_occupied_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_loopback_port_is_free", lambda _port: False)

    with pytest.raises(RuntimeError, match="already in use"):
        server.start_gui_server(port=5555)


def test_start_gui_server_reports_cleanup_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_prepare_gui", lambda *args, **kwargs: _fake_launch())
    monkeypatch.setattr(server, "_serve_gui", lambda launch: None)
    monkeypatch.setattr(server, "_loopback_port_is_free", lambda _port: True)
    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", lambda self, timeout=30.0: False)
    monkeypatch.setattr(server.GuiServerHandle, "stop", lambda self, timeout=30.0: False)

    with pytest.raises(TimeoutError, match="did not stop"):
        server.start_gui_server(port=0, timeout=1)


def test_start_gui_server_rejects_invalid_explicit_token(monkeypatch: pytest.MonkeyPatch) -> None:
    def should_not_prepare(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("prepare must not run for a bad token")

    monkeypatch.setattr(server, "_prepare_gui", should_not_prepare)

    with pytest.raises(ValueError, match="invalid launch token"):
        server.start_gui_server(port=0, launch_token="short")


def test_start_gui_server_passes_explicit_launch_token(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, object]] = []
    token = "a" * 43
    stop_event = threading.Event()

    def fake_prepare(*_args: object, **kwargs: object) -> types.SimpleNamespace:
        seen.append(kwargs)
        return types.SimpleNamespace(port=5555, token=token)

    monkeypatch.setattr(server, "_prepare_gui", fake_prepare)
    monkeypatch.setattr(server, "_serve_gui", lambda launch: stop_event.wait(5))
    monkeypatch.setattr(server, "_loopback_port_is_free", lambda _port: True)
    monkeypatch.setattr(server.GuiServerHandle, "wait_until_listening", lambda self, timeout=30.0: True)
    monkeypatch.setattr(server.app, "shutdown", stop_event.set)

    handle = server.start_gui_server(port=0, launch_token=token)

    assert seen[0]["launch_token"] == token
    assert handle.token == token
    assert handle.stop(timeout=5) is True
