# TO DO

Short active backlog for GUISkinDose. Keep this file focused on actionable work and open questions; use
`CHANGELOG.md`, archived plans, and `dev-docs/index.md` for historical traceability. Release/distribution
map (PyPI, GitHub notes vs changelog, portable app plan):
[RELEASES_AND_DISTRIBUTION.md](RELEASES_AND_DISTRIBUTION.md).

House rule: keep each item to a few lines — what, why, acceptance. Design detail, evidence, and
history belong in the linked plan, assessment, or maintenance log, not here. Keep this file near
250 lines (checked by `scripts/check_agent_guidance.py`).

For harness rules, validation commands, and plan conventions, see
[HARNESS_ENGINEERING.md](HARNESS_ENGINEERING.md). For backlog lifecycle rules, see
[AGENT_PLAYBOOK.md](AGENT_PLAYBOOK.md): completed items must be removed from this file after their user-facing or
maintenance impact is logged — in the same PR once the work lands (not post-merge) — and completed plans must
be archived.

---

## Next Up

- [ ] **Manual Smokes** — native-window and Windows file-dialog passes remain for the user; see
   "Manual Smokes" in Active Work.
- [ ] **Reusable custom equipment profiles (in progress)** — coordinate inputs, API/CLI/settings wiring,
   GUI sessions, run-state v2, and review surfaces implemented:
   [CUSTOM_EQUIPMENT_PROFILES_SPEC.md](plans/CUSTOM_EQUIPMENT_PROFILES_SPEC.md) /
   [CUSTOM_EQUIPMENT_PROFILES_EXECUTION.md](plans/CUSTOM_EQUIPMENT_PROFILES_EXECUTION.md);
   next: close remaining Phase 2 acceptance and per-slice contracts; later activation/transmission/authoring work remains open.
- [ ] **Geometry-driven support transmission** — See the correction-data roadmap in
  Active Work / [GEOMETRY_DRIVEN_SUPPORT_TRANSMISSION_PLAN.md](plans/GEOMETRY_DRIVEN_SUPPORT_TRANSMISSION_PLAN.md).
- [ ] **Portable phantom packs (in progress)** — user library, manifest, and safe zip install:
  [PORTABLE_PHANTOM_PACKS_PLAN.md](plans/PORTABLE_PHANTOM_PACKS_PLAN.md) (acceptance / manual Light smoke remain; Phase 3 download: [PORTABLE_PHASE3_PACK_DOWNLOAD_PLAN.md](plans/PORTABLE_PHASE3_PACK_DOWNLOAD_PLAN.md)).
- [ ] **Portable desktop app** — Light and Full double-click builds. Phase 1 partial (editions, pywebview floor, Light PNG gate, WebView2 registry pre-check, preview proof, packaging note, Windows edition matrix, PNG timing, Unix pipe-wrapper code, macOS Helpers plus Linux `chromium/` layout, `portable-spike.yml` macOS/Linux jobs, frozen Full `--png-check` on run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) (2026-11-07), notarized macOS release zips on run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211) (2026-11-09), and unsigned Light Windows/Linux release uploads via `portable-windows-linux-release.yml`):
  [PORTABLE_APP_PLAN.md](plans/PORTABLE_APP_PLAN.md). Store/winget/hospital IT: plan § Future distribution channels. Wrapper and CI build proof: [archive/PORTABLE_BROWSER_WRAPPER_PLAN.md](plans/archive/PORTABLE_BROWSER_WRAPPER_PLAN.md), [archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md](plans/archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md). Detail in Active Work.

## Active Work

- [ ] **Frozen portable GUI E2E (in progress)** — interactive Playwright flow against built Light/Full apps, weekly and on release/tag validation:
  [PORTABLE_GUI_E2E_PLAN.md](plans/PORTABLE_GUI_E2E_PLAN.md); implementation landed, Windows/Linux CI E2E and local macOS Full pass recorded; CI macOS arm64 + scheduled/tag/release evidence pending GitHub runner capacity.
- [ ] **Microsoft Store MSIX (in progress)** — individual Store account/name reserved, identity values
  in GitHub Actions variables, listing complete except Packages/Submission options, Store artwork and
  Phase 1 MSIX packaging scaffold added with CI-installed validation passing; remaining clear
  WACK/clean-VM/flight validation in
  [WINDOWS_STORE_MSIX_PLAN.md](plans/WINDOWS_STORE_MSIX_PLAN.md). Store does not replace GitHub zips
  or Phase 5 Authenticode for direct-download Windows zips (Light and Full). macOS Developer ID
  signing/notarization is already shipped.
- [ ] **Donations and tips (in progress)** — GitHub Sponsors approved and Phase 1 repository funding
  links added (inherited funding configuration, README/SUPPORT, PRIVACY disclosure). Sponsorships
  setting and Sponsor button confirmed by maintainer. Remaining: optional in-app support link,
  Store tip/donation options, and the native/frozen license audit; see [DONATIONS_AND_TIPS_PLAN.md](plans/DONATIONS_AND_TIPS_PLAN.md).
- [ ] **Correction-data modernization roadmap** — umbrella and current-state reference:
  [CORRECTION_DATA_AND_SUPPORT_TRANSMISSION_PLAN.md](plans/CORRECTION_DATA_AND_SUPPORT_TRANSMISSION_PLAN.md).
  Plan 1 (correction safety and tube identity) is archived; the packaging/runtime
  fix shipped (Phases A–D, 2026-09-19;
  [packaging/provenance master plan](plans/CORRECTION_DATA_PACKAGING_AND_PROVENANCE_PLAN.md)).
  Remaining delivery:
  1. **Separate future feature (see Next Up):** [reusable custom equipment/model profiles](plans/CUSTOM_EQUIPMENT_PROFILES_SPEC.md)
     ([execution plan](plans/CUSTOM_EQUIPMENT_PROFILES_EXECUTION.md)).
  2. **Separate research/physics work:** [closed-volume table/pad intersection and evidence-gated path-length transmission](plans/GEOMETRY_DRIVEN_SUPPORT_TRANSMISSION_PLAN.md).
- [ ] **Manual Smokes** — user-only passes that remain. The agent-run browser smokes for all of these
  features completed 2026-10-07; evidence is in [MAINTENANCE_LOG.md](MAINTENANCE_LOG.md) and the smoke
  sections of [MULTI_EXAM_GEOMETRY_OFFSETS_PLAN.md](plans/archive/MULTI_EXAM_GEOMETRY_OFFSETS_PLAN.md),
  [multiple-exams.md](plans/archive/multiple-exams.md),
  [KERMA_METER_CF_WORKFLOW_PLAN.md](plans/archive/KERMA_METER_CF_WORKFLOW_PLAN.md),
  [SETTINGS_PHANTOM_PREVIEW_PLAN.md](plans/archive/SETTINGS_PHANTOM_PREVIEW_PLAN.md), and
  [RICH_EXPORT_PLAN.md](plans/RICH_EXPORT_PLAN.md):
  - *Rich export* — native (pywebview) window pass; Windows native file dialogs (Export tab,
    "Download example calibration file").
  - *Corrections tab / kerma-meter CF* — native pass of the Corrections tab, the factor dialog, and
    the transmission info icon.
  - *Native window* — restore-from-maximize and multi-display OS smokes
    ([MAC_NATIVE_WINDOW_MAXIMIZE_PLAN.md](plans/archive/MAC_NATIVE_WINDOW_MAXIMIZE_PLAN.md),
    [NATIVE_WINDOW_GEOMETRY_PLAN.md](plans/archive/NATIVE_WINDOW_GEOMETRY_PLAN.md)).
  - *NiceGUI 4 native pass* — browser mode passed on Chromium and WebKit (2026-11-22, PR #240); see Step 7
    of [NICEGUI_4_MIGRATION_PLAN.md](plans/archive/NICEGUI_4_MIGRATION_PLAN.md). The macOS native window launched
    cleanly and rendered (macOS 27.2, user-observed, 2026-11-22). Remaining: on Windows with WebView2 121+,
    run `python -m guiskindose --mode gui --native`, load the example RDSR, run a calculation, and confirm the
    3D views draw; also confirm a WebView2 below 121 is refused with the install message.
- [ ] **Portable desktop app (PyInstaller)** — Phase 1 partial (the Light/Full editions, the pywebview floor, the Light PNG gate, the WebView2 registry pre-check, the preview proof, the packaging note, the Windows edition matrix, the PNG timing, the Unix pipe-wrapper code, the macOS/Linux CI workflow jobs, frozen Full `--png-check` on macOS and Linux (run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464), 2026-11-07), and Developer ID signed, notarized macOS Light/Full arm64 and Full x64 zips from `portable-macos-release.yml` (run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211), 2026-11-09) are in; the Linux air-gapped library proof, the manual offline PNG check, and the clean-VM checks remain):
  [PORTABLE_APP_PLAN.md](plans/PORTABLE_APP_PLAN.md). Store/winget/hospital IT: plan § Future distribution channels. Archived execution plans:
  [archive/PORTABLE_BROWSER_WRAPPER_PLAN.md](plans/archive/PORTABLE_BROWSER_WRAPPER_PLAN.md),
  [archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md](plans/archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md). Light is a small phantom set with no PNG export
  and no bundled browser. Full is the clinical library plus Chromium for offline Kaleido PNG
  (not Chrome for Testing). Phase 0 is a Windows freeze spike. Light checks for
  WebView2 before the window starts and does not ship that 250 MB runtime. Public Full
  Windows waits for Phase 4. Linux v1 opens in the browser. Phase 5 signs. AppLocker bypass is out of scope.

## Product Backlog

### Input Data And Calculation

- [ ] **Site-measured patient-support transmission (`k_tab`) values** — make it easy to add measured values
  for specific equipment. The measured table is `table_data/correction_table_and_pad_attenuation.csv` with
  columns `device_model`, `acquisition_plane` (`Single Plane` / `Plane A` / `Plane B`), `kvp_kv`,
  `filtration_added_mmcu`, `filtration_added_mmal`, `k_patient_support` (in `(0, 1]`), `comment`. For now, copy
  that table into a SQLite file and point `corrections_db_path` at it (validated read-only). **Goal:** document
  this how-to, then let users supply the rows as a profile file (see
  [CUSTOM_EQUIPMENT_PROFILES_SPEC.md](plans/CUSTOM_EQUIPMENT_PROFILES_SPEC.md)). **Acceptance:** how-to in the
  help pages; unit tests for a user-supplied row set.
- [ ] **Explore additional phantoms** — keep expanding anthropomorphic coverage beyond the shipped MPFB v1
  catalog (Phases 0–4 complete; see
  [archive/AUTOMATED_PHANTOM_LIBRARY_PLAN.md](plans/archive/AUTOMATED_PHANTOM_LIBRARY_PLAN.md)). Survey and
  integration notes: [ADDITIONAL_PHANTOMS.md](ADDITIONAL_PHANTOMS.md). Fun/demo backlog:
  [FUN_DEMO_PHANTOMS_PLAN.md](plans/FUN_DEMO_PHANTOMS_PLAN.md). Demo v1 + QA/demo gate / thick bariatric are
  archived under `plans/archive/`.
- [ ] **Consider user-imported custom meshes** — GUI/CLI pipeline for user-supplied STL phantoms: orient/scale into the PSD frame, watertight/face-up validate, local non-committed cache, Settings selector + preview (prior art: `scripts/phantom_gen/ingest_fun_mesh.py`, `validate_phantom.py`). License/redistribution stays with the user (see [references/fun_phantom_provenance.md](references/fun_phantom_provenance.md)).
- [ ] **Simplified DICOM-only estimate** — investigate a fast pre-scan/fallback estimate from DICOM fields without
  the full phantom-mesh pipeline.
- [ ] **Run examples in JupyterLab and compare** — confirm notebook examples remain useful and current.
- [ ] **Anode-angle awareness in HVL lookup** — add device-model anode-angle mapping, angle-aware lookup, and
  nearest-angle warnings; see [hvl-interpolation-and-below-floor-kvp.md](plans/archive/hvl-interpolation-and-below-floor-kvp.md).
- [ ] **Rotational-acquisition handling** — initial envelope implementation complete
  (classifier, normalizer contract, dose loop, prompt, exports, badge); source of truth:
  [coverage-envelope plan](plans/ROTATIONAL_COVERAGE_ENVELOPE_PLAN.md), with the historical/current-code
  [assessment](assessments/ROTATIONAL_ACQUISITION_ASSESSMENT.md). Remaining: per-event override UI,
  scenarios/nominal-arc selection UI, XA-header direction ingestion, film/array validation.
  Additional vendor fixtures improve profiles but do not block.
- [ ] **XA-header direction/trajectory ingestion (future input source)** — classic RDSR carries no rotation direction (69-concept survey), but XA image headers do: `Positioner Motion (0018,1500)`, signed angle increments `(0018,1520/1521)`, and the 3D-XA acquisition sequence (scan arc/start/increments + per-projection angles). **Goal:** parse direction/trajectory from same-case XA headers to resolve arc direction. **Constraint:** needs image-object ingestion (pipeline is RDSR + tabular only) + RDSR↔XA case matching; same privacy fixture rules. See assessment §4.
- [ ] **Independent per-plane geometry** — A/B detection and combined maps already ship. Remaining: split
  tabular rows still share one `(RF)` pose; use per-plane angles/SID/kVp when the export has them.
- [ ] **Tabular input Phase 5+** — implement Qaelum, DoseMonitor, and DoseWatch adapters when real export fixtures
  are available; see [TABULAR_RDSR_INPUT_PLAN.md](plans/TABULAR_RDSR_INPUT_PLAN.md).
- [ ] **Column-pattern customization** — support site-specific column-name overrides after Python-only adapter
  behavior is stable.
- [ ] **GE coordinate fixture confirmation** — obtain one matched GE DICOM RDSR + tabular export from the same case to pin regression values (travel-direction conventions already confirmed). See [references/ge_coordinate_validation.md](references/ge_coordinate_validation.md) and [COORDINATE_CONVENTIONS_CLEANUP_PLAN.md](plans/archive/COORDINATE_CONVENTIONS_CLEANUP_PLAN.md) Task 7.
- [ ] **Vendor coordinate validation** — confirm per-vendor export frames (beam position-field usage, gaps) and Philips double-correction risk against source RDSRs before expanding adapters. Code-level validation once fixtures exist (distinct from the GE acquisition above). See [VENDOR_COORDINATE_SYSTEMS.md](VENDOR_COORDINATE_SYSTEMS.md).
- [ ] **Patient orientation support (prone / decubitus + auto-detect)** — HFS/FFS already exist in settings, GUI, and
  geometry. Remaining: prone/decubitus positions and optional DICOM `PatientPosition` auto-detection. See
  [assessment](assessments/PATIENT_ORIENTATION_ASSESSMENT.md).
- [ ] **Add more normalizations and offsets for different models** — extend vendor/model-specific coordinate normalization and table-origin offsets to cover additional scanner models beyond current coverage.
- [ ] **Blank study IDs normalize to the literal `"nan"`** — `input_adapters/normalized.py::_locate_study_id_values`
  stringifies before dropping blanks, so an all-blank column records `study_id="nan"` and a mixed column can split a
  spurious exam. Mask blanks before stringifying; keep multi-study grouping safe when rows lack an id.

### GUI / UX

- [ ] **NiceGUI hidden-plot ResizeObserver pageerror** — `ui.plotly` elements in hidden tabs
  can throw `Resize must be passed a displayed plot div element.` when NiceGUI 4's
  ResizeObserver fires on a hidden/zero-size plot; the frozen GUI E2E counts this known
  runtime error separately and fails on any other pageerror. Fix or safely suppress in the
  tab/plot lifecycle, then remove the E2E allowlist.
- [ ] **Bug-hunt near-misses from PR #256** — reproduce and triage two non-critical findings: the subset dose-map
  plot can use the wrong frame, and a hard kill during phantom-pack install can leave a partial upgrade. Fix or
  close each with a note; they were named in the PR but not filed.
- [ ] **Native GUI optional file logging** — `run_gui()` / `__main__` never pass `log_file`, so there is one console sink only (stderr), including `--native`. **Goal:** pass a temp-path `log_file` in native/pywebview mode. Privacy model: value-free logging boundaries stay as-is; file defaults to INFO (DEBUG only with an explicit `dprint` category); rotation ~1 MiB × 4, session purge, POSIX `0o600` (`guiskindose.debug`). **Acceptance:** manual native smoke shows the file; `docs/source/user/running_the_gui.md` + `PRIVACY_AND_SENSITIVE_ASSETS.md` updated; unit test for handler registration; privacy review of the enabled path. **Optional follow-on:** settings/CLI toggle to disable file logging on shared machines. **Progress (2026-10-30):** the portable frozen entry (`packaging/portable/entry.py`) already attaches this sink at `debug.default_native_log_path()`, a per-user `0o700` temp folder, and honors a `GUISKINDOSE_NO_FILE_LOG` opt-out. It is documented under *Logging and privacy* in `docs/source/user/running_the_gui.md`. Source-checkout `--native` runs and the privacy review remain.
- [ ] **GUI clutter cleanup** — simplify the interface and hide lower-priority or advanced info behind warning/info buttons, collapsible cards, or similar patterns; consider other UX ideas for reducing cognitive load.
- [ ] **Export audit trail for `table_origin_override`** — record per-exam table-origin overrides in normalized
  export metadata.
- [ ] **Expanded RDSR browser** — expose more irradiation-event detail after load.
- [ ] **In-app settings/workflow help** — link to `VENDOR_COORDINATE_SYSTEMS.md` and related technical docs.
- [ ] **Visual refinement** — reduce left-nav spacing, soften the brutalist look, tune fonts/light mode/backgrounds
  per [DESIGN.md](../DESIGN.md) and [gui-aesthetic-redesign.md](plans/gui-aesthetic-redesign.md).
- [ ] **Central Help entry point** — per-tab `HelpButton`s and the help harness already ship. Remaining: add a
  left-nav Help item and/or dedicated Help tab that indexes in-app help (`gui/help/`) and links to the online docs.
- [ ] **Offset UX polish** — Geometry patient/table-origin sliders and Settings → Per-exam corrections already
  support interactive overrides (single- and multi-exam). Remaining: clearer per-exam offset summary, inline
  Geometry hints, and less nesting for advanced coordinate fixes. Optional arrow graphic is deferred separately.
- [ ] **3D mesh export** — export the patient phantom mesh with vertex colors (e.g., PLY format) for use in external 3D tools.
- [ ] **DICOM export** — export a DICOM Secondary Capture of the dose map or a DICOM SR to push results back to PACS.

### Harness / Repo Hygiene

- [ ] **SonarCloud issues API filter** — `scripts/check_sonarcloud_gate.py` still uses `types=BUG` for the
  new-code sample; migrate to `impactSoftwareQualities` when SonarCloud documents stable query parameters
  (see SonarCloud API deprecation notices).
- [ ] **Dedupe Sonar `.env` token parsing** — share dotenv token resolution between `dump_sonar_issues.py` and
  `check_sonarcloud_gate.py` if duplication shows up as a Sonar smell or drifts in behavior.
- [ ] **Worktree hook environment tracking** — `commit-msg` hook path resolution is worktree-aware (`resolve_commit_message_path` checks `--git-common-dir`/`--git-dir`). Pre-push hooks (basedpyright, gui-test-placement) still resolve `guiskindose` from whichever editable install is on `PATH` — document or detect venv resolution when running pre-push hooks from linked worktrees.
- [ ] **Retire the pre-rename compatibility shims** — three independent pieces with different
  triggers (semgrep rules-file rename and rule-ID rename: any time, atomic diff required, no
  migration dependency; legacy config-read/env shims: after the user-migration window).
  Full sequencing, file lists, and the migration-window criterion are documented in
  `plans/archive/GUISKINDOSE_RENAME_PLAN.md` § "Post-PR-1 retirement".
- [ ] **Stale-brand CHANGELOG Unreleased pattern audit** — `CHANGELOG_CURRENT_PATTERNS` in
  `scripts/check_stale_brand.py` allow rename-prose in Unreleased. If more patterns are added,
  re-check that they still cannot hide an unquoted import of the pre-rename package.
- [ ] **Deferred documentation experience ideas** — after the documentation/help harness lands, evaluate the ideas
  intentionally left out of the implementation plan: screenshot-driven help regression tests, in-app "report
  inaccurate help" feedback, per-run processing-log narratives in exports, generated normalization-flow diagrams,
  and release documentation audit checklist generation (fold into
  [RELEASES_AND_DISTRIBUTION.md](RELEASES_AND_DISTRIBUTION.md) if pursued). Original brainstorm:
  [DOCUMENTATION_AND_HELP_INFRASTRUCTURE_BRAINSTORM.md](plans/archive/DOCUMENTATION_AND_HELP_INFRASTRUCTURE_BRAINSTORM.md).
- [ ] **Re-check ignored dependency advisories** — quarterly or pre-release (see [RELEASES_AND_DISTRIBUTION.md](RELEASES_AND_DISTRIBUTION.md)): run
  `python scripts/audit_dependencies.py` (and `--tool-project tools/semgrep` / `--tool-project tools/phi-scan` / `--tool-project tools/privacy-scan`), review `[tool.uv.audit]` in
  `pyproject.toml`, `tools/semgrep/pyproject.toml`, `tools/phi-scan/pyproject.toml`, and `tools/privacy-scan/pyproject.toml`. **Current state (2026-12-22): the root `ignore` list holds `GHSA-c3cf-rq9c-2hg9` and `GHSA-v94f-35v7-v735` (docutils 0.22.4, blocked by Sphinx 9.0.4/9.1.x `docutils<0.23` on Python 3.11/3.12; docs-only trusted-content usage — remove when the docs stack supports docutils>=0.23 on all supported Pythons); root `ignore-until-fixed` holds `GHSA-rr9w-vmjp-9cg9` (pillow 13.0.0, no fix; ImageMath unreachable in our usage, clears itself when Pillow ships a fix); `tools/privacy-scan` and `tools/phi-scan` `ignore-until-fixed` hold the same pillow ID; the Semgrep
  tool list holds 7 scanner-only IDs (2026-11-25); the phi-scan tool list otherwise has only the pillow ignore-until-fixed entry (2026-12-22).** GitHub Dependabot advisories remain independent of these lists and stay visible. The weekly `ci-latest` `docutils-bump-probe` runs `scripts/check_docutils_bump.py` in a temp copy and its metadata-only `docutils-bump-issue` job opens/updates or auto-closes a `dependencies` issue when docutils >= 0.23.1 becomes resolvable. All five entries the root list ever held (click, mcp x3, pyjwt) existed because semgrep pinned those
  transitive deps below their fixes; isolating semgrep as a standalone tool project resolved every one, and the semgrep 1.179.0
  bump moved the tool lock to patched pyjwt 2.15.1. `nltk` resolved when `safety` was removed (2026-09-03). Before adding a new
  suppression, check whether a CLI-only dependency is the actual cause. CI's `uv audit` is the gate that matters.
- [ ] **Archive the older MAINTENANCE_LOG entries** — `dev-docs/MAINTENANCE_LOG.md` passed 800
  lines. It is deliberately exempt from the file-size cap (`APPEND_ONLY_HISTORY` in
  `scripts/check_file_sizes.py`), so this is gardening rather than a blocker, and entries must
  never be condensed just to shrink the file. **Acceptance:** move entries for shipped releases
  into a dated archive file beside this one (mirroring the plans-archive convention), leave a
  pointer at the top, and update the docs index in the same PR.
- [ ] **Bump the pinned scanner versions** — `semgrep` and `phi-scan` are isolated `uv run --locked` tool projects
  outside the root `uv.lock`, so **Dependabot cannot see or bump the scanners themselves**. Each pin lives in
  `dev-docs/privacy_tool_inventory.json` and is repeated as a literal in `tools/<scanner>/pyproject.toml` (tests and
  the resolvers keep the two in agreement). Semgrep drift is at least detected: weekly `ci-latest` runs the OWASP
  scan unpinned and opens a tracking issue. phi-scan has no such probe. **Acceptance:** review both pins at each
  release (`uv lock --project tools/semgrep` / `tools/phi-scan` after editing the inventory and manifest); consider
  an unpinned probe mirroring semgrep's for phi-scan.
- [ ] **Scheduled inter-release grype scan** — add a weekly `grype-scheduled.yml` workflow that builds and scans without publishing, to catch CVEs disclosed between releases. Dependabot already covers Python dep bumps; this would catch supply-chain issues in the built artifact specifically. Fits the release/artifact map in [RELEASES_AND_DISTRIBUTION.md](RELEASES_AND_DISTRIBUTION.md); release-time grype already runs in `release.yml`.
- [ ] **Optional supply-chain hardening** — enable GitHub code scanning/security alerts, release SBOM upload, or
  Trufflehog only if needed beyond gitleaks. Coordinate with [RELEASES_AND_DISTRIBUTION.md](RELEASES_AND_DISTRIBUTION.md) / `PUBLISHING.md` so SBOM or extra scanners attach to the real publish path.
- [ ] **Doc-freshness follow-ups** — add intentional stale-word excludes, extend inventory contradiction rules, and
  consider release-only strict stale-pattern checks (candidate release gate; see
  [RELEASES_AND_DISTRIBUTION.md](RELEASES_AND_DISTRIBUTION.md)).
- [ ] **Optional doc-pruning release gate** — run `python scripts/check_doc_pruning.py --strict` before releases
  once the team is comfortable with the advisory workflow (add to the hub checklist when enabled).
- [ ] **Architecture follow-ups** — evaluate `import-linter` if layer contracts grow; revisit documented
  `phantom_class` -> `plotting` coupling.
- [ ] **Confirm docs-build notebook** — plot/HTML raise is fixed
  ([archived plan](plans/archive/NOTEBOOK_PLOT_HTML_FIX_PLAN.md)); tqdm fallback shipped. Remaining:
  confirm Sphinx/RTD is green, then remove this item.
- [ ] **Philips u104 default-offset check** — confirm whether `philips_allura_clarity_u104.dcm` default offsets are correct or need tuned offsets; the CLI smoke pins the current known all-miss behavior (PSD 0.0, all 25 events miss the patient). Acceptance: documented decision or fixed offsets/test update.
- [ ] **Optional clean-install `[gui]` smoke** — Chunk 1 skipped the Ubuntu-only clean-venv `guiskindose[gui]` install/import smoke to keep CI time down; add it if build runtime allows. Acceptance: Ubuntu leg installs the wheel with `[gui]` and imports the GUI app.
- [ ] **Coordinate diagrams** — expand and validate `VENDOR_COORDINATE_SYSTEMS.md` diagrams against vendor data.
- [ ] **Plan template** — add shared headers for objective, acceptance criteria, progress log, and decision log.
- [ ] **Expand `dev-docs/references/` stubs** before the next major dependency review.

## Deferred Until Needed

- [ ] **GUI network-exposure follow-on (parked)** — loopback refusal shipped. Remaining: per-client
  state + auth only on a demonstrated clinical-LAN/shared-workstation need. See
  [assessment](assessments/GUI_NETWORK_EXPOSURE_ASSESSMENT.md).
- [ ] **Privacy hardening follow-ons (parked)** — Phases 0-9 done ([PRIVACY_HARDENING_PLAN.md](plans/PRIVACY_HARDENING_PLAN.md)); Phase 10 needs an approved private environment. Follow-ons below are parked evaluations, not a restart. Revisit only when privacy work is next prioritized:
  - *Nested/unsupported containers* — recursive inspection vs blocking for nested archives and exotic types (7z/RAR); current gate scans first-level text + requires manual clearance.
  - *Local OCR bake-off* — benchmark Tesseract vs local-only ML OCR on synthetic burned-in fixtures (accuracy, runtime, report safety); no CI/uploads until written up. See [LOCAL_PII_MODELS.md](references/LOCAL_PII_MODELS.md).
  - *Local PII detector evaluation* — benchmark the Presidio runner vs Fastino GLiNER2 on the synthetic-fixture protocol; keep only if worth a scheduled advisory check.
  - *NVIDIA GLiNER-PII macOS trial* — verify local execution, licensing, throughput, and memory on the Mac; advisory only, never CI.
  - *DICOM pixel-PHI scanner keep/drop* — decide whether the `dicom-phi-scan` wrapper stays as a local advisory step on synthetic fixtures; never replaces human clearance or runs in public CI.
- [ ] **HTML/PNG export root-cause fix (awaiting fresh repro)** — Phase 1 (raise +
  actionable errors) shipped; Phase 0 never captured the original multi-exam
  exception, so Phase 2 has no evidence to work from. Demoted from Next Up
  2026-09-11: no further action until a new incident reproduces it. Re-trigger:
  on the next real failure, capture the exception via the Phase 0 instrumentation,
  then run Phase 2 + Phase 3 closeout. Plan:
  [HTML_EXPORT_BACKGROUND_TASK_FIX_PLAN.md](plans/HTML_EXPORT_BACKGROUND_TASK_FIX_PLAN.md). Assessment:
  [HTML_EXPORT_BACKGROUND_TASK_ERROR_20260719T123241.md](assessments/HTML_EXPORT_BACKGROUND_TASK_ERROR_20260719T123241.md).
- [ ] **Split `constants.py`** — defer until the file grows hard to navigate or a large new constant block is added.
- [ ] **Narrow broad `except Exception` sites** — avoid repo-wide sweeps; tighten only where a broad catch masks a
  bug or when already editing that boundary.
- [ ] **Full GUI observability stack** — defer until smoke/tab tests show a concrete observability gap.
- [ ] **Geometry offset arrow (interactive offsets Phase 3)** — optional visual arrow for offsets; deferred when
  Phases 0–2b shipped. See
  [archive/INTERACTIVE_TABLE_OFFSETS_PLAN.md](plans/archive/INTERACTIVE_TABLE_OFFSETS_PLAN.md).
- [ ] **Rich export — phantom dimensions** — report AP / L-R / S-I phantom extents in cm (max/thickest) in rich
  reports rather than scale factors only. See [RICH_EXPORT_PLAN.md](plans/RICH_EXPORT_PLAN.md).
- [ ] **Rich export — polish (Phase 7 leftovers)** — multi-exam image-cap GUI toggle (7.1); deeper tagged-PDF/DOCX
  accessibility + alt text, HTML already sets `alt` (7.2); extract user-visible strings to a localization module
  (7.3); align the Results tab correction table to include `k_med` as a small separate PR (7.4); Export-tab help
  page if a central Help index lands.
- [ ] **Rich export — minor code deferrals** — set explicit `openpyxl` `cell.number_format` on numeric XLSX cells
  (values are pre-formatted strings today); add browser `showSaveFilePicker()` progressive enhancement (must never
  replace the baseline `ui.download()` fallback).
- [ ] **Fixture-DICOM identifier scrub** — the upstream-inherited serials/lab codes
  in `device_info.csv` are substituted with synthetic tokens (Phase A), but the same
  identifiers persist in 4 hash-pinned approved fixture DICOMs and 2 asserting test
  files (retained under the KG 2026-07-16 asset-inventory approval). A full binary
  scrub would invalidate clearance, force re-clearance, and risk golden tests for
  identifiers public upstream since 2018. Revisit only under a future privacy review
  with maintainer re-clearance. See
  [CORRECTION_DATA_PHASE_A_MANIFEST_VALIDATION_PLAN.md](plans/archive/CORRECTION_DATA_PHASE_A_MANIFEST_VALIDATION_PLAN.md).

## Open Questions

- **Original flow inputs** — Do examples need JSON sidecars, different normalization settings, or other files to
  avoid unexpected body-region projections?
