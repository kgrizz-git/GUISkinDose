#!/usr/bin/env python3
"""Resolve the isolated Presidio / image-advisory scanner environment.

The scanners need a spaCy model that is only published as a direct github.com wheel URL.
That URL used to sit in the root lock (a dependency group) and broke every Dependabot root
refresh, so it now lives in the standalone uv project ``tools/privacy-scan/``. This module
is the one place that knows how to launch a script inside that project's own ``.venv``.

Like ``tools/semgrep``, the project is deliberately not a workspace member of the root.
"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

TOOL_PROJECT: Final = Path("tools/privacy-scan")
_TOOL_ENV_DIRNAME: Final = ".venv"

# Ambient uv variables that can retarget or bypass the locked invocation. The command
# line supplies `--project` and `--no-sync`, but these can still change the interpreter,
# force a throwaway environment, or change the working directory. `UV_CACHE_DIR` and
# `UV_OFFLINE` are deliberately kept. Names verified against `uv help run` for uv
# 0.13.5; `UV_WORKING_DIRECTORY` is not a uv variable.
_DROPPED_UV_PROJECT_VARS: Final = (
    "UV_NO_SYNC",
    "UV_FROZEN",
    "UV_LOCKED",
    "UV_ISOLATED",
    "UV_PROJECT",
    "UV_NO_PROJECT",
    "UV_WORKING_DIR",
)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def tool_environment(environ: Mapping[str, str] | None = None, *, root: Path | None = None) -> dict[str, str]:
    """Return ``environ`` with uv's project settings redirected to the tool project.

    ``.envrc`` exports ``UV_PYTHON`` and ``UV_PROJECT_ENVIRONMENT`` (and activates a
    ``VIRTUAL_ENV``) for the root project. Left in place they would make
    ``uv run --project tools/privacy-scan`` use the root ``.venv``. Ambient uv variables
    that can retarget or bypass the run are dropped too; ``UV_CACHE_DIR`` and
    ``UV_OFFLINE`` survive.
    """
    source = dict(os.environ if environ is None else environ)
    source.pop("UV_PYTHON", None)
    source.pop("VIRTUAL_ENV", None)
    for name in _DROPPED_UV_PROJECT_VARS:
        source.pop(name, None)
    base = repo_root() if root is None else root
    source["UV_PROJECT_ENVIRONMENT"] = str(base / TOOL_PROJECT / _TOOL_ENV_DIRNAME)
    return source


def environment_missing(root: Path | None = None) -> bool:
    """Return whether the tool project's venv is absent or lacks the spaCy model.

    Checking for the model, not just ``pyvenv.cfg``, also catches the empty venv that a
    ``uv run --no-sync`` against a missing environment leaves behind.
    """
    base = repo_root() if root is None else root
    venv = base / TOOL_PROJECT / _TOOL_ENV_DIRNAME
    if not (venv / "pyvenv.cfg").is_file():
        return True
    posix_model = any(venv.glob("lib/python*/site-packages/en_core_web_sm"))
    return not (posix_model or (venv / "Lib/site-packages/en_core_web_sm").is_dir())


SYNC_COMMAND: Final = (
    'env -u UV_PYTHON -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$PWD/tools/privacy-scan/.venv" '
    "uv sync --project tools/privacy-scan --locked"
)
# PowerShell cannot run the POSIX form. Clearing the three variables for the session lets
# uv fall back to the tool project's own tools/privacy-scan/.venv.
WINDOWS_SYNC_COMMAND: Final = (
    "Remove-Item Env:UV_PROJECT_ENVIRONMENT, Env:UV_PYTHON, Env:VIRTUAL_ENV -ErrorAction SilentlyContinue; "
    "uv sync --project tools/privacy-scan --locked"
)


def script_argv(script: str | Path, args: Sequence[str] = (), *, root: Path | None = None) -> list[str]:
    """Build ``uv run --project <tool> --no-sync python <script> <args>``."""
    base = repo_root() if root is None else root
    return ["uv", "run", "--project", str(base / TOOL_PROJECT), "--no-sync", "python", str(script), *args]
