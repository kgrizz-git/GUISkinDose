"""Tests for packaging/portable/guicheck.py helpers.

The full check starts a real NiceGUI server and is exercised by the workflows;
the pure pieces (cookie parsing, atomic report writes, value-free failure
records) run here without a server.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

_PORTABLE = Path(__file__).resolve().parents[2] / "packaging" / "portable"


@pytest.fixture(scope="module")
def guicheck() -> Any:
    sys.path.insert(0, str(_PORTABLE))
    try:
        yield importlib.import_module("guicheck")
    finally:
        sys.path.remove(str(_PORTABLE))


def test_cookie_pair_drops_attributes(guicheck: Any) -> None:
    assert guicheck._cookie_pair("guiskindose_session=abc; Path=/; HttpOnly") == "guiskindose_session=abc"
    assert guicheck._cookie_pair("") == ""


def test_failure_record_has_no_message_or_path(guicheck: Any) -> None:
    record = guicheck._failure_record(ValueError("/secret/checkout/path"))

    assert set(record) == {"error_type", "at"}
    assert record["error_type"] == "ValueError"
    assert "/secret" not in json.dumps(record)


def test_write_atomic_replaces_without_leftovers(guicheck: Any, tmp_path: Path) -> None:
    target = tmp_path / "guicheck_report.json"
    target.write_text("old", encoding="utf-8")

    guicheck._write_atomic(target, '{"passed": true}')

    assert target.read_text(encoding="utf-8") == '{"passed": true}'
    assert [path.name for path in tmp_path.iterdir()] == ["guicheck_report.json"]


def test_owned_subdir_does_not_collide_with_selfcheck(guicheck: Any) -> None:
    assert guicheck.OWNED_SUBDIR != "guiskindose-selfcheck"
