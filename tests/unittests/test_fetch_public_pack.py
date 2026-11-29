"""Public phantom-pack fetcher: approved redirect hops, retries, and bounded attempts."""

from __future__ import annotations

import io
import urllib.error
from email.message import Message
from pathlib import Path
from typing import Self

import pytest

from scripts.fetch_public_pack import FetchError, fetch

_URL = "https://github.com/kgrizz-git/GUISkinDose/releases/download/v1.1.1/pack.zip"
_CDN = "https://release-assets.githubusercontent.com/pack.zip?X-Amz-Signature=abc"


class _Response:
    def __init__(self, body: bytes) -> None:
        self._stream = io.BytesIO(body)

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


class _Opener:
    def __init__(self, actions: list[object]) -> None:
        self._actions = actions
        self.urls: list[str] = []
        self.timeouts: list[float] = []

    def open(self, request, timeout: float):
        self.urls.append(request.full_url)
        self.timeouts.append(timeout)
        action = self._actions.pop(0)
        if isinstance(action, BaseException):
            raise action
        return action


def _redirect(target: str) -> urllib.error.HTTPError:
    headers = Message()
    headers["Location"] = target
    return urllib.error.HTTPError(_URL, 302, "Found", headers, None)


def test_follows_an_allowed_redirect_and_keeps_the_signed_query(tmp_path: Path) -> None:
    opener = _Opener([_redirect(_CDN), _Response(b"pack")])
    fetch(_URL, tmp_path / "pack.zip", opener=opener, attempts=1)
    assert (tmp_path / "pack.zip").read_bytes() == b"pack"
    assert opener.urls == [_URL, _CDN]
    assert all(0 < timeout <= 20 for timeout in opener.timeouts)


def test_refuses_a_disallowed_redirect_without_a_second_request(tmp_path: Path) -> None:
    opener = _Opener([_redirect("https://evil.example/pack.zip")])
    with pytest.raises(FetchError, match="outside the allowed set"):
        fetch(_URL, tmp_path / "pack.zip", opener=opener, attempts=1)
    assert opener.urls == [_URL]


def test_stops_after_the_hop_limit(tmp_path: Path) -> None:
    actions: list[object] = [
        _redirect(f"https://release-assets.githubusercontent.com/pack-{index}.zip") for index in range(10)
    ]
    opener = _Opener(actions)
    output = tmp_path / "pack.zip"
    with pytest.raises(FetchError, match="too many times"):
        fetch(_URL, output, opener=opener, attempts=1)


def test_retries_a_transport_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import scripts.fetch_public_pack as module

    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)
    opener = _Opener([urllib.error.URLError("down"), _Response(b"pack")])
    fetch(_URL, tmp_path / "pack.zip", opener=opener, attempts=2)
    assert opener.urls == [_URL, _URL]
    assert (tmp_path / "pack.zip").read_bytes() == b"pack"


def test_rejects_a_start_url_outside_the_release_host(tmp_path: Path) -> None:
    opener = _Opener([])
    with pytest.raises(FetchError, match="not an allowed release URL"):
        fetch("https://evil.example/pack.zip", tmp_path / "pack.zip", opener=opener, attempts=1)
    assert opener.urls == []
    assert not (tmp_path / "pack.zip").exists()
