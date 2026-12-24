"""Shared owned-process and loopback-listener helpers for GUI smoke scripts.

Used by ``packaging/portable/gui_launch_smoke.py`` and
``scripts/portable_gui_e2e.py``. ``terminate_tree`` touches only the launched
process and its descendants. ``terminate`` also sweeps processes whose
executable resolves to the supplied path, excluding pre-existing PIDs owned by
another session.
"""

from __future__ import annotations

import contextlib
import socket
import subprocess
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import psutil

_POLL_SECONDS = 0.5


def port_open(host: str, port: int) -> bool:
    """True when a TCP connection to host:port succeeds."""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def wait_for_port(host: str, port: int, timeout: float) -> bool:
    """Poll host:port until it accepts a connection or the timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if port_open(host, port):
            return True
        time.sleep(_POLL_SECONDS)
    return False


def free_loopback_port() -> int:
    """Return an OS-assigned free TCP port on 127.0.0.1."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        assert isinstance(port, int)
        return port


def matching_processes(exe: Path, exclude_pids: set[int] | None = None) -> list[Any]:
    """Live processes whose executable resolves to *exe* (window children included)."""
    target = exe.resolve()
    excluded = exclude_pids or set()
    found: list[Any] = []
    for process in psutil.process_iter(["exe"]):
        try:
            if getattr(process, "pid", None) in excluded:
                continue
            candidate = process.info.get("exe")
            if candidate and Path(candidate).resolve() == target:
                found.append(process)
        except (psutil.Error, OSError):
            continue
    return found


def process_count(exe: Path, exclude_pids: set[int] | None = None) -> int:
    """Number of live processes for *exe* not in *exclude_pids*."""
    return len(matching_processes(exe, exclude_pids))


def kill_matching(exe: Path, exclude_pids: set[int] | None = None) -> None:
    """Kill processes running *exe* except *exclude_pids*; window children included."""
    for process in matching_processes(exe, exclude_pids):
        with contextlib.suppress(psutil.Error, OSError):
            process.kill()


def descendants(pid: int) -> list[Any]:
    """Live descendants of *pid*, or an empty list when it is gone or unreadable."""
    try:
        return list(psutil.Process(pid).children(recursive=True))
    except (psutil.Error, OSError):
        return []


def owns_listener(pid: int, port: int) -> bool:
    """True when *pid* or one of its descendants listens on TCP *port*."""
    try:
        processes = [psutil.Process(pid), *descendants(pid)]
    except psutil.Error:
        return False
    for process in processes:
        with contextlib.suppress(psutil.Error, OSError):
            for connection in process.net_connections(kind="tcp"):
                if connection.status == psutil.CONN_LISTEN and connection.laddr.port == port:
                    return True
    return False


def _stop_process(proc: subprocess.Popen[bytes], timeout: float) -> None:
    """Terminate *proc*, killing it only when it outlives the timeout."""
    with contextlib.suppress(OSError):
        proc.terminate()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(OSError):
            proc.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=timeout)


def terminate_tree(proc: subprocess.Popen[bytes], timeout: float = 10.0, known: Iterable[Any] = ()) -> int:
    """Stop *proc* and its descendants only; return how many are still running.

    Pass an earlier ``descendants`` snapshot as *known*: descendants cannot be
    found through a parent that has already exited, for example after a crash.
    """
    children = list({*known, *descendants(proc.pid)})
    _stop_process(proc, timeout)
    for child in children:
        with contextlib.suppress(psutil.Error, OSError):
            child.kill()
    _gone, alive = psutil.wait_procs(children, timeout=timeout)
    return len(alive) + (proc.poll() is None)


def terminate(
    proc: subprocess.Popen[bytes],
    exe: Path,
    timeout: float = 10.0,
    exclude_pids: set[int] | None = None,
) -> int:
    """Terminate the app and same-exe survivors owned by this launch; return remaining count."""
    _stop_process(proc, timeout)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and process_count(exe, exclude_pids):
        kill_matching(exe, exclude_pids)
        time.sleep(0.2)
    return process_count(exe, exclude_pids)


def wait_for_owned_listener(proc: subprocess.Popen[bytes], port: int, timeout: float) -> bool:
    """True when the launched process tree is alive and itself listens on the loopback port."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        if port_open("127.0.0.1", port) and owns_listener(proc.pid, port):
            return proc.poll() is None
        time.sleep(_POLL_SECONDS)
    return False
