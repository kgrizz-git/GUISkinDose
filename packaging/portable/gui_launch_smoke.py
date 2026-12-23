#!/usr/bin/env python3
"""Launch a built portable app and assert its GUI comes up.

Native mode proves the frozen entry reaches its window (log lines and, when
``--min-processes`` is set, the window child process). Browser mode proves the
Linux server listens on loopback. Captured console output is never printed:
browser mode prints a launch URL that carries a credential. Output lines hold
booleans, counts, and seconds only.

Run from the repository root after ``uv sync``:
    uv run --no-sync python packaging/portable/gui_launch_smoke.py \
        --exe <app executable> --mode native --min-processes 2 --require-log-lines
"""

from __future__ import annotations

import argparse
import contextlib
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from typing import IO, Any

import psutil

STARTUP_LINE = "Portable GUI starting"
READY_LINE = "NiceGUI ready"
_POLL_SECONDS = 0.5


def _port_open(host: str, port: int) -> bool:
    """True when a TCP connection to host:port succeeds."""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def _wait_for_port(host: str, port: int, timeout: float) -> bool:
    """Poll host:port until it accepts a connection or the timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _port_open(host, port):
            return True
        time.sleep(_POLL_SECONDS)
    return False


def _matching_processes(exe: Path, exclude_pids: set[int] | None = None) -> list[Any]:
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


def _process_count(exe: Path, exclude_pids: set[int] | None = None) -> int:
    """Number of live processes for *exe* not in *exclude_pids*."""
    return len(_matching_processes(exe, exclude_pids))


def _kill_matching(exe: Path, exclude_pids: set[int] | None = None) -> None:
    """Kill processes running *exe* except *exclude_pids*; window children included."""
    for process in _matching_processes(exe, exclude_pids):
        with contextlib.suppress(psutil.Error, OSError):
            process.kill()


def _terminate(
    proc: subprocess.Popen[bytes],
    exe: Path,
    timeout: float = 10.0,
    exclude_pids: set[int] | None = None,
) -> int:
    """Terminate the app and same-exe survivors owned by this launch; return remaining count."""
    with contextlib.suppress(OSError):
        proc.terminate()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(OSError):
            proc.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=timeout)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and _process_count(exe, exclude_pids):
        _kill_matching(exe, exclude_pids)
        time.sleep(0.2)
    return _process_count(exe, exclude_pids)


def _wait_for_owned_listener(proc: subprocess.Popen[bytes], port: int, timeout: float) -> bool:
    """True when the launched process is alive and the loopback port accepts connections."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        if _port_open("127.0.0.1", port):
            return proc.poll() is None
        time.sleep(_POLL_SECONDS)
    return False


def _read_text(path: Path | None) -> str:
    """File text, or an empty string when unreadable."""
    if path is None:
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _log_lines(text: str) -> tuple[bool, bool]:
    """(startup line seen, ready line seen)."""
    return STARTUP_LINE in text, READY_LINE in text


def _native_log_path() -> Path | None:
    """The frozen entry's native log path for this user, if any."""
    from guiskindose.debug import default_native_log_path

    return default_native_log_path()


def _check(condition: bool, failures: list[str], message: str) -> None:
    """Record a PASS/FAIL line and collect failures."""
    print(("PASS" if condition else "FAIL") + f": {message}")
    if not condition:
        failures.append(message)


def _launch_env(mode: str) -> dict[str, str]:
    """Environment for the launch; browser mode never invokes a real opener."""
    env = os.environ.copy()
    if mode == "browser":
        env["BROWSER"] = "true"
    return env


def _console_text(console: IO[bytes]) -> str:
    """Captured console output, or an empty string when unreadable (never printed)."""
    try:
        console.seek(0)
        return console.read().decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return ""


def _observe(console: IO[bytes], log_path: Path | None, settle_seconds: float) -> tuple[bool, bool]:
    """Settle, then return (startup logged, ready logged) from log + console."""
    time.sleep(settle_seconds)
    return _log_lines(_read_text(log_path) + _console_text(console))


def _log_files(log_path: Path | None) -> list[Path]:
    """The base native log plus any rotated siblings for this session."""
    if log_path is None:
        return []
    return sorted({log_path, *log_path.parent.glob(log_path.name + "*")})


def _snapshot_and_clear_logs(log_path: Path | None) -> dict[Path, bytes]:
    """Save every existing native log before removing any; backup errors propagate."""
    saved: dict[Path, bytes] = {}
    files = _log_files(log_path)
    for path in files:
        try:
            if path.is_file():
                saved[path] = path.read_bytes()
        except FileNotFoundError:
            continue
    for path in files:
        with contextlib.suppress(OSError):
            path.unlink()
    return saved


def _restore_logs(log_path: Path | None, saved: dict[Path, bytes]) -> None:
    """Put the caller's original native logs back and drop files this launch created."""
    for path in _log_files(log_path):
        if path not in saved:
            with contextlib.suppress(OSError):
                path.unlink()
    for path, data in saved.items():
        with contextlib.suppress(OSError):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def main(argv: list[str] | None = None) -> int:
    """Launch the app once and print value-free PASS/FAIL lines."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True, help="portable app executable")
    parser.add_argument("--mode", choices=("native", "browser"), default="native")
    parser.add_argument("--port", type=int, default=8765, help="frozen entry's default/fallback port")
    parser.add_argument("--startup-timeout", type=float, default=120.0)
    parser.add_argument("--settle-seconds", type=float, default=15.0)
    parser.add_argument("--min-processes", type=int, default=0, help="0 disables the window-child count")
    parser.add_argument("--require-log-lines", action="store_true")
    args = parser.parse_args(argv)

    if args.require_log_lines and args.mode != "native":
        print("FAIL: --require-log-lines requires --mode native")
        return 2
    if not args.exe.is_file():
        print("FAIL: app executable missing")
        return 1
    if _port_open("127.0.0.1", args.port):
        print(f"FAIL: port {args.port} is already in use")
        return 1

    log_path = _native_log_path() if args.mode == "native" else None
    try:
        saved_logs = _snapshot_and_clear_logs(log_path)
    except OSError as exc:
        print(f"FAIL: could not back up existing native logs ({type(exc).__name__})")
        return 1
    preexisting_pids: set[int] = set()
    for process in _matching_processes(args.exe):
        pid = getattr(process, "pid", None)
        if isinstance(pid, int):
            preexisting_pids.add(pid)

    failures: list[str] = []
    try:
        with tempfile.TemporaryFile() as console:
            started_at = time.monotonic()
            try:
                proc = subprocess.Popen(
                    [str(args.exe)],
                    stdout=console,
                    stderr=subprocess.STDOUT,
                    env=_launch_env(args.mode),
                )
            except OSError as exc:
                print(f"FAIL: launch failed ({type(exc).__name__})")
                return 1
            try:
                up = _wait_for_owned_listener(proc, args.port, args.startup_timeout)
                startup_s = round(time.monotonic() - started_at, 1)
                processes = 0
                started_logged = ready_logged = False
                if up and args.mode == "native":
                    started_logged, ready_logged = _observe(console, log_path, args.settle_seconds)
                    processes = _process_count(args.exe, preexisting_pids)
            finally:
                survivors = _terminate(proc, args.exe, exclude_pids=preexisting_pids)
    finally:
        _restore_logs(log_path, saved_logs)

    _check(up, failures, f"loopback server listened (startup_s={startup_s})")
    if args.mode == "native" and args.min_processes:
        _check(
            processes >= args.min_processes,
            failures,
            f"window processes={processes} (min={args.min_processes})",
        )
    if args.require_log_lines:
        _check(started_logged, failures, f"log line present: {STARTUP_LINE!r}")
        _check(ready_logged, failures, f"log line present: {READY_LINE!r}")
    _check(survivors == 0, failures, f"app processes terminated (remaining={survivors})")

    if failures:
        print(f"RESULT: FAIL ({len(failures)} failing check(s))")
        return 1
    print("RESULT: PASS - portable GUI launch verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
