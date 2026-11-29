"""Download the phantom pack published for this application release.

The public entry point takes no URL and no transport override. The release URL
is derived from the running version by :mod:`guiskindose.phantom_pack_release`,
TLS is always verified, and redirects are restricted to GitHub's release hosts.
The downloaded stream is handed to :func:`phantom_pack_install.install_phantom_pack`,
so the manifest pin and per-member hashes are the same checks a local zip gets.
"""

from __future__ import annotations

import http.client
import logging
import socket
import ssl
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any, Protocol, cast

import certifi

from guiskindose.phantom_pack import PhantomPackError
from guiskindose.phantom_pack_install import (
    MAX_COMPRESSED_PACK_BYTES,
    InstallResult,
    install_phantom_pack,
)
from guiskindose.phantom_pack_release import (
    is_allowed_pack_url,
    is_allowed_redirect_url,
    pack_release_url,
)
from guiskindose.privacy import safe_error_event

_LOG = logging.getLogger(__name__)

_OPERATION = "phantom_pack_download"
_SOCKET_TIMEOUT_SECONDS = 5.0
_READ_CHUNK_BYTES = 64 * 1024
_SPOOL_MAX_BYTES = 8 * 1024 * 1024
_MAX_REDIRECTS = 5

DOWNLOAD_UNAVAILABLE = "This build has no downloadable phantom pack. Install a pack zip instead."
DOWNLOAD_NOT_PUBLISHED = (
    "No phantom pack is published for this GUISkinDose version. "
    "Install a pack zip, or use the GUISkinDose Full download."
)
DOWNLOAD_OFFLINE = (
    "Could not reach the GUISkinDose release server. Installed meshes are unchanged."
)
DOWNLOAD_TLS_FAILED = (
    "A secure connection to the GUISkinDose release server could not be established."
)
DOWNLOAD_REDIRECT_REFUSED = (
    "The download was redirected to an untrusted host and was stopped."
)
DOWNLOAD_TOO_LARGE = (
    "The phantom pack download exceeded the size limit and was stopped."
)
DOWNLOAD_INCOMPLETE = (
    "The phantom pack download did not finish. Installed meshes are unchanged."
)
DOWNLOAD_STORAGE_FAILED = (
    "The phantom pack could not be written to temporary storage. Installed meshes are unchanged."
)
DOWNLOAD_CANCELLED = "Download cancelled. Installed meshes are unchanged."
DOWNLOAD_FAILED = "Phantom pack download failed. Installed meshes are unchanged."


class PhantomPackDownloadError(PhantomPackError):
    """A download failure with a fixed, value-free user sentence."""


class PhantomPackDownloadCancelled(PhantomPackDownloadError):
    """The user cancelled the download before install."""


class DownloadProgress:
    """Thread-safe byte progress written by the worker and read by the UI."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._received = 0
        self._total: int | None = None
        self._phase = "downloading"

    def update(self, *, received: int | None = None, total: int | None = None, phase: str | None = None) -> None:
        with self._lock:
            if received is not None:
                self._received = received
            if total is not None:
                self._total = total
            if phase is not None:
                self._phase = phase

    def snapshot(self) -> tuple[int, int | None, str]:
        """Return ``(received, total, phase)``."""
        with self._lock:
            return self._received, self._total, self._phase


class DownloadControl:
    """Cancel flag plus the response handle a cancel may close to unblock a read.

    ``begin_install`` and ``cancel`` share the lock, so the hand-off from the
    cancellable download to the install is one step: either a cancel already
    landed and no install starts, or the install owns the control and later
    cancel requests are refused instead of being silently swallowed.
    """

    def __init__(self) -> None:
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._interrupter: Callable[[], None] | None = None
        self._install_started = False

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def begin_install(self) -> bool:
        """Leave the cancellable phase atomically; False when a cancel already landed."""
        with self._lock:
            if self._event.is_set():
                return False
            self._install_started = True
            return True

    def bind_response(self, interrupter: Callable[[], None] | None) -> None:
        """Register the callable that wakes a blocked read; call it at once if already cancelled."""
        with self._lock:
            self._interrupter = interrupter
            cancelled = self._event.is_set()
        if cancelled and interrupter is not None:
            _close_quietly(interrupter)

    def cancel(self) -> bool:
        """Set the flag and interrupt the live response, unless the install has begun.

        Returns ``True`` when the request was accepted, ``False`` when the
        install already owns the control and cannot be stopped.
        """
        with self._lock:
            if self._install_started:
                return False
            self._event.set()
            interrupter = self._interrupter
        if interrupter is not None:
            _close_quietly(interrupter)
        return True


def _close_quietly(closer: Callable[[], None]) -> None:
    try:
        closer()
    except Exception:
        return


def _response_socket(response: Any) -> socket.socket | None:
    """Return the socket under a urllib response, if one is reachable."""
    fp = getattr(response, "fp", None)
    raw = getattr(fp, "raw", None)
    sock = getattr(raw, "_sock", None)
    return sock if isinstance(sock, socket.socket) else None


def _interrupt_response(response: Any) -> None:
    """Wake a blocked read without closing the response from the cancelling thread.

    ``HTTPResponse.close()`` is not documented as safe while another thread is
    reading. A best-effort ``shutdown`` on the underlying socket unblocks the
    reader; the worker keeps ownership of the final close. Only a response with
    no reachable socket (test doubles) falls back to ``close()``.
    """
    sock = _response_socket(response)
    if sock is not None:
        try:
            sock.shutdown(socket.SHUT_RDWR)
            return
        except OSError:
            pass
    _close_quietly(response.close)


class _Transport(Protocol):
    """One HTTP request. Tests supply their own implementation."""

    def open(self, url: str, *, timeout: float) -> Any:
        """Open *url* and return a response object to stream and close."""


class _PinnedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only when its target is HTTPS on an allowed GitHub host."""

    max_redirections = _MAX_REDIRECTS

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        if not is_allowed_redirect_url(newurl):
            raise PhantomPackDownloadError(DOWNLOAD_REDIRECT_REFUSED)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

    def http_error_302(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
    ) -> Any:
        """Follow one allowed hop without reading the intermediate body.

        urllib's own handler calls ``fp.read()`` first, which would buffer an
        unbounded redirect body; close it instead. The host check and hop limit
        match the stdlib handler.
        """
        newurl = headers.get("location") or headers.get("uri")
        if not newurl:
            return None
        target = urllib.parse.urljoin(req.full_url, newurl)
        if not is_allowed_redirect_url(target):
            raise PhantomPackDownloadError(DOWNLOAD_REDIRECT_REFUSED)
        visited = getattr(req, "redirect_dict", None)
        if visited is None:
            visited = {}
            cast(Any, req).redirect_dict = visited
        if visited.get(target, 0) >= self.max_repeats or len(visited) >= self.max_redirections:
            raise urllib.error.HTTPError(req.full_url, code, "redirect limit reached", headers, fp)
        visited[target] = visited.get(target, 0) + 1
        new_request = self.redirect_request(req, fp, code, msg, headers, target)
        if new_request is None:
            return None
        cast(Any, new_request).redirect_dict = visited
        _close_quietly(fp.close)
        return self.parent.open(new_request, timeout=getattr(req, "timeout", None))

    http_error_301 = http_error_302
    http_error_303 = http_error_302
    http_error_307 = http_error_302
    http_error_308 = http_error_302


def _tls_context() -> ssl.SSLContext:
    """Return the shared verified context; never disable verification."""
    context = ssl.create_default_context(cafile=certifi.where())
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


class _UrllibTransport:
    """Production transport: verified HTTPS, environment proxies, pinned redirects."""

    def __init__(self, *, app_version: str) -> None:
        self._app_version = app_version
        self._opener = urllib.request.build_opener(
            urllib.request.ProxyHandler(),
            urllib.request.HTTPSHandler(context=_tls_context()),
            _PinnedRedirectHandler(),
        )

    def open(self, url: str, *, timeout: float) -> Any:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/zip",
                "Connection": "close",
                "User-Agent": f"GUISkinDose/{self._app_version}",
            },
        )
        return self._opener.open(request, timeout=timeout)


def _content_length(headers: Any) -> int | None:
    try:
        raw = headers.get("Content-Length")
        value = int(raw) if raw is not None else 0
    except (TypeError, ValueError):
        # A malformed header is ignored; the streaming cap in _read_body still applies.
        return None
    return value if value > 0 else None


def _transport_error_message(exc: BaseException) -> str:
    """Map one transport exception to a fixed user sentence."""
    if isinstance(exc, urllib.error.HTTPError):
        return DOWNLOAD_NOT_PUBLISHED if exc.code == 404 else DOWNLOAD_FAILED
    if isinstance(exc, (ssl.SSLError, ssl.CertificateError)):
        return DOWNLOAD_TLS_FAILED
    if isinstance(exc, urllib.error.URLError):
        if isinstance(exc.reason, (ssl.SSLError, ssl.CertificateError)):
            return DOWNLOAD_TLS_FAILED
        return DOWNLOAD_OFFLINE
    if isinstance(exc, (TimeoutError, OSError)):
        return DOWNLOAD_OFFLINE
    return DOWNLOAD_FAILED


def _open_response(transport: _Transport, url: str, control: DownloadControl) -> Any:
    """Open *url* and map transport failures to fixed sentences."""
    try:
        return transport.open(url, timeout=_SOCKET_TIMEOUT_SECONDS)
    except PhantomPackDownloadError:
        raise
    except Exception as exc:
        safe_error_event(_LOG, _OPERATION, exc)
        if control.cancelled:
            raise PhantomPackDownloadCancelled(DOWNLOAD_CANCELLED) from None
        raise PhantomPackDownloadError(_transport_error_message(exc)) from None


def _read_chunk(response: Any, *, control: DownloadControl) -> bytes:
    """Read one chunk, mapping a closed/failed response to the right fixed sentence."""
    try:
        return response.read(_READ_CHUNK_BYTES)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        if control.cancelled:
            raise PhantomPackDownloadCancelled(DOWNLOAD_CANCELLED) from exc
        safe_error_event(_LOG, _OPERATION, exc)
        raise PhantomPackDownloadError(DOWNLOAD_INCOMPLETE) from None
    except Exception as exc:
        # A cancel shuts the socket down from another thread. ``SSLSocket.shutdown``
        # clears its TLS object, so a read racing it can fail with an arbitrary
        # error (for example AttributeError). After a cancel that is still a cancel.
        if control.cancelled:
            raise PhantomPackDownloadCancelled(DOWNLOAD_CANCELLED) from exc
        raise


def _copy_chunks(
    response: Any,
    spool: IO[bytes],
    *,
    control: DownloadControl,
    progress: DownloadProgress,
) -> int:
    """Copy the body under the running size cap; return the received byte count."""
    received = 0
    while True:
        if control.cancelled:
            raise PhantomPackDownloadCancelled(DOWNLOAD_CANCELLED)
        chunk = _read_chunk(response, control=control)
        if not chunk:
            return received
        received += len(chunk)
        if received > MAX_COMPRESSED_PACK_BYTES:
            raise PhantomPackDownloadError(DOWNLOAD_TOO_LARGE)
        try:
            spool.write(chunk)
        except OSError as exc:
            # The spool may have rolled to disk (full, read-only, or removed)
            # since the download began; never let a raw path-bearing error out.
            safe_error_event(_LOG, _OPERATION, exc)
            raise PhantomPackDownloadError(DOWNLOAD_STORAGE_FAILED) from None
        progress.update(received=received)


def _read_body(
    response: Any,
    spool: IO[bytes],
    *,
    control: DownloadControl,
    progress: DownloadProgress,
) -> None:
    """Stream the response into *spool* under the compressed-size cap."""
    total = _content_length(getattr(response, "headers", {}))
    if total is not None and total > MAX_COMPRESSED_PACK_BYTES:
        raise PhantomPackDownloadError(DOWNLOAD_TOO_LARGE)
    progress.update(total=total)
    control.bind_response(lambda: _interrupt_response(response))
    try:
        received = _copy_chunks(response, spool, control=control, progress=progress)
        # A cancel that lands after the last chunk must win over a short-body
        # report; otherwise the user sees "did not finish" for their own cancel.
        if control.cancelled:
            raise PhantomPackDownloadCancelled(DOWNLOAD_CANCELLED)
        if total is not None and received != total:
            raise PhantomPackDownloadError(DOWNLOAD_INCOMPLETE)
    finally:
        control.bind_response(None)
    spool.seek(0)


def _download_from(
    url: str,
    *,
    transport: _Transport,
    expected_manifest_sha256: str,
    app_version: str,
    user_library_dir: Path,
    shipped_dir: Path,
    control: DownloadControl,
    progress: DownloadProgress,
) -> InstallResult:
    """Private transport seam used by tests; production callers use the public function."""
    if not is_allowed_pack_url(url):
        raise PhantomPackDownloadError(DOWNLOAD_UNAVAILABLE)
    response = _open_response(transport, url, control)
    with tempfile.SpooledTemporaryFile(max_size=_SPOOL_MAX_BYTES, prefix="guiskindose-pack-") as spool:
        with response:
            _read_body(response, spool, control=control, progress=progress)
        # Take the cancel decision and the phase flip as one step. A cancel that
        # lands after the last chunk must stop the install; a cancel that lands
        # after this point is refused by ``DownloadControl.cancel`` instead of
        # reporting "cancelling" while the install completes.
        if not control.begin_install():
            raise PhantomPackDownloadCancelled(DOWNLOAD_CANCELLED)
        progress.update(phase="installing")
        return install_phantom_pack(
            spool,
            user_library_dir=user_library_dir,
            shipped_dir=shipped_dir,
            expected_manifest_sha256=expected_manifest_sha256,
            app_version=app_version,
        )


def download_release_pack(
    *,
    expected_manifest_sha256: str,
    app_version: str,
    user_library_dir: Path,
    shipped_dir: Path,
    control: DownloadControl,
    progress: DownloadProgress,
) -> InstallResult:
    """Download this build's pinned phantom pack and install it.

    The public API deliberately accepts no URL, opener, transport, or insecure
    flag. Tests use the private ``_download_from`` seam.
    """
    url = pack_release_url(app_version)
    if url is None:
        raise PhantomPackDownloadError(DOWNLOAD_UNAVAILABLE)
    return _download_from(
        url,
        transport=_UrllibTransport(app_version=app_version),
        expected_manifest_sha256=expected_manifest_sha256,
        app_version=app_version,
        user_library_dir=user_library_dir,
        shipped_dir=shipped_dir,
        control=control,
        progress=progress,
    )
