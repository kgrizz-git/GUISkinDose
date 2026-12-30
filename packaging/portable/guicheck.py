"""Frozen headless GUI check for the portable app (``--gui-check DIR``).

Starts the real browser-mode GUI on an ephemeral loopback port, bootstraps a
session cookie from the launch token, fetches ``/`` and one bundled static
asset, asserts unauthenticated requests are rejected, and shuts the server
down. The report holds booleans, status codes, byte counts, and seconds only:
no token, no path, no URL, and no response body.
"""

from __future__ import annotations

import http.client
import json
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

OWNED_SUBDIR = "guiskindose-guicheck"
# Served by register_gui_static_files(); a help page is read from disk, not HTTP.
STATIC_ASSET = "/guiskindose-static/guiskindose_icon.svg"
REQUEST_TIMEOUT_S = 10.0


def _get(port: int, path: str, cookie: str = "") -> tuple[int, str, str, bytes]:
    """One loopback GET; returns (status, Set-Cookie, Content-Type, body)."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=REQUEST_TIMEOUT_S)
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


def _cookie_pair(set_cookie: str) -> str:
    """The ``name=value`` pair from a Set-Cookie header (attributes dropped)."""
    return set_cookie.split(";", 1)[0].strip()


def _failure_record(exc: BaseException) -> dict[str, Any]:
    """Error class and location only: exception text can carry paths or URLs."""
    from guiskindose.privacy import exception_class_name, innermost_location

    return {"error_type": exception_class_name(exc), "at": innermost_location(exc)}


def _write_atomic(path: Path, text: str) -> None:
    """Write *text* beside *path*, then replace it in one step."""
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def _exercise(
    port: int,
    token: str,
    checks: dict[str, bool],
    codes: dict[str, int],
    sizes: dict[str, int],
) -> None:
    """Run the HTTP checks against one listening server; fill the report maps."""
    status, _set_cookie, _content_type, body = _get(port, "/")
    checks["unauthenticated_root_rejected"] = status == 403
    codes["root_unauth"] = status
    sizes["root_unauth"] = len(body)

    status, set_cookie, _content_type, _body = _get(port, f"/?token={quote(token, safe='')}")
    checks["token_bootstrap_redirect"] = status == 302
    codes["root_token"] = status
    cookie = _cookie_pair(set_cookie)
    checks["session_cookie_set"] = cookie.startswith("guiskindose_session=")

    status, _set_cookie, _content_type, body = _get(port, "/", cookie)
    checks["authenticated_root_ok"] = status == 200 and b"GUISkinDose" in body
    codes["root_auth"] = status
    sizes["root_auth"] = len(body)

    status, _set_cookie, content_type, body = _get(port, STATIC_ASSET, cookie)
    checks["static_asset_ok"] = (
        status == 200 and content_type.startswith("image/svg") and b"<svg" in body[:500]
    )
    codes["static"] = status
    sizes["static"] = len(body)


def run_gui_check(output_dir: str) -> int:
    """Run the frozen GUI check, write ``guicheck_report.json``, and return an exit code."""
    started = time.perf_counter()
    out_dir = Path(output_dir) / OWNED_SUBDIR
    out_dir.mkdir(parents=True, exist_ok=True)
    checks = {
        "server_listened": False,
        "unauthenticated_root_rejected": False,
        "token_bootstrap_redirect": False,
        "session_cookie_set": False,
        "authenticated_root_ok": False,
        "static_asset_ok": False,
        "server_stopped": False,
    }
    codes: dict[str, int] = {}
    sizes: dict[str, int] = {}
    report: dict[str, Any] = {
        "frozen": bool(getattr(sys, "frozen", False)),
        "platform": sys.platform,
        "checks": checks,
        "status_codes": codes,
        "response_bytes": sizes,
    }
    handle = None
    try:
        from guiskindose.gui.server import start_gui_server

        handle = start_gui_server(port=0, open_browser=False, announce_token=False)
        checks["server_listened"] = True
        _exercise(handle.port, handle.token, checks, codes, sizes)
    except Exception as exc:
        report["error"] = _failure_record(exc)
    finally:
        if handle is not None:
            checks["server_stopped"] = handle.stop()
        report["passed"] = all(checks.values()) and "error" not in report
        report["total_seconds"] = round(time.perf_counter() - started, 2)
        _write_atomic(out_dir / "guicheck_report.json", json.dumps(report, indent=2))
    print(f"gui-check passed={report['passed']} frozen={report['frozen']} checks={sum(checks.values())}/{len(checks)}")
    return 0 if report["passed"] else 1
