# Frozen portable GUI E2E plan

_Status: In progress — implementation landed; Windows/Linux CI E2E green and local macOS Full pass recorded; scheduled/tag/release evidence and CI macOS arm64 evidence pending GitHub runner capacity._
_Created: 2026-12-23._
_Follows: [TEST_AND_BUILT_APP_CI_EXPANSION_PLAN.md](archive/TEST_AND_BUILT_APP_CI_EXPANSION_PLAN.md) (complete) and [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md)._

This plan adds an automated interactive GUI end-to-end check against the **built frozen
portable app**. It runs weekly and for release/tag validation, not on routine pull requests.

## Gap this closes

The built-app surface is already well covered at the packaging and headless seams:

- `--self-check` exercises calculation and HTML/JSON/CSV export inside the freeze and checks
  package data, golden PSD, edition payload, WebView2 detection, and bundled Chromium.
- `--gui-check` starts the frozen GUI server and verifies token/cookie auth, authenticated
  root HTML, a static asset, and shutdown.
- `gui_launch_smoke.py` proves the frozen process starts and listens / opens its window child.
- `--png-check` proves Full's bundled Chromium renders offline PNGs.
- `verify_distribution.py` and `smoke_dist_cli.py` prove the wheel/sdist packaging and CLI.
- `tests/gui/test_full_user_flow.py`, `tests/gui/test_gui_live_server.py`, and the manual
  `scripts/browser_gui_smoke.py` exercise interactive behavior from the source checkout.

What is missing is one real browser session driving the **frozen executable** through the
user journey: load the bundled example, calculate, view results, and export a result. The
source-checkout flow can pass while a freeze-only issue breaks the UI, and neither weekly
nor release validation currently performs that interaction.

## Goal

Run a headless Chromium session against the actual frozen app server and verify:

1. The app launches in browser mode on loopback with its token gate intact.
2. The real UI renders and the first-run/onboarding path can be dismissed.
3. The bundled Siemens example loads successfully with a positive event count.
4. A dose calculation completes and produces a positive numeric PSD.
5. The Results view explicitly displays the calculated result (Results heading plus PSD).
6. The Export tab downloads JSON that contains the displayed PSD, a non-empty dose map, and
   the intended-use notice.
7. No unexpected page errors, console errors, or non-loopback requests occur. One known
   NiceGUI 4 hidden-plot `ResizeObserver` pageerror (`Resize must be passed a displayed plot
   div element.`) is counted separately as `known_runtime_error_count` (no raw message in the
   report) and tracked in `dev-docs/TO_DO.md`; any other page error fails the check.

The check must run for both Light and Full editions, report only value-free booleans/counts/
durations plus non-sensitive metadata (edition, platform, error class/location; no PSD value,
paths, URLs, tokens, or response bodies), and fail nonzero when any step fails.

## Scope

**In scope**

- A narrow frozen-only browser-server test mode and secure token handoff from an external
  Playwright driver.
- A reusable Playwright driver script with a value-free JSON report, plus shared UI steps
  reused by the existing manual browser smoke.
- Weekly scheduled runs, release/tag runs, manual dispatch, and release-artifact validation.
- Unit tests, workflow guard tests, documentation, and maintenance-log updates.
- A small policy clarification: Playwright stays out of PR/routine E2E execution, but this
  scheduled/release-only built-app E2E is explicitly allowed. (`playwright` remains a locked
  `[dev]` dependency installed in PR CI for existing unit/import coverage; the policy covers
  browser-driven test runs, not package installation.)

**Out of scope**

- Bundling Playwright or a second browser driver inside the portable app.
- Automating native pywebview window controls or OS file dialogs; those remain manual smokes.
- Replacing `--self-check`, `--gui-check`, `--png-check`, or `gui_launch_smoke.py`.
- Running browser-driven E2E on `pull_request`, default branch pushes, or every local test run.
- Visual/layout regression screenshots, pixel comparisons, or clinical validation beyond the
  existing golden PSD checks.

## Design

### 1. Frozen E2E server mode and token handoff

Add a frozen-entry-only mode in `packaging/portable/entry.py`:

```
GUISkinDose --gui-e2e-server <port>
```

- `<port>` must be an explicit TCP port in `1..65535`. A missing, blank, or malformed value
  exits `2` with its own fixed port-specific value-free message (`--gui-e2e-server requires
  a port`) and never falls through to the GUI. Do not reuse the `_HEADLESS_FLAGS`
  output-directory message. Add this flag to the module docstring's flag list. This mode is
  implemented only in the portable entry (not the wheel CLI); allow it in an unfrozen
  `python packaging/portable/entry.py --gui-e2e-server <port>` invocation for local tests
  without requiring a `sys.frozen` bypass.
- The driver chooses a free loopback port and generates a random URL-safe token with at least
  256 bits of entropy (`secrets.token_urlsafe(32)`, matching `generate_launch_token`). It
  passes the token only through a per-child environment dict, for example
  `GUISKINDOSE_E2E_TOKEN`; it must **not** mutate the driver's own `os.environ`, so the
  Playwright Chromium subprocess never inherits it.
- The frozen entry consumes and deletes `GUISKINDOSE_E2E_TOKEN` from `os.environ` before
  importing the GUI server. Missing, empty, or malformed tokens exit `2` without echoing the
  value. The normal `run_gui`, `--self-check`, `--gui-check`, and release behavior must never
  read this variable.
- Set `GUISKINDOSE_NO_FILE_LOG=1` in the child env for E2E mode so the frozen entry does not
  persist a native log file; the driver keeps child stdout/stderr in a private temporary
  sink/file and never prints or uploads raw output.
- Give the child an isolated temporary home tree (`HOME`, and where applicable
  `USERPROFILE`/`LOCALAPPDATA`/`APPDATA`) so first-run/preferences are deterministic and the
  developer's real `~/.guiskindose/` is never touched; remove the tree in the driver cleanup.
- The explicit-token seam belongs in `src/guiskindose/gui/app.py` and
  `src/guiskindose/gui/loopback_security.py`, threaded from
  `src/guiskindose/gui/server.py`:
  - add a helper in `loopback_security.py` that builds a `LoopbackSecurityConfig.for_port`
    with `launch_token_hash` derived from a supplied valid token (never storing the raw token
    in the config);
  - add an optional keyword-only launch-token parameter through `_prepare_gui` /
    `start_gui_server`, used only by the frozen E2E mode, while normal callers keep
    server-generated tokens and existing defaults. Validate token shape/length at both the
    entry and server seams. Keep the token off repr/logs/reports.
- Serve on `127.0.0.1` only, block until stopped, and install `SIGTERM`/`SIGINT` handlers
  calling `handle.stop()` where supported. The driver owns termination in a `finally` block
  and kills only the launched process tree (same pre-existing-process protection idea as
  `gui_launch_smoke.py`; reuse/share its owned-listener/terminate helpers where practical).

The frozen app remains fully token-protected in this mode. No endpoint is added to weaken or
bypass `LoopbackSecurityMiddleware`.

### 2. Shared browser steps and Playwright driver

Create `scripts/browser_gui_steps.py` for value-free Playwright step helpers and move the
common selectors/waits out of `scripts/browser_gui_smoke.py`:

- Initial UI visible, onboarding dismissal, bundled-example load with `OK:` and positive
  event-count waits, calculation click and `PSD: <number>` wait, Results/Export navigation,
  JSON download capture, and console/page-error collection.
- Keep `scripts/browser_gui_smoke.py` behavior and CLI unchanged for source checkouts, but
  have it call the shared helpers so the two paths cannot drift.
- Keep helper modules split if needed to stay under the 800-line limit and C901 ≤ 10.
- Resolve the direct-script vs pytest import context explicitly (for example the repo-root
  `sys.path` bootstrap pattern used by `scripts/check_complexity.py`, or a top-level/package
  import fallback), and update `tests/unittests/test_browser_gui_smoke.py` to import the
  shared helpers directly.
- Put shared owned-process/listener helpers in a normal package module under `scripts/`
  (for example `scripts/gui_process_helpers.py`) so both `scripts/portable_gui_e2e.py` and
  `packaging/portable/gui_launch_smoke.py` import it via repo-root `sys.path` bootstrap. Do
  not rely on importing `packaging.portable...` as a namespace package: the installed
  `packaging` distribution shadows it. Keep lazy Playwright imports so pytest collection
  never requires a browser.

Create `scripts/portable_gui_e2e.py`:

```
uv run --no-sync python scripts/portable_gui_e2e.py \
  --exe <path-to-frozen-executable> --edition light|full --out <report-directory>
```

- Require Playwright (dev extra) and a real executable path; print a value-free missing-
  Playwright hint if unavailable. Accept the macOS executable path
  `GUISkinDose.app/Contents/MacOS/GUISkinDose` (the bundle root is not an executable).
- Launch the frozen app with `--gui-e2e-server <port>` and the generated per-child env, wait
  for the owned process to listen on loopback (120 s cold-start default), and fail if the
  child exits early or a port squatter answers instead of the owned process.
- Open `http://127.0.0.1:<port>/?token=...` in headless Playwright Chromium with a fresh
  browser context (`accept_downloads=True`) and `viewport` set explicitly. Never print the URL
  or token; never classify failures from Playwright exception text (it embeds the token URL).
  Use only exception class plus `innermost_location()` / value-free error labels.
- Use bounded waits: server startup 120 s, initial UI/load/step transitions 30 s, calculation
  180 s (covers the frozen cold-start calculation), browser download 30 s, and shutdown 15 s.
- Reuse the shared steps:
  1. Render the initial header/upload tab; dismiss onboarding when present (`Got it`).
  2. Select the bundled Siemens AXIOM-Artis example and wait for `OK:` plus a positive event
     count.
  3. Open Calculate and run the calculation; wait for a positive numeric PSD (`PSD: \d`).
     With default settings the chosen example is expected to show **zero** pre-calculation
     prompts (verified in the current data). The driver watches for the known dialog set
     using visible headings and scoped buttons with bounded waits and fails with a
     prompt-specific label if any appears: `Events below the 25 kV HVL floor` (Run/Cancel),
     `Rotational or moving acquisitions detected` (Run/Cancel), `Collapse multiple equipment
     keys?` (Apply label/Cancel), and `Kerma-meter correction factors` (Confirm/Cancel); it
     never blindly auto-accepts or ignores an unexpected dialog. If a future prompt becomes
     intended behavior, update this plan and add its exact heading/scoped button path here.
  4. Open Results explicitly and assert a Results-specific element (for example the Results
     heading and/or `Peak Skin Dose` caption, not just the persistent sidebar PSD readout),
     plus the calculated PSD display.
  5. Open Export, download JSON through Playwright's download event into a temporary directory,
     parse it, and assert its `psd` matches the displayed value within a small rounding
     tolerance, its `dose_map` is non-empty, and `intended_use` is present. Confirm the actual
     payload key names during implementation. Delete the temporary download after checking it
     (after browser context close on Windows); never upload it.
  6. Record page errors and browser console errors with value-free labels only. Classify the
     exact known NiceGUI hidden-plot resize pageerror message as a counted known runtime
     noise event (report only the count, never the message); every other page error fails.
     Route/record non-loopback requests as failures to prove the flow stays local.
- Stop the browser and frozen process in `finally`; assert clean shutdown and no leftover
  owned child processes.
- Write `portable_gui_e2e_report.json` atomically under an owned subdirectory
  `<out>/guiskindose-guie2e/` (same `OWNED_SUBDIR` pattern as selfcheck/guicheck; refuse or
  atomically replace only the file it owns). Report contains a `schema_version`, booleans per
  check, edition, platform, event count, error type/location on failure, `passed`, exit code,
  and timings — never raw paths, URLs, tokens, PSD values, downloaded report contents, or
  response bodies. Exit 0 only when every check passes.

### 3. Workflow triggers and placement

Keep browser-driven Playwright E2E out of PR CI and ordinary main push runs. Add the built-app
E2E in two places that already own the frozen artifact lifecycle:

**Fresh builds — `portable-spike.yml`**

- Add a weekly `schedule` trigger (Wednesday 07:23 UTC; clear of the existing Sun/Mon/Wed/
  Thu jobs including the Wednesday 04:41 dependency audit) and release-tag filter
  `push.tags: ['v[0-9]*']` to `portable-spike.yml`.
- Note deliberately: GitHub Actions does not evaluate `paths:` filters for tag pushes, so
  every `v[0-9]*` tag runs the full spike matrix, not just E2E. That is desired for release
  tags. `needs:` on a matrix job waits for all edition legs, so per-edition E2E jobs wait for
  the sibling edition too; accept and document that.
- Change concurrency so schedule runs cannot cancel normal main push runs (and vice versa):
  use an event-aware group such as `portable-spike-${{ github.event_name }}-${{ github.ref }}`
  with cancellation disabled for schedule runs.
- Add a `gui_e2e` boolean `workflow_dispatch` input (default `false`; dispatch with
  `gui_e2e=true` to opt in) alongside existing `macos_intel`.
- Keep the existing build/self-check/gui-check/png-check jobs as they are.
- Add conditional E2E jobs (Linux x64, Windows x64, macOS arm64; Light and Full) that:
  - run only for `schedule`, release-tag pushes (`github.event_name == 'push'` and tag
    ref `refs/tags/v[0-9]*`), or explicit `workflow_dispatch` input (`gui_e2e == true`);
    explicitly never for `pull_request`, ordinary main branch pushes, `spike/portable-*`, or
    `portable/**` branch pushes;
  - depend on their platform/edition build job, download that job's uploaded zip artifact,
    unzip into a fresh directory, and run `scripts/portable_gui_e2e.py` against the unzipped
    executable (macOS executable path inside the bundle);
  - work in a **separate tool environment**: set `UV_PROJECT_ENVIRONMENT` to a runner-temp
    venv (keeping release build/attach toolchains intact) and run `uv sync --locked --extra
    dev` (the spike build step uses `--extra gui-native --group portable`, which lacks
    `dev`/Playwright); on Ubuntu run `uv run --no-sync python -m playwright install
    --with-deps chromium`, on Windows/macOS run `uv run --no-sync python -m playwright
    install chromium`;
  - set `PLAYWRIGHT_BROWSERS_PATH` explicitly (for example under `${{ runner.temp }}`) on
    every E2E/install job so install and driver use the same path on all OSes, and cache
    that exact path with `actions/cache` keyed by OS + Playwright version/lock hash;
    do not rely on the runner's ambient browser cache directory env vars;
  - upload only the value-free E2E report artifact with `if: always()` (short retention) so
    failed runs keep evidence; never upload child logs, downloaded JSON, or tokens;
  - use minimal `contents: read` permissions and no secrets; SHA-pin any new
    `actions/download-artifact` / `actions/cache` uses per `check_action_pins.py`;
  - set `timeout-minutes` on every E2E job (45 min; browser/calculation waits stay bounded).
- Keep `fail-fast: false` so one OS/edition failure does not hide other results. A macOS
  runner-capacity cancellation is reported as infrastructure, not silently skipped; retry via
  manual dispatch/re-run when capacity recovers.
- The build jobs already unzip and check the exe; the separate E2E jobs are deliberate so they
  test the uploaded zip artifact users receive and keep build/verification responsibility
  isolated. Accept the extra runner allocations for weekly/tag runs only.

**Release artifacts — existing release workflows**

- `portable-windows-linux-release.yml` (attach jobs have no signing secrets; only release
  upload permission): after the frozen app is unpacked from the zip and existing
  self-check/gui checks pass, run the same Playwright driver against the unpacked
  Windows/Linux Light app **before** attaching assets. On `release: published`, add OS-native
  verification jobs (Windows and Linux runners) that download the published Light zip, unzip
  it, and run the E2E; preserve the existing sidecar verification. Attach remains the sole
  owner of release upload in these workflows.
- `portable-macos-release.yml`: **do not install Playwright/download a browser inside either
  `macos-release` secrets-bearing signing/notarization job** (`sign-macos` and optional
  `macos-intel-full`). Give the non-secret dependent arm64 job a single attach owner: move
  the `Attach to GitHub Release` step out of the signing job entirely; the dependent job
  downloads the signed/stapled zip artifact, expands it with `ditto -x -k`, runs E2E against
  `GUISkinDose.app/Contents/MacOS/GUISkinDose`, and attaches on success for both dispatch
  (preserving the existing `attach_to_tag != ''` condition) and published flows (update
  existing workflow guard tests accordingly; the signing job uploads zip/checksum artifacts).
  Job permissions stay explicit and minimal without `macos-release` secrets: arm64 attach
  gets `contents: write` + `actions: read`; Intel E2E and published verify get
  `contents: read` + `actions: read`. The optional Intel Full signing job keeps its current
  artifact-only behavior: add a separate dependent non-secret macOS Intel job that downloads
  its uploaded artifact, expands, and runs E2E only — it does **not** attach (preserve the
  existing guard test asserting no Intel attach). Make published verification a downstream
  non-secret job that `needs` the arm64 attach job (use an `if: always()`-style guard that
  still runs for non-cancelled attach outcomes where practical so failed attach still yields
  evidence), downloads the published Light and Full arm64 zips, expands with `ditto -x -k`,
  and runs E2E; a failure there is post-publish red verification and cannot block an
  already-published asset. If an edition asset is absent from a release (for example a manual
  release without portable assets), report that clearly as skipped/missing rather than
  substituting a different artifact.
- In attach flows, an E2E failure blocks attach/upload; do not add `continue-on-error` or
  hide failures behind a success-only summary. On `release: published`, assets are already
  published: E2E there is verification/reporting, not a rollback gate. Preserve release
  workflow preflights, secret isolation, and no-inline-expressions-in-`run` rules.
- Download-Artifact/cache actions used in release workflows must also be SHA-pinned and use
  the same bounded timeouts and value-free report upload.

**Why not trigger on raw `push.tags` alone?** A tag can exist before draft assets are built or
attached. Tag pushes exercise fresh builds from the tag commit; the attach workflow exercises
the exact final artifact (including signed/stapled macOS zips); published-release jobs test
what users actually download.

### 4. Tests and documentation

- Unit tests for new pure helpers in `tests/unittests/test_portable_gui_e2e.py`: token
  generation/validation, URL value redaction, report schema/value-free guarantees, download
  payload predicates, and failure classification. Do not require a browser in pytest.
- Update `tests/unittests/test_portable_entry.py` for `--gui-e2e-server` parsing, missing/
  invalid token/port refusals (including the port-specific message), env cleanup, no
  fall-through to GUI, and normal mode ignoring the E2E env var/`GUISKINDOSE_NO_FILE_LOG`.
- Update `tests/gui/test_gui_server.py` and add unit tests around `_prepare_gui` /
  `loopback_security` for the explicit-token launch helper, rejection of invalid tokens, env
  never being read by normal launch, and no token in repr/logs/reports.
- Update/add workflow guard tests (for example
  `tests/unittests/test_portable_gui_e2e_workflow.py` and existing portable workflow tests):
  triggers include schedule/tag/release/manual, no `pull_request` trigger, no E2E jobs on
  ordinary main/spike/portable branch pushes, concurrency group/cancel behavior, restricted
  permissions, E2E jobs depend on build/attach plans, `if: always()` report upload, pinned
  actions, bounded timeouts/waits, reports are value-free, and token env vars are not
  referenced in logs or uploaded artifacts.
- Update `dev-docs/AGENT_PLAYBOOK.md` (browser-driven Playwright policy exception for
  scheduled/release frozen GUI E2E only) and `dev-docs/HARNESS_ENGINEERING.md`
  (commands/triggers/local run and frozen flag inventory).
- Update `dev-docs/plans/PORTABLE_APP_PLAN.md` links, `dev-docs/TO_DO.md`, and
  `dev-docs/index.md` when implementation lands; record in `dev-docs/MAINTENANCE_LOG.md`
  (test/harness work, not a user-facing feature unless the frozen UI behavior changes). Note
  the new verification in `dev-docs/RELEASES_AND_DISTRIBUTION.md` release checklist.
- Run `python scripts/check_doc_freshness.py`, `python scripts/check_file_sizes.py`,
  `python scripts/check_action_pins.py`, complexity/ruff/basedpyright, privacy admission,
  and relevant unit/GUI tests.

## Delivery steps

Each step is a reviewable PR or a smaller PR that finishes all its boxes; do not leave the
previous step's checks red.

### Step 0 — Register the plan

- [x] Add this file to `dev-docs/plans/`.
- [x] Add an execution-plan entry in `dev-docs/index.md` and an Active Work entry in
  `dev-docs/TO_DO.md` linking here.
- [x] Link the follow-up from `PORTABLE_APP_PLAN.md` when implementation starts.

### Step 1 — Frozen E2E server mode

- [x] Add `--gui-e2e-server <port>` and token env/file-log env handling in
  `packaging/portable/entry.py` with its own port-specific refusal message.
- [x] Add the explicit-token launch helper in `loopback_security.py` and thread an optional
  token through `_prepare_gui` / `start_gui_server` without changing normal launch defaults;
  keep token values out of logs/reprs/reports.
- [x] Add graceful stop/fallback cleanup and negative-path exit codes.
- [x] Add entry/server/loopback unit tests and prove `--gui-e2e-server` starts locally
  (unfrozen entry driver run passed; frozen artifact run awaits scheduled/release CI).

### Step 2 — Shared GUI steps and driver

- [x] Extract shared owned-process/listener helpers from `packaging/portable/gui_launch_smoke.py`
  into `scripts/gui_process_helpers.py` with repo-root/package import handling; have
  `gui_launch_smoke.py` import them, and update or split
  `tests/unittests/test_portable_gui_launch_smoke.py` (for example a new
  `test_gui_process_helpers.py`) while preserving its `smoke.psutil` monkeypatch/import
  contract.
- [x] Extract shared Playwright step helpers to `scripts/browser_gui_steps.py` with explicit
  direct-script/pytest import handling; keep `scripts/browser_gui_smoke.py` working and update
  its unit tests.
- [x] Add `scripts/portable_gui_e2e.py` with the load → calculate → results → JSON export flow,
  known-prompt detection (zero-prompt expectation), local-request guard, console/page-error
  capture, bounded waits/timeouts, cleanup, owned report subdirectory/atomic write, and
  value-free report.
- [x] Add pure helper tests and run the driver locally (passed against an unfrozen entry
  wrapper for light edition, including the `ui.download` browser download event; the same
  driver also exposed the known NiceGUI hidden-plot resize pageerror now tracked in `TO_DO.md`).

### Step 3 — CI schedules and release gates

- [x] Add weekly schedule, `v[0-9]*` tag trigger, concurrency/input changes, and conditional
  E2E jobs to `portable-spike.yml` (Light + Full on Linux x64, Windows x64, macOS arm64) with
  Playwright cache/install and `if: always()` report upload.
- [x] Add E2E before attach and published-asset verification to the portable Windows/Linux
  and macOS release workflows, moving macOS attach out of the secrets-bearing signing job to
  a single non-secret attach owner and keeping optional Intel E2E-only with no attach.
- [x] Add workflow guard tests; verify no E2E runs on ordinary PR/main push events and no
  token/path/URL/PSD value reaches logs or uploaded artifacts.
- [x] Document the policy exception and local usage in `AGENT_PLAYBOOK.md` and
  `HARNESS_ENGINEERING.md`.

### Step 4 — Evidence and closeout

- [ ] Record one green scheduled run, one green tag/dispatch run, and release-artifact
  evidence in `MAINTENANCE_LOG.md` and `RELEASES_AND_DISTRIBUTION.md`.
  **Progress (2026-12-27):** dispatch run [51917087016](https://github.com/kgrizz-git/GUISkinDose/actions/runs/51917087016)
  passed the Windows/Linux Light and Full frozen builds and all four Windows/Linux E2E jobs on
  attempts 1-4; `macos-full` was cancelled before runner assignment (`runner_id: 0`, ~15 min) every
  time with GitHub hosted macOS arm64 capacity annotations, and `macos-gui-e2e-*` skipped. A local
  macOS 27.2.1 arm64 **Full** build from `main` (`7fb836a1`) passed frozen self-check, gui-check,
  post-resign png-check, native launch smoke, and frozen E2E (21 events, all checks green, 2 known
  hidden-plot messages). Scheduled/tag/release-artifact CI evidence is still pending.
- [ ] Update/remove the `TO_DO.md` entry and archive this plan with the `index.md` update.
- [ ] Keep manual smokes listed; this plan does not replace native window/dialog smokes.

## Acceptance criteria

1. A frozen Light and Full app can be launched by an external Playwright driver and complete
   the real UI journey (example load, positive PSD calculation, Results visibility, JSON
   export verified) on Linux, Windows, and macOS runners.
2. The check fails on missing/bad token, early child exit, missing UI state, zero/non-numeric
   PSD, Results-specific view absence, unexpected pre-calculation prompt, export mismatch,
   any unexpected page/console error, or unexpected external requests; the known NiceGUI
   hidden-plot resize pageerror is counted separately and tracked in `TO_DO.md`.
3. No token, launch URL, absolute path, PSD value, or downloaded clinical/result payload
   appears in stdout/stderr, reports, or uploaded CI artifacts. Normal GUI auth remains
   unchanged.
4. Weekly schedule, `v[0-9]*` tag pushes, release attach jobs, published release verification,
   and manual dispatch (`gui_e2e=true`) all run the intended matrix; ordinary PR/main/spike/
   portable branch pushes do not execute browser-driven Playwright E2E.
5. Existing self-check, gui-check, png-check, launch smokes, packaging tests, and privacy
   gates remain green; docs and workflow guard tests pass.

## Risks and notes

- **Playwright install cost** adds runner time; cache the browser under the runner cache and
  keep browser-driven execution out of PR CI. Use Playwright's Chromium for the driver; Full's
  bundled Chromium remains independently proven by `--png-check`.
- **Credential handling** is the main privacy risk. Treat the token as a runtime secret:
  generated in memory, passed only in a per-child env, consumed/stripped immediately, never
  in the driver's env, file log disabled, never printed/written/reported; assert its absence
  in tests and captured logs/reports.
- **macOS runner capacity** has cancelled queued jobs before. Keep macOS jobs visible rather
  than silently passing; retries are manual dispatch/re-run. Do not count a cancelled job as
  green evidence. Splitting macOS attach out of the signing job adds a non-secret macOS job
  but keeps Playwright out of a secrets-bearing environment.
- **UI selector drift**: sharing the step helpers between the manual browser smoke and the
  frozen driver prevents one path from silently diverging; keep selectors text-based and
  value-free where possible.
- **Do not claim native window automation**: pywebview window controls, native save/open
  dialogs, and OS file associations remain manual checklist items.
