#!/usr/bin/env python3
"""Phase D distribution proof: packaged correction data from an installed wheel.

Builds the wheel/sdist, installs the wheel into a hermetic proof venv under
gitignored ``tmp/dist-proof/``, and asserts the installed distribution
reproduces checkout-numerical results with no working-directory writes, no
ignored-DB resurrection, and no absolute paths in exports.

Parity is direct comparison (installed vs checkout), never new hardcoded
goldens. Tolerances mirror the golden suite (PSD abs=1e-6, rel=1e-9).

The explicit-DB proof runs against a legacy SQLite fixture generated from the
packaged correction tables under ``tmp/dist-proof/``; ``--legacy-db PATH``
runs a local real database instead (never committed).

Preconditions: ``uv`` on PATH. The hermetic venv resolves runtime deps from
the index (CI) or the local ``uv`` cache (offline). ``--quick`` reuses the
host environment via ``--system-site-packages`` for offline iteration only
(never the canonical evidence) behind the same import-path guard.

Exit 0 with a PASS report on success, nonzero on any failure.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
PROOF_DIR = REPO / "tmp" / "dist-proof"
RDSR_NAME = "siemens_axiom_artis.dcm"

# Legacy SQLite tables the explicit-DB proof needs. The fixture is generated
# from the packaged CSVs: it proves the explicit adapter against normalized
# tables, not a historical database schema.
LEGACY_TABLES = (
    "hvl_combined",
    "correction_medium_and_backscatter",
    "correction_table_and_pad_attenuation",
    "device_info",
)

# Golden-suite tolerances for installed-vs-checkout parity.
PSD_ABS, PSD_REL = 1e-6, 1e-9
DOSE_SUM_ABS, DOSE_SUM_REL = 1e-6, 1e-9
AIR_KERMA_ABS = 1e-9

# Tolerance per compared metric: (rel_tol, abs_tol).
_TOLERANCES = {
    "psd": (PSD_REL, PSD_ABS),
    "psd-seeded": (PSD_REL, PSD_ABS),
    "psd-explicit": (PSD_REL, PSD_ABS),
    "dose_sum": (DOSE_SUM_REL, DOSE_SUM_ABS),
    "air_kerma": (0.0, AIR_KERMA_ABS),
}

# Runs in BOTH interpreters (checkout baseline + proof venv). Resolves the
# fixture via the imported package's own API so each side uses the data it
# ships. Prints one JSON report line to stdout.
SNIPPET = r"""
import hashlib, json, os, re
import guiskindose
from importlib import resources
from guiskindose import get_path_to_example_rdsr_files, load_settings_example_json
from guiskindose.main import main
from guiskindose.settings import PyskindoseSettings

report = {"guiskindose_file": guiskindose.__file__}
pkg = resources.files("guiskindose") / "table_data"
manifest = json.loads((pkg / "correction_data_manifest.json").read_text())
report["tables_sha"] = {
    table["file"]: hashlib.sha256((pkg / table["file"]).read_bytes()).hexdigest()
    for table in manifest["tables"]
    if table.get("role") == "runtime_lookup"
}
base = load_settings_example_json()
base["mode"] = "calculate_dose"
base["silence_pydicom_warnings"] = True
base["phantom"]["model"] = "cylinder"
base["plot"]["notebook_mode"] = False
base["plot"]["plot_dosemap"] = False
if os.environ.get("PROOF_MODE") == "explicit":
    base["corrections_db_path"] = os.environ["PROOF_EXPLICIT_DB"]
rdsr = str(get_path_to_example_rdsr_files() / "siemens_axiom_artis.dcm")
out = main(file_path=rdsr, settings=PyskindoseSettings(settings=base, output_format="dict"))
report["psd"] = float(out["psd"])
report["dose_sum"] = float(sum(d for _, d in out["dose_map"]))
report["air_kerma"] = float(out["air_kerma"])
report["n_events"] = int(out["events"]["number_of_events"])


def _flat(values):
    flat = []
    for value in values:
        if isinstance(value, (list, tuple)):
            flat.extend(_flat(value))
        else:
            flat.append(float(value))
    return flat


report["corrections"] = {key: _flat(out["corrections"][key]) for key in ("medium", "table", "backscatter")}
import pandas as pd
from guiskindose.geom_calc import fetch_and_append_hvl

probe_frame = pd.DataFrame(
    {
        "kVp": [70.0, 100.0],
        "filter_thickness_Cu": [0.0, 0.3],
        "filter_thickness_Al": [0.0, 1.0],
    }
)
hvl_db = os.environ.get("PROOF_HVL_DB", "corrections.db")
probe_out = fetch_and_append_hvl(data_norm=probe_frame, inherent_filtration=2.5, corrections_db=hvl_db)
report["hvl_probe"] = [float(v) for v in probe_out["HVL"]]
payload = json.dumps(out, default=str)
json_out = main(file_path=rdsr, settings=PyskindoseSettings(settings=base, output_format="json"))
combined = payload + str(json_out)
markers = {
    "cwd": os.environ["PROOF_CWD"],
    "repo": os.environ["PROOF_REPO"],
    "home": os.path.expanduser("~"),
    "explicit_db": os.environ.get("PROOF_EXPLICIT_DB", ""),
    "db_suffix": ".db",
}
leaks = sorted(label for label, value in markers.items() if value and value in combined)
abs_pattern = r"(/(Users|home|private|tmp|opt|usr|var)/|[A-Za-z]:[\\/]|\\\\)"
if re.search(abs_pattern, combined):
    leaks.append("abs_path_shape")
report["leaks"] = sorted(leaks)
print(json.dumps(report))
"""


_SECRET_ENV_SUFFIXES = ("_TOKEN", "_SECRET", "_PASSWORD", "_KEY", "_CREDENTIALS")


def _is_secret_env(key: str) -> bool:
    """True for environment variables that could carry CI or cloud credentials."""
    return key.upper().endswith(_SECRET_ENV_SUFFIXES)


def _clean_env(extra: dict[str, str]) -> dict[str, str]:
    """Subprocess env without checkout leakage, secrets, or inherited virtualenvs."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key != "PYTHONPATH" and not _is_secret_env(key)
    }
    env.pop("VIRTUAL_ENV", None)
    env.pop("VIRTUAL_ENV_PROMPT", None)
    env.update(extra)
    return env


def _override_inside_proof_dir(path: Path) -> bool:
    """True when a caller-supplied fixture is inside the scratch dir the proof clears."""
    return path.resolve().is_relative_to(PROOF_DIR.resolve())


def _safe(text: str) -> str:
    """Redact absolute local paths from failure output (privacy rule)."""
    redacted = text.replace(str(REPO), "<repo>")
    home = os.path.expanduser("~")
    if home and home != "/":
        redacted = redacted.replace(home, "<home>")
    return redacted


def _legacy_db(path: Path) -> None:
    """Write the legacy SQLite fixture the explicit-DB proof runs against.

    Mirrors ``_legacy_db`` in ``tests/unittests/test_correction_data_provider.py``:
    each packaged CSV table is copied into a SQLite table with its pandas-inferred
    column types. The real DB is not shipped, so this proves the explicit adapter
    against normalized tables, not a historical schema. The caller never commits it.
    """
    from guiskindose.correction_data import get_table

    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        for name in LEGACY_TABLES:
            get_table(name).to_sql(name, connection, if_exists="replace", index=False)
        connection.commit()
    finally:
        connection.close()


def _run(python: Path, snippet: Path, cwd: Path, extra: dict[str, str]) -> dict[str, Any]:
    """Execute the proof snippet in one interpreter, return its JSON report."""
    try:
        proc = subprocess.run(
            [str(python), str(snippet)],
            cwd=cwd,
            env=_clean_env(extra),
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("FAIL: proof run timed out")
        raise SystemExit(1) from None
    if proc.returncode != 0:
        raise RuntimeError(f"proof run failed in {cwd.name}:\n{_safe(proc.stderr[-2000:])}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


def _check(condition: bool, failures: list[str], message: str) -> None:
    """Record a PASS/FAIL line, collecting failures for the final verdict."""
    print(("PASS" if condition else "FAIL") + f": {message}")
    if not condition:
        failures.append(message)


def _close_lists(label: str, got: list[float], want: list[float], failures: list[str]) -> None:
    """Element-wise tolerance comparison for numeric value arrays."""
    ok = len(got) == len(want) and all(
        math.isclose(g, w, rel_tol=PSD_REL, abs_tol=PSD_ABS) for g, w in zip(got, want, strict=False)
    )
    _check(ok, failures, f"{label} per-event values match checkout ({len(want)} values)")


def _close_enough(label: str, got: float, want: float, failures: list[str]) -> None:
    """Tolerance comparison for scalar metrics using the per-label budget."""
    rel_tol, abs_tol = _TOLERANCES[label]
    ok = math.isclose(got, want, rel_tol=rel_tol, abs_tol=abs_tol)
    _check(ok, failures, f"{label} installed={got!r} checkout={want!r}")


def _report_result(failures: list[str]) -> int:
    """Print the final PASS/FAIL banner and return a process exit code."""
    print("---")
    if failures:
        print(f"RESULT: FAIL ({len(failures)} failing check(s))")
        return 1
    print("RESULT: PASS — installed wheel reproduces checkout results (packaged + explicit)")
    return 0


def _existing_file(value: str) -> Path:
    """argparse type: an existing file path, resolved and reported without echoing the value."""
    path = Path(value)
    if not path.is_file():
        raise argparse.ArgumentTypeError("must be an existing file")
    return path.resolve()


def _venv_python(bin_dir: Path, *, windows: bool | None = None) -> Path:
    """The proof interpreter in *bin_dir* for this OS (``python.exe`` on Windows)."""
    is_windows = os.name == "nt" if windows is None else windows
    return bin_dir / ("python.exe" if is_windows else "python")


def _build_and_select_wheel(uv: str, skip_build: bool) -> Path | None:
    """Build (unless skipped) and return the exactly-one guiskindose wheel."""
    dist = REPO / "dist"
    if not skip_build:
        print("--- uv build ---")
        try:
            proc = subprocess.run(
                [uv, "build", "--clear"],
                cwd=REPO,
                env=_clean_env({}),
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
        except subprocess.TimeoutExpired:
            print("FAIL: uv build timed out")
            return None
        if proc.returncode != 0:
            print(f"FAIL: uv build failed:\n{_safe(proc.stderr[-2000:])}")
            return None
    wheels = sorted(dist.glob("guiskindose-*.whl"))
    if not wheels:
        print("FAIL: no guiskindose wheel in dist/ (run without --skip-build)")
        return None
    if len(wheels) != 1:
        # Never guess: lexicographic [-1] can select a stale artifact across
        # versions (e.g. 1.0.10 sorts before 1.0.9). Fail with names only.
        names = sorted(candidate.name for candidate in wheels)
        print(f"FAIL: expected exactly one guiskindose wheel, found {len(names)}: {names}")
        return None
    print(f"wheel under test: {wheels[0].name}")
    return wheels[0]


def _prepare_legacy_db(override: Path | None) -> Path | None:
    """Return the explicit-DB fixture: the caller's file or one generated in tmp/.

    None means generation failed; the error line is value-free because the
    exception text can carry absolute paths.
    """
    if override is not None:
        print("legacy fixture: caller-provided database")
        return override
    legacy_db = PROOF_DIR / "legacy-corrections.db"
    try:
        _legacy_db(legacy_db)
    except Exception as exc:
        print(f"FAIL: could not generate the legacy SQLite fixture ({type(exc).__name__})")
        return None
    print("legacy fixture: generated from packaged tables")
    return legacy_db


def _prepare_proof_scratch(override: Path | None) -> Path | None:
    """Clear the proof scratch tree and return the legacy DB fixture for this run."""
    if override is not None and _override_inside_proof_dir(override):
        print("FAIL: --legacy-db path must be outside the proof scratch directory")
        return None
    if PROOF_DIR.exists():
        shutil.rmtree(PROOF_DIR)
    PROOF_DIR.mkdir(parents=True, exist_ok=True)
    return _prepare_legacy_db(override)


def _create_proof_venv(uv: str, *, quick: bool) -> Path | None:
    """Create the hermetic proof venv and return its interpreter path."""
    venv_dir = PROOF_DIR / "venv"
    venv_args = [uv, "venv", str(venv_dir)]
    if quick:
        venv_args.append("--system-site-packages")
        print("NOTE: --quick mode (system-site-packages); not canonical §5 evidence")
    try:
        proc = subprocess.run(
            venv_args, cwd=REPO, env=_clean_env({}), capture_output=True, text=True, timeout=600, check=False
        )
    except subprocess.TimeoutExpired:
        print("FAIL: proof venv creation timed out")
        return None
    if proc.returncode != 0:
        print(f"FAIL: proof venv creation failed:\n{_safe(proc.stderr[-2000:])}")
        return None
    bin_dir = venv_dir / ("Scripts" if os.name == "nt" else "bin")
    return _venv_python(bin_dir)


def _install_wheel(uv: str, proof_python: Path, wheel: Path) -> bool:
    """Install the wheel into the proof venv; True when uv succeeds."""
    print("--- install wheel into proof venv ---")
    try:
        proc = subprocess.run(
            # argv list (no shell) of validated repo-local paths; values are never user input.
            # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-tainted-env-args.dangerous-subprocess-use-tainted-env-args
            [uv, "pip", "install", "--python", str(proof_python), str(wheel)],
            cwd=REPO,
            env=_clean_env({}),
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("FAIL: wheel install timed out")
        return False
    if proc.returncode != 0:
        print(f"FAIL: wheel install failed:\n{_safe(proc.stderr[-2000:])}")
        return False
    return True


def _import_guard_ok(proof_python: Path, cwd: Path, venv_dir: Path) -> bool:
    """True when the installed package imports from inside the proof venv."""
    # Import-path guard: the installed import must resolve inside the proof
    # venv (containment is the whole check — no extra path-component rules,
    # which would false-fail when the checkout itself lives under a "src"
    # directory). Never print guard_file: on failure it is an absolute
    # checkout path and raw paths must not be emitted (privacy rule).
    try:
        proc = subprocess.run(
            # argv list (no shell) of a validated proof-venv path and a constant snippet.
            # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-tainted-env-args.dangerous-subprocess-use-tainted-env-args
            [str(proof_python), "-c", "import guiskindose; print(guiskindose.__file__)"],
            cwd=cwd,
            env=_clean_env({}),
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("FAIL: import guard timed out")
        return False
    if proc.returncode != 0:
        return False
    return Path(proc.stdout.strip()).resolve().is_relative_to(venv_dir.resolve())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-build", action="store_true", help="reuse the dist/* wheel (fails unless exactly one)")
    parser.add_argument(
        "--legacy-db",
        type=_existing_file,
        default=None,
        help="explicit legacy SQLite DB for the explicit-mode proof (default: generated from packaged tables)",
    )
    parser.add_argument(
        "--quick", action="store_true", help="offline shortcut: --system-site-packages (not canonical evidence)"
    )
    args = parser.parse_args()
    failures: list[str] = []

    uv = shutil.which("uv")
    if uv is None:
        print("FAIL: `uv` not found on PATH (precondition for build + venv)")
        return 1
    wheel = _build_and_select_wheel(uv, args.skip_build)
    if wheel is None:
        return 1

    legacy_db = _prepare_proof_scratch(args.legacy_db)
    if legacy_db is None:
        return 1
    proof_python = _create_proof_venv(uv, quick=args.quick)
    if proof_python is None:
        return 1
    venv_dir = proof_python.parent.parent
    if not _install_wheel(uv, proof_python, wheel):
        return 1

    snippet = PROOF_DIR / "snippet.py"
    snippet.write_text(SNIPPET, encoding="utf-8")

    guard_ok = _import_guard_ok(proof_python, PROOF_DIR, venv_dir)
    _check(guard_ok, failures, "installed import resolves inside proof venv")
    if failures:
        return 1

    def fresh_cwd(name: str) -> Path:
        path = PROOF_DIR / name
        path.mkdir(parents=True, exist_ok=False)
        return path

    checkout_src = str(REPO / "src")

    def baseline_env(cwd: Path, mode: str, explicit_db: str = "") -> dict[str, str]:
        """Baseline env: import the checkout via PYTHONPATH (no editable-install assumption)."""
        env = {"PROOF_MODE": mode, "PROOF_CWD": str(cwd), "PROOF_REPO": str(REPO), "PYTHONPATH": checkout_src}
        if explicit_db:
            env["PROOF_EXPLICIT_DB"] = explicit_db
            env["PROOF_HVL_DB"] = explicit_db
        return env

    def check_baseline_import(report: dict[str, Any], failures: list[str]) -> None:
        imported = Path(str(report["guiskindose_file"])).resolve()
        _check(
            imported.is_relative_to((REPO / "src" / "guiskindose").resolve()),
            failures,
            "baseline imports the checkout package",
        )

    # Checkout baseline (own interpreter, fresh CWD, checkout on PYTHONPATH).
    baseline_cwd = fresh_cwd("baseline-cwd")
    baseline = _run(Path(sys.executable), snippet, baseline_cwd, baseline_env(baseline_cwd, "packaged"))
    check_baseline_import(baseline, failures)
    _check(list(baseline_cwd.iterdir()) == [], failures, "checkout baseline writes no CWD artifacts")

    # Installed run 1: clean CWD, packaged mode.
    run_cwd = fresh_cwd("run-cwd-clean")
    installed = _run(
        proof_python,
        snippet,
        run_cwd,
        {"PROOF_MODE": "packaged", "PROOF_CWD": str(run_cwd), "PROOF_REPO": str(REPO)},
    )
    _check(list(run_cwd.iterdir()) == [], failures, "installed run writes no CWD artifacts")
    _check(installed["tables_sha"] == baseline["tables_sha"], failures, "packaged table bytes identical")
    _check(installed["n_events"] == baseline["n_events"], failures, "event count matches checkout")
    _close_enough("psd", installed["psd"], baseline["psd"], failures)
    _close_enough("dose_sum", installed["dose_sum"], baseline["dose_sum"], failures)
    _close_enough("air_kerma", installed["air_kerma"], baseline["air_kerma"], failures)
    for key in ("medium", "table", "backscatter"):
        _close_lists(f"k-{key}", installed["corrections"][key], baseline["corrections"][key], failures)
    _close_lists("hvl-probe", installed["hvl_probe"], baseline["hvl_probe"], failures)
    _check(installed["leaks"] == [], failures, f"no path leaks in installed exports (got {installed['leaks']})")

    # Installed run 2: sentinel-seeded CWD DB must be ignored, bytes untouched.
    seed_cwd = fresh_cwd("run-cwd-seeded")
    sentinel = seed_cwd / "corrections.db"
    conn = sqlite3.connect(sentinel)
    conn.execute("CREATE TABLE hvl_combined (kvp_kv REAL)")
    conn.execute("INSERT INTO hvl_combined VALUES (1.0)")
    conn.commit()
    conn.close()
    before = sentinel.read_bytes()
    seeded = _run(
        proof_python,
        snippet,
        seed_cwd,
        {"PROOF_MODE": "packaged", "PROOF_CWD": str(seed_cwd), "PROOF_REPO": str(REPO)},
    )
    _check(sentinel.read_bytes() == before, failures, "seeded CWD DB left untouched")
    _check({p.name for p in seed_cwd.iterdir()} == {"corrections.db"}, failures, "seeded CWD gains no artifacts")
    _close_enough("psd-seeded", seeded["psd"], baseline["psd"], failures)

    # Installed run 3: explicit legacy SQLite mode + export leak check.
    explicit_cwd = fresh_cwd("run-cwd-explicit")
    explicit = _run(
        proof_python,
        snippet,
        explicit_cwd,
        {
            "PROOF_MODE": "explicit",
            "PROOF_EXPLICIT_DB": str(legacy_db),
            "PROOF_HVL_DB": str(legacy_db),
            "PROOF_CWD": str(explicit_cwd),
            "PROOF_REPO": str(REPO),
        },
    )
    checkout_explicit_cwd = fresh_cwd("baseline-cwd-explicit")
    checkout_explicit = _run(
        Path(sys.executable),
        snippet,
        checkout_explicit_cwd,
        baseline_env(checkout_explicit_cwd, "explicit", explicit_db=str(legacy_db)),
    )
    check_baseline_import(checkout_explicit, failures)
    _check(list(explicit_cwd.iterdir()) == [], failures, "explicit run writes no CWD artifacts")
    _check(list(checkout_explicit_cwd.iterdir()) == [], failures, "explicit baseline writes no CWD artifacts")
    _check(explicit["tables_sha"] == baseline["tables_sha"], failures, "explicit mode ships packaged tables")
    _close_enough("psd-explicit", explicit["psd"], checkout_explicit["psd"], failures)
    for key in ("medium", "table", "backscatter"):
        _close_lists(f"k-{key}-explicit", explicit["corrections"][key], checkout_explicit["corrections"][key], failures)
    _close_lists("hvl-probe-explicit", explicit["hvl_probe"], checkout_explicit["hvl_probe"], failures)
    _check(explicit["leaks"] == [], failures, f"no path leaks in explicit exports (got {explicit['leaks']})")

    return _report_result(failures)


if __name__ == "__main__":
    raise SystemExit(main())
