#!/usr/bin/env python3
"""Clean-venv wheel + sdist + console-script smoke for built distributions.

For each built artifact (``dist/*.whl`` and ``dist/*.tar.gz``) this installs it
into its own hermetic ``uv`` venv under gitignored ``tmp/dist-smoke/`` and
proves, from inside that venv:

* the imported package resolves inside the venv (never the checkout),
* the ``guiskindose`` console script and ``python -m guiskindose --help`` work,
* one ``calculate_dose`` CLI run on a bundled example returns the positive
  golden PSD and leaks no absolute path to stdout/stderr.

The sdist install is the real build-and-install proof: setuptools resolves
through PEP 517 build isolation, so the network or the uv cache must be
available. Output is PASS/FAIL lines with counts, booleans, and repo-relative
names only. Preconditions: ``uv`` on PATH and built artifacts in ``dist/``.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
SMOKE_DIR = REPO / "tmp" / "dist-smoke"
RDSR_NAME = "siemens_axiom_artis.dcm"
GOLDEN_PSD_MGY = 1.1773
PSD_ABS_TOL = 1e-3
INSTALL_TIMEOUT_S = 900
CLI_TIMEOUT_S = 600
_ARTIFACTS = (("wheel", "guiskindose-*.whl"), ("sdist", "guiskindose-*.tar.gz"))
_ABS_PATH_PATTERN = r"(/(?:Users|home|private|tmp|opt|usr|var)/|[A-Za-z]:[\\/]|\\\\)"

_EXAMPLE_CODE = """\
from guiskindose import get_path_to_example_rdsr_files
print(get_path_to_example_rdsr_files() / "siemens_axiom_artis.dcm")
"""

_SETTINGS_CODE = """\
import json

from guiskindose import load_settings_example_json

base = load_settings_example_json()
base["mode"] = "calculate_dose"
base["phantom"]["model"] = "cylinder"
base["plot"]["plot_dosemap"] = False
base["plot"]["notebook_mode"] = False
print(json.dumps(base))
"""


def _safe(text: str) -> str:
    """Redact absolute local paths from failure output (privacy rule)."""
    redacted = text.replace(str(REPO), "<repo>")
    home = os.path.expanduser("~")
    if home and home != "/":
        redacted = redacted.replace(home, "<home>")
    return redacted


_SECRET_ENV_SUFFIXES = ("_TOKEN", "_SECRET", "_PASSWORD", "_KEY", "_CREDENTIALS")


def _clean_env() -> dict[str, str]:
    """Environment for the smoke venv: no checkout leakage and no CI/cloud secrets."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PYTHONPATH", "VIRTUAL_ENV", "VIRTUAL_ENV_PROMPT")
        and not key.upper().endswith(_SECRET_ENV_SUFFIXES)
    }
    return env


def _run(
    command: list[str],
    *,
    cwd: Path,
    timeout: int,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run one command with captured text output; a timeout is a value-free failure."""
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 124, "", "timed out")


def _check(condition: bool, failures: list[str], message: str) -> None:
    """Record a PASS/FAIL line, collecting failures for the final verdict."""
    print(("PASS" if condition else "FAIL") + f": {message}")
    if not condition:
        failures.append(message)


def _single_artifact(dist: Path, pattern: str, label: str) -> Path | None:
    """Return the exactly-one matching artifact, or None with a names-only error."""
    matches = sorted(dist.glob(pattern))
    if len(matches) == 1:
        return matches[0]
    names = sorted(candidate.name for candidate in matches)
    print(f"FAIL: expected exactly one {label} in dist/, found {len(names)}: {names}")
    return None


def _venv_bin(venv: Path) -> Path:
    """The venv's executable directory for this OS."""
    return venv / ("Scripts" if os.name == "nt" else "bin")


def _venv_python(venv: Path) -> Path:
    """The venv interpreter for this OS."""
    return _venv_bin(venv) / ("python.exe" if os.name == "nt" else "python")


def _console_script(venv: Path) -> Path:
    """The installed ``guiskindose`` console script for this OS."""
    return _venv_bin(venv) / ("guiskindose.exe" if os.name == "nt" else "guiskindose")


def _last_json_line(text: str) -> dict[str, Any]:
    """Parse the last non-empty output line as a JSON object."""
    for line in reversed(text.splitlines()):
        stripped = line.strip()
        if not stripped:
            continue
        payload = json.loads(stripped)
        if not isinstance(payload, dict):
            raise ValueError("last output line is not a JSON object")
        return payload
    raise ValueError("no JSON output line")


def _leak_labels(combined: str, markers: dict[str, str]) -> list[str]:
    """Labels (never values) of markers or absolute-path shapes found in output."""
    leaks = sorted(label for label, value in markers.items() if value and value in combined)
    if re.search(_ABS_PATH_PATTERN, combined):
        leaks.append("abs_path_shape")
    return leaks


def _install(uv: str, artifact: Path, venv: Path) -> subprocess.CompletedProcess[str]:
    """Create ``venv`` and install ``artifact`` into it."""
    created = _run([uv, "venv", str(venv)], cwd=REPO, timeout=INSTALL_TIMEOUT_S, env=_clean_env())
    if created.returncode != 0:
        return created
    return _run(
        [uv, "pip", "install", "--python", str(_venv_python(venv)), str(artifact)],
        cwd=REPO,
        timeout=INSTALL_TIMEOUT_S,
        env=_clean_env(),
    )


def _import_guard(python: Path, venv: Path, cwd: Path) -> bool:
    """True when the imported package resolves inside the smoke venv."""
    code = (
        "import pathlib\n"
        "import guiskindose\n"
        f"root = pathlib.Path({str(venv.resolve())!r})\n"
        "target = pathlib.Path(guiskindose.__file__).resolve()\n"
        "raise SystemExit(0 if target.is_relative_to(root) else 1)\n"
    )
    proc = _run([str(python), "-c", code], cwd=cwd, timeout=CLI_TIMEOUT_S, env=_clean_env())
    return proc.returncode == 0


def _help_ok(command: list[str], cwd: Path) -> bool:
    """True when ``command --help`` exits 0 with a usage line and a known option."""
    proc = _run([*command, "--help"], cwd=cwd, timeout=CLI_TIMEOUT_S, env=_clean_env())
    lowered = proc.stdout.lower()
    return proc.returncode == 0 and "usage" in lowered and "--output-format" in proc.stdout


def _example_rdsr(python: Path, cwd: Path) -> Path | None:
    """Resolve a bundled example RDSR through the installed package, never printing it."""
    proc = _run([str(python), "-c", _EXAMPLE_CODE], cwd=cwd, timeout=CLI_TIMEOUT_S, env=_clean_env())
    if proc.returncode != 0:
        return None
    lines = proc.stdout.strip().splitlines()
    candidate = Path(lines[-1]) if lines else None
    return candidate if candidate is not None and candidate.is_file() else None


def _write_settings(python: Path, path: Path, cwd: Path) -> bool:
    """Write the example-based calculate_dose settings JSON used by the CLI run."""
    proc = _run([str(python), "-c", _SETTINGS_CODE], cwd=cwd, timeout=CLI_TIMEOUT_S, env=_clean_env())
    if proc.returncode != 0:
        return False
    try:
        payload = _last_json_line(proc.stdout)
    except ValueError:
        return False
    path.write_text(json.dumps(payload), encoding="utf-8")
    return True


def _calculation_reason(python: Path, console: Path, work: Path, venv: Path) -> str | None:
    """None when the CLI calculation matches the positive golden with no path leak.

    Any failure returns a value-free reason: no paths, no command output.
    """
    rdsr = _example_rdsr(python, work)
    if rdsr is None:
        return "example RDSR unavailable from the installed package"
    settings = work / "settings.json"
    if not _write_settings(python, settings, work):
        return "settings JSON unavailable"
    proc = _run(
        [str(console), "-f", str(rdsr), "-s", str(settings), "--output-format", "json"],
        cwd=work,
        timeout=CLI_TIMEOUT_S,
        env=_clean_env(),
    )
    if proc.returncode != 0:
        return f"CLI exit {proc.returncode}"
    try:
        report = _last_json_line(proc.stdout)
    except ValueError:
        return "CLI printed no JSON report"
    try:
        psd = float(report["psd"])
    except (KeyError, TypeError, ValueError):
        return "CLI report has no numeric PSD"
    if not math.isfinite(psd) or psd <= 0:
        return "PSD is not finite and positive"
    if not math.isclose(psd, GOLDEN_PSD_MGY, abs_tol=PSD_ABS_TOL):
        return "PSD differs from the positive golden"
    markers = {
        "repo": str(REPO),
        "home": os.path.expanduser("~"),
        "venv": str(venv),
        "work": str(work),
        "settings": str(settings),
        "rdsr": str(rdsr),
    }
    leaks = _leak_labels(proc.stdout + proc.stderr, markers)
    if leaks:
        return "path leak labels: " + ",".join(leaks)
    return None


def _smoke_artifact(label: str, artifact: Path, uv: str, failures: list[str]) -> None:
    """Install one artifact and run every check against its venv."""
    base = SMOKE_DIR / label
    venv = base / "venv"
    work = base / "work"
    work.mkdir(parents=True, exist_ok=True)

    installed = _install(uv, artifact, venv)
    if installed.returncode != 0:
        _check(False, failures, f"{label}: install {artifact.name}")
        print(_safe(installed.stderr[-1200:]))
        return
    _check(True, failures, f"{label}: install {artifact.name}")

    python = _venv_python(venv)
    console = _console_script(venv)
    _check(_import_guard(python, venv, work), failures, f"{label}: import resolves inside the venv")
    _check(_help_ok([str(python), "-m", "guiskindose"], work), failures, f"{label}: python -m guiskindose --help")

    if not console.is_file():
        _check(False, failures, f"{label}: console script exists")
        return
    _check(True, failures, f"{label}: console script exists")
    _check(_help_ok([str(console)], work), failures, f"{label}: console script --help")
    reason = _calculation_reason(python, console, work, venv)
    suffix = f" ({reason})" if reason else ""
    _check(reason is None, failures, f"{label}: example CLI calculation{suffix}")


def _validated_dist_dir(value: Path) -> Path | None:
    """Resolve --dist in the caller's cwd and refuse paths inside the smoke scratch tree."""
    dist = value.expanduser().resolve()
    if dist.is_relative_to(SMOKE_DIR.resolve()):
        print("FAIL: --dist must be outside the smoke scratch directory")
        return None
    if not dist.is_dir():
        print("FAIL: dist directory not found (run `uv build` first)")
        return None
    return dist


def main(argv: list[str] | None = None) -> int:
    """Run the wheel and sdist smokes; return the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=REPO / "dist", help="directory with built wheel and sdist")
    args = parser.parse_args(argv)
    uv = shutil.which("uv")
    if uv is None:
        print("FAIL: `uv` not found on PATH (precondition for venv + install)")
        return 1
    dist = _validated_dist_dir(args.dist)
    if dist is None:
        return 1
    if SMOKE_DIR.exists():
        shutil.rmtree(SMOKE_DIR)
    SMOKE_DIR.mkdir(parents=True)

    failures: list[str] = []
    for label, pattern in _ARTIFACTS:
        artifact = _single_artifact(dist, pattern, label)
        if artifact is None:
            failures.append(f"{label}: artifact present")
            continue
        _smoke_artifact(label, artifact, uv, failures)

    print("---")
    if failures:
        print(f"RESULT: FAIL ({len(failures)} failing check(s))")
        return 1
    print(f"RESULT: PASS - wheel and sdist install, console script, and {RDSR_NAME} CLI calculation verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
