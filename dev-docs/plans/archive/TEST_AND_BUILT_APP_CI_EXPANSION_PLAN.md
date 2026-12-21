# Expanded functional tests and built-app CI

_Status: complete (archived 2026-12-21; branch `feature/expanded-tests-and-built-app-ci`)._
_Created: 2026-12-21. Revised after helium + savant plan review; final Helium review clean._

## Goal

Close the gaps between what the test suite exercises and what users actually run, and prove the
built artifacts (wheel, sdist, portable app bundles) work in the workflows that produce them.

This plan combines the 2026-12-21 ideas from the orchestrator, the Antigravity (`helium`) planning
agent, and the OpenCode (`savant`) planning agent. Items that are impractical for PR CI,
duplicate existing coverage, or conflict with repo policy are explicit non-goals.

## Current state (verified 2026-12-21)

- `tests/` contains 261 `test_*.py` files (including script/guard tests); `tests/unittests/test_cli_end_to_end.py` runs real
  subprocess `python -m guiskindose` calls on `siemens_axiom_artis.dcm` and tabular fixtures.
- `tests/gui/` uses NiceGUI's simulated `User` fixture (`gui-smoke` on Ubuntu; combined coverage
  in `coverage-pr`); Windows/macOS never run GUI tests. No test uses Playwright.
- RDSR example coverage beyond the CLI: `philips_allura_clarity_u104.dcm` runs in
  `tests/unittests/test_multi_exam.py` (`analyze_multiple_input_files`), `fake_scanner.dcm` in
  `tests/unittests/test_equipment_capture_replay.py` (`analyze_input_file` + `analyze_data`); only
  `philips_allura_clarity_u601.dcm` has no full run. CLI subprocess E2E does not cover the Philips
  or fake-scanner files.
- `tests/unittests/test_packaging.py` inspects wheel/sdist **file lists** only; its docstring says
  sdist install is out of scope.
- `scripts/verify_distribution.py` builds a wheel, installs it into a hermetic venv
  (`tmp/dist-proof/venv`), and proves checkout-vs-installed parity, table hashes, CWD DB isolation,
  and path-leak checks. **No workflow invokes it.** It requires `tests/manual_tests/corrections.db`
  as the explicit-mode fixture; that path is gitignored and absent from clean checkouts. The script
  resolves the proof venv's `Scripts/` (not `.venv/Scripts`) on Windows.
- `.github/workflows/release.yml` runs `uv build`, grype, and publishes to PyPI in one
  `id-token: write` job without installing or executing the artifacts. Release runs on
  `ubuntu-latest` with Python 3.12.
- `.github/workflows/portable-spike.yml`: Windows/Linux/macOS arm64 build Light/Full, run unfrozen
  + frozen `--self-check`, Full `--png-check` with bundled Chromium, network-block probe
  (Windows/Linux only; macOS records `skipped`), and Native GUI launch smoke on Windows/macOS.
- Release portable workflows:
  - `portable-macos-release.yml`: Light arm64 runs `--self-check` (asserts only `passed`/`frozen`);
    Full (arm64 and Intel) runs only `--png-check`; no edition/GUI launch smoke on any release
    artifact. No unfrozen self-check baseline exists in this workflow; golden PSD is checked
    internally by `selfcheck.py` against `GOLDEN_PSD_MGY`.
  - `portable-windows-linux-release.yml`: Windows/Linux Light run frozen `--self-check`; no GUI
    launch check. `ci_attach_github_release.sh` uploads without `--clobber`, so release smoke must
    run before attach.
- `tests/unittests/test_portable_macos_release_workflow.py` asserts macOS release step order and
  forbids inline `${{ }}` in `run:` blocks. `tests/unittests/test_ci_scanner_security_policy.py`
  slices `ci.yml` jobs by adjacent job names. `ci-issue-notify`/`ci-issue-close` maintain explicit
  `needs:` lists and failure summaries.
- Plot modes: `settings.mode` includes `MODE_PLOT_DOSEMAP = "plot_dosemap"` as a real dose mode
  handled by `calculate_dose()` (`calculate_dose/calculate_dose.py:202-204`) alongside
  `calculate_dose`; `settings.plot.plot_dosemap` is a separate boolean consumed by
  `create_dose_map_plot()` (`plotting/create_dose_map_plot.py:57`). For the geometry modes
  `plot_setup`, `plot_event`, `plot_procedure`, `calculate_dose()` returns `(None, None, None)`;
  `analyze_data` raises for `dict`/`json` output when output is `None`; geometry plots are rendered
  for side effect via `create_plot_and_save_to_file()` (called by name in
  `create_setup_and_event_plot.py` and `plot_procedure.py`, which builds a `go.Figure` and calls
  `Figure.show`) and are not returned. `plot_dosemap` with `dict` output skips the dose-map plot.
  Existing `test_analyze_data.py` covers only the HTML/missing-output slices.
- NiceGUI server: `run_gui()` always auto-opens the browser in browser mode, generates the launch
  token internally, and blocks in `ui.run`; only `/` is an HTTP page (help markdown is read from
  disk), and static assets live under the `register_gui_static_files()` route. Every HTTP request
  needs the launch token or its session cookie; unauthenticated root is rejected too
  (`gui/loopback_security.py:265-286`). NiceGUI 4.2 starts and stops cleanly when
  `run_gui(native=False, port=<free>)` runs in a worker thread and `app.shutdown()` is called
  (verified read-only on this checkout; record the model in the seam tests).
- `playwright` / `pytest-playwright` are in `[dev]`; per `dev-docs/AGENT_PLAYBOOK.md` Playwright is
  for explicit visual verification only and must not enter the routine CI loop. `ci.yml` has a
  weekly schedule (no nightly workflow); its `coverage-pr` comment still claims Playwright tests run
  (stale). `matrix-prep`: PRs run Ubuntu + Windows 3.14; `main` pushes run Ubuntu 3.11–3.14 +
  Windows 3.14; macOS only on schedule/dispatch.

## Scope and work chunks

Each chunk is a reviewable, committable unit with tests/scripts and doc updates. Run
`python scripts/check_doc_freshness.py`, relevant pytest suites, `ruff`, `basedpyright`, complexity
and file-size checks for every chunk that touches Python. Update workflow guard tests in the same
commit as workflow edits.

### Chunk 1 — Distribution proof and clean-install CLI smoke

1. **Make `scripts/verify_distribution.py` self-contained for CI.**
   - Replace the hard dependency on gitignored `tests/manual_tests/corrections.db` with a
     generated legacy SQLite fixture built under `tmp/dist-proof/` from the packaged correction
     tables (mirror `_legacy_db` in `tests/unittests/test_correction_data_provider.py:104-109`:
     create `hvl_combined`, `correction_medium_and_backscatter`,
     `correction_table_and_pad_attenuation`, and `device_info` from the package's CSV tables).
     This proves the adapter against normalized tables, not a historical DB schema; keep an
     optional `--legacy-db PATH` override for local real-DB checks and never commit the DB.
   - Add pure-helper unit tests (new `tests/unittests/test_verify_distribution.py`, or extend an
     existing script test) for fixture creation, path sanitization/leak detection, and failure
     reporting. Keep output free of absolute paths.
2. **Wire distribution proof into CI and release.**
   - `.github/workflows/ci.yml` `build` job: after `uv build`, run
     `uv run --no-sync python scripts/verify_distribution.py --skip-build` on Ubuntu and Windows
     only (explicit `if:` excluding the scheduled macOS matrix cells). Confirm hermetic venv
     resolution works in CI (network/uv cache allowed; no `--quick`). Measure added time and raise
     the 30-minute build timeout if needed.
   - `.github/workflows/release.yml`: **split the single release job** into a no-OIDC
     build/verify job (checkout, commit-on-main check, setup, privacy gates, `uv build`, grype,
     distribution proof, clean-install smoke, upload `dist/` artifact) and a dependent publish job
     that alone has `id-token: write`, downloads `dist/`, and publishes via Trusted Publishing.
     Do not install or build untrusted sdist/dependency code in the OIDC job. Update
     `PUBLISHING.md` / `dev-docs/RELEASES_AND_DISTRIBUTION.md` if job names or flow change.
3. **Clean-venv wheel + sdist + console-script smoke.**
   - Add a small script or flag (prefer extending `verify_distribution.py` or a sibling
     `scripts/smoke_dist_cli.py`) that creates fresh hermetic venvs from `dist/*.whl` and
     `dist/*.tar.gz` (sdist install triggers PEP 517 backend resolution: needs network or uv cache;
     budget ~30–60 s and a bounded timeout), verifies the import resolves inside the venv, runs the
     installed `guiskindose` console script (proof venv path:
     `tmp/dist-proof/venv/bin/guiskindose`, or `tmp/dist-proof/venv/Scripts/guiskindose.exe` on
     Windows) and `python -m guiskindose --help`, and one CLI calculation on the named example
     `siemens_axiom_artis.dcm` with a temp settings JSON (from `load_settings_example_json()` with
     `mode="calculate_dose"`, `phantom.model="cylinder"`, `plot.plot_dosemap=False`, matching
     `tests/unittests/test_cli_end_to_end.py`), invoked as
     `guiskindose -f <example> -s <settings.json> --output-format json`; parse the last JSON line
     and assert the PSD matches the existing positive golden (~1.1773 mGy, abs=1e-3) with no
     absolute path leakage. `philips_allura_clarity_u104.dcm` is not a positive-PSD fixture (see
     Chunk 3.2).
   - Optionally install `guiskindose[gui]` in an Ubuntu-only leg and import `guiskindose.gui.app`
     so the common user extra is proven (skip on Windows/macOS if runtime cost is too high).
   - Add the smoke to the `ci.yml` build job (Ubuntu + Windows) and to the release verify job
     before publish. Update `test_packaging.py`'s "sdist install out of scope" docstring.

### Chunk 2 — Portable release verification parity and GUI launch checks

1. **macOS Full `--self-check` parity.**
   - In `.github/workflows/portable-macos-release.yml`, run frozen `--self-check` for Full on both
     the arm64 matrix job and `macos-intel-full` against the stapled/expanded app (before upload),
     using env vars rather than inline `${{ }}` in `run:` blocks (existing guard test).
   - Assert report fields explicitly: `passed`, `frozen`, `package_data.certifi_ca_bundle`,
     `edition.edition == "full"`, `edition.png_export_available == true`,
     `edition.bundled_browser_present == true`, `edition.non_starter_mesh == "loads"`. Golden PSD
     parity relies on `selfcheck.py`'s internal `GOLDEN_PSD_MGY` check (no unfrozen baseline step is
     added). Strengthen the existing Light assertions in the same workflow to check
     `edition.edition == "light"`, `png_export_available == false`,
     `bundled_browser_present == false`, and `certifi_ca_bundle == true`.
2. **Reusable GUI launch smoke for release artifacts.**
   - Extract the proven smoke from `portable-spike.yml` into reusable helpers under
     `packaging/portable/` (POSIX shell + Windows PowerShell or a small Python driver):
     parameterize native-window-child vs browser-mode loopback assertions; native smoke stays on
     the default/fallback port `8765` (the frozen entry takes no port argument); ephemeral ports
     are only for the seam/`--gui-check`; redact `token=` in any captured output (match
     `redact_launch_token` in `entry.py`) and never upload raw console logs; always terminate child
     processes on timeout.
   - Run the smoke in `portable-windows-linux-release.yml` on the unzipped final artifact before
     `ci_attach_github_release.sh`: Windows native-window smoke; Linux **browser-mode loopback**
     smoke with `BROWSER` pointed at a no-op (or `--gui-check` below) because Linux has no native
     launch check and a headless `xdg-open` can hang (`NATIVE_GUI` in the workflow is only a summary
     label; `entry.py` selects native mode by platform). On `portable-macos-release.yml`, run the
     established native smoke for arm64 Light/Full and Intel Full before upload/attach.
   - Keep `portable-spike.yml` working (call the extracted helpers or stay equivalent). Add unit
     tests for any new Python helper (token redaction, port/process handling).
3. **Shared headless GUI server seam + frozen `--gui-check`.**
   - First add a tested seam in `src/guiskindose/gui/app.py`: server startup that can disable
     browser auto-open (`open_browser=False`), exposes the bound loopback port and launch token to
     the caller (never logged), and supports explicit shutdown (NiceGUI `app.shutdown()` / server
     stop) without relying on disconnect-idle shutdown (plain HTTP GETs do not hold sockets).
     `run_gui()` uses the same seam. Prefer the verified worker-thread model:
     `run_gui(native=False, port=<free>)` runs in a worker thread and `app.shutdown()` stops it
     (NiceGUI 4.2); tests must join/clean up the thread deterministically.
   - Add `packaging/portable/guicheck.py`: starts the GUI headless on an ephemeral port, uses the
     launch token to bootstrap a session cookie, GETs `/` and one static asset from
     `register_gui_static_files()` with the cookie, asserts unauthenticated requests are rejected
     (403), writes a value-free report, and shuts down cleanly. Do **not** assert an HTTP help
     page (help markdown is read from disk; package-data self-check already covers it).
   - Wire `--gui-check <dir>` into `entry.py` (`_HEADLESS_FLAGS`, CLI docstring), add `guicheck` to
     `guiskindose.spec` `hiddenimports`, and extend `tests/unittests/test_portable_entry.py` for
     missing/blank dir handling/dispatch plus unit tests for `guicheck` helpers.
   - Run `--gui-check` in `portable-spike.yml` and release workflows after `--self-check` (gives
     Linux and all editions a headless GUI proof). Keep the native launch smoke separate.

### Chunk 3 — Functional end-to-end test breadth

1. **CLI export format E2E** (`tests/unittests/test_cli_end_to_end.py`): subprocess
   `--export-format` runs for `pdf`, `docx`, `xlsx`, `html` on a bundled example with an explicit
   `--export-path <tmp file>` destination (`--export-path` is required by `--export-format`; see
   `src/guiskindose/main.py:689-690`). `run_cli_export()`
   calls `collect_export_payload()` with images by default (`main.py:705`,
   `export/payload.py:225,260`), so each export may render two PNGs through Kaleido or record
   "image unavailable"; do not assert image content, account for browser/runtime variance, and
   assert the file exists, is non-empty, parses (`zipfile`/readers or magic bytes), and contains no
   local path strings. Keep existing `xlsx`/`html` helper tests intact.
2. **All bundled RDSR examples through the CLI** (parameterized smoke): add a per-file expectation
   table rather than a naive positive-PSD assertion. Verified read-only with `settings_example.json`,
   cylinder phantom, default offsets on 2026-12-21: `siemens_axiom_artis.dcm` (known golden),
   `siemens_axiom_example_procedure.dcm` (self-check golden), `philips_allura_clarity_u601.dcm`
   PSD ≈ 1.09405 with k_tab clamped on 2 events and exact on the rest, `fake_scanner.dcm`
   PSD ≈ 1.302021 with k_tab fallback on all events, and `philips_allura_clarity_u104.dcm`
   PSD 0.0 (all events miss the patient). Put the four positive/fallback examples in the normal smoke with finite non-negative
   PSD + expected statuses/warnings/counts; keep `u104` as a **separate known all-miss case**
   asserting the all-miss warning from `calculate_irradiation_event_result.py:79` and PSD 0.0
   (do not claim it is desired geometry behavior), and record a follow-up in this plan/`TO_DO.md`
   to confirm whether default offsets for `u104` are correct or need tuned offsets. No new fixtures.
3. **Full NiceGUI `User` flow** (`tests/gui/`): load a positive-PSD bundled Siemens example (not
   `_load_philips_example`/`u104`, whose default-offset PSD is 0.0), run calculation, assert
   Results shows a PSD/result state with PSD > 0, then exercise the Export tab with download/save
   captured by
   monkeypatching `ui.download` or the native save path (see `tests/gui/test_export_tab_coverage.py`)
   to assert an output is produced in a temp dir/named temp file. Follow existing GUI timing/retry
   conventions and expected error handling. Keep runtime bounded (~10–20 s); it runs in `gui-smoke`
   and `coverage-pr` with the rest of `tests/gui/`.
4. **Human-mesh `calculate_dose` smoke** (non-GUI unittest): `main()` with
   `phantom.model = "human"` for `hudfrid` and one `*_arms_down` mesh, plus directional habitus
   scaling (`scale_lat`/`scale_ap`/`scale_lon`) changing geometry; assert finite PSD, expected mesh
   resolution, and scaling behavior. Use a fast bundled RDSR/settings and keep under ~15 s (no
   reliance on the informational `slow` marker; if it cannot stay fast enough for PR CI, split or
   deselect it explicitly in the job and record runtime in the plan progress log).
5. **Plot-mode tests with the real contracts**: test `plot_setup`, `plot_event`, and
   `plot_procedure` through `main()`/`analyze_data()` with the capture target `go.Figure.show`
   patched (or both module-local `create_plot_and_save_to_file` names) so every side-effect render
   is captured as a `go.Figure`; assert traces and layout (including the procedure slider layout),
   `output is None` for geometry plot modes, the expected `RuntimeError` for `dict`/`json` output
   with `None` result, and that Plotly config keeps cloud sharing off. Separately cover the real
   `MODE_PLOT_DOSEMAP` dose mode (returns dose output in HTML/dict; existing
   `test_analyze_data.py` has only its missing-output HTML slice) and the
   `settings.plot.plot_dosemap` boolean where `create_dose_map_plot()` consumes it (including
   `dict` output skipping dose-map creation). Do not assert "calculate_dose was not called" (it is
   always called by `analyze_data`).

### Chunk 4 — Cross-OS GUI and opt-in real-browser smoke

1. **Live HTTP server asset smoke** (non-frozen test, using the Chunk 2 seam): start the GUI in
   browser mode on an ephemeral loopback port, fetch `/` with the launch token/cookie, fetch a
   shipped static icon/font under the static route and assert 200 + expected content type/body
   marker, assert unauthenticated `/` is rejected, then shut down. Do not fetch help pages over
   HTTP. Verify loopback token/Host/Origin behavior is unchanged.
2. **Cross-OS GUI subset**: run a prerequisite local/CI-measured spike of a fast subset on
   Windows and macOS, record results in this plan, then add a lightweight `gui-cross-os` job in
   `ci.yml` (own `uv sync --extra dev --extra gui --locked`, `needs: [schedule-gate,
   privacy-gates]`, `if:` schedule-gate true). Windows runs on PR + main + schedule/dispatch;
   macOS only on schedule/dispatch (preserve `matrix-prep` billing policy; do not add macOS to
   PR/main). Suggested explicit list: `tests/gui/test_gui_smoke.py`,
   `tests/gui/test_gui_helpers.py`, `tests/gui/test_export_open_path.py`,
   `tests/gui/test_save_dialog_errors.py`, `tests/unittests/test_path_safety.py`, plus
   `tests/gui/test_webview2_check.py` on Windows only (macOS only has the non-applicable branch).
   Add the job to `ci-issue-notify`/`ci-issue-close` `needs:` lists and failure summary
   (`test_ci_scanner_security_policy.py` slicing: avoid placing PR-gated jobs between `sonar-scan`
   and `gitleaks`, or update that test accordingly). Update the `ci.yml` header DAG comment.
3. **Opt-in browser smoke (Playwright)**: honor `dev-docs/AGENT_PLAYBOOK.md` — do **not** add
   Playwright to routine pre-commit/CI (`ci.yml`, `gui-smoke`, `coverage-pr`, or the weekly
   schedule). Add an explicitly opt-in manual smoke (pytest marker/script or a
   `workflow_dispatch`-only job clearly outside required PR/scheduled checks) that starts the
   server via the seam on loopback, opens it with headless Chromium using plain Playwright API
   (browser binaries are not installed by `ci.yml`), waits for initial UI, exercises onboarding /
   example load (and calculate if reliable), and asserts no page/console errors. If scheduling it
   is later desired, amend `AGENT_PLAYBOOK.md` first with maintainer approval and record the
   decision; if flaky, keep the smoke manual-only and record the decision here.

### Chunk 5 — Documentation, tracking, and harness bookkeeping

- Update `dev-docs/HARNESS_ENGINEERING.md` validation/CI expectations for new scripts/jobs;
  update `ci.yml` header DAG comment, remove the stale "runs the Playwright GUI tests" comment in
  `coverage-pr`, and add any new `.sh` files to the `static-analysis` ShellCheck command list.
- Update `dev-docs/TO_DO.md`: replace/update the "GUI test depth" item with a link to this plan
  (required: every active execution plan has a `TO_DO.md` entry); remove it when the work completes
  per the backlog lifecycle. Record any deferred items in `TO_DO.md` or this plan's follow-up
  section before archiving.
- Bookkeeping per `AGENT_PLAYBOOK.md`: log test/CI/harness changes under **Unreleased** in
  `dev-docs/MAINTENANCE_LOG.md`; log user-facing changes (e.g., any new `run_gui` seam/CLI flag) in
  `CHANGELOG.md`; update `AGENTS.md` harness-focus summary, `FEATURE_INVENTORY.md` §0,
  `dev-docs/feature_doc_matrix.json` as required, `dev-docs/index.md` entries for new scripts,
  and `dev-docs/HARNESS_ENGINEERING.md` script references. Update `test_portable_entry.py`,
  `test_portable_macos_release_workflow.py`, and any other guard tests whose expectations change.
- When implementation is complete: archive this plan under `dev-docs/plans/archive/` and update
  `dev-docs/index.md` (and in-plan progress/decision log).

## Non-goals

- Running full PyInstaller portable builds on every PR (too slow/expensive; `portable-spike.yml`
  already covers main/portable paths). A label-gated or scheduled portable smoke is acceptable
  only if added later and recorded.
- Adding Playwright to the routine CI loop or making a browser test a required gate (policy
  change would require maintainer approval).
- New clinical/patient fixtures; use only existing bundled de-identified examples under
  `src/guiskindose/example_data/` and `tests/fixtures/`.
- Replacing or duplicating existing `--self-check` package-data/edition/PSD checks.
- Adding real PII or absolute paths to reports/logs.
- Adding macOS to PR/main matrices (billing policy).

## Acceptance criteria

- `ci.yml` `build` runs `verify_distribution.py` (Ubuntu/Windows, after fixture fix) and clean
  wheel+sdist install/CLI smoke; failures block the job. Release build/verify job runs the same
  without OIDC; publish remains a separate `id-token: write` job.
- macOS Full release runs `--self-check` with the listed assertions on arm64 and Intel; all release
  portable jobs run the reusable GUI launch smoke (`--gui-check` and/or native/browser loopback) on
  the final artifact before upload/attach.
- New functional tests pass under existing locked dev/gui extras, respect privacy gates (no PHI,
  no path leaks), and keep runtime practical; plot-mode tests match the real `(None, None, None)`
  and `plot_dosemap` contracts.
- Cross-OS GUI subset runs on Windows (PR/main/schedule/dispatch) and macOS (schedule/dispatch);
  Playwright
  smoke is opt-in/manual only.
- Ruff, basedpyright, complexity, doc-freshness, file-size, privacy, workflow guard tests, and
  ShellCheck pass; `git diff` contains no unrelated changes.
- Plan archived/indexed and changelog/log/TO_DO entries updated when implementation completes.

## Risks / notes

- `verify_distribution.py` hermetic venv resolution and sdist build-isolation need network/uv
  cache in CI; measure wall time and raise the 30-min build timeout if needed.
- Release workflow edits touch signing/secrets; keep existing step order and no inline expressions
  in `run:` blocks, run smoke before attach (no `--clobber` on release assets), and never expose
  secrets or unredacted launch tokens.
- Frozen `--gui-check` must work without a display (browser-mode HTTP only), handle the launch
  token/cookie without logging it, and terminate child processes reliably on all OSes.
- Windows/macOS GUI test subsets may need environment guards and generous timeouts to avoid
  flakiness; validate with a measured spike before gating PRs.
- Playwright browser download cost stays out of required CI; keep isolated/cached and manual-only.

## Follow-ups recorded during implementation

- 2026-12-21 (Chunk 5): all five chunks are implemented on
  `feature/expanded-tests-and-built-app-ci`; final Helium review clean, plan archived,
  index updated, and remaining follow-ups moved to `dev-docs/TO_DO.md`.
- 2026-12-21 (Chunk 1): the optional Ubuntu-only `guiskindose[gui]` clean-venv leg was
  skipped to keep CI time down; the GUI extra is already exercised by `gui-smoke` and the
  cross-OS GUI subset.
- 2026-12-21 (Chunk 3): `philips_allura_clarity_u104.dcm` with `settings_example.json`, the
  cylinder phantom, and default offsets reports PSD 0.0 because every event misses the
  patient. The CLI smoke pins that known all-miss behavior and its warning; confirm whether
  the default offsets are correct or whether the Philips frame needs tuned offsets.
- 2026-12-21 (Chunk 4): the cross-OS subset was measured on this macOS checkout: 57 passed
  (16.6 s cold, 9.0 s warm) for `test_gui_smoke.py`, `test_gui_helpers.py`,
  `test_export_open_path.py`, `test_save_dialog_errors.py`, `test_path_safety.py`.
  `gui-cross-os` runs that set on Windows on every event (plus `test_webview2_check.py`)
  and on macOS only for schedule/dispatch; Windows platform safety is by inspection and
  will be exercised in CI.
- 2026-12-21 (Chunk 4): the live HTTP smoke (`tests/gui/test_gui_live_server.py`) snapshots and
  restores NiceGUI's process-global server state, and the full `tests/gui/` suite passes after
  it. Playwright stays manual-only (`scripts/browser_gui_smoke.py`, opt-in `--calculate`); no
  workflow runs it, per `AGENT_PLAYBOOK.md`, and a missing browser is reported with the
  `python -m playwright install chromium` hint.
