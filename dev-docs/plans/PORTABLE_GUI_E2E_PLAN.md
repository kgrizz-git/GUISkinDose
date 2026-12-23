# Frozen portable GUI E2E plan

_Status: Planned — not implemented._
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
5. The Results view displays the calculated result.
6. The Export tab downloads JSON that contains the displayed PSD, a non-empty dose map, and
   the intended-use notice.
7. No page errors, console errors, or non-loopback requests occur.

The check must run for both Light and Full editions, report only value-free booleans/counts/
durations, and fail nonzero when any step fails.

## Scope

**In scope**

- A narrow frozen-only browser-server test mode and secure token handoff from an external
  Playwright driver.
- A reusable Playwright driver script with a value-free JSON report, plus shared UI steps
  reused by the existing manual browser smoke.
- Weekly scheduled runs, release/tag runs, manual dispatch, and release-artifact validation.
- Unit tests, workflow guard tests, documentation, and maintenance-log updates.
- A small policy clarification: Playwright stays out of PR/routine CI, but this
  scheduled/release-only built-app E2E is explicitly allowed.

**Out of scope**

- Bundling Playwright or a second browser driver inside the portable app.
- Automating native pywebview window controls or OS file dialogs; those remain manual smokes.
- Replacing `--self-check`, `--gui-check`, `--png-check`, or `gui_launch_smoke.py`.
- Running Playwright on `pull_request`, default branch pushes, or every local test run.
- Visual/layout regression screenshots, pixel comparisons, or clinical validation beyond the
  existing golden PSD checks.

## Design

### 1. Frozen E2E server mode and token handoff

Add a frozen-entry-only mode in `packaging/portable/entry.py`:

```
GUISkinDose --gui-e2e-server <port>
```

- `<port>` must be an explicit TCP port in `1..65535`; a missing, blank, or malformed value
  exits `2` with a fixed value-free message and never falls through to the GUI.
- The driver chooses a free loopback port and generates a random URL-safe token with at least
  256 bits of entropy. It passes the token only through a child-process environment variable,
  for example `GUISKINDOSE_E2E_TOKEN`.
- The frozen entry consumes and deletes `GUISKINDOSE_E2E_TOKEN` from `os.environ` before
  importing the GUI server. Missing, empty, or malformed tokens exit `2` without echoing the
  value. The normal `run_gui`, `--self-check`, `--gui-check`, and release behavior must never
  read this variable.
- Add a narrow internal launch option to `src/guiskindose/gui/server.py` so the E2E mode can
  start browser mode (`native=False`, `open_browser=False`, `announce_token=False`) with the
  supplied token. Normal callers keep server-generated tokens and the existing defaults.
  Validate the token shape inside the server seam as well; keep the token off repr/logs and
  never return it in any report.
- Serve on `127.0.0.1` only, block until stopped, and on `SIGTERM`/`SIGINT` stop the worker
  gracefully where the platform supports signal handling. The driver owns termination in a
  `finally` block and kills only the launched process tree (same pre-existing-process
  protection idea as `gui_launch_smoke.py`).
- The driver redirects child stdout/stderr to a private temporary file or discards it; it
  never prints or uploads raw child output. Any failure record uses error type/location only.

The frozen app remains fully token-protected in this mode. No endpoint is added to weaken or
bypass `LoopbackSecurityMiddleware`.

### 2. Shared browser steps and Playwright driver

Create `scripts/gui_browser_steps.py` (or similarly named small module) for value-free
Playwright step helpers and move the common selectors/waits out of `scripts/browser_gui_smoke.py`:

- Initial UI visible, onboarding dismissal, bundled-example load with `OK:` and positive
  event-count waits, calculation click and `PSD: <number>` wait, Results/Export navigation,
  JSON download capture, and console/page-error collection.
- Keep `scripts/browser_gui_smoke.py` behavior and CLI unchanged for source checkouts, but
  have it call the shared helpers so the two paths cannot drift.
- Keep helper modules split if needed to stay under the 800-line limit and C901 ≤ 10.

Create `scripts/portable_gui_e2e.py`:

```
uv run --no-sync python scripts/portable_gui_e2e.py \
  --exe <path-to-frozen-executable> --edition light|full --out <report-directory>
```

- Require Playwright (dev extra) and a real executable path; print a value-free missing-
  Playwright hint if unavailable.
- Launch the frozen app with `--gui-e2e-server <port>` and the generated token env var, wait
  for the owned process to listen on loopback, and fail if the child exits early.
- Open `http://127.0.0.1:<port>/?token=...` in headless Playwright Chromium with a fresh
  browser context. Never print the URL or token; redact any `token=` value before any error
  classification.
- Reuse the shared steps:
  1. Render the initial header/upload tab; dismiss onboarding when present.
  2. Select the bundled Siemens AXIOM-Artis example and wait for `OK:` plus a positive event
     count.
  3. Open Calculate and run the calculation; wait for a positive numeric PSD. Handle only
     explicit, known informational prompts through their visible buttons; do not inject
     private Python state or monkeypatch the frozen process.
  4. Open Results and verify the calculated PSD is visible.
  5. Open Export, download JSON through Playwright's download event, parse it in a temp file,
     and assert its `psd` matches the displayed value within a small rounding tolerance, its
     `dose_map` is non-empty, and `intended_use` is present. Delete the temporary download
     after checking it; never upload it.
  6. Record page errors and browser console errors with value-free labels only. Route/record
     non-loopback requests as failures to prove the flow stays local.
- Stop the browser and frozen process in `finally`; assert clean shutdown and no leftover
  owned child processes.
- Write `portable_gui_e2e_report.json` under `--out`: booleans per check, edition, platform,
  event count, PSD rounded/counts only if useful (never raw paths, URLs, tokens, downloaded
  report contents, or response bodies), error type/location on failure, and timings. Exit 0
  only when every check passes.

### 3. Workflow triggers and placement

Keep Playwright out of PR CI and normal main push runs. Add the built-app E2E in two places
that already own the frozen artifact lifecycle:

**Fresh builds — `portable-spike.yml`**

- Add a weekly `schedule` trigger (for example Wednesday 07:23 UTC; choose a slot clear of
  the existing Monday/Wednesday/Thursday jobs) and `push.tags: ['v*']` to `portable-spike.yml`.
- Keep the existing build/self-check/gui-check/png-check jobs as they are.
- Add conditional E2E jobs (Linux x64, Windows x64, macOS arm64; Light and Full) that:
  - run only for `schedule`, `push` of a `v*` tag, or an explicit `workflow_dispatch` input
    (never for ordinary main branch pushes or pull requests);
  - depend on their platform/edition build job, download that job's uploaded zip artifact,
    unzip into a fresh directory, and run `scripts/portable_gui_e2e.py` against the unzipped
    executable;
  - install Playwright's own Chromium in the runner's tool environment (not in the frozen
    app); use the locked dev extra and cache the Playwright browser directory where practical;
  - upload only the value-free E2E report artifact (short retention); never upload child
    logs, downloaded JSON, or tokens;
  - use minimal `contents: read` permissions and no secrets.
- Keep `fail-fast: false` so one OS/edition failure does not hide other results. A macOS
  runner-capacity cancellation is reported as infrastructure, not silently skipped; retry via
  manual dispatch/re-run when capacity recovers.

**Release artifacts — existing release workflows**

- `portable-windows-linux-release.yml`: after the frozen app is unpacked from the zip and
  existing self-check/gui checks pass, run the same Playwright driver against the unpacked
  Windows/Linux app in the attach jobs, **before** attaching assets. On `release: published`,
  add OS-native verification jobs (Windows/Linux) that download the published Light zip,
  unzip it, and run the E2E; preserve the existing sidecar verification.
- `portable-macos-release.yml`: run the driver against the expanded/stapled macOS app after
  notarization verification and before attaching to the release; apply the same step to the
  optional Intel Full job when dispatched.
- Ensure an E2E failure blocks attach/upload; do not add `continue-on-error` or hide failures
  behind a success-only summary. Preserve release workflow preflights, secret isolation, and
  no-inline-expressions-in-`run` rules.

**Why not trigger on raw `push.tags` alone?** A tag can exist before draft assets are built or
attached. Tag pushes exercise fresh builds from the tag commit; the attach workflow exercises
the exact final artifact (including signed/stapled macOS zips); published-release jobs test
what users actually download.

### 4. Tests and documentation

- Unit tests for new pure helpers in `tests/unittests/test_portable_gui_e2e.py`: token
  generation/validation, URL value redaction, report schema/value-free guarantees, download
  payload predicates, and failure classification. Do not require a browser in pytest.
- Update `tests/unittests/test_portable_entry.py` for `--gui-e2e-server` parsing, missing/
  invalid token/port refusals, env cleanup, no fall-through to GUI, and normal mode ignoring
  the E2E env var.
- Update `tests/gui/test_gui_server.py` for the explicit-token server seam and rejection of
  invalid tokens; keep the normal token path green.
- Update/add workflow guard tests (for example
  `tests/unittests/test_portable_gui_e2e_workflow.py` and existing portable workflow tests):
  triggers include schedule/tag/release/manual, no `pull_request` trigger, restricted
  permissions, E2E jobs depend on build/attach plans, reports are value-free, and token env
  vars are not referenced in logs or uploaded artifacts.
- Update `dev-docs/AGENT_PLAYBOOK.md` (Playwright policy exception for scheduled/release
  frozen GUI E2E only) and `dev-docs/HARNESS_ENGINEERING.md` (commands/triggers/local run).
- Update `dev-docs/PLANS` parent links and `dev-docs/TO_DO.md`/`dev-docs/index.md` when
  implementation lands; record in `dev-docs/MAINTENANCE_LOG.md` (test/harness work, not a
  user-facing feature unless the frozen UI behavior changes). Note the new verification in
  `dev-docs/RELEASES_AND_DISTRIBUTION.md` release checklist.
- Run `python scripts/check_doc_freshness.py`, `python scripts/check_file_sizes.py`,
  complexity/ruff/basedpyright, privacy admission, and relevant unit/GUI tests.

## Delivery steps

Each step is a reviewable PR or a smaller PR that finishes all its boxes; do not leave the
previous step's checks red.

### Step 0 — Register the plan

- [x] Add this file to `dev-docs/plans/`.
- [x] Add an execution-plan entry in `dev-docs/index.md` and an Active Work entry in
  `dev-docs/TO_DO.md` linking here.
- [ ] Link the follow-up from `PORTABLE_APP_PLAN.md` when implementation starts.

### Step 1 — Frozen E2E server mode

- [ ] Add `--gui-e2e-server <port>` and token env handling in `packaging/portable/entry.py`.
- [ ] Add explicit-token support to the headless server seam without changing normal launch
  defaults; keep token values out of logs/reprs/reports.
- [ ] Add graceful stop/fallback cleanup and negative-path exit codes.
- [ ] Add entry/server unit tests and prove `--gui-e2e-server` starts on a local frozen build
  when available.

### Step 2 — Shared GUI steps and driver

- [ ] Extract shared Playwright step helpers; keep `scripts/browser_gui_smoke.py` working.
- [ ] Add `scripts/portable_gui_e2e.py` with the load → calculate → results → JSON export flow,
  local-request guard, console/page-error capture, cleanup, and value-free report.
- [ ] Add pure helper tests and run the driver against a built artifact locally.

### Step 3 — CI schedules and release gates

- [ ] Add weekly schedule/tag triggers and conditional E2E jobs to `portable-spike.yml`
  (Light + Full on Linux x64, Windows x64, macOS arm64).
- [ ] Add E2E before attach and published-asset verification to the portable Windows/Linux
  and macOS release workflows.
- [ ] Add workflow guard tests; verify no E2E runs on ordinary PR/main push events and no
  token/path/URL reaches logs or uploaded artifacts.
- [ ] Document the policy exception and local usage in `AGENT_PLAYBOOK.md` and
  `HARNESS_ENGINEERING.md`.

### Step 4 — Evidence and closeout

- [ ] Record one green scheduled run, one green tag/dispatch run, and release-artifact
  evidence in `MAINTENANCE_LOG.md` and `RELEASES_AND_DISTRIBUTION.md`.
- [ ] Update/remove the `TO_DO.md` entry and archive this plan with the `index.md` update.
- [ ] Keep manual smokes listed; this plan does not replace native window/dialog smokes.

## Acceptance criteria

1. A frozen Light and Full app can be launched by an external Playwright driver and complete
   the real UI journey (example load, positive PSD calculation, Results visibility, JSON
   export verified) on Linux, Windows, and macOS runners.
2. The check fails on missing/bad token, early child exit, missing UI state, zero/non-numeric
   PSD, export mismatch, page/console errors, or unexpected external requests.
3. No token, launch URL, absolute path, or downloaded clinical/result payload appears in
   stdout/stderr, reports, or uploaded CI artifacts. Normal GUI auth remains unchanged.
4. Weekly schedule, `v*` tag pushes, release attach jobs, published release verification, and
   manual dispatch all run the intended matrix; ordinary PR/main push CI remains
   Playwright-free.
5. Existing self-check, gui-check, png-check, launch smokes, packaging tests, and privacy
   gates remain green; docs and workflow guard tests pass.

## Risks and notes

- **Playwright install cost** adds runner time; cache the browser under the runner cache and
  keep this out of PR CI. Use Playwright's Chromium for the driver; Full's bundled Chromium
  remains independently proven by `--png-check`.
- **Credential handling** is the main privacy risk. Treat the token as a runtime secret:
  generated in memory, passed only in the child env, consumed/stripped immediately, never
  printed/written/reported; assert its absence in tests and captured logs.
- **macOS runner capacity** has cancelled queued jobs before. Keep macOS jobs visible rather
  than silently passing; retries are manual dispatch/re-run. Do not count a cancelled job as
  green evidence.
- **UI selector drift**: sharing the step helpers between the manual browser smoke and the
  frozen driver prevents one path from silently diverging; keep selectors text-based and
  value-free where possible.
- **Do not claim native window automation**: pywebview window controls, native save/open
  dialogs, and OS file associations remain manual checklist items.
