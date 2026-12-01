#!/usr/bin/env python3
"""Download a published phantom-pack asset through the approved redirect hosts.

The release workflow's public check runs this instead of ``curl -L``: the asset
URL is built from the code-owned release location and a ``vX.Y.Z`` tag argument,
never from caller-supplied text, and every hop is checked against the same host
set the application uses, so the workflow needs no second trust list. Each
attempt has a socket timeout and a total deadline, and the file is moved into
place only when the body is complete. Nothing prints a path, URL, or signed
query.
"""

from __future__ import annotations

import argparse
import http.client
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import certifi

REPO_ROOT = Path(__file__).resolve().parents[1]
# Run from a fresh clone without installing: import guiskindose from the checkout.
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.path_guard import confined_path  # noqa: E402

_SOCKET_TIMEOUT_SECONDS = 20.0
_ATTEMPT_SECONDS = 120.0
_HOP_LIMIT = 5
_READ_CHUNK_BYTES = 1024 * 1024
_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})
_BACKOFF_SECONDS = (2, 4, 8, 16, 32)

# One sentence, no tag and no URL, so a refusal can be pasted into any log.
_BAD_TAG_MESSAGE = "That tag is not a published release; use vX.Y.Z."


class FetchError(Exception):
    """A fixed failure sentence for the workflow log; never carries a path or URL."""


class _RetryableBodyError(Exception):
    """A truncated or mis-sized body; the attempt is retried and its partial file discarded."""


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """Refuse to follow redirects inside urllib so every hop can be checked first."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        return None


def _tls_context() -> ssl.SSLContext:
    """Return a verified TLS context; certificate checking is never disabled."""
    context = ssl.create_default_context(cafile=certifi.where())
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def build_opener() -> urllib.request.OpenerDirector:
    """Return the verified-HTTPS opener used by the workflow."""
    return urllib.request.build_opener(
        urllib.request.ProxyHandler(),
        urllib.request.HTTPSHandler(context=_tls_context()),
        _NoRedirects(),
    )


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("attempt deadline exceeded")
    return remaining


def _declared_length(headers: Any) -> int | None:
    """Return a non-negative ``Content-Length``, or ``None`` when absent or malformed."""
    raw = headers.get("Content-Length") if headers is not None else None
    try:
        value = int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None
    return value if value is not None and value >= 0 else None


def _shrink_read_timeout(response: Any, seconds: float) -> None:
    """Bound the next read by the attempt deadline, when the socket is reachable.

    Best effort: a response without a socket (test doubles) keeps the socket
    timeout the opener applied, so one read can overshoot by at most that.
    """
    from guiskindose.phantom_pack_download import _response_socket

    sock = _response_socket(response)
    if sock is None:
        return
    try:
        # Never lengthen the opener's socket timeout; only shorten it near the deadline.
        sock.settimeout(max(min(seconds, _SOCKET_TIMEOUT_SECONDS), 0.001))
    except OSError:
        return


def _next_hop(url: str, error: urllib.error.HTTPError) -> str:
    """Return the checked redirect target for *error*, or raise a fixed failure."""
    from guiskindose.phantom_pack_release import is_allowed_redirect_url

    location = error.headers.get("Location") if error.headers is not None else None
    if not location:
        raise FetchError("the release server sent no redirect target")
    target = urllib.parse.urljoin(url, location)
    if not is_allowed_redirect_url(target):
        raise FetchError("the download was redirected to a host outside the allowed set")
    return target


def _copy_body(response: Any, output: Path, *, deadline: float, expected: int | None) -> None:
    """Stream the body into *output* under the pack size cap, publishing it only when complete."""
    from guiskindose.phantom_pack_install import MAX_COMPRESSED_PACK_BYTES

    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_name(f"{output.name}.part")
    received = 0
    try:
        with partial.open("wb") as handle:
            while True:
                _shrink_read_timeout(response, _remaining(deadline))
                chunk = response.read(_READ_CHUNK_BYTES)
                if not chunk:
                    break
                received += len(chunk)
                if received > MAX_COMPRESSED_PACK_BYTES:
                    raise FetchError("the public pack is larger than the size limit")
                handle.write(chunk)
        if expected is not None and received != expected:
            raise _RetryableBodyError("the body did not match its declared length")
        _remaining(deadline)
        partial.replace(output)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise


def _download_once(start_url: str, output: Path, *, opener: Any, attempt_seconds: float) -> None:
    """Download *start_url* through approved hops into *output* in one bounded attempt."""
    from guiskindose.phantom_pack_release import is_allowed_pack_url

    if not is_allowed_pack_url(start_url):
        raise FetchError("the public pack URL is not an allowed release URL")
    deadline = time.monotonic() + attempt_seconds
    url = start_url
    for _hop in range(_HOP_LIMIT + 1):
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/zip", "Connection": "close"},
        )
        try:
            response = opener.open(request, timeout=min(_SOCKET_TIMEOUT_SECONDS, _remaining(deadline)))
        except urllib.error.HTTPError as exc:
            if exc.code not in _REDIRECT_CODES:
                raise
            url = _next_hop(url, exc)
            continue
        with response:
            _copy_body(
                response,
                output,
                deadline=deadline,
                expected=_declared_length(getattr(response, "headers", None)),
            )
        return
    raise FetchError("the download redirected too many times")


def fetch(
    url: str,
    output: Path,
    *,
    opener: Any,
    attempts: int = len(_BACKOFF_SECONDS),
    attempt_seconds: float = _ATTEMPT_SECONDS,
) -> None:
    """Try up to *attempts* bounded downloads with backoff; refused hosts are not retried."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            _download_once(url, output, opener=opener, attempt_seconds=attempt_seconds)
            return
        except FetchError:
            raise
        except (OSError, http.client.HTTPException, _RetryableBodyError) as exc:
            last_error = exc
        if attempt + 1 < attempts:
            time.sleep(_BACKOFF_SECONDS[min(attempt, len(_BACKOFF_SECONDS) - 1)])
    raise FetchError("the public pack could not be downloaded") from last_error


def release_url_for_tag(tag: str) -> str:
    """Return the pinned asset URL for a ``vX.Y.Z`` *tag*, or raise a fixed failure.

    The host, repository, and asset name all come from the application's own
    release-location module, so no part of the caller's text reaches the URL.
    """
    from guiskindose.phantom_pack_release import is_plain_release_version, pack_release_url

    version = tag[1:] if isinstance(tag, str) and tag.startswith("v") else ""
    if not is_plain_release_version(version):
        raise FetchError(_BAD_TAG_MESSAGE)
    url = pack_release_url(version)
    if url is None:
        raise FetchError(_BAD_TAG_MESSAGE)
    return url


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download the public phantom-pack asset through approved hosts.")
    parser.add_argument("--tag", required=True, help="Release tag whose pack asset is downloaded (vX.Y.Z).")
    parser.add_argument("--output", required=True, type=Path, help="Destination file, inside the checkout or CI temp.")
    parser.add_argument("--attempts", type=int, default=len(_BACKOFF_SECONDS), help="Bounded download attempts.")
    parser.add_argument("--attempt-seconds", type=float, default=_ATTEMPT_SECONDS, help="Deadline per attempt.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Download the asset and print one fixed line; never print the URL or path."""
    args = _parse_args(argv)
    try:
        url = release_url_for_tag(args.tag)
        output = confined_path(args.output)
        fetch(
            url,
            output,
            opener=build_opener(),
            attempts=args.attempts,
            attempt_seconds=args.attempt_seconds,
        )
    except FetchError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("Downloaded the public phantom pack.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
