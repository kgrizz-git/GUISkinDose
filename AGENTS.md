# AGENTS.md — GUISkinDose

This file provides orientation for AI agents (and new developers) working on this codebase.

## What this project is

GUISkinDose estimates **peak skin dose (PSD)** and generates **3D skin dose maps** for fluoroscopic X-ray procedures. It reads a DICOM RDSR file, reconstructs the 3D geometry of each irradiation event, places a computational patient phantom in that geometry, and accumulates dose to each skin cell using physics-based correction factors.

It is a fork of [PySkinDose](https://github.com/rvbCMTS/PySkinDose). The package name in code is `guiskindose` (formerly `mypyskindose`). First GUISkinDose version is **`1.0.0`**.

## Detailed documentation

- **[dev-docs/AGENT_PLAYBOOK.md](dev-docs/AGENT_PLAYBOOK.md)** — shared workflow rules for coding agents; `CLAUDE.md`, `GEMINI.md`, and `QWEN.md` are thin pointers to this guidance.
- **[dev-docs/CODEBASE_OVERVIEW.md](dev-docs/CODEBASE_OVERVIEW.md)** — full architecture, data flow, all settings, classes, and functions
- **[dev-docs/PSD_CALCULATION_ALGORITHM.md](dev-docs/PSD_CALCULATION_ALGORITHM.md)** — canonical PSD dose algorithm in execution order (machine-checked by `tests/unittests/test_psd_algorithm_doc.py`)
- **[dev-docs/FEATURE_INVENTORY.md](dev-docs/FEATURE_INVENTORY.md)** — exhaustive list of every feature: calculations, rendering, settings, outputs, CLI, API
- **[dev-docs/plans/GUI_PLAN.md](dev-docs/plans/GUI_PLAN.md)** — GUI current state (§0) and NiceGUI implementation plan
- **[DESIGN.md](DESIGN.md)** — GUI aesthetic intent; **[dev-docs/UI_values.md](dev-docs/UI_values.md)** — auto-generated design tokens from `app.py`
- **[dev-docs/plans/TABULAR_RDSR_INPUT_PLAN.md](dev-docs/plans/TABULAR_RDSR_INPUT_PLAN.md)** — plan for CSV/TSV/XLSX exported event-table inputs
- **[dev-docs/INPUT_SCHEMA_DETECTION.md](dev-docs/INPUT_SCHEMA_DETECTION.md)** — tabular schema auto-detection (GUI/CLI default `auto`; a schema is elected only with a distinctive marker and at least two known columns, otherwise the user picks one) and the DAP-unit / equipment-manufacturer caveat. User page, also opened by the Upload info icon: `docs/source/gui_help/input_formats.md`.
- **[dev-docs/INPUT_DATA_FLOW_AND_OFFSETS.md](dev-docs/INPUT_DATA_FLOW_AND_OFFSETS.md)** — RDSR normalization, vendor offsets, and the internal DataFrame contract
- **[dev-docs/HARNESS_ENGINEERING.md](dev-docs/HARNESS_ENGINEERING.md)** — repository harness principles, source-of-truth map, and validation commands (includes `python scripts/check_doc_freshness.py`)
- **[dev-docs/PRIVACY_AND_SENSITIVE_ASSETS.md](dev-docs/PRIVACY_AND_SENSITIVE_ASSETS.md)** — public-repository PII/PHI safeguards, DICOM/image review policy, and approved-asset inventory
- **[dev-docs/PRIVACY_INCIDENT_RESPONSE.md](dev-docs/PRIVACY_INCIDENT_RESPONSE.md)** — private evidence handling, history/release audit, containment, remediation, and release checklist
- **[dev-docs/plans/PRIVACY_HARDENING_PLAN.md](dev-docs/plans/PRIVACY_HARDENING_PLAN.md)** — phased plan for runtime diagnostics, de-identified exports, test/write containment, scanner cadence, asset review, and release privacy gates
- **[dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md](dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md)** — in-repo rename to GUISkinDose / `guiskindose` (**complete**, PR #73). **First `guiskindose` version is `1.0.0`** (new identity, not a continuation of MyPySkinDose `25.2.0`). Its "Post-PR-1 retirement" section remains the lifecycle guidance for the dual-read/semgrep-ID shims.
- **[dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md](dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md)** — GitHub fork renamed to `GUISkinDose`, SonarCloud key flipped, live URLs retargeted (**complete**, 2026-09-04).
- **[dev-docs/plans/archive/HARNESS_ENGINEERING_IMPROVEMENT_PLAN.md](dev-docs/plans/archive/HARNESS_ENGINEERING_IMPROVEMENT_PLAN.md)** — phased plan to close harness gaps (CI parity, doc-freshness, entropy cleanup)
- **[dev-docs/LICENSE_COMPLIANCE.md](dev-docs/LICENSE_COMPLIANCE.md)** — third-party license policy, audit commands, and notices workflow
- **[dev-docs/assessments/](dev-docs/assessments/)** — diagnostics and assessments of code quality, refactoring, bug checks, or security
- **[CHANGELOG.md](CHANGELOG.md)** — notable changes per version; version source of truth is `pyproject.toml`
- **[dev-docs/RELEASES_AND_DISTRIBUTION.md](dev-docs/RELEASES_AND_DISTRIBUTION.md)** — release/distribution hub (PyPI, GitHub notes vs changelog, portable app plan)

## Quick orientation

### Entry point
```python
from guiskindose.main import main
from guiskindose import PyskindoseSettings, load_settings_example_json

settings = PyskindoseSettings(settings=load_settings_example_json())
settings.mode = "calculate_dose"
settings.phantom.model = "human"
settings.phantom.human_mesh = "hudfrid"
output = main(file_path="path/to/file.dcm", settings=settings)
print(output["psd"])  # peak skin dose in mGy
```

### Key files

| File | Role |
|------|------|
| `src/guiskindose/main.py` | Public API: `main()`, `analyze_input_file()`; re-exports `get_argument_parser` |
| `src/guiskindose/__main__.py` | CLI dispatch for `python -m guiskindose`, `python -m guiskindose.main`, and the `guiskindose` console script |
| `src/guiskindose/cli_args.py` | argparse construction (extracted from `main.py`); per-flag helpers |
| `src/guiskindose/analyze_data.py` | Core orchestration |
| `src/guiskindose/phantom_class.py` | Patient/table/pad phantom mesh |
| `src/guiskindose/beam_class.py` | X-ray beam geometry |
| `src/guiskindose/geom_calc.py` | Geometry calculations |
| `src/guiskindose/corrections.py` | Physics correction factors |
| `src/guiskindose/calculate_dose/` | Dose calculation pipeline |
| `src/guiskindose/settings/` | Settings dataclasses |
| `src/guiskindose/plotting/` | Plotly visualisation |
| `src/guiskindose/settings_example.json` | Template settings |
| `corrections.db` | SQLite correction-factor database |

### Run modes

| `settings.mode` | What it does |
|-----------------|-------------|
| `"plot_setup"` | Show phantom + table in starting position (no RDSR needed) |
| `"plot_event"` | Show geometry for one irradiation event |
| `"plot_procedure"` | Interactive slider through all events |
| `"calculate_dose"` | Full dose calculation + dose map |

### Output formats

Set `settings.output_format` to:
- `"html"` — renders interactive Plotly plot (default)
- `"dict"` — returns Python dict with `psd`, `dose_map`, `corrections`, etc.
- `"json"` — returns JSON string of the same

### Phantom models

| `settings.phantom.model` | Description |
|--------------------------|-------------|
| `"plane"` | 2D flat grid |
| `"cylinder"` | Elliptic cylinder |
| `"human"` | STL mesh (set `settings.phantom.human_mesh`) |

Clinical human meshes resolve **shipped `phantom_data/` first**, then an optional per-OS user library (phantom pack zips install there). Settings lists the full clinical catalog and marks installed vs not; missing stems are not rewritten to another body. Pack zips, `--install-phantom-pack`, and the pinned per-release `--download-phantom-pack` / Settings download (with local-zip fallback when offline) are documented in `docs/source/gui_help/phantom_packs.md`. Shipped STL files live under `src/guiskindose/phantom_data/`. The clinical library covers age bands (preschool through
senior), sex variants, habitus families (ecto / endo / bariatric series), and optional
`*_arms_down` twins for table-side posing. Exact stems may change as the catalog is
trimmed; prefer the in-app mesh list or `get_human_mesh_names()` over hard-coded
inventories. Legacy stems (e.g. `pediatric_5y_male`, `bariatric_class2_male`) still
resolve via aliases. Non-clinical demo STLs are **not** shipped (local stash only under
gitignored `tmp/phantom_data_demo_stash/` if retained on a developer machine).

Human meshes can be directionally scaled with `settings.phantom.scale_lat`, `scale_ap`, and
`scale_lon` (defaults `1.0`; clamped to `0.5–2.0`). The GUI exposes these in
**Settings → Phantom Settings → Body habitus scaling** and geometry/dose calculations use the
scaled STL vertices and recomputed normals. Settings also shows a live 3D human-mesh preview
(no RDSR; prefers `_reduced_3000t` when present, else `_reduced_1000t`) so users can confirm mesh, face-up pose,
habitus scales, and patient offsets before upload. GUI measurements use left-right width,
anterior-posterior thickness, and superior-inferior length; the width is measured
in a torso band below the arms while `scale_lat` still scales the full lateral mesh axis.

## Current development focus

**Goal: make the code easier to use and more user-friendly, including an intuitive GUI.**

Public contribution and support docs: [CONTRIBUTING.md](CONTRIBUTING.md), [SUPPORT.md](SUPPORT.md),
[SECURITY.md](SECURITY.md). Fork stewardship: [dev-docs/FORK_MAINTAINER_GUIDE.md](dev-docs/FORK_MAINTAINER_GUIDE.md).
Intended use is research / education / development / institutional QA — **not FDA-cleared**;
physicists and physicians remain responsible for reviewing results and patient-care decisions.
Unsolicited cold PRs are discouraged; ideas and submissions are welcome via Issues or Discussions.

See [dev-docs/plans/GUI_PLAN.md](dev-docs/plans/GUI_PLAN.md) for the full implementation plan. In-repo
rename to GUISkinDose / `guiskindose`: [dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md](dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md)
(**complete**; **first version `1.0.0`**). GitHub/Sonar/live URLs:
[dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md](dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md) (**complete**, 2026-09-04). The short version:

1. A NiceGUI app now exists in `src/guiskindose/gui/`. `app.py` builds layout and `PageContext` (the headless server seam is `gui/server.py`); each tab lives under `gui/tabs/` (`upload`, `data`, `settings`, `corrections`, `geometry`, `calculate`, `results`, `export`); upload widgets under `gui/widgets/`.
2. The CLI supports `--mode gui` and optional `--native`; `python -m guiskindose --mode gui` (or the `guiskindose` console script) launches the GUI.
3. Current GUI focus: refine validation, exports, and user-facing help. **Multi-exam Geometry** (Parts I–V shipped): exam selector, per-active patient/table-origin sliders, composite preview, Calculate/Settings summaries, N4 Settings→Geometry refresh — see [dev-docs/plans/archive/MULTI_EXAM_GEOMETRY_OFFSETS_PLAN.md](dev-docs/plans/archive/MULTI_EXAM_GEOMETRY_OFFSETS_PLAN.md). Multi-exam support: the Data Table tags each row with an `Exam` column (`gui/helpers.rebuild_rdsr_df()`); editable per-exam controls live in **Settings → Per-exam corrections** (`gui/tabs/_per_exam.py`). Single-exam offsets plan: `dev-docs/plans/archive/INTERACTIVE_TABLE_OFFSETS_PLAN.md`.
4. Tabular input Phases 1–5 are **shipped**: `input_adapters/` handles `.csv`, `.tsv`, `.xlsx` via `normalized`, `generic_rdsr_like`, `radimetrics`, and `dosetrack` schemas. DoseTrack adapter: Equipment Name → Manufacturer inference (`MODEL2MANUF`), ffill, integer Plane Code normalization, unit conversions, CFA derivation from DAP formula, Siemens/Philips filter thickness, Philips lat/lon swap warning. GE lateral/longitudinal handling is now normalization-level via `swap_lateral_longitudinal`; GUI `Tx↔Tz` swap remains a manual expert override for site-specific exports. CLI flags `--input-schema`, `--sheet-name`, `--input-preview-only`, `--swap-lat-lon`, `--flip-ap1`, and `--flip-ap2` are wired (tabular-only coordinate overrides; DICOM/JSON with flags set fail loudly). GUI Phase 5: upload tab accepts all tabular formats; import preview panel; schema selector including DoseTrack; **individual coordinate correction toggles** (Tx↔Tz swap, Ap1×−1, Ap2×−1) applied live; **XLSX sheet picker** for multi-sheet workbooks with re-parse on change. Radimetrics biplane exports with per-plane `(A)`/`(B)` reference-point dose columns are split into Plane A and Plane B events (kerma conserved); a biplane export with no plane column resolves to an unknown tube. Qaelum, DoseMonitor, and DoseWatch are Phase 5+ placeholders (stub adapters exist; need real export fixtures). See `dev-docs/plans/TABULAR_RDSR_INPUT_PLAN.md` and `dev-docs/references/`. Every normalized frame
carries a canonical `manufacturer` column (exact per-event spelling; `None` when unknown); the `normalized`
schema accepts it as optional with a count-only legacy warning when absent, and anything but one canonical
(manufacturer, model) pair within one exam fails closed — identity only, no profile activation (`src/guiskindose/exam_identity.py`).
Custom equipment-profile sessions (`equipment_profiles.assemble_session()`) bind on settings via the never-serialized `equipment_profile_session` parameter and apply to raw inputs only (pre-transformed inputs refuse closed); per-exam match records surface under `equipment_profile_match` in dict/JSON results (`src/guiskindose/equipment_resolution.py`).
5. Robustness/physics: the HVL and `k_tab` lookups now **interpolate** off-grid filtration and **clamp** (never extrapolate) out-of-range queries, warning per event (`grid_interp.py`). Events below the 25 kV HVL floor are handled by a user-selectable policy — `below_floor_kvp_policy` ∈ `exam_average` (default) / `snap` / `skip` / `manual` (`geom_calc.apply_below_floor_kvp_policy()`), surfaced as a Physics setting + a pre-calc prompt. See `dev-docs/plans/archive/hvl-interpolation-and-below-floor-kvp.md`.
6. Kerma-meter correction factors resolve per exam and equipment × tube as manual entry for that exam > calibration file (optional `valid_from`/`valid_to` periods, chosen per exam in the GUI or by `--kerma-meter-calibration-date`; never read from exam dates) > `default_factor`; a set file always loads. The GUI asks about missing pairs at load time (setting `ask_for_missing`, default on, replacing `prompt_at_calc`; the legacy `mode` setting and `--kerma-meter-correction-mode` flag are deprecated and mapped). Exams with no equipment identity get a per-exam unit choice. CLI runs never prompt and log one count-only warning per exam. Biplane studies also report dose by tube (`tube_summary`, partial maps summing to the combined map; per-tube peaks do not sum to the PSD). See `dev-docs/plans/archive/KERMA_METER_CF_WORKFLOW_PLAN.md`.
7. Harness focus: keep `AGENTS.md` and `dev-docs/` synchronized with behavior and use the checks in `dev-docs/HARNESS_ENGINEERING.md`. New or changed images, DICOM, and opaque binaries require an exact approved-inventory hash; extensionless files are scanned as text only when their complete contents are valid, NUL-free UTF-8. See `PRIVACY_AND_SENSITIVE_ASSETS.md`. OWASP Semgrep runs locally after `privacy-gates`; tokenized SonarCloud is now **enabled** — `main` is protected by a ruleset and `SONAR_PROTECTED_MAIN_ENABLED=true`, so the `sonar-scan` job runs on `main` pushes only (never on a PR head), still gated behind `privacy-gates` + `build` and skipped if `SONAR_TOKEN` is absent. CodeRabbit auto-review is off; the obsolete CI bot-comment request job is removed because its comments no longer trigger review. Request review through a supported maintainer action only after the exact head passes `privacy-gates`; path filters remain defense in depth rather than an admission boundary. Built-artifact verification is CI-wired: `scripts/verify_distribution.py` and `scripts/smoke_dist_cli.py` prove the wheel/sdist in the `build` matrix and the release verify job, `tests/gui/test_gui_live_server.py` and the `gui-cross-os` job cover the live server and the Windows/macOS GUI subset, and portable releases run frozen `--self-check` (including macOS Full), `--gui-check`, and the native/browser launch smoke. `scripts/browser_gui_smoke.py` is manual-only and never routine CI.
8. **Phantom library:** MPFB/Blender true-shape catalog Phases 0–4 are complete (23 base clinical meshes shipped, plus `*_arms_down` twins; runbook archived at [dev-docs/plans/archive/AUTOMATED_PHANTOM_LIBRARY_PLAN.md](dev-docs/plans/archive/AUTOMATED_PHANTOM_LIBRARY_PLAN.md)). Further phantoms and optional user-imported custom meshes remain open in `dev-docs/TO_DO.md` and [dev-docs/ADDITIONAL_PHANTOMS.md](dev-docs/ADDITIONAL_PHANTOMS.md).

## Development setup

```bash
pip install -e .
pip install -e ".[dev,gui]"   # ruff, pytest, basedpyright, bandit, pip-audit, shellcheck-py, pre-commit + stubs (matches CI)
pip install -e ".[docs,notebooks]"   # Sphinx site + JupyterLab for the getting-started notebook
```

Extras live in `pyproject.toml` (`gui`, `gui-native`, `dev`, `docs`, `notebooks`) — the single
source of truth for dependencies; there are no `requirements*.txt` files. `uv.lock` pins exact
versions (`uv sync --all-extras`). Installing and using **`uv`** is recommended for package
management and local development (it runs dependency audits and environment syncing much faster).

### Local Python version

`.envrc` pins the local interpreter to **3.14** via `UV_PYTHON`, because a pull request builds
3.14 only (`matrix-prep` in `.github/workflows/ci.yml`); 3.11–3.13 coverage arrives later, on `main`
pushes and the weekly sweep. Developing on another version means version-specific breakage surfaces in
CI rather than locally — as it did when Python 3.14 changed `PurePath.suffix` for leading-dot names,
passing on 3.12 and failing both PR jobs.

`requires-python` is still `>=3.11`. The floor is **partially** covered statically by
`[tool.basedpyright] pythonVersion = "3.11"`, which does not depend on the running interpreter — but
that catches only use of APIs absent in 3.11, not behaviour that differs between versions. The bug
that motivated this pin (`PurePath.suffix` on leading-dot names) was exactly such a semantic change
and basedpyright would not have caught it. So run the floor check when a change could be
version-sensitive:

```bash
UV_PROJECT_ENVIRONMENT="$PWD/tmp/venv-py311" \
  uv run --python 3.11 --extra dev pytest --ignore=tests/gui -n auto
```

Redirecting `UV_PROJECT_ENVIRONMENT` is not optional: a bare `uv run --python 3.11` rebuilds `.venv`
itself as 3.11, silently leaving the project environment on the wrong version. `tmp/` is gitignored, so
the throwaway environment stays out of `git status` and out of the write-containment snapshot.

Set `UV_PYTHON` yourself to override the pin; `.envrc` defers to an existing value.

Optional local git hooks (fast subset of CI):

```bash
# macOS / Linux
bash scripts/setup-dev.sh

# Windows
scripts\setup-dev.bat
```

Ruff, Bandit, and ShellCheck hooks run through `uv run --locked --extra dev --extra gui`, using the same
versions as CI. Gitleaks retains a reviewed release pin; `ci-latest` checks upstream release metadata
weekly and tracks newer versions without automatically changing the hook.

To run hooks manually:

```bash
pre-commit run --all-files                           # pre-commit stage hooks
pre-commit run --hook-stage pre-push --all-files     # pre-push hooks (semgrep, audit_dependencies, basedpyright, changelog)
```

**Semgrep is not a project dependency, so the two semgrep hooks now require `uv`**; a
pip-only install can run them only by installing semgrep at exactly the pinned version by hand,
which the resolver accepts with a warning; anything else is a blocked push. It is run as a pinned,
hash-locked isolated tool, because its own requirements held four transitive advisories below
their fixes while it sat in the `dev` extra. Its current pins are `click~=8.4.2`, `mcp==1.29.0`
and `pyjwt[crypto]>=2.15.0,<3` (semgrep 1.179.0), so the lock carries a patched pyjwt; the older
pyjwt alerts that were dismissed as unreachable should now close as fixed. `scripts/semgrep_tool.py` resolves the invocation, preferring
`uv run --locked --project tools/semgrep`: that mini-project is a standalone uv project (**not** a
workspace member — joining the workspace would merge the dependencies back into the root
resolution) whose `uv.lock` pins all ~68 transitive packages by exact version and sha256. `uvx
--from semgrep==<pin>` is the fallback, and gets the right scanner with an unverified dependency
tree. A `semgrep` merely on `PATH` is accepted only when it reports the pinned version, since one
that disagrees with CI makes the gate advisory without saying so.

The version of record is `dev-docs/privacy_tool_inventory.json`; `tools/semgrep/pyproject.toml`
repeats it because uv needs a literal requirement, and a test asserts the two agree. Both entry
points (`scripts/run_semgrep_owasp.py`, `scripts/run_semgrep_privacy.py`) resolve through
`semgrep_tool`, so the hook and CI cannot diverge. Dependabot uses uv for the root project and
the isolated scanner project; the scanner entry refreshes transitive lock versions only and ignores
the inventory-controlled Semgrep pin. The weekly `ci-latest` workflow runs the newest Semgrep as a drift probe
and opens a tracking issue when it breaks. Bumping means editing the inventory *and* re-running
`uv lock --project tools/semgrep`. Doing only one fails loudly at gate time: `semgrep_argv`
compares the inventory against the tool manifest before it will run the locked command, and
`--locked` then compares that manifest against its own lock. (`--locked` alone would not catch an
inventory-only bump, since it never reads the inventory.)

The scanner's environment lives at `tools/semgrep/.venv` (gitignored). Note that
`.envrc` exports `UV_PYTHON` and `UV_PROJECT_ENVIRONMENT`, and `uv run` honours both, so
`semgrep_tool.tool_environment()` must be used to launch it — otherwise the scanner installs
straight into the project `.venv`.

`tools/phi-scan` is the same pattern for the PHI text scanner: a standalone uv project whose
`uv.lock` records 38 hash-pinned packages (excluding the virtual tool-project root) in phi-scan
0.7.0's dependency tree (the tool itself needs
Python >=3.12; this does not move the root project floor). `scripts/phi_scan_tool.py` resolves
the invocation, preferring `uv run --locked --project tools/phi-scan`, and
`scripts/run_phi_scan.py` is the single runner used by `.github/workflows/phi-scan.yml` and
manual runs. `scripts/privacy_admission.py` imports the resolver directly, so the privacy hook
and CI share one environment. `.envrc` provisions `tools/phi-scan/.venv` (gitignored) on
`direnv allow`, and `scripts/setup-dev.sh` / `setup-dev.bat` print the manual sync command. The
bare `uvx --from phi-scan==<pin>` route is a **warned local fallback** when `uv` or the lock is
missing; in CI every non-locked route fails rather than running an unverified dependency tree.
To bump it, set the same version in `dev-docs/privacy_tool_inventory.json` and
`tools/phi-scan/pyproject.toml`, then run `uv lock --project tools/phi-scan`; the
resolver refuses an inventory/manifest mismatch before `--locked` is reached.
`dependency-audit.yml` audits the lock weekly.

`tools/privacy-scan` is a second isolated tool project. It carries Presidio, spaCy, the `en_core_web_sm`
model and the image-advisory imports. The model is a direct github.com wheel URL, and Dependabot's proxy
fails on that download, so the wheel cannot sit in the root lock. The project is not a workspace member.
It has no Dependabot version entry. `dependency-audit.yml` audits its lock weekly. Its environment lives
at `tools/privacy-scan/.venv`, and `scripts/privacy_scan_tool.py` redirects the `.envrc` uv variables.
`.envrc` also syncs this project, so the first `direnv allow` downloads the spaCy model. When the environment
is missing, the privacy hook prints the install command for macOS/Linux and for Windows PowerShell.

The **semgrep** pre-push hook fetches `p/owasp-top-ten` from the Semgrep registry, so it
needs network access (offline pushes will fail). On Windows, semgrep runs natively (beta)
but may need `PYTHONUTF8=1` in the environment; treat the local pre-push hook as
best-effort on Windows — CI runs semgrep on Ubuntu.

Run the getting-started notebook without dirtying the tracked documentation source:
```bash
python scripts/open_getting_started_notebook.py
```

The launcher opens an ignored local copy under `tmp/notebooks/`. Use `--reset` to replace that local copy with the
current tracked tutorial.

Example RDSR files are in `src/guiskindose/example_data/RDSR/`.

Run the GUI locally:
```bash
python -m guiskindose --mode gui
```

Opt-in real-browser smoke (manual only; needs `python -m playwright install chromium`):
```bash
uv run --no-sync python scripts/browser_gui_smoke.py
```

On Windows, `--native` first checks the registry for the WebView2 runtime and .NET Framework 4.6.2+
(`gui/webview2.py`) and exits with a message instead of opening a broken MSHTML window. The portable app
comes in a Light and a Full edition (`guiskindose/edition.py`; committed `_edition.py` stays `"full"`, so the
wheel is Full). Light ships a starter phantom set and no PNG export. Release artifacts are verified with
frozen `--self-check` (including macOS Full), `--gui-check`, and the native/browser launch smoke before assets are attached. See
[dev-docs/plans/PORTABLE_APP_PLAN.md](dev-docs/plans/PORTABLE_APP_PLAN.md).

From a checkout, `run_gui.sh` / `run_gui.bat` (or double-click `GUISkinDose.command` on macOS) wrap
this with interpreter and dependency setup; on each run `scripts/desktop_launchers.py` converges a
double-click launcher with the app icon (generated `GUISkinDose.lnk` / `GUISkinDose.desktop` are
git-ignored and never-track; `GUISKINDOSE_NO_LAUNCHER_SETUP=1` skips it).

## Conventions

- Python 3.11+

### Cross-platform (Windows, macOS, Linux)

- Target all three OSes for user-facing behavior; browser-mode GUI must work everywhere.
- Use `pathlib.Path` for file paths; never concatenate paths with `/` or `\`. For atomic config writes, use `Path.replace()`, not `os.rename`.
- Avoid `sys.platform` / `platform.system()` branches unless unavoidable; prefer portable libraries, try/except, and fallbacks (not platform-native APIs from the NiceGUI main process).
- Keep `gui` and `gui-native` as optional extras; CI unit tests must pass without `gui-native`.
- `run_gui.sh` and `run_gui.bat` may be OS-specific launchers; application logic under `src/` must not be.
- Native or OS-sensitive GUI work (pywebview, window geometry, file dialogs): note Windows manual smoke in the PR or test plan when behavior may differ by OS.

- Line length: 120 (ruff)
- All units in **cm** unless otherwise noted
- Settings always passed as `PyskindoseSettings` object internally; JSON/dict accepted at the boundary
- Correction factors are dimensionless floats in range 0–1 (or slightly above 1 for backscatter)
- Coordinate conventions are nuanced: physical world geometry uses X=lateral, Y=vertical/AP, Z=longitudinal for head-first supine positioning (unified +Y points down toward the floor; the `(0,0,0)` origin is the beam isocenter, which coincides with the table head-end when the table-position readout is zero), while PySkinDose plot labels show `X - LON / PT L-R`, `Y - VER / PT A-P`, `Z - LAT / PT S-I`. RDSRs use table-position names, not x/y/z; Siemens/Philips use the DICOM/operator table convention, while GE raw data uses patient-anatomy longitudinal/lateral naming and is normalized by swapping raw long/lat into the common plotted frame. See `dev-docs/VENDOR_COORDINATE_SYSTEMS.md` before changing normalization, plotting labels, or vendor coordinate handling.
- GUI dependencies are optional extras: `pip install guiskindose[gui]` — do not add them to core dependencies
- **Modularity:** Keep Python source and Markdown files under `src/`, `scripts/`, and `dev-docs/` under ~800 lines unless strictly unavoidable (checked in CI; outliers must be whitelisted in `scripts/check_file_sizes.py`). Append-only history is out of scope by design, not by whitelist: `CHANGELOG.md` by sitting at the repository root, and `dev-docs/MAINTENANCE_LOG.md` via `APPEND_ONLY_HISTORY` in the checker. Do not condense log entries to fit a cap.
- **Complexity gate:** Ruff `C901` ≤ 10 for every function in `src/`/`scripts/`, grandfathered in `dev-docs/complexity_caps.json`. New code must stay under the limit; ratchet with `uv run --extra dev --extra gui --locked python scripts/check_complexity.py --update` or `--migrate`; CI and pre-push enforce it (see `dev-docs/HARNESS_ENGINEERING.md` → Complexity gate).
- **Local SonarQube review:** When a local scan is required, run it and inspect issues introduced since the previous scan before pushing, especially bugs and vulnerabilities. Triage new findings even when the quality gate passes; the freshness hook reminds you but does not compare issue counts. Use the local SonarQube New Code view or compare the private issue dumps described in `dev-docs/SONARQUBE_LOCAL.md`.
- **Plan lifecycle:** Completed or superseded execution plans must be archived under `dev-docs/plans/archive/` (always update `dev-docs/index.md` in the same PR).
- **Doc paths:** Never commit absolute filesystem paths or `file://` URIs in repository docs. Use repo-relative Markdown links for tracked files and normal prose/backticks for commands or examples.
- **Privacy admission:** Do not commit PHI/PII, internal PACS endpoints, private-network addresses (IPv4 or IPv6), or diagnostic artifacts. Run the sensitive-content gate; the commit message is checked separately at `commit-msg`. Protected ignore rules/never-track roots and conditional scanner receipts are enforced by `scripts/privacy_admission.py`; run `python scripts/privacy_admission.py run --mode staged` when the route requires it. Images, DICOM, PDFs, supported archive/document containers, and opaque binary files require hash-pinned human clearance; extensionless configuration files are scanned as text only when their complete contents are valid, NUL-free UTF-8. See `dev-docs/PRIVACY_AND_SENSITIVE_ASSETS.md` before adding fixtures or handling findings.
- **Runtime privacy:** Never log, print, or write raw identifiers, source filenames, or absolute paths; blocking project privacy Semgrep and local HoundDog flag leaks, and every secondary finding must be triaged. See `dev-docs/AGENT_PLAYBOOK.md` → Privacy and sensitive data for scanner triggers and cadence.
- **GUI help files:** The canonical source for in-app help markdown is `docs/source/gui_help/`. These files are mirrored to `src/guiskindose/gui/help/` by `scripts/sync_gui_help.py` (enforced by pre-commit + CI). Edit the source under `docs/`, never the mirrored copies under `src/`. Same pattern for UI copy: `dev-docs/ui_copy.json` is canonical, mirrored to `src/guiskindose/gui/ui_copy.json` by `scripts/sync_ui_copy.py` (also enforced) because `dev-docs/` never ships in wheels and `copy_text()` runs on every page render.
- **GUI help registry / UI copy:** GUI help coverage and high-risk UI copy are checked by `scripts/check_help_registry.py` and `scripts/check_ui_copy.py`; update `dev-docs/help_registry.json`, `dev-docs/ui_copy.json`, `dev-docs/glossary.json`, and `dev-docs/feature_doc_matrix.json` when adding tabs, help pages, warnings, explanatory tooltips, or feature docs.
- **Assessments:** Place diagnostic reports or assessments (such as for refactoring, code quality, bug checks, etc.) under `dev-docs/assessments/` (always update `dev-docs/index.md` in the same PR).
- **Workspace cleanliness:** Temporary scratch scripts or local output files must be kept in explicitly gitignored paths (e.g. `tmp/`, `scripts/scratch_*`, `*.tmp`, `debug_*`) or deleted immediately unless they are intended for reuse. Run `python scripts/check_doc_pruning.py` during doc-gardening to review stale active plans/assessments (30 days + 10 commits by default).
- **Agent guidance:** Keep shared instructions in `AGENTS.md` and `dev-docs/AGENT_PLAYBOOK.md`. Tool-specific files (`CLAUDE.md`, `GEMINI.md`, `QWEN.md`) should stay short and point back to the shared guidance. Run `python scripts/check_agent_guidance.py` to review drift; it is advisory unless `--strict` is used.
- **Git hooks (pre-commit / pre-push):** Never bypass hooks without **explicit user permission for that specific commit or push**. This includes `--no-verify` / `-n` on `git commit` or `git push`, and **any environment or flag that disables an opt-in gate** (for example `SONAR_FRESHNESS_GATE=0` to skip the Sonar freshness pre-push hook, `SKIP=…`, `HUSKY=0`, or similar). If a hook fails — even when the failure looks unrelated to your work — **stop**, report the hook name and output, attempt the documented remediation the hook prints, and **ask the user** before retrying with a bypass. Hooks enforce privacy, security, and harness invariants; silent circumvention can introduce undetected violations.
- **Branch workflow (no direct-to-main):** Never commit or push directly to `main` — all changes, however trivial (including docs-only edits), go on a feature branch and reach `main` via pull request and user merge. The sole exception is an explicit user instruction to push a specific change to `main` for that instance only; such permission never carries over.
