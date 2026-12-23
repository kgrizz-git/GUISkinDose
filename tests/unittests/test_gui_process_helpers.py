"""Tests for shared owned-process/loopback helpers used by GUI smokes."""

from __future__ import annotations

import socket

from scripts import gui_process_helpers as process


def test_free_loopback_port_is_bindable() -> None:
    port = process.free_loopback_port()

    assert 1 <= port <= 65535
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", port))


def test_port_open_and_wait_detect_listener() -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        assert process.port_open("127.0.0.1", port) is True
        assert process.wait_for_port("127.0.0.1", port, timeout=1.0) is True

    assert process.port_open("127.0.0.1", port) is False