"""Unit tests for the loopback security middleware (no server needed)."""

from __future__ import annotations

import asyncio

import pytest

from guiskindose.gui.loopback_security import (
    SESSION_COOKIE_NAME,
    LoopbackSecurityConfig,
    LoopbackSecurityMiddleware,
    configure_loopback_security,
    generate_launch_token,
)


async def _ok_app(scope: dict, receive, send) -> None:
    if scope["type"] == "websocket":
        await send({"type": "websocket.accept"})
        return
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def _http_scope(
    *,
    host: str = "127.0.0.1:8765",
    origin: str | None = None,
    cookie: str = "",
    path: str = "/",
    query: bytes = b"",
    method: str = "GET",
) -> dict:
    headers = [(b"host", host.encode("latin-1"))]
    if origin is not None:
        headers.append((b"origin", origin.encode("latin-1")))
    if cookie:
        headers.append((b"cookie", cookie.encode("latin-1")))
    return {
        "type": "http",
        "http_version": "1.1",
        "method": method,
        "path": path,
        "query_string": query,
        "headers": headers,
    }


def _ws_scope(*, host: str = "127.0.0.1:8765", origin: str = "", cookie: str = "") -> dict:
    headers = [(b"host", host.encode("latin-1"))]
    if origin:
        headers.append((b"origin", origin.encode("latin-1")))
    if cookie:
        headers.append((b"cookie", cookie.encode("latin-1")))
    return {"type": "websocket", "path": "/socket.io/", "headers": headers}


@pytest.fixture
def live_config():
    token, config = generate_launch_token()
    configure_loopback_security(config)
    yield token, config
    configure_loopback_security(None)


async def _run(mw: LoopbackSecurityMiddleware, scope: dict) -> list[dict]:
    sent: list[dict] = []

    async def send(message: dict) -> None:
        sent.append(message)

    async def receive() -> dict:
        return {"type": "http.request", "body": b"", "more_body": False}

    await mw(scope, receive, send)
    return sent


def _status(sent: list[dict]) -> int | None:
    for message in sent:
        if message["type"] == "http.response.start":
            return message["status"]
        if message["type"] == "websocket.close":
            return message["code"]
    return None


def _set_cookie(sent: list[dict]) -> str:
    for message in sent:
        if message["type"] == "http.response.start":
            for name, value in message.get("headers", []):
                if name == b"set-cookie":
                    return value.decode("ascii").split(";", 1)[0]
    raise AssertionError("no set-cookie header")


def test_passthrough_without_config() -> None:
    configure_loopback_security(None)
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _http_scope(host="evil.com")))
    assert _status(sent) == 200


def test_bad_host_rejected_http(live_config) -> None:
    _, _ = live_config
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _http_scope(host="evil.com")))
    assert _status(sent) == 400


def test_bad_host_rejected_websocket(live_config) -> None:
    _, _ = live_config
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _ws_scope(host="evil.com", origin="http://evil.com")))
    assert _status(sent) == 4403


def test_websocket_requires_allowlisted_origin(live_config) -> None:
    _, _ = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)
    assert _status(asyncio.run(_run(mw, _ws_scope(origin="http://evil.com")))) == 4403
    assert _status(asyncio.run(_run(mw, _ws_scope()))) == 4403


def test_websocket_missing_origin_with_session_passes(live_config) -> None:
    """Browsers always send Origin, so a missing one is a non-browser client:
    admitted with a session, rejected without (browser mode)."""
    token, _ = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)
    assert _status(asyncio.run(_run(mw, _ws_scope()))) == 4403
    sent = asyncio.run(_run(mw, _http_scope(query=f"token={token}".encode("ascii"))))
    cookie = _set_cookie(sent)
    sent = asyncio.run(_run(mw, _ws_scope(cookie=cookie)))
    assert sent
    assert sent[0]["type"] == "websocket.accept"


def test_websocket_requires_session_cookie(live_config) -> None:
    """Sockets skip nothing: no cookie (or a forged one) means no socket."""
    token, _ = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)
    origin = "http://127.0.0.1:8765"
    assert _status(asyncio.run(_run(mw, _ws_scope(origin=origin)))) == 4403
    assert _status(asyncio.run(_run(mw, _ws_scope(origin=origin, cookie=f"{SESSION_COOKIE_NAME}=tampered")))) == 4403
    sent = asyncio.run(_run(mw, _http_scope(query=f"token={token}".encode("ascii"))))
    cookie = _set_cookie(sent)
    sent = asyncio.run(_run(mw, _ws_scope(origin=origin, cookie=cookie)))
    assert sent
    assert sent[0]["type"] == "websocket.accept"


def test_native_websocket_needs_no_cookie() -> None:
    """Native exemption covers sockets too (Host/Origin still enforced)."""
    configure_loopback_security(LoopbackSecurityConfig(require_token=False))
    try:
        sent = asyncio.run(
            _run(
                LoopbackSecurityMiddleware(_ok_app),
                _ws_scope(origin="http://127.0.0.1:8765"),
            )
        )
        assert sent
        assert sent[0]["type"] == "websocket.accept"
        sent = asyncio.run(
            _run(
                LoopbackSecurityMiddleware(_ok_app),
                _ws_scope(origin="http://evil.com"),
            )
        )
        assert _status(sent) == 4403
        sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _ws_scope()))
        assert sent
        assert sent[0]["type"] == "websocket.accept"
    finally:
        configure_loopback_security(None)


def test_bootstrap_issues_cookie_then_session_passes(live_config) -> None:
    token, _ = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)
    sent = asyncio.run(_run(mw, _http_scope(query=f"token={token}".encode("ascii"))))
    assert _status(sent) == 302
    cookie = _set_cookie(sent)
    assert cookie.startswith(f"{SESSION_COOKIE_NAME}=")
    assert b"HttpOnly" in sent[0]["headers"][1][1]
    sent = asyncio.run(_run(mw, _http_scope(cookie=cookie)))
    assert _status(sent) == 200
    assert sent[1] == {"type": "http.response.body", "body": b"ok"}


def test_bootstrap_redirect_strips_token(live_config) -> None:
    token, _ = live_config
    sent = asyncio.run(
        _run(
            LoopbackSecurityMiddleware(_ok_app),
            _http_scope(path="/", query=f"token={token}&foo=bar".encode("ascii")),
        )
    )
    locations = [
        value
        for message in sent
        if message["type"] == "http.response.start"
        for name, value in message.get("headers", [])
        if name == b"location"
    ]
    assert locations == [b"/?foo=bar"]


def test_bootstrap_redirect_preserves_query_encoding(live_config) -> None:
    """Values with '+'/'%20' must round-trip, not corrupt into spaces."""
    token, _ = live_config
    sent = asyncio.run(
        _run(
            LoopbackSecurityMiddleware(_ok_app),
            _http_scope(path="/", query=f"token={token}&note=a%2Fb+c".encode("ascii")),
        )
    )
    locations = [
        value
        for message in sent
        if message["type"] == "http.response.start"
        for name, value in message.get("headers", [])
        if name == b"location"
    ]
    assert locations == [b"/?note=a%2Fb+c"]


def test_bootstrap_redirect_uses_raw_path_bytes(live_config) -> None:
    """Non-latin-1 path characters must survive the redirect unmangled."""
    token, _ = live_config
    scope = _http_scope(path="/caf\u00e9", query=f"token={token}".encode("ascii"))
    scope["raw_path"] = "/caf%C3%A9".encode("ascii")
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), scope))
    locations = [
        value
        for message in sent
        if message["type"] == "http.response.start"
        for name, value in message.get("headers", [])
        if name == b"location"
    ]
    assert locations == ["/caf%C3%A9".encode("ascii")]


@pytest.mark.parametrize(
    ("path", "raw_path", "expected"),
    [
        ("/", b"//evil.test/", b"/evil.test/"),
        ("/", b"/\\evil.test/", b"/evil.test/"),
        ("/", b"///evil.test", b"/evil.test"),
        ("/", b"\\evil.test", b"/evil.test"),
        ("//evil.test/", None, b"/evil.test/"),
    ],
)
def test_bootstrap_redirect_never_protocol_relative(
    live_config, path: str, raw_path: bytes | None, expected: bytes
) -> None:
    """A '//host' path (raw_path or decoded path) must not become a Location that leaves loopback."""
    token, _ = live_config
    scope = _http_scope(path=path, query=f"token={token}".encode("ascii"))
    if raw_path is not None:
        scope["raw_path"] = raw_path
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), scope))
    locations = [
        value
        for message in sent
        if message["type"] == "http.response.start"
        for name, value in message.get("headers", [])
        if name == b"location"
    ]
    assert locations == [expected]


def test_refusal_carries_probe_proof_only_for_valid_nonce(live_config) -> None:
    """The 403 answers a well-formed probe nonce with HMAC(probe_secret, nonce)."""
    import hashlib
    import hmac

    _, config = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)

    def proof_for(nonce: str, *, path: str = "/", query: bytes = b"", method: str = "GET") -> list[bytes]:
        scope = _http_scope(path=path, query=query, method=method)
        scope["headers"].append((b"x-guiskindose-probe", nonce.encode("latin-1")))
        sent = asyncio.run(_run(mw, scope))
        assert _status(sent) == 403
        return [
            value
            for message in sent
            if message["type"] == "http.response.start"
            for name, value in message.get("headers", [])
            if name == b"x-guiskindose-proof"
        ]

    nonce = "ab" * 16
    expected = hmac.new(config.probe_secret, nonce.encode("ascii"), hashlib.sha256).hexdigest()
    assert proof_for(nonce) == [expected.encode("ascii")]
    assert proof_for("not-hex!") == []
    assert proof_for("a" * 129) == []
    assert proof_for(nonce, path="/api/x") == []
    assert proof_for(nonce, query=b"a=1") == []
    assert proof_for(nonce, method="POST") == []


def test_wrong_token_and_tampered_cookie_rejected(live_config) -> None:
    _, _ = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)
    assert _status(asyncio.run(_run(mw, _http_scope(query=b"token=wrong")))) == 403
    assert _status(asyncio.run(_run(mw, _http_scope(cookie=f"{SESSION_COOKIE_NAME}=tampered")))) == 403
    assert _status(asyncio.run(_run(mw, _http_scope()))) == 403


def test_state_changing_request_with_foreign_origin_rejected(live_config) -> None:
    token, _ = live_config
    mw = LoopbackSecurityMiddleware(_ok_app)
    sent = asyncio.run(_run(mw, _http_scope(query=f"token={token}".encode("ascii"))))
    cookie = _set_cookie(sent)
    sent = asyncio.run(_run(mw, _http_scope(method="POST", origin="http://evil.com", cookie=cookie)))
    assert _status(sent) == 403


def test_native_style_config_skips_token(live_config) -> None:
    _, _ = live_config
    configure_loopback_security(LoopbackSecurityConfig(require_token=False))
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _http_scope()))
    assert _status(sent) == 200


def test_non_http_scope_passes_through(live_config) -> None:
    _, _ = live_config
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), {"type": "lifespan"}))
    assert _status(sent) == 200


def test_non_ascii_query_rejected(live_config) -> None:
    _, _ = live_config
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _http_scope(query=b"\xff\xfetoken=x")))
    assert _status(sent) == 403


def test_percent_encoded_unicode_token_rejected_without_error(live_config) -> None:
    """%C3%A9 decodes past the ASCII-bytes guard; it must 403, not 500."""
    _, _ = live_config
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _http_scope(query=b"token=%C3%A9")))
    assert _status(sent) == 403


def test_malformed_cookie_treated_as_no_session(live_config, monkeypatch) -> None:
    _, _ = live_config
    import guiskindose.gui.loopback_security as loopback_security

    class _Unparseable:
        def load(self, _header: str) -> None:
            raise ValueError("bad cookie")

    monkeypatch.setattr(loopback_security, "SimpleCookie", lambda: _Unparseable())
    sent = asyncio.run(_run(LoopbackSecurityMiddleware(_ok_app), _http_scope(cookie="x=y")))
    assert _status(sent) == 403


def _config_for_port(port: int, *, require_token: bool = True):
    from guiskindose.gui.loopback_security import LoopbackSecurityConfig

    return LoopbackSecurityConfig.for_port(port, require_token=require_token)


def test_custom_port_scopes_rejection(live_config) -> None:
    """A config for :9999 rejects :8765 Host/Origin values, accepts its own."""
    token, live = live_config
    from dataclasses import replace

    import guiskindose.gui.loopback_security as loopback_security

    configure_loopback_security(replace(_config_for_port(9999), launch_token_hash=live.launch_token_hash))
    try:
        mw = LoopbackSecurityMiddleware(_ok_app)
        assert (
            _status(
                asyncio.run(
                    _run(
                        mw,
                        _http_scope(
                            host="127.0.0.1:8765",
                            origin="http://127.0.0.1:8765",
                            query=f"token={token}".encode("ascii"),
                        ),
                    )
                )
            )
            == 400
        )
        sent = asyncio.run(_run(mw, _http_scope(host="127.0.0.1:9999", query=f"token={token}".encode("ascii"))))
        assert _status(sent) == 302
        cookie = _set_cookie(sent)
        sent = asyncio.run(
            _run(
                mw,
                _ws_scope(host="127.0.0.1:9999", origin="http://127.0.0.1:9999", cookie=cookie),
            )
        )
        assert sent
        assert sent[0]["type"] == "websocket.accept"
        sent = asyncio.run(
            _run(
                mw,
                _ws_scope(host="127.0.0.1:9999", origin="http://127.0.0.1:8765", cookie=cookie),
            )
        )
        assert _status(sent) == 4403
    finally:
        configure_loopback_security(None)
    assert loopback_security.get_loopback_security_config() is None


def test_probe_own_server_requires_hmac_proof(live_config) -> None:
    """The auto-open gate trusts only a listener that proves it holds probe_secret.

    A squatter that copies the public 403 refusal body, without the proof, fails.
    """
    import threading
    from collections.abc import Callable
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from guiskindose.gui.loopback_security import _FORBIDDEN_BODY, _probe_proof, probe_own_server

    _, config = live_config

    def _make_handler(status: int, body: bytes, prove: Callable[[str], str] | None) -> type[BaseHTTPRequestHandler]:
        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self.send_response(status)
                nonce = self.headers.get("x-guiskindose-probe", "")
                if prove is not None:
                    self.send_header("x-guiskindose-proof", prove(nonce))
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:
                pass

        return _Handler

    def _run_server(status: int, body: bytes, prove: Callable[[str], str] | None = None) -> int:
        server = HTTPServer(("127.0.0.1", 0), _make_handler(status, body, prove))
        port = server.server_address[1]
        assert isinstance(port, int)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.daemon = True
        thread.start()
        return port

    own = _run_server(403, _FORBIDDEN_BODY, lambda nonce: _probe_proof(config.probe_secret, nonce))
    assert probe_own_server("127.0.0.1", own) is True
    spoof = _run_server(403, _FORBIDDEN_BODY)
    assert probe_own_server("127.0.0.1", spoof) is False
    wrong_key = _run_server(403, _FORBIDDEN_BODY, lambda nonce: _probe_proof(b"x" * 32, nonce))
    assert probe_own_server("127.0.0.1", wrong_key) is False
    assert probe_own_server("127.0.0.1", _run_server(200, b"ok")) is False
    oversized = _run_server(403, _FORBIDDEN_BODY + b"x" * 4096, lambda nonce: _probe_proof(config.probe_secret, nonce))
    assert probe_own_server("127.0.0.1", oversized) is False
    import socket as socket_module

    with socket_module.socket(socket_module.AF_INET, socket_module.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        closed_port = probe.getsockname()[1]
    assert isinstance(closed_port, int)
    assert probe_own_server("127.0.0.1", closed_port, timeout=0.5) is False


def test_probe_own_server_false_without_config() -> None:
    from guiskindose.gui.loopback_security import probe_own_server

    configure_loopback_security(None)
    assert probe_own_server("127.0.0.1", 8765, timeout=0.2) is False


def test_probe_own_server_against_real_middleware(live_config) -> None:
    """End to end: probe_own_server() accepts the real middleware over TCP."""
    import threading
    from dataclasses import replace
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from guiskindose.gui.loopback_security import probe_own_server

    middleware = LoopbackSecurityMiddleware(_ok_app)

    class _AsgiBridge(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path, _, query = self.path.partition("?")
            scope = _http_scope(host=self.headers.get("host", ""), path=path, query=query.encode("ascii"))
            scope["headers"] = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in self.headers.items()]
            sent = asyncio.run(_run(middleware, scope))
            start = next(m for m in sent if m["type"] == "http.response.start")
            body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
            self.send_response(start["status"])
            for name, value in start.get("headers", []):
                self.send_header(name.decode("latin-1"), value.decode("latin-1"))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), _AsgiBridge)
    port = server.server_address[1]
    assert isinstance(port, int)
    _, config = live_config
    configure_loopback_security(replace(config, allowed_hosts=(f"127.0.0.1:{port}",)))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        assert probe_own_server("127.0.0.1", port) is True
    finally:
        server.shutdown()


def test_is_valid_launch_token_accepts_generated_and_rejects_bad_values() -> None:
    from guiskindose.gui.loopback_security import is_valid_launch_token

    token, _ = generate_launch_token()
    assert is_valid_launch_token(token) is True
    assert is_valid_launch_token("a" * 43) is True
    for bad in (None, "", "short", "a" * 42, "a" * 129, "bad token", "tök" + "a" * 45):
        assert is_valid_launch_token(bad) is False


def test_launch_config_for_token_accepts_supplied_token_without_exposing_it() -> None:
    from guiskindose.gui.loopback_security import launch_config_for_token

    token = "a" * 43
    config = launch_config_for_token(8765, token)
    configure_loopback_security(config)
    try:
        assert token not in repr(config)
        assert config.launch_token_hash != token.encode("ascii")
        sent = asyncio.run(
            _run(
                LoopbackSecurityMiddleware(_ok_app),
                _http_scope(query=f"token={token}".encode("ascii")),
            )
        )
        assert _status(sent) == 302
        assert _set_cookie(sent).startswith(f"{SESSION_COOKIE_NAME}=")
        with pytest.raises(ValueError, match="invalid_launch_token"):
            launch_config_for_token(8765, "short")
    finally:
        configure_loopback_security(None)
