"""Tests for shared owned-process/loopback helpers used by GUI smokes."""

from __future__ import annotations

import contextlib
import socket
import subprocess
import sys
from collections.abc import Iterator

import psutil
import pytest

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

_LISTENER = """
import socket, time
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen()
print(s.getsockname()[1], flush=True)
time.sleep(60)
"""

_PARENT = """
import subprocess, sys, time
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
print(child.pid, flush=True)
time.sleep(60)
"""


@contextlib.contextmanager
def _spawn(code: str) -> Iterator[tuple[subprocess.Popen[bytes], int]]:
    """Run *code* and yield the process with the integer it prints first."""
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE)
    try:
        assert proc.stdout is not None
        yield proc, int(proc.stdout.readline())
    finally:
        proc.kill()
        proc.wait(timeout=10)
        if proc.stdout is not None:
            proc.stdout.close()


def test_wait_for_owned_listener_accepts_the_launched_process() -> None:
    with _spawn(_LISTENER) as (proc, port):
        assert process.wait_for_owned_listener(proc, port, timeout=10.0) is True


def test_wait_for_owned_listener_rejects_a_port_squatter() -> None:
    with _spawn("import time; print(0, flush=True); time.sleep(60)") as (proc, _), socket.socket() as squatter:
        squatter.bind(("127.0.0.1", 0))
        squatter.listen()
        port = squatter.getsockname()[1]

        assert process.port_open("127.0.0.1", port) is True
        assert process.wait_for_owned_listener(proc, port, timeout=1.0) is False


def test_terminate_tree_stops_descendants_but_not_unrelated_same_exe_process() -> None:
    with _spawn(_PARENT) as (unrelated, _), _spawn(_PARENT) as (proc, child_pid):
        child = psutil.Process(child_pid)
        unrelated_children = process.descendants(unrelated.pid)
        try:
            assert process.terminate_tree(proc, timeout=10.0) == 0
            assert not child.is_running()
            assert unrelated.poll() is None
        finally:
            for leftover in unrelated_children:
                leftover.kill()


def test_terminate_tree_stops_known_descendants_after_the_parent_crashed() -> None:
    with _spawn(_PARENT) as (proc, child_pid):
        child = psutil.Process(child_pid)
        known = process.descendants(proc.pid)
        proc.kill()
        proc.wait(timeout=10)

        assert process.terminate_tree(proc, timeout=10.0, known=known) == 0
        assert not child.is_running()


def test_terminate_tree_kills_a_process_that_ignores_terminate(monkeypatch: pytest.MonkeyPatch) -> None:
    with _spawn("import time; print(0, flush=True); time.sleep(60)") as (proc, _):
        monkeypatch.setattr(proc, "terminate", lambda: None)

        assert process.terminate_tree(proc, timeout=0.5) == 0
        assert proc.poll() is not None
