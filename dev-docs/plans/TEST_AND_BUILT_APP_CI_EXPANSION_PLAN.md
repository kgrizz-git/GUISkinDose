# Expanded functional tests and built-app CI

_Status: active (branch `feature/expanded-tests-and-built-app-ci`)._
_Created: 2026-12-21._

## Goal

Close the gaps between what the test suite exercises and what users actually run, and prove the
built artifacts (wheel, sdist, portable app bundles) work in the workflows that produce them.

The plan covers every worthwhile proposal raised in the 2026-12-21 review by the Antigravity
(`helium`) and OpenCode (`savant`) planning agents plus the orchestrator. Items that are
impractical for PR CI or duplicate existing coverage are listed as explicit non-goals.

## Current state (verified 2026-12-21)

- `tests/` has ~200 unit/GUI/CLI files; `tests/unittests/test_cli_end_to_end.py` runs real
  subprocess CLI calls on bundled examples; `tests/gui/` uses NiceGUI's simulated `User` fixture.
- `tests/unittests/test_packaging.py` inspects wheel/sdist **file lists** only.
- `scripts/verify_distribution.py` already builds a wheel, installs it into a hermetic venv, and
  proves checkout-vs-installed numeric parity, table hashes, CWD DB isolation, and path-leak
  checks. **No workflow invokes it.**
- `.github/workflows/release.yml` runs `uv build`, scans `dist/` with grype, and publishes to
  PyPI without installing or running the artifacts.
- `.github/workflows/portable-spike.yml` builds Light/Full on Windows, macOS arm64, and Linux,
  and runs unfrozen + frozen `--self-check`, Full `--png-check`, network-block probe, and
  Windows/macOS native GUI launch smoke.
- Release portable workflows have gaps:
  - `portable-macos-release.yml`: macOS Full (arm64 and Intel) runs only `--png-check`, never
    `--self-check` (Light arm64 does run `--self-check`). Neither edition runs the native GUI
    launch smoke.
  - `portable-windows-linux-release.yml`: Windows and Linux Light run frozen `--self-check` but
    no native/loopback GUI launch smoke.
- `playwright` / `pytest-playwright` are dev dependencies but zero tests use a real browser.
- Plot modes (`plot_setup`, `plot_event`, `plot_procedure`, `plot_dosemap`) are exercised only by
  manual tests/notebooks and scattered unit tests; no full `main()`/CLI end-to-end coverage.
- GUI tests run only on `ubuntu-latest`; no Windows/macOS GUI test runs.
- Only `siemens_axiom_artis.dcm` and `siemens_axiom_example_procedure.dcm` are run end-to-end;
  the Philips example RDSRs and `fake_scanner.dcm` are not.

## Scope and work chunks

Each chunk is a reviewable, committable unit: tests/scripts for the chunk, workflow wiring where
stated, and doc updates. Run `python scripts/check_doc_freshness.py`, the relevant pytest suites,
`ruff`, and `basedpyright`/complexity checks for every chunk that touches Python.

### Chunk 1 — Distribution proof and clean-install CLI smoke

Goal: every CI/release build of the Python distributions installs and runs the artifact in a clean
environment.

1. **Wire `scripts/verify_distribution.py --skip-build` into CI.**
   - `.github/workflows/ci.yml` `build` job: after `uv build`, run
     `uv run --no-sync python scripts/verify_distribution.py --skip-build` on Ubuntu and Windows
     (the script already resolves `.venv/Scripts` on Windows). Confirm the hermetic venv install
     source works in CI (index/network allowed; no `--quick`).
   - `.github/workflows/release.yml`: after `uv build` and before PyPI publish, run the same proof
     using the already-built `dist/` artifacts.
   - Keep parity direct-comparison (no new hardcoded goldens) and privacy: pass/fail output only
     counts, booleans, and repo-relative paths.
2. **Add sdist + console-script smoke** (extends the same gap; may be a new small script or a
   flag on `verify_distribution.py`).
   - In fresh hermetic venvs from the built `dist/*.whl` and `dist/*.tar.gz` (sdist install also
     proves the sdist is complete and buildable), run `guiskindose --help` and one
     `guiskindose` CLI calculation on a bundled example RDSR with a temp settings JSON, asserting
     a finite positive PSD and no absolute path leakage in stdout/stderr.
   - Assert the console script exists at `bin/guiskindose` (`Scripts/guiskindose.exe` on Windows)
     and that the installed package imports from the venv (not the checkout).
   - Add focused unit tests for any new script helper functions (stdlib-only helpers, injected
     runner, no network in unit tests).
   - Run the smoke in the `build` matrix on Ubuntu + Windows, and in `release.yml` before publish.

### Chunk 2 — Portable release verification parity

Goal: the signed/zipped release artifacts run the same verifications as the spike builds.

1. **macOS Full `--self-check`.**
   - In `.github/workflows/portable-macos-release.yml` run the frozen `--self-check` for Full on
     both `sign-macos` (`matrix.edition == 'full'`) and `macos-intel-full`, on the expanded
     stapled app (reuse the existing Light step pattern and report assertions: `passed`, `frozen`,
     edition `full`, `png_export_available`, browser present, golden PSD parity).
2. **Release native/loopback GUI launch smoke.**
   - Extract the proven native launch smoke from `.github/workflows/portable-spike.yml` into a
     reusable script under `packaging/portable/` (POSIX) and a PowerShell counterpart for Windows,
     or parameterize an existing script, so release workflows and spike call one implementation.
   - Add the smoke to `portable-windows-linux-release.yml` (Windows native window child/process
     check; Linux loopback listen check with `NATIVE_GUI=false`) and to
     `portable-macos-release.yml` (arm64 Light/Full and Intel Full) after unzip/expansion of the
     final release artifact.
   - Must not log paths or tokens; redact any launch token; clean up child processes on timeout.
   - Cover new helper scripts with unit tests (mirroring `test_portable_selfcheck.py` style).
3. **Frozen GUI server check (`--gui-check`)** (optional stretch within this chunk; do it if it
   can be made reliable headless).
   - Add a frozen `--gui-check <dir>` mode to `packaging/portable/entry.py` that starts the
     browser-mode NiceGUI server on an ephemeral loopback port without auto-opening a browser, GETs
     `/` plus one static asset and one help page over HTTP, and shuts down cleanly, writing a
     small value-free report.
   - Run it in `portable-spike.yml` and release workflows after `--self-check`. Keep the existing
     native launch smoke separate.

### Chunk 3 — Functional end-to-end test breadth

Goal: exercise real user paths beyond the current CLI slice.

1. **CLI export format E2E** (`tests/unittests/test_cli_end_to_end.py`): subprocess
   `--export-format` runs for `pdf`, `docx`, `xlsx`, `html` on a bundled example. Assert the file
   exists, is non-empty, parses (`zipfile`/readers or magic bytes), and contains no local path
   strings. Keep `xlsx`/`html` existing coverage intact.
2. **All bundled RDSR examples through the CLI** (parameterized smoke): every shipped
   `src/guiskindose/example_data/RDSR/*.dcm` completes with a finite/expected PSD; for
   `fake_scanner.dcm` assert the documented warning/fallback rather than treating it as a normal
   case. No new fixtures.
3. **Full NiceGUI `User` flow** (`tests/gui/`): load the bundled example → run calculation →
   assert Results shows a PSD/result state → export path produces an output in `tmp_path` (or the
   test's temp area). Follow existing GUI test timing/retry conventions and `expected_gui_errors`
   expectations; no real browser.
4. **Human-mesh `calculate_dose` smoke** (non-GUI unittest): `main()` with `phantom.model =
   "human"` for `hudfrid` and one `*_arms_down` mesh, plus directional habitus scaling
   (`scale_lat`/`scale_ap`/`scale_lon`) changing geometry, asserting finite PSD and expected mesh
   resolution. Use a fast bundled RDSR/settings.
5. **Plot modes end-to-end**: drive `main()`/`analyze_data()` in `plot_setup`, `plot_event`,
   `plot_procedure`, and `plot_dosemap` (where supported without browser) with `output_format` dict;
   assert figure/trace/slider structure, `plot_setup` performs no dose calculation, and Plotly
   config keeps cloud sharing off.

### Chunk 4 — Cross-OS GUI and real-browser smoke

Goal: catch OS-specific GUI/path failures and real JS/WebSocket/static-asset breakage.

1. **Live HTTP server asset smoke** (non-frozen test): start the GUI in browser mode on an
   ephemeral loopback port (no auto-open), fetch `/`, a shipped static icon/font, and a help page,
   assert 200 and expected content type/body marker, then shut down. Verify loopback token
   behavior is not weakened.
2. **Cross-OS GUI subset**: add a Windows GUI smoke job/step (PR + main) and macOS run (main +
   schedule/dispatch per existing macOS billing policy) running a fast subset such as
   `tests/gui/test_gui_smoke.py`, `test_gui_webview2_check.py` (Windows-focused),
   `test_gui_helpers.py`, and platform-sensitive IO/path tests. Do not add the full GUI suite to
   every matrix cell.
3. **Playwright real-browser smoke** (nightly or opt-in workflow, never `coverage-pr`/`gui-smoke`):
   start the server on loopback, open it with headless Chromium, wait for initial UI, exercise
   onboarding/example load (and calculate if reliable), assert no console/page errors. Add
   `playwright install chromium` caching and bounded timeouts; keep it out of required PR checks.
   If this proves flaky, record the decision and keep the smoke manual-only.

### Chunk 5 — Documentation, changelog, and harness records

- Update `dev-docs/HARNESS_ENGINEERING.md` (validation commands / CI expectations) for new
  scripts and jobs; update `.github/workflows/ci.yml` header DAG comment if jobs change.
- Update `CHANGELOG.md` (Unreleased/Added if applicable), `dev-docs/MAINTENANCE_LOG.md`, and any
  relevant active plans (`PORTABLE_APP_PLAN.md`, `RELEASES_AND_DISTRIBUTION.md`) with the new
  verification coverage.
- Record any deferred item explicitly in `dev-docs/TO_DO.md` or this plan's follow-up section
  before completion; archive this plan and update `dev-docs/index.md` when done.

## Non-goals

- Running full PyInstaller portable builds on every PR (too slow/expensive; `portable-spike.yml`
  already covers main/portable paths). A label-gated or scheduled portable smoke is acceptable
  only if added later and recorded.
- Adding Playwright to `coverage-pr`/`gui-smoke` or making a flaky browser test a required gate.
- New clinical/patient fixtures; use only existing bundled de-identified examples under
  `src/guiskindose/example_data/` and `tests/fixtures/`.
- Replacing or duplicating existing `--self-check` package-data/edition/PSD checks.
- Adding real PII or absolute paths to reports/logs.

## Acceptance criteria

- `ci.yml` `build` and `release.yml` run `verify_distribution.py` and clean wheel+sdist install/CLI
  smoke; failures block the job.
- macOS Full release runs `--self-check` on arm64 and Intel; all release portable jobs run the
  native/loopback GUI launch smoke (and `--gui-check` if implemented).
- New functional tests pass under the existing locked dev/gui extras, respect privacy gates
  (no PHI, no path leaks), and keep runtime practical (each new test group small).
- Cross-OS GUI subset runs on Windows (and macOS on main/schedule); Playwright smoke runs in a
  non-required workflow if reliable.
- Ruff, basedpyright, complexity, doc-freshness, file-size, and privacy checks pass; `git diff`
  contains no unrelated changes.
- Plan archived/indexed and changelog/log entries updated when implementation completes.

## Risks / notes

- `verify_distribution.py` hermetic venv needs package resolution; in CI this uses the network/
  uv cache and may be slower than local `--quick`; measure and keep under a few minutes.
- Release workflows use secrets/environments; edits must not expose secrets or attach assets
  earlier than before. Self-check/GUI smokes run after artifact creation/expiry checks and before
  attach/upload where possible, or on the expanded artifact in temp dirs.
- Frozen `--gui-check` must not require a display (browser mode HTTP only) and must kill child
  processes reliably on all OSes.
- Windows/macOS GUI test subsets may need environment guards (e.g., WebView2 probe, no GUI display)
  and generous timeouts to avoid flakiness.
- Playwright adds browser download cost; keep isolated and cached.

## Follow-ups recorded during implementation

(Record any deferred items here or in `dev-docs/TO_DO.md` before archiving.)
