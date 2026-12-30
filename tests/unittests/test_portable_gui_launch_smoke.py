"""Tests for packaging/portable/gui_launch_smoke.py helpers.

A real launch needs a frozen portable app, so the workflows exercise that. The
pure pieces (port polling, process matching, log classification, safe console
reads) run here without launching anything.
"""

from __future__ import annotations

import importlib
import socket
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from typing import Any

import pytest

_PORTABLE = Path(__file__).resolve().parents[2] / "packaging" / "portable"


@pytest.fixture(scope="module")
def smoke() -> Any:
    sys.path.insert(0, str(_PORTABLE))
    try:
        yield importlib.import_module("gui_launch_smoke")
    finally:
        sys.path.remove(str(_PORTABLE))


class _FakeProcess:
    def __init__(self, exe: str, pid: int) -> None:
        self.info = {"exe": exe}
        self.pid = pid


def test_matching_processes_filters_by_executable(
    smoke: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    exe = tmp_path / "GUISkinDose"
    exe.write_bytes(b"")
    other = tmp_path / "other"
    other.write_bytes(b"")
    monkeypatch.setattr(
        smoke.psutil,
        "process_iter",
        lambda _fields: [_FakeProcess(str(exe), 1), _FakeProcess(str(other), 2), _FakeProcess(str(exe), 3)],
    )

    assert smoke._process_count(exe) == 2
    assert smoke._process_count(exe, {1}) == 1


def test_wait_for_port_detects_a_listener(smoke: Any) -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        assert smoke._process.wait_for_port("127.0.0.1", port, timeout=2.0) is True

    assert smoke._process.wait_for_port("127.0.0.1", port, timeout=0.2) is False


def test_wait_for_owned_listener_rejects_exited_process(smoke: Any) -> None:
    class _Exited:
        def poll(self) -> int:
            return 1

    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        assert smoke._wait_for_owned_listener(_Exited(), port, timeout=1.0) is False


def test_log_lines_reports_each_marker(smoke: Any) -> None:
    assert smoke._log_lines(f"{smoke.STARTUP_LINE}\n{smoke.READY_LINE}") == (True, True)
    assert smoke._log_lines(smoke.STARTUP_LINE) == (True, False)
    assert smoke._log_lines("nothing") == (False, False)


def test_read_text_missing_file_is_empty(smoke: Any, tmp_path: Path) -> None:
    assert smoke._read_text(tmp_path / "missing.log") == ""
    assert smoke._read_text(None) == ""


def test_console_text_reads_without_printing(smoke: Any) -> None:
    with tempfile.TemporaryFile() as console:
        console.write(b"hello\n")
        assert smoke._console_text(console) == "hello\n"


def test_snapshot_and_restore_logs_preserves_existing_history(smoke: Any, tmp_path: Path) -> None:
    base = tmp_path / "guiskindose-native.log"
    rotated = tmp_path / "guiskindose-native.log.1"
    base.write_bytes(b"old session")
    rotated.write_bytes(b"older session")

    saved = smoke._snapshot_and_clear_logs(base)
    assert not base.exists()
    assert not rotated.exists()

    base.write_bytes(b"this run")
    created = tmp_path / "guiskindose-native.log.2"
    created.write_bytes(b"this run rotated")
    smoke._restore_logs(base, saved)

    assert base.read_bytes() == b"old session"
    assert rotated.read_bytes() == b"older session"
    assert not created.exists()


def test_snapshot_failure_leaves_logs_untouched(
    smoke: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    base = tmp_path / "guiskindose-native.log"
    rotated = tmp_path / "guiskindose-native.log.1"
    base.write_bytes(b"old session")
    rotated.write_bytes(b"older session")
    original_read_bytes = Path.read_bytes

    def fail_base(path: Path) -> bytes:
        if path == base:
            raise PermissionError("denied")
        return original_read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", fail_base)

    with pytest.raises(PermissionError):
        smoke._snapshot_and_clear_logs(base)
    assert base.exists()
    assert rotated.exists()


def test_browser_mode_rejects_require_log_lines(smoke: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exe = tmp_path / "GUISkinDose"
    exe.write_bytes(b"")

    assert smoke.main(["--exe", str(exe), "--mode", "browser", "--require-log-lines"]) == 2
    assert "requires --mode native" in capsys.readouterr().out


def test_occupied_port_fails_before_launch(
    smoke: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exe = tmp_path / "GUISkinDose"
    exe.write_bytes(b"")
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        assert smoke.main(["--exe", str(exe), "--mode", "browser", "--port", str(port)]) == 1

    assert "already in use" in capsys.readouterr().out


def test_launch_env_browser_uses_noop_opener(smoke: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BROWSER", "custom-opener")
    assert smoke._launch_env("browser")["BROWSER"] == "true"
    assert smoke._launch_env("native")["BROWSER"] == "custom-opener"


_APP = """
import socket, subprocess, sys, time
subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
s = socket.socket(); s.bind(("127.0.0.1", int(sys.argv[1]))); s.listen()
time.sleep(60)
"""


def test_main_stops_only_the_tree_it_launched(
    smoke: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    port = smoke._process.free_loopback_port()
    launched: list[subprocess.Popen[Any]] = []
    snapshots: list[Any] = []
    others: list[subprocess.Popen[bytes]] = []

    def launch(_command: list[str], **kwargs: Any) -> subprocess.Popen[Any]:
        launched.append(subprocess.Popen([sys.executable, "-c", _APP, str(port)], **kwargs))
        # Same executable, started after the pre-launch snapshot by "another session".
        others.append(subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]))
        return launched[0]

    def record_descendants(pid: int) -> list[Any]:
        found = smoke._process.descendants(pid)
        snapshots.extend(found)
        return found

    fake = types.SimpleNamespace(Popen=launch, STDOUT=subprocess.STDOUT)
    monkeypatch.setattr(smoke, "subprocess", fake)
    monkeypatch.setattr(smoke, "_descendants", record_descendants)
    try:
        code = smoke.main(["--exe", sys.executable, "--mode", "browser", "--port", str(port)])

        assert code == 0, capsys.readouterr().out
        assert launched[0].poll() is not None
        assert snapshots
        assert not any(child.is_running() for child in snapshots)
        assert others[0].poll() is None
    finally:
        for process in [*launched, *others]:
            process.kill()
            process.wait(timeout=10)
