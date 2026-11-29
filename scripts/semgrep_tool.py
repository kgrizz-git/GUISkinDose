#!/usr/bin/env python3
"""Resolve a pinned, hash-locked, isolated Semgrep invocation.

Semgrep is deliberately **not** a project dependency. Its own requirements are
tightly pinned — currently `click~=8.4.2`, `mcp==1.29.0`, `pyjwt[crypto]>=2.15.0,<3` —
and while it sat in the ``dev`` extra those pins held four transitive advisories
unfixable in the shared lock — every `[tool.uv.audit]` suppression the project
carried traced back to this one package. Semgrep is only ever run as a CLI, never
imported, so running it as an isolated tool removes the constraint entirely
without losing the scanner.

Isolation alone would cost integrity, though: ``uvx --from semgrep==<pin>`` fixes
the scanner's own version but re-resolves its ~68 transitive dependencies on every
run, with no recorded hashes. So the preferred invocation is a ``uv run --locked``
against ``tools/semgrep/``, a standalone mini-project whose ``uv.lock`` pins every
transitive package to an exact version and sha256 — restoring what ``uv sync
--locked`` provided before Semgrep left the root lock. ``uvx`` remains a fallback.

The version of record is ``dev-docs/privacy_tool_inventory.json``, already the
tracked source of truth for scanner versions and validated by
``scripts/render_privacy_tool_inventory.py --check``. ``tools/semgrep/pyproject.toml``
must repeat the pin because uv needs a literal requirement; the two are checked
against each other by ``tests/unittests/test_semgrep_tool.py``.

The PHI text scanner follows the same pattern: ``tools/phi-scan`` is the hash-locked
environment and ``scripts/phi_scan_tool.py`` resolves it (see that module for the
``uv run --locked`` preference and CI refusal to use an unverified ``uvx`` fallback).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final

INVENTORY_PATH: Final = Path("dev-docs/privacy_tool_inventory.json")
_TOOL_ID: Final = "semgrep"
_TOOL_ID_KEY: Final = "id"

# Standalone uv project carrying the hash-locked scanner environment. Not a workspace
# member of the root project: joining the workspace would merge these dependencies back
# into the root resolution and undo the isolation.
TOOL_PROJECT: Final = Path("tools/semgrep")
_TOOL_LOCK: Final = "uv.lock"
_TOOL_MANIFEST: Final = "pyproject.toml"

# Kept inside the tool project rather than under `tmp/`: pytest's write-containment
# snapshot in tests/conftest.py prunes directories named `.venv` at any depth, but not
# `tmp/`, and tests/unittests/test_privacy_semgrep_rules.py runs the scanner.
_TOOL_ENV_DIRNAME: Final = ".venv"
# Semgrep's settings file, beside the venv rather than in it. The uvx and PATH fallbacks
# run without creating the venv, and Semgrep writes this file on first run; inside `.venv`
# that left a directory with no interpreter, which every later `uv run --project
# tools/semgrep` refused ("not a valid Python environment"). Gitignored, and pruned by
# the write-containment snapshot in tests/conftest.py like `.venv`.
_TOOL_STATE_DIRNAME: Final = ".semgrep-state"

# Set by the weekly `ci-latest` probe to run the newest Semgrep instead of the pin.
# Dependabot refreshes isolated transitive lock versions but ignores the Semgrep pin.
# The probe surfaces scanner drift and upstream breakage; a human then bumps the
# inventory version and relocks tools/semgrep together.
#
# Honoured ONLY in CI. Locally it would be an unaudited way to run an arbitrary
# scanner version through the same blocking gates, which is the opposite of the
# point; a developer wanting to try a new release can run uvx directly.
UNPINNED_ENV: Final = "GUISKINDOSE_SEMGREP_UNPINNED"
_CI_ENV_VARS: Final = ("CI", "GITHUB_ACTIONS")
_TRUTHY: Final = frozenset({"1", "true", "yes", "on"})

_VERSION_PROBE_TIMEOUT_S: Final = 60

# Ambient uv variables that can retarget or bypass the locked invocation. The command
# line supplies `--project` and `--locked`, but these can still change the interpreter,
# skip the locked sync, force a throwaway environment, or change the working directory.
# `UV_CACHE_DIR` and `UV_OFFLINE` are deliberately kept. Names verified against
# `uv help run` for uv 0.13.5; `UV_WORKING_DIRECTORY` is not a uv variable.
_DROPPED_UV_PROJECT_VARS: Final = (
    "UV_NO_SYNC",
    "UV_FROZEN",
    "UV_LOCKED",
    "UV_ISOLATED",
    "UV_PROJECT",
    "UV_NO_PROJECT",
    "UV_WORKING_DIR",
)

# The gate must be unauthenticated, must fetch its rules from a known host, and must send
# nothing incidental. `tool_environment()` inherits the ambient environment, so each of these
# is stated rather than assumed.
#
# Auditing Semgrep's own `Env` factory fields is not enough, and successive review rounds
# proved it three times over: the cookie and user-agent variables are read straight from
# `os.getenv` elsewhere in Semgrep, and `NETRC` is not Semgrep's at all — it belongs to
# `requests`, which `AppSession` subclasses. Hence "tool", not "semgrep", in these names.
_DROPPED_TOOL_VARS: Final = (
    # get_token() prefers this; without it, and with the settings file redirected below,
    # get_token() returns None and nothing attaches a credential to a request.
    "SEMGREP_APP_TOKEN",
    # app/session.py loads this cookie jar into the session that is otherwise
    # unauthenticated, and MozillaCookieJar.load() raises an uncaught LoadError on a
    # malformed jar, so a stale path would abort a blocking gate over nothing.
    "SEMGREP_COOKIES_PATH",
    # app/session.py appends this to the User-Agent of every request. Unsanitized egress.
    "SEMGREP_USER_AGENT_APPEND",
    # Second name for the endpoint forced below; dropped so it cannot compete.
    "SEMGREP_APP_URL",
    # Endpoint for fail-open reporting, consulted only on the pro fail-open path these OSS
    # gates never take, so dropping it asserts no security property. If a release ever
    # consulted it on the OSS path, force it below instead of dropping it here.
    "SEMGREP_FAIL_OPEN_URL",
)

_FORCED_TOOL_VARS: Final = {
    # Not a Semgrep variable: `requests` attaches Basic auth from a netrc entry matching the
    # request host, reading $NETRC first and otherwise ~/.netrc. A developer with a
    # `machine semgrep.dev` line would therefore send those credentials from every gate run,
    # which no audit of SEMGREP_* names would ever surface. Forcing an empty file is what
    # closes both sources at once: with NETRC set, requests never consults the home directory,
    # and an empty file yields no authenticators. Verified both halves directly.
    "NETRC": os.devnull,
    # Pinned, not dropped. `config_resolver` resolves `p/owasp-top-ten` against this, so an
    # ambient value silently redirects where the *rules that constitute the blocking gate*
    # come from, and the gate still passes. That is the same "advisory without saying so"
    # failure this module refuses for an unpinned PATH semgrep. Pinning it costs the ability
    # to point the gate at an internal mirror; doing that should be a deliberate code change,
    # not an environment variable. This is byte-identical to Semgrep's own default today, so
    # it changes nothing until someone sets the variable — and if upstream ever moves its
    # default endpoint, the weekly drift probe fails loudly rather than quietly following the
    # rules to a new host, which is the outcome we want.
    "SEMGREP_URL": "https://semgrep.dev",
    # Both gates also pass --metrics=off. This lived in the OWASP runner alone while the docs
    # claimed both gates had it.
    "SEMGREP_SEND_METRICS": "off",
}


def _is_truthy(value: object) -> bool:
    return value is not None and str(value).strip().lower() in _TRUTHY


def unpinned_probe_requested(environ: object = None) -> bool:
    """Whether the drift probe asked for the newest Semgrep, and may have it."""
    source = os.environ if environ is None else environ
    get = source.get  # type: ignore[union-attr]
    if not _is_truthy(get(UNPINNED_ENV)):
        return False
    return any(_is_truthy(get(name)) for name in _CI_ENV_VARS)


class SemgrepUnavailableError(RuntimeError):
    """Neither an isolated nor an installed Semgrep could be resolved.

    Raised rather than falling back to "skip the scan": a security gate that
    quietly does nothing is worse than one that fails.
    """


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def pinned_version(root: Path | None = None) -> str:
    """Semgrep version recorded in the privacy tool inventory."""
    base = repo_root() if root is None else root
    payload = json.loads((base / INVENTORY_PATH).read_text(encoding="utf-8"))
    for tool in payload.get("tools", []):
        if isinstance(tool, dict) and tool.get(_TOOL_ID_KEY) == _TOOL_ID:
            version = tool.get("version")
            if isinstance(version, str) and version.strip():
                return version.strip()
            raise SemgrepUnavailableError("inventory entry for semgrep has no version")
    raise SemgrepUnavailableError("no semgrep entry in the privacy tool inventory")


def in_ci(environ: object = None) -> bool:
    source = os.environ if environ is None else environ
    get = source.get  # type: ignore[union-attr]
    return any(_is_truthy(get(name)) for name in _CI_ENV_VARS)


def tool_manifest_pin(project: Path) -> str | None:
    """Semgrep version literal declared by the tool project, or None if unreadable."""
    try:
        text = (project / _TOOL_MANIFEST).read_text(encoding="utf-8")
    except OSError:
        return None
    match = re.search(r"semgrep==([A-Za-z0-9][A-Za-z0-9._+-]*)", text)
    return match.group(1) if match else None


def locked_tool_project(root: Path | None = None) -> Path | None:
    """The hash-locked tool project, or None if this checkout has no usable one."""
    base = repo_root() if root is None else root
    project = base / TOOL_PROJECT
    if (project / _TOOL_MANIFEST).is_file() and (project / _TOOL_LOCK).is_file():
        return project
    return None


def tool_environment(environ: dict[str, str] | None = None, *, root: Path | None = None) -> dict[str, str]:
    """Environment for the isolated tool, with the project's uv settings redirected.

    Two `.envrc` exports would otherwise leak into the scanner run:

    ``UV_PYTHON`` pins the *project* to 3.14 and uv honours it — so without this the
    local blocking gate would run Semgrep on whatever the project pins while CI ran it
    on the runner default. The day a Semgrep release drops that interpreter, every
    direnv developer's pre-push gate breaks and CI stays green.

    ``UV_PROJECT_ENVIRONMENT`` points at the project's own ``.venv``. Left in place,
    ``uv run --project tools/semgrep`` would install Semgrep and its pinned
    dependencies straight into the environment this change exists to keep them out of.

    Ambient uv variables that can retarget or bypass the locked run are also dropped;
    see ``_DROPPED_UV_PROJECT_VARS``. ``UV_CACHE_DIR`` and ``UV_OFFLINE`` survive.
    """
    source = dict(os.environ if environ is None else environ)
    source.pop("UV_PYTHON", None)
    source.pop("VIRTUAL_ENV", None)
    for name in _DROPPED_UV_PROJECT_VARS:
        source.pop(name, None)
    base = repo_root() if root is None else root
    tool_env = base / TOOL_PROJECT / _TOOL_ENV_DIRNAME
    source["UV_PROJECT_ENVIRONMENT"] = str(tool_env)

    for name in _DROPPED_TOOL_VARS:
        source.pop(name, None)
    source.update(_FORCED_TOOL_VARS)
    # Not a constant: it depends on where the tool project lives. Redirecting the settings
    # file is what closes get_token()'s second channel, the token a past `semgrep login`
    # saved. See _TOOL_STATE_DIRNAME for where it lives and why not inside the venv.
    state_dir = base / TOOL_PROJECT / _TOOL_STATE_DIRNAME
    source["SEMGREP_SETTINGS_FILE"] = str(state_dir / "semgrep-settings.yaml")
    return source


def installed_version(executable: str) -> str | None:
    """Version reported by a Semgrep executable, or None if it cannot be read."""
    try:
        completed = subprocess.run(
            [executable, "--version"],
            check=False,
            capture_output=True,
            text=True,
            timeout=_VERSION_PROBE_TIMEOUT_S,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip().splitlines()[0].strip() if completed.stdout.strip() else None


def _probe_argv(uvx: str | None, args: list[str]) -> list[str]:
    """Unpinned drift probe: deliberately the newest release, or nothing."""
    if uvx is None:
        # Falling through to the pinned paths here would be worse than failing: the probe
        # exists to answer "has the pin drifted behind upstream?", and a run that quietly
        # scanned the pinned version instead would answer "no" whatever upstream did. Same
        # failure mode as the skip-when-missing this module removed.
        raise SemgrepUnavailableError(
            f"{UNPINNED_ENV} requested the newest Semgrep, but uvx is unavailable; "
            "install uv in the probe workflow instead of silently probing the pin"
        )
    print(
        f"NOTE: {UNPINNED_ENV} is set in CI; running the latest Semgrep instead "
        "of the pinned version (weekly drift probe).",
        file=sys.stderr,
    )
    return [uvx, "semgrep", *args]


def _locked_argv(uv: str, project: Path, version: str, args: list[str]) -> list[str]:
    """Strongest tier: exact versions and sha256 hashes for the whole dependency tree."""
    declared = tool_manifest_pin(project)
    if declared != version:
        # `--locked` compares the tool manifest against its own lock and never reads the
        # inventory, so without this an inventory-only bump gates green on the previous
        # scanner and fails later in pytest — advisory exactly where it matters most.
        raise SemgrepUnavailableError(
            f"the inventory pins semgrep {version} but {TOOL_PROJECT}/pyproject.toml declares "
            f"{declared or 'no version'}; update both, then run: uv lock --project {TOOL_PROJECT}"
        )
    # --locked then refuses to proceed if uv.lock is stale rather than silently
    # re-resolving, which is the whole point of having the lock.
    return [uv, "run", "--locked", "--project", str(project), "semgrep", *args]


def _uvx_argv(uvx: str, project: Path | None, version: str, args: list[str]) -> list[str]:
    """Middle tier: the right scanner version, with an unverified dependency tree."""
    if project is None:
        detail = (
            f"{TOOL_PROJECT} is missing or has no uv.lock, so the scanner's dependency tree cannot be hash-verified"
        )
        # Locally this is a stale or partial checkout, and degrading to version-only
        # isolation beats blocking the push. In CI it means the tracked lock did not
        # arrive, and a warning would be invisible in a green log.
        if in_ci():
            raise SemgrepUnavailableError(f"{detail}; a CI checkout must include it")
        print(f"WARNING: {detail}; running the pinned version without it.", file=sys.stderr)
    return [uvx, "--from", f"semgrep=={version}", "semgrep", *args]


def _path_argv(base: Path, version: str, args: list[str]) -> list[str]:
    """Weakest tier: whatever is on PATH, accepted only at the pinned version."""
    installed = shutil.which("semgrep")
    if installed is None:
        raise SemgrepUnavailableError("semgrep is not a project dependency; install uv (for uvx) or semgrep itself")
    # `.envrc` puts the project venv on PATH and `tool_environment()` does not sanitise
    # PATH, so a semgrep left behind by the leak fixed earlier on this branch would
    # otherwise satisfy the version check below: right version, wrong environment.
    if Path(installed).resolve().is_relative_to((base / ".venv").resolve()):
        raise SemgrepUnavailableError(
            "the only semgrep on PATH lives in the project virtual environment, which means "
            "the scanner leaked into it; remove it and install uv"
        )
    reported = installed_version(installed)
    if reported != version:
        raise SemgrepUnavailableError(
            f"the semgrep on PATH reports {reported or 'an unreadable version'}, "
            f"but the gate is pinned to {version}; install uv so the pinned tool can be used"
        )
    print(
        "WARNING: uv not found; using the semgrep on PATH. Its version matches the pin, "
        "but its dependencies are not the hash-locked ones.",
        file=sys.stderr,
    )
    return [installed, *args]


def semgrep_argv(args: list[str], *, root: Path | None = None) -> list[str]:
    """Command that runs the pinned Semgrep with ``args``.

    Preference order, strongest first: a hash-locked ``uv run --locked`` against
    ``tools/semgrep``; an isolated ``uvx --from semgrep==<pin>`` (right version,
    unverified dependency tree); a Semgrep already on ``PATH``, which is accepted only
    when it reports the pinned version, because an unpinned local binary that disagrees
    with CI makes the gate advisory without saying so. Every tier either returns a command
    that runs the pinned scanner or raises; none of them degrades to running nothing.
    """
    base = repo_root() if root is None else root
    uv = shutil.which("uv")
    uvx = shutil.which("uvx")

    if unpinned_probe_requested():
        return _probe_argv(uvx, args)
    # Reached only when the probe was not honoured, i.e. the flag is set outside CI.
    if _is_truthy(os.environ.get(UNPINNED_ENV)):
        print(
            f"WARNING: ignoring {UNPINNED_ENV} outside CI; the pinned version is "
            "what the blocking gates use. Run uvx directly to try another release.",
            file=sys.stderr,
        )

    # Read the inventory on every tier, the locked one included: it is the version of record.
    version = pinned_version(base)
    project = locked_tool_project(base)
    if uv is not None and project is not None:
        return _locked_argv(uv, project, version, args)
    if uvx is not None:
        return _uvx_argv(uvx, project, version, args)
    return _path_argv(base, version, args)
