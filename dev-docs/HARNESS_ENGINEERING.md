# Harness engineering alignment

_Date: 2026-06-04_

This document turns the repository into a more reliable harness for AI agents and human maintainers. It is based on the OpenAI harness-engineering pattern: keep project knowledge in the repo, make `AGENTS.md` a concise map, encode recurring checks as commands, and prefer mechanical validation over tribal knowledge.

## Repository contract for agents

Agents working in this repository should be able to answer three questions quickly:

1. **What is this system?**
   GUISkinDose estimates peak skin dose and 3D skin dose maps from fluoroscopic irradiation event data.
2. **Where is the authoritative context?**
   `AGENTS.md` is the short entry point. Detailed context lives in `dev-docs/`.
3. **How do I validate changes?**
   Use the checks listed below and add/extend tests when changing behavior.

## Source-of-truth map

| Topic | File |
|---|---|
| Agent quickstart, conventions, current development focus | `AGENTS.md` |
| Shared coding-agent playbook | `dev-docs/AGENT_PLAYBOOK.md` |
| Claude Code pointer file | `CLAUDE.md` |
| Gemini CLI pointer file | `GEMINI.md` |
| Qwen Code pointer file | `QWEN.md` |
| Harness principles, validation commands, known gaps | `dev-docs/HARNESS_ENGINEERING.md` |
| Harness improvement plan and phased roadmap | `dev-docs/plans/archive/HARNESS_ENGINEERING_IMPROVEMENT_PLAN.md` |
| Documentation catalog | `dev-docs/index.md` |
| Architecture, data flow, and layering rules | `dev-docs/CODEBASE_OVERVIEW.md` |
| PSD dose algorithm in execution order (machine-checked) | `dev-docs/PSD_CALCULATION_ALGORITHM.md` via `tests/unittests/test_psd_algorithm_doc.py` |
| Feature inventory and known missing features | `dev-docs/FEATURE_INVENTORY.md` |
| RDSR normalization, offsets, DataFrame contract | `dev-docs/INPUT_DATA_FLOW_AND_OFFSETS.md` |
| Tabular schema auto-detection + DAP-unit caveat (machine-checked) | `dev-docs/INPUT_SCHEMA_DETECTION.md` via `tests/unittests/test_input_schema_doc.py` |
| Vendor coordinate systems | `dev-docs/VENDOR_COORDINATE_SYSTEMS.md` |
| GUI current state + implementation plan | `dev-docs/plans/GUI_PLAN.md` (§0 current state) |
| GUI design tokens (auto-generated) | `dev-docs/UI_values.md` via `scripts/generate_ui_values.py` |
| GUI help registry | `dev-docs/help_registry.json` via `scripts/check_help_registry.py` |
| GUI UI copy catalog and glossary | `dev-docs/ui_copy.json`, `dev-docs/glossary.json` via `scripts/check_ui_copy.py` |
| Feature documentation traceability | `dev-docs/feature_doc_matrix.json` via `scripts/check_feature_doc_matrix.py` |
| GUI aesthetic design spec (root) | `DESIGN.md` |
| Third-party license inventory | `dev-docs/THIRD_PARTY_NOTICES.md` (generated; do not move to repo root) |
| External library reference links | `dev-docs/references/` |
| In-app positioning help | `docs/source/gui_help/positioning_offsets.md` |
| Tabular CSV/TSV/XLSX input plan | `dev-docs/plans/TABULAR_RDSR_INPUT_PLAN.md` |
| In-repo GUISkinDose / `guiskindose` rename (**complete**, PR #73) | `dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md` |
| GitHub/Sonar/live-URL follow-up (**complete**, 2026-09-04) | `dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md` |
| Privacy republication, fixture sanitization, PyPI publish | `dev-docs/plans/GUISKINDOSE_PRIVACY_REPUBLICATION_PLAN.md` |
| Fork vs upstream migration status | `dev-docs/GUISKINDOSE_MIGRATION_STATUS.md` |
| Short-term task list | `dev-docs/TO_DO.md` |
| Diagnostics and assessments (refactoring, code quality, etc.) | `dev-docs/assessments/` |
| Active plans folder | `dev-docs/plans/` |
| Archived completed plans | `dev-docs/plans/archive/` |
| Package install and build | `dev-docs/info/PACKAGE_INSTALL.md` |
| Project packaging and tool configuration | `pyproject.toml` |
| Release history and semver notes | `CHANGELOG.md` |
| CI | `.github/workflows/ci.yml` (`static-analysis` runs `scripts/check_action_pins.py`, which requires every third-party `uses:` pin to be a commit that exists; the weekly zizmor job only flags known-vulnerable actions) |
| Weekly dependency audit (scheduled, ungated) | `.github/workflows/dependency-audit.yml` (runs `scripts/audit_dependencies.py` on `uv.lock` even when HEAD is unchanged; a second job runs zizmor's `known-vulnerable-actions` audit, since Dependabot never alerts on SHA-pinned actions) |
| Latest-deps canary (scheduled) | `.github/workflows/ci-latest.yml` (unpinned install into `.venv`; soft-fails with issue notify so `main` stays green; `scripts/ci_latest_report.py` adds each failed probe's log excerpt and the versions that differ from `uv.lock` to the issue; a second probe installs the pyproject floors with `--resolution lowest-direct` on Python 3.11 and runs the suite; the weekly `docutils-bump-probe` + metadata-only `docutils-bump-issue` jobs run `scripts/check_docutils_bump.py` in a temp copy and open/update or auto-close a `dependencies` issue when the temporary docutils GHSAs can be removed) |
| Local git hooks | `.pre-commit-config.yaml` |
| Changelog enforcement (CI on PRs + pre-push) | `scripts/check_changelog.py` |
| Built-distribution proof (installed wheel parity) | `scripts/verify_distribution.py` (CI `build` on Ubuntu/Windows and the release build-verify job) |
| Clean wheel/sdist CLI smoke | `scripts/smoke_dist_cli.py` |
| Portable frozen verification | `packaging/portable/selfcheck.py`, `packaging/portable/guicheck.py`, `packaging/portable/gui_launch_smoke.py` |
| Frozen portable GUI E2E (scheduled/release-only Playwright) | `scripts/portable_gui_e2e.py`, `scripts/browser_gui_steps.py`, `scripts/gui_process_helpers.py`; `packaging/portable/entry.py --gui-e2e-server`; weekly/tag `portable-spike.yml` and release workflows; never PR/main routine CI |
| Opt-in real-browser GUI smoke (manual, never routine CI) | `scripts/browser_gui_smoke.py` (Playwright; see `AGENT_PLAYBOOK.md`) |
| Stale-brand allowlist (GUISkinDose rename) | `scripts/check_stale_brand.py` (live-tree gate is active; dual-read config/env and historical identity phrases are allowlisted; `CHANGELOG.md` Unreleased is scanned, then the gate stops at the first `## [25.` historical header) |
| Inventory path rewrite helper (GUISkinDose rename) | `scripts/rewrite_package_paths.py` (`rewrite` dry-run/apply; `scan` report-only) |
| Agent guidance drift check (advisory) | `scripts/check_agent_guidance.py` |
| Doc pruning candidates (advisory) | `scripts/check_doc_pruning.py` |
| Docstring inventory (advisory) | `scripts/check_docstring_inventory.py` |
| Canonical getting-started notebook guard | `scripts/check_notebook_cleanliness.py` (rejects stored outputs/execution counts in the tracked tutorial); `scripts/open_getting_started_notebook.py` creates and opens its ignored local copy under `tmp/notebooks/` |
| Secret scanning | `.github/workflows/gitleaks.yml` |
| Sensitive-content + approved-asset gate | `scripts/check_sensitive_content.py` (policy/CLI), `scripts/check_sensitive_helpers.py` (notebook/PDF/container readers), `scripts/git_identity_trailers.py` (Dependabot/GitHub noreply commit trailers), `scripts/check_commit_message.py`, `scripts/render_asset_inventory.py`, `dev-docs/approved_asset_inventory.json`, `dev-docs/approved_asset_inventory.md`, `dev-docs/PRIVACY_AND_SENSITIVE_ASSETS.md` |
| Conditional privacy admission | `scripts/privacy_admission.py`, `dev-docs/privacy_admission_policy.json`; receipts stay under `.git/privacy-scan-receipts/` |
| Privacy tool inventory | `dev-docs/privacy_tool_inventory.json`, generated `dev-docs/privacy_tool_inventory.md`, `scripts/render_privacy_tool_inventory.py` |
| Privacy scanners | `scripts/run_semgrep_privacy.py`, `scripts/run_presidio_advisory.py`, `scripts/run_hounddog_advisory.py`, `scripts/run_dicom_phi_advisory.py`, `scripts/run_image_privacy_advisory.py`, `scripts/phi_scan_tool.py`, `scripts/run_phi_scan.py`, `.github/workflows/phi-scan.yml`, `.github/workflows/presidio.yml` |
| Sonar configuration / local SonarQube | `scripts/check_sonar_properties.py` (shared scope parity), `scripts/check_cloud_scanner_exclusions.py` (Sonar + CodeRabbit sensitive-file policy), `scripts/run_sonarqube_local.py`, `scripts/check_sonarcloud_gate.py` (SonarCloud QG + new-code sample via API), `scripts/dump_sonar_issues.py`, `sonar-project.properties`, `.sonarcloud.properties`, `dev-docs/SONARQUBE_LOCAL.md`. Cloud exclusions omit asset/fixture/binary surfaces; GUI stays in coverage. README Quality Gate badge removed on Free/Sonar-way (untunable 80% new coverage). |
| Python SAST (Bandit) | `[tool.bandit]` in `pyproject.toml`; CI `bandit` job |
| OWASP SAST (Semgrep) | `p/owasp-top-ten`; CI local CLI on include-list roots (`src scripts .github/workflows docs/source/conf.py`); pre-push hook; **Semgrep Cloud App stays disabled** (`--metrics=off`, no `SEMGREP_APP_TOKEN`) |
| Shell-script lint (ShellCheck) | `shellcheck-py` pre-commit hook + CI `static-analysis` job |
| Type-check helpers | `scripts/type_baseline.sh`, `.basedpyright/README.md` |
| Release build | `.github/workflows/release.yml` |
| Dependency and Actions updates | `.github/dependabot.yml` (monthly on the 21st, 4pm US Eastern; uv root + isolated Semgrep and phi-scan locks + Actions; routine minor/patch grouped, gate tools and majors ungrouped) |

## Documentation conventions

Plans and backlog are split on purpose (Phase 6 closed `exec-plans/` as unnecessary at current team size). Use this map before adding or moving plan files:

| Tier | Location | When to use | Examples |
|---|---|---|---|
| **Master plan** | `dev-docs/plans/*_PLAN.md` | Long-lived topic source of truth; link from `AGENTS.md` | `GUI_PLAN.md`, `TABULAR_RDSR_INPUT_PLAN.md`, `POSITIONING_HELP_PLAN.md` |
| **Harness meta-plan** | `dev-docs/plans/archive/HARNESS_ENGINEERING_IMPROVEMENT_PLAN.md` | Repository/process improvement only — not product features | Phases 0–7 roadmap |
| **Execution plan** | `dev-docs/plans/*.md` | Phased work derived from a diagnostic or master plan | `refactor-execution.md`, `gui-decomposition-design.md` |
| **Archive** | `dev-docs/plans/archive/` | Completed or superseded execution plans | `basedpyright-fix-plan.md` |
| **Scratch backlog** | `dev-docs/TO_DO.md` | Short-term actionable items; link out to plans above | Harness CI tasks, open investigations |
| **Assessment** | `dev-docs/assessments/*.md` | Diagnostics and assessments of code quality, refactoring, bug checks, or security | `REFACTOR_ASSESSMENT.md` |

**Naming:** keep `Topic_PLAN.md` for master plans under `dev-docs/plans/`. Do not add new docs under `src/` — all maintainer docs live under `dev-docs/`.

**Catalog:** every new or retired doc must update `dev-docs/index.md` in the same PR.

**Archive rules:** Once work in an execution plan is complete or superseded, move the plan file into `dev-docs/plans/archive/` and update its path in the catalog to keep the active plans directory uncluttered.

## Golden rules

1. **Keep docs current with behavior.**
   If a change adds, removes, or wires a feature, update `AGENTS.md` and the relevant `dev-docs/` page in the same PR.
2. **Do not hide input transformations.**
   RDSR parsing, tabular imports, unit conversions, and normalization offsets must be documented and tested — see [INPUT_DATA_FLOW_AND_OFFSETS.md](INPUT_DATA_FLOW_AND_OFFSETS.md).
3. **One internal calculation contract.**
   All input sources should feed the same normalized DataFrame contract before dose calculation.
4. **Optional UX dependencies stay optional.**
   GUI and Excel-specific dependencies should remain extras unless maintainers intentionally promote them to core.
5. **Cross-platform by default.**
   Target Windows, macOS, and Linux for user-facing behavior. Use `pathlib.Path` and `Path.replace()` for paths and
   atomic writes; avoid `sys.platform` branches unless unavoidable with fallbacks. Keep `gui` / `gui-native` optional
   and CI unit tests passing without `gui-native`. See `AGENTS.md` → Conventions → Cross-platform.
6. **Fail loudly on clinical-data ambiguity.**
   Unknown units, missing geometry, unsupported scanner models, or ambiguous tabular schemas should produce actionable errors or explicit warnings before calculation.
7. **Keep files to a reasonable size (Modularity).**
    Keep Python source files and Markdown documentation files under `src/`, `scripts/`, and `dev-docs/` under ~800 lines to ensure maintainability and agent legibility. Outliers must be explicitly whitelisted in `scripts/check_file_sizes.py` and scheduled for refactoring. Root-level append-only history (`CHANGELOG.md`) is out of scope by design, not by whitelist.
8. **Archive completed or superseded plans.**
   Always move completed or superseded execution plans from `dev-docs/plans/` to `dev-docs/plans/archive/` and update `dev-docs/index.md` catalog references.
9. **Store diagnostics and assessments in the designated folder.**
   Place diagnostic reports or assessments (such as for refactoring, code quality, bug checks, etc.) under `dev-docs/assessments/` and register them in `dev-docs/index.md`.
10. **Maintain workspace cleanliness.**
    Scratch scripts, temporary code, and local output files must be kept in explicitly gitignored paths (e.g. `scripts/scratch_*`, `*.tmp`, `debug_*`) or deleted immediately unless they are intended for reuse. Do not check temp or experimental scrap into the repository.
11. **Review stale docs before deleting them.**
    `scripts/check_doc_pruning.py` reports active execution plans and assessments that have not been touched for at least 30 days and 10 commits. Treat this as a review queue: archive completed/superseded plans, keep still-useful assessments, and delete only when intentionally obsolete.
12. **Keep agent guidance shared and short.**
    `AGENTS.md` is the project entry point and `dev-docs/AGENT_PLAYBOOK.md` holds shared workflow rules. Tool-specific files such as `CLAUDE.md`, `GEMINI.md`, and `QWEN.md` should be short pointers unless the tool needs a documented local override.



## Validation commands

Run the smallest relevant set locally before committing, and run the full set before changes that affect calculations, parsing, packaging, or CI.

### Fast checks

```bash
python -m compileall src/guiskindose
python -m pytest tests/unittests
```

Unit tests include structural layer checks in `tests/unittests/test_architecture_layers.py` (settings independence, GUI → orchestration, dose pipeline isolation). See **Package layering** in `dev-docs/CODEBASE_OVERVIEW.md`.

### Full checks

```bash
python -m pytest
python -m ruff check src tests
python -m build
python scripts/check_changelog.py   # requires origin/main to be fetched
```

### Repository hygiene checks

```bash
python scripts/check_untracked_scratch.py
python scripts/check_ignored_asset_files.py
python scripts/check_ignored_asset_files.py --strict   # optional release/maintenance gate
python scripts/check_agent_guidance.py
python scripts/check_agent_guidance.py --strict   # optional release/maintenance gate
python scripts/check_doc_pruning.py
python scripts/check_doc_pruning.py --strict   # optional release/maintenance gate
```

`check_untracked_scratch.py` blocks untracked scratch/temp files, including anything under `tmp/`.
`check_ignored_asset_files.py` is advisory by default. It warns when `.png` or `.html` files
outside `PlotOutputs/` (and other build/output trees) are untracked or gitignored — including
tracked-but-ignored assets that can be dropped by `git rm --cached` while `*.png` / `*.html`
remain in `.gitignore` (only `!docs/**/*.png` is exempted today).
`check_doc_pruning.py` is advisory by default. It reports direct active execution plans under
`dev-docs/plans/*.md` (excluding master `*_PLAN.md` files) and assessments under
`dev-docs/assessments/*.md` once both thresholds are met: **30 days** and **10 commits** since
last git touch. It does not auto-delete documentation.
`check_agent_guidance.py` is advisory by default. It warns when tool-specific agent files do not
point back to `AGENTS.md`, when `TO_DO.md` is drifting back into a historical ledger, or when
active execution plans appear complete but have not been archived.

### Complexity gate (Ruff C901 caps)

The complexity gate is a pre-push hook and a `static-analysis` CI step. Locally, run:

```bash
uv run --extra dev --extra gui --locked python scripts/check_complexity.py
```

CI runs `python scripts/check_complexity.py` inside the locked `.venv` from
`uv sync --locked`.

- Metric: Ruff `C901`, threshold 10; new functions scoring 11+ fail.
- The scan ignores all project Ruff configuration, including exclusions and
  per-file ignores, plus `noqa` comments. Every non-ignored Python file under
  `src/` and `scripts/` is measured regardless of ordinary lint exemptions.
- Exceptions live in `dev-docs/complexity_caps.json` (schema, metric, locked ruff version,
  threshold, sorted `caps`/`migrations` entries). The file must be canonical: repeated
  serialization must be byte-identical.
- Ratchet: caps may only decrease or disappear. Use `--update` to lower/remove to measured
  scores and `--migrate OLD NEW` to rename a cap with a provenance record (`migrations`).
  Run `--migrate` after the old function is removed or simplified to score 10 or less;
  it rejects an old function that still exceeds the limit without changing the file.
  A migrated cap may later decrease, and a sequence of reviewed renames may form a chain.
  Lowering a cap with `--update` before `--migrate` is also supported in one change.
  Neither may add or raise a cap. If a new exception is unavoidable, propose a separate,
  reviewed policy change with a specific reason and tests before changing any caps; the
  ordinary ratchet must remain enabled during that review.
- Base comparison: PRs compare against the current `origin/$GITHUB_BASE_REF` tip;
  main pushes compare against `$COMPLEXITY_BEFORE_SHA`; locally, against the current
  `origin/main` tip. This catches cap reductions made after a feature branch diverged.
  An unavailable base fails closed with a `git fetch` hint. Fetch before local checks
  when `origin/main` may be stale. Local Git history lookups time out after 30 seconds
  and fail the gate.
- When upgrading Ruff, run `--update` to record the newly locked `tool_version`
  (it also lowers or drops caps) and remeasure with `--check`; historical caps retain their own version.
  The mismatch error names this command. When the gate fails in CI, a read-only follow-up step writes
  the `--update` output and the resulting `complexity_caps.json` diff to the job summary, so a reviewer
  can see whether a Ruff bump is version-only; it never commits or pushes, and the job stays red.
  Scores must still respect the existing caps, so a scoring change that raises a
  function above its cap requires a code reduction or separately reviewed policy change.
- SonarQube `python:S3776` is a separate review signal (cognitive complexity); its findings
  are not part of the gate baseline or cap scores.
- `--bootstrap` is once-only and only allowed when neither the branch nor its base has a caps file.
  On that first PR, review the exact caps diff against the measured scores; no earlier
  caps file exists to bound the baseline historically.

### Documentation freshness check

Run the harness doc-freshness script before feature or status PRs:

```bash
python scripts/check_doc_freshness.py
```

The script scans `AGENTS.md`, `README.md`, `CHANGELOG.md`, optional `DESIGN.md`, and all markdown under `dev-docs/`:

- **CI-blocking:** broken relative markdown links; stale root-relative path references in active non-plan docs; checkable contradictions against `FEATURE_INVENTORY.md` (e.g. one document says a feature is roadmap-only while another says it has shipped).
- **Advisory only:** stale-keyword hits — printed as warnings; review and update text that is no longer true.

### Documentation/help harness checks

Run these checks when changing GUI help, user-facing tooltips/warnings, glossary terms, or feature documentation:

```bash
python scripts/check_help_registry.py
python scripts/check_help_registry.py --strict   # optional release/maintenance gate
python scripts/check_ui_copy.py
python scripts/check_ui_copy.py --strict         # optional release/maintenance gate
python scripts/check_feature_doc_matrix.py
```

`check_help_registry.py` validates `dev-docs/help_registry.json`, confirms each source help page exists under
`docs/source/gui_help/`, confirms bundled copies under `src/guiskindose/gui/help/` are in sync, and checks that
registered GUI files reference the expected `content_path` and `help_id`. Default mode warns for orphaned help files;
`--strict` fails on them.

`check_ui_copy.py` validates `dev-docs/ui_copy.json` and `dev-docs/glossary.json`, verifies `copy_text()` keys used by
GUI code, rejects leftover literal catalog text in owner files, and emits terminology warnings. Default mode warns for
unused copy keys and terminology findings; `--strict` fails on them.

`check_feature_doc_matrix.py` validates `dev-docs/feature_doc_matrix.json`. It can also compare changed implementation
paths against linked docs/help with `--changed-paths`, `--against-ref`, and `--strict-impact`; CI uses metadata
validation only.

### Doc-gardening cadence

| When | Action |
|------|--------|
| Every feature/status PR | Run `python scripts/check_doc_freshness.py`; update `FEATURE_INVENTORY.md` if behavior changed |
| After GUI help/copy changes | Run `python scripts/sync_gui_help.py --check`, `python scripts/check_help_registry.py`, and `python scripts/check_ui_copy.py` |
| After feature docs or implementation mapping changes | Run `python scripts/check_feature_doc_matrix.py` |
| After GUI CSS changes | Run `python scripts/generate_ui_values.py` (or `--check` in CI later) |
| After dependency changes | Run `uv run --extra dev --extra gui --locked python scripts/check_licenses.py --write-notices` and commit `dev-docs/THIRD_PARTY_NOTICES.md` |
| Monthly / before release | Run `python scripts/check_doc_pruning.py`; archive or intentionally keep stale candidates |
| **Before each release** | Re-run full doc-freshness; resolve stale-pattern warnings; bump `pyproject.toml` and `CHANGELOG.md`; verify harness rows in `FEATURE_INVENTORY.md` §0 match `[Unreleased]` |

**Release gate (target):** stale-pattern advisory warnings should become CI-blocking in the release workflow before the semver tag is cut. Until wired, maintainers clear warnings manually as part of release prep.

### Dependency update review

Dependabot uses `uv` at `/` so manifest edits carry an updated `uv.lock`; `increase-if-necessary`
preserves existing requirements when they already admit the new version. CI still installs with `--locked`.
Every ecosystem has a 7-day `cooldown`, so a newly published release is proposed only after a week in
which a hijacked or broken upload can be caught and yanked upstream; Dependabot security updates are not delayed.
A policy test keeps the cooldown on every ecosystem.
Gate tools (Ruff, Basedpyright, Bandit, pip-audit, pre-commit, ShellCheck) are excluded from the routine
minor/patch group and arrive as individual PRs. Review behavior changes even for pre-1.0 minor updates.

Ruff, Bandit, and ShellCheck hooks now run through `uv run --locked --extra dev --extra gui`,
so they use the same versions as CI without separate remote hook pins. Both hook-install launchers
check that uv is available before installing hooks. PyYAML is an explicit dev dependency for YAML policy tests. For a Ruff update, coordinate
`pyproject.toml`, `uv.lock`, and the complexity baseline's `tool_version` in one reviewed change. Run the complexity ratchet described
above; the lock/baseline parity test blocks partial updates. Refresh third-party notices when root dependencies change.
Configuration-only changes do not require notice regeneration; verify the inventory after dependency declarations change.

The separate `/tools/semgrep` and `/tools/phi-scan` uv entries use `lockfile-only`, allow transitive
dependencies, and ignore the scanner itself. They cannot widen scanner manifest constraints or change the
inventory-controlled scanner pins. Keep the isolated projects outside the root workspace. Scanner-version
upgrades still require inventory/manifest coordination, relocking, and (for Semgrep) the weekly
latest-scanner probe's review. When a scanner pin blocks a transitive security fix, prefer a scanner
upgrade. If no upgrade relaxes the pin, a reviewed `override-dependencies` entry in the scanner's
`pyproject.toml` is the sanctioned alternative, verified by an unchanged scan result. Never relax the
lock gate itself. Advisories that only an exact scanner pin holds back are listed by ID in that file's
`[tool.uv.audit] ignore`, so any new advisory still fails the blocking scanner-lock audit.

Gitleaks is the remaining remote hook, pinned to a reviewed release. The metadata-only
`hook-release-monitor` job in `ci-latest` compares the pinned tag with the latest stable upstream release,
opens or updates one bot-owned dependency issue when it is newer, reconciles duplicate bot issues, and
closes its drift issues once the pin catches up. Metadata failures keep the monitor job red and open/update
a separate actionable bot-owned issue; the next successful check closes that failure issue.
It never checks out code, installs tools, edits pins, pushes, or opens PRs. This keeps its issue-writing
credential separate from the unpinned-dependency test job. It runs on the weekly schedule and manual
dispatches on `main`; manual dispatches on other branches skip the monitor. To upgrade in a feature branch:

```bash
pre-commit autoupdate --repo https://github.com/gitleaks/gitleaks
pre-commit run gitleaks --all-files
```

Dependabot-triggered runs have a read-only token. The obsolete CodeRabbit comment-request job is removed
for all PRs because bot comments no longer trigger reviews. Maintainers should use a supported review action
only after checking that the exact head's privacy gate passed; cloud review filters remain defense in depth.
See [uv integration](https://docs.astral.sh/uv/guides/integration/dependabot/),
[Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference),
and [bot workflow restrictions](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-on-actions).

CI runs doc-freshness on Ubuntu for every push/PR (links and inventory contradictions only).

### GUI smoke tests (optional `[gui]` extra)

```bash
pip install -e ".[gui]"
python -m pytest tests/gui/
# or
python tests/scripts/launch_gui_headless.py
```

Uses NiceGUI user simulation (no browser). CI runs `tests/gui/` on Ubuntu in the `gui-smoke` job, in parallel with `-n auto` (the coverage runs in `coverage-pr` and `sonar-scan` do the same). Parallel workers vary test order, so a test that leans on a patch made in another module, or on state left by an earlier test, fails there. Run `pytest tests/gui/ -n auto` locally before pushing GUI test changes. Core matrix tests exclude `tests/gui/` (see `--ignore=tests/gui` in CI).

The `gui-cross-os` job runs a fast subset on Windows on every event and on macOS only for schedule/dispatch (billing policy): `test_gui_smoke.py`, `test_gui_helpers.py`, `test_export_open_path.py`, `test_save_dialog_errors.py`, `test_path_safety.py`, plus `test_webview2_check.py` on Windows. `tests/gui/test_gui_live_server.py` starts the real ASGI server through `guiskindose.gui.server.start_gui_server()` and checks the token/cookie gate and static route, restoring NiceGUI's process-global state afterward.

Portable GUI checks run against frozen artifacts, not this checkout: `packaging/portable/guicheck.py` (`--gui-check DIR`) starts the GUI headless and checks the token-gated `/` and one static asset; `packaging/portable/gui_launch_smoke.py` checks a native window on Windows/macOS or browser-mode loopback on Linux. Release workflows run them after `--self-check` and before attaching assets.

The frozen portable GUI E2E (`scripts/portable_gui_e2e.py`) drives the built executable's browser-mode GUI with Playwright: it starts `entry.py --gui-e2e-server PORT` with a per-child token, loads the bundled example, calculates, checks Results, exports/downloads JSON, and writes a value-free report. It runs from `portable-spike.yml` on the weekly schedule (Wed 07:23 UTC), `v[0-9]*` tags, and explicit `workflow_dispatch` (`gui_e2e=true`), plus the portable release attach/published-verification jobs; it never runs on `pull_request` or ordinary main pushes. The NiceGUI 4 hidden-plot resize pageerror is counted separately as known runtime noise and tracked in `TO_DO.md`; any other pageerror fails. Local run (dev extra + Playwright Chromium):

```bash
uv run --no-sync python -m playwright install chromium
uv run --no-sync python scripts/portable_gui_e2e.py --exe <frozen executable> --edition light --out tmp/gui-e2e
```

Real-browser smoke is manual only and must stay out of routine CI (see `AGENT_PLAYBOOK.md`):

```bash
uv run --no-sync python -m playwright install chromium
uv run --no-sync python scripts/browser_gui_smoke.py [--calculate]
```

#### Writing NiceGUI `User` tests — gotchas (learned the hard way)

These pass locally but fail on CI if you get them wrong; `basedpyright` and the pre-push hook **cannot** catch them (they're runtime/environment behavior, not types), so a GUI test must be validated with an actual `pytest tests/gui/ -n auto` run — and ideally a CI run, since CI runners are slower than local.

- **Trigger handlers via `.click()` / `.trigger()`, not `element.set_value(...)`.** A direct `set_value` fires `on_value_change` *outside* the NiceGUI client context, so a handler that notifies or touches elements raises `RuntimeError: The current slot cannot be determined` and any `ui.notify`-based assertion fails. (Since NiceGUI 4.0, `run.io_bound` itself no longer short-circuits to `None` outside a client context: it runs the callback and raises `asyncio.CancelledError` when the call is cancelled or the app shuts down, so handlers that awaited it under 3.x with a `None` unwrap work unchanged.) `UserInteraction.click()` runs the handler inside `with user.client:`, so widgets and notifications work.
- **Wait before interacting with elements that render lazily.** Clicking a `ui.select` option immediately after opening the dropdown races the menu render and silently no-ops on slower runners. `await user.should_see("<option label>")` first, then click it.
- **`should_see` defaults to `retries=3` (~0.3s).** An async `run.io_bound` load (e.g. parsing an RDSR) can outlast that on CI, so the assertion times out a beat before the UI updates. Pass `retries=` generously (e.g. 50) when asserting on a result that follows an awaited background task.
- **`should_see(content=...)` is a case-sensitive substring match**, and the simulation treats the whole page as visible (no scrolling). `"EVENTS"` matches `"25 EVENTS"`; `"Events"` does not.

### Type checking (optional `[dev]` extra)

```bash
pip install -e ".[dev,gui]"
basedpyright
```

CI runs plain `basedpyright` in the `typecheck` job — **any type error fails**. Configuration lives in `[tool.basedpyright]` in `pyproject.toml`.

**Optional baseline (incremental typing only):** when temporarily accepting known errors, see `.basedpyright/README.md`.

| Action | Command |
|--------|---------|
| Shrink baseline after fixes | `./scripts/type_baseline.sh shrink` (auto-removes fixed diagnostics; **do not** use `--writebaseline`) |
| Add current errors to baseline | `./scripts/type_baseline.sh write` |
| Re-enable baseline in CI | `basedpyright --baselinefile .basedpyright/baseline.json` (lock mode in CI; commit baseline updates with fix PRs) |

Locally, `basedpyright --baselinefile .basedpyright/baseline.json` uses **auto** mode and updates the file when errors decrease. CI defaults to **lock** mode when a baseline file is used — never delete the baseline to shrink it; run `shrink` locally and commit the result.

`table_data/` offline scripts are excluded from analysis (optional `spekpy` dependency).

### Secret scanning

Gitleaks scans full repository history on every pull request through the `gitleaks` job in `ci.yml` (after `privacy-gates`) and on every `main` push through `.github/workflows/gitleaks.yml`. Do not commit credentials; see CodeGuard hardcoded-credentials rules in `.cursor/rules/`.

### Sensitive-content and asset admission

`python scripts/check_sensitive_content.py --require-approved-assets` runs in pre-commit and the CI `privacy-gates` job. It scans all tracked
text-like files for direct-identifier, private-network/DICOM-endpoint, and absolute-path patterns; rejects common
diagnostic artifacts; enforces exact-hash inventory entries for images, embedded notebook visuals, DICOM, PDFs,
PostScript/EPS, supported archives/Office-iWork containers, and opaque binaries; and fails
closed when a PDF or supported container cannot have its bounded text-bearing contents parsed locally. TeX is scanned
as ordinary text. A standard-preamble DICOM is recognized even without a filename suffix. It never writes a matched
value to output.
`python scripts/check_commit_message.py <git-message-file>` runs at local
`commit-msg` time with the same value-free rules and no exemptions. See
[`PRIVACY_AND_SENSITIVE_ASSETS.md`](PRIVACY_AND_SENSITIVE_ASSETS.md) for the mandatory human-review process and strict
approved baseline. The separate phi-scan workflow is pinned in a hash-locked `tools/phi-scan`
environment (38 hash-pinned packages, excluding the virtual tool-project root), runs through
`scripts/run_phi_scan.py`, and fails on new/expired reviewed-baseline deltas; it has no report upload or AI review.
`python scripts/render_asset_inventory.py --check` also runs in pre-commit and CI to ensure the linked Markdown
review view precisely matches the machine-enforced JSON.
`python scripts/render_privacy_tool_inventory.py --check` similarly ensures every conditional scanner names its
direct external tools and that their reviewed version, execution boundary, purpose, and output policy are recorded.
For a local Presidio check, sync the standalone `tools/privacy-scan` project and run the advisory inside it.
Under direnv, `.envrc` exports `UV_PYTHON` and `UV_PROJECT_ENVIRONMENT`, so use this form:

```bash
env -u UV_PYTHON -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$PWD/tools/privacy-scan/.venv" uv sync --project tools/privacy-scan --locked
env -u UV_PYTHON -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$PWD/tools/privacy-scan/.venv" uv run --project tools/privacy-scan --no-sync python scripts/run_presidio_advisory.py
```

The commit hook and CI redirect the environment automatically. Automation checks structured identifiers with value-safe
path tokens; targeted local name review adds `--include-person --verbose-paths`. No findings are uploaded.

`python scripts/privacy_admission.py route --mode staged` determines whether the index requires phi-scan, Presidio,
HoundDog, DICOM scanning, or image OCR. `run --mode staged` executes those tools against a private index snapshot and
stores content-bound, expiring receipts only under Git metadata. Pre-commit verifies staged receipts; pre-push
verifies outgoing-commit receipts. The policy also rejects tracked local-data/scanner-output paths and deletion of
privacy-critical `.gitignore` entries. See the privacy policy document before changing routing criteria.

### Dependency vulnerability scan (optional `[dev]` extra)

```bash
pip install -e ".[dev,gui]"
python scripts/audit_dependencies.py
```

Auditing is orchestrated by a wrapper script [scripts/audit_dependencies.py](../scripts/audit_dependencies.py) which checks locked dependencies using `uv audit` when `uv` (>= 0.11.19) is installed and a `uv.lock` is present. Locally the wrapper passes `--frozen` (audit the committed lockfile without relocking or downloading an interpreter); in CI it passes `--locked` so a stale `uv.lock` fails loudly. Otherwise, it falls back to auditing the active environment using `pip-audit --desc on`.

CI runs the same audit (Ubuntu, Python 3.12, with `uv` installed) in the `static-analysis` job, and `.github/workflows/dependency-audit.yml` repeats it weekly
without `ci.yml`'s schedule gate, so a newly published advisory fails a scheduled run even on a quiet week.
Both jobs also audit the isolated scanner locks in their own blocking steps:

```bash
python scripts/audit_dependencies.py --tool-project tools/semgrep
python scripts/audit_dependencies.py --tool-project tools/phi-scan
```

Those steps are separate from the application locks so a scanner-only advisory is reported where it belongs.
The Semgrep lock lists its known scanner-only advisories by ID in `tools/semgrep/pyproject.toml`; the phi-scan lock
currently has none, so any new advisory fails the step.

**Policy:**

- **Scope:** PyPI-resolved packages for core dependencies plus `[dev]` and `[gui]` extras (widest maintained install surface).
- **Gate:** CI **fails** on any known vulnerability in the OSV/PyPI advisory data (via `uv audit` when `uv` is available, otherwise `pip-audit`).
- **Local editable install:** `guiskindose` itself is skipped because the audit covers its dependencies, not the local project; this is expected.
- **Remediation:** bump the affected dependency in `pyproject.toml`, or add a documented entry under
  `[tool.uv.audit]` in `pyproject.toml` only after maintainer review (avoid silent ignores). Use
  `ignore-until-fixed` when no patched release exists yet so the audit re-fails automatically once
  upstream ships a fix. The wrapper mirrors those IDs to `pip-audit --ignore-vuln` on its fallback
  path. Revisit suppressions quarterly or before releases (see `dev-docs/TO_DO.md`).

**Release artifact scanning (grype):** The release workflow (`release.yml`) scans the built wheel and sdist with [grype](https://github.com/anchore/grype) before publishing. Policy is set in `.grype.yaml` at the repository root (`fail-on: high`, `only-fixed: true`). See [`dev-docs/plans/GRYPE_RELEASE_SCAN_PLAN.md`](plans/GRYPE_RELEASE_SCAN_PLAN.md).

To scan locally before tagging a release:

```bash
rm -rf dist/ build/
python -m build
# macOS:
brew install grype
# Linux/macOS curl installer:
# curl -sSfL https://get.anchore.io/grype | sudo sh -s -- -b /usr/local/bin
grype dist/*.whl dist/*.tar.gz --fail-on high --only-fixed
```

### License compliance

Policy and workflow: [`dev-docs/LICENSE_COMPLIANCE.md`](LICENSE_COMPLIANCE.md).

```bash
pip install -e ".[dev,gui]"
uv run --extra dev --extra gui --locked python scripts/check_licenses.py
uv run --extra dev --extra gui --locked python scripts/check_licenses.py --write-notices   # after dependency changes
uv run --extra dev --extra gui --locked python scripts/check_licenses.py --check-notices   # verify tracked inventory
```

A pre-commit hook (`license-notices`) runs the locked `dev` + `gui` environment's `--check-notices` automatically on every commit, blocking if `THIRD_PARTY_NOTICES.md` is stale. This prevents a global interpreter from producing a different inventory. CI runs the same check (plus `python scripts/audit_dependencies.py`) in the `static-analysis` job.

**Policy:**

- **Scope:** Same install surface as vulnerability audit (core + `[dev]` + `[gui]`).
- **Gate:** CI **fails** on forbidden strong-copyleft licenses (GPL/AGPL family).
- **Inventory:** `dev-docs/THIRD_PARTY_NOTICES.md` is generated from the installed environment; commit updates when dependencies change.
- **Remediation:** Replace or avoid forbidden packages; for unknown metadata, improve normalization in `scripts/check_licenses.py` or escalate for legal review.

### Bandit (Python SAST, optional `[dev]` extra)

```bash
pip install -e ".[dev]"
bandit -c pyproject.toml -r src/guiskindose scripts --severity-level medium
```

CI runs the same command in the Ubuntu `bandit` job (Python 3.12).

**Policy:**

- **Scope:** Application code under `src/guiskindose/` and `scripts/` (not `tests/`).
- **Config:** `[tool.bandit]` in `pyproject.toml` (excludes `table_data/`, venvs, backups).
- **Gate:** CI **fails** on **medium or high** severity findings. Low-severity items (e.g. `B110` try/except/pass in GUI helpers) are visible with `--severity-level low` but do not block CI.
- **Overlap:** Complements gitleaks (secrets in git) and pip-audit (dependency CVEs); does not replace either.

### Local git hooks (optional `[dev]` extra)

Fast checks run via [pre-commit](https://pre-commit.com/) (subset of CI — not a replacement):

```bash
# macOS / Linux
bash scripts/setup-dev.sh

# Windows
scripts\setup-dev.bat

# Manual runs
pre-commit run --all-files                       # commit-stage hooks
pre-commit run --hook-stage pre-push --all-files # pre-push hooks (semgrep, pip-audit, basedpyright, changelog)
```

**Commit hooks** (`.pre-commit-config.yaml`):

| Hook | What it runs |
|---|---|
| **ruff** | `ruff check --fix` on `src/` and `tests/` |
| **gitleaks** | Secret scan on staged changes |
| **shellcheck** | Shell-script lint (auto-detects `*.sh` + shell shebangs) |
| **bandit** | Python SAST on `src/guiskindose/` + `scripts/` (medium+ severity) |
| **doc-freshness** | `python scripts/check_doc_freshness.py` (broken links/path refs/inventory contradictions; stale-pattern warnings only) |
| **sensitive-content** | `python scripts/check_sensitive_content.py` (direct PII/PHI-like text, absolute paths, and hash-pinned sensitive assets) |
| **sensitive-commit-message** | `python scripts/check_commit_message.py` (commit-message PII/PHI-like text, internal endpoints, and local paths; `commit-msg` stage only) |
| **asset-inventory-markdown** | `python scripts/render_asset_inventory.py --check` (generated linked review inventory matches JSON) |
| **privacy-tool-inventory** | `python scripts/render_privacy_tool_inventory.py --check` (tool versions/boundaries and scanner references) |
| **sync-gui-help** | `python scripts/sync_gui_help.py --check` |
| **help-registry** | `python scripts/check_help_registry.py` |
| **ui-copy** | `python scripts/check_ui_copy.py` |
| **feature-doc-matrix** | `python scripts/check_feature_doc_matrix.py` |
| **check-stale-brand** | `python scripts/check_stale_brand.py` (leftover pre-rename package/brand tokens outside the allowlist; live-tree gate is active; CHANGELOG Unreleased is scanned, historical `## [25.` sections are not) |
| **check-ignored-assets** | `python scripts/check_ignored_asset_files.py` (advisory: PNG/HTML outside `PlotOutputs/`) |
| **cleanup-old-backups** | `python scripts/cleanup_old_backups.py` (delete `backups/*.bak` older than 5 commits) |
| **license-notices** | `uv run --extra dev --extra gui --locked python scripts/check_licenses.py --check-notices` (blocks commit if `THIRD_PARTY_NOTICES.md` is stale) |

**Pre-push hook:**

| Hook | What it runs |
|---|---|
| **basedpyright** | Full-project type check (matches CI `typecheck` job; requires `.[dev,gui]`) |
| **semgrep** | OWASP Top 10 SAST via `scripts/run_semgrep_owasp.py` (`p/owasp-top-ten`; needs network to fetch rules; `--metrics=off`). Pinned, hash-locked `tools/semgrep` project, **not** a `dev` dependency — its own pins previously blocked four transitive advisory fixes. Pin lives in `dev-docs/privacy_tool_inventory.json`; weekly `ci-latest` probes the latest release for drift. |
| **pip-audit** | Dependency vulnerability scan (`python scripts/audit_dependencies.py`; `uv audit` on `uv.lock` when `uv` >= 0.11.19 is available) |
| **check-changelog** | `python scripts/check_changelog.py` when `src/` or `tests/` change |

**Not in local hooks** (CI-only or manual): full pytest matrix, license compliance (`--write-notices`), GUI smoke, `compileall`, `python -m build`.

Hooks can be skipped with `SKIP=gitleaks git commit ...`, `git commit --no-verify`, or `git push --no-verify` (CI remains the blocking gate on push/PR).

## CI expectations

CI should be treated as a blocking quality gate, not only as telemetry:

- syntax/lint checks should fail the workflow on errors
- tests should fail the workflow on errors
- pull requests receive a fast current-runtime check on Ubuntu plus one Windows
  job; `main` pushes cover all supported Python versions on Ubuntu plus one Windows job;
  the full cross-platform matrix runs weekly and on demand
- docs-only changes may run a smaller check set, but should still pass basic syntax and markdown/link sanity when such tooling exists

### Test matrix policy (`build` job)

| Trigger | Matrix |
|---------|--------|
| Pull request | 2 cells — Ubuntu + Windows × Python 3.14 |
| Push to `main` | 5 cells — Ubuntu × Python 3.11–3.14, plus Windows × Python 3.14 |
| Weekly schedule | 8 cells — Ubuntu × Python 3.11–3.14, plus macOS/Windows × Python 3.11 and 3.14; skipped when `main` has not changed since the prior scheduled or manual compatibility sweep |
| Manual dispatch | Same 8-cell compatibility sweep, regardless of whether `main` changed; it becomes the baseline for the next weekly run |

Other CI jobs (`static-analysis`, `owasp-semgrep`, `gui-smoke`, `gui-cross-os`, `build`, `codeql`) still run on every push/PR; `gui-cross-os` adds macOS only on schedule/dispatch. Workflow concurrency cancels superseded runs on the same branch/PR.

**Current CI vs local checks:** `.github/workflows/ci.yml` matches the **Full checks** list above on CI:

| Check | Where in CI |
|---|---|
| `python -m compileall src/guiskindose` | `build` job (matrix policy above) |
| `python -m pytest` | `build` job (matrix policy above) |
| `python -m ruff check src tests` | `build` job (matrix policy above) |
| `uv build` | Ubuntu `static-analysis` job (Python 3.12) |
| `python scripts/check_doc_freshness.py` | Ubuntu `static-analysis` job |
| `python scripts/check_sensitive_content.py --require-approved-assets` | Ubuntu `privacy-gates` job + pre-commit; strict asset/content admission with value-safe output |
| `python scripts/privacy_admission.py check/route` | Ubuntu `privacy-gates` job + local hooks; protected paths and conditional scanner routing |
| `python scripts/run_semgrep_privacy.py` | Ubuntu `privacy-gates` job + pre-push; blocking project privacy SAST |
| phi-scan / Presidio | Scheduled secondary workflows (`phi-scan.yml` Thu; `presidio.yml` Mon) + manual dispatch. Presidio PR path triggers were removed in the Jul 2026 privacy-streamline change — it no longer runs on every PR. Both are value-suppressed with no report upload. phi-scan runs from its hash-locked `tools/phi-scan` environment via `scripts/run_phi_scan.py`. |
| CodeQL (GitHub code scanning) | `CodeQL analysis (python)` and `CodeQL analysis (actions)` matrix legs in `ci.yml` on PRs, `main` pushes, and scheduled or manual runs (via `schedule-gate`), after `privacy-gates`; the `actions` leg scans the workflow files. GitHub Default Setup is disabled to avoid a parallel ungated run. |
| GUI smoke tests (`pytest tests/gui/ -n auto`) | Ubuntu `gui-smoke` job after `privacy-gates` (requires `.[gui]`) |
| GUI cross-OS subset | `gui-cross-os` job after `privacy-gates`: Windows on PR/main/schedule/dispatch; macOS only schedule/dispatch |
| Built-artifact proof (`verify_distribution.py`) + clean-install smoke (`smoke_dist_cli.py`) | `build` job on Ubuntu/Windows after `uv build`; release `build-verify` job before publish (the separate publish job alone holds OIDC) |
| `basedpyright` | Ubuntu `static-analysis` job (requires `.[dev,gui]`) |
| gitleaks secret scan | Pull requests: `gitleaks` job in `ci.yml` after `privacy-gates`; `main` pushes: separate `.github/workflows/gitleaks.yml` workflow |
| `bandit -c pyproject.toml -r src/guiskindose scripts --severity-level medium` | Ubuntu `static-analysis` job (requires `.[dev]`) |
| `shellcheck run_gui.sh GUISkinDose.command scripts/type_baseline.sh scripts/setup-dev.sh` | Ubuntu `static-analysis` job (requires `.[dev]`) |
| `semgrep --config=p/owasp-top-ten --error --metrics=off` on include-list code roots, excluding example/phantom/table data and fixtures | Ubuntu `owasp-semgrep` job after `privacy-gates` (local CLI; Semgrep Cloud App disabled) |
| `python scripts/audit_dependencies.py`, plus `--tool-project tools/semgrep` and `--tool-project tools/phi-scan` | Ubuntu `static-analysis` job (requires `.[dev,gui]`); the weekly `dependency-audit` workflow repeats all three without `ci.yml`'s schedule gate |
| SonarCloud CI scan | **Enabled**: `main` is protected by a ruleset and repository variable `SONAR_PROTECTED_MAIN_ENABLED=true`, so `sonar-scan` runs on protected `main` pushes only, after `privacy-gates` + `build`, with combined non-GUI+GUI `coverage.xml`. Automatic Analysis is disabled (CI-based analysis is authoritative). The scan requires the `SONAR_TOKEN` repository secret; no tokenized scanner runs on a PR head. The scan waits on the Quality Gate (`sonar.qualitygate.wait=true`), so a red gate fails `sonar-scan` and `ci-issue-notify` files a tracking issue. Treat that as triage, not a revert: fix the finding or resolve a false positive in SonarCloud. Local SonarQube Community Build has no `pythonsecurity:*` taint rules, so local scans cannot pre-screen findings such as S2083. |
| Dependency auditors | `uv audit` on `uv.lock` with `pip-audit` fallback via `scripts/audit_dependencies.py` — runs in the Ubuntu `static-analysis` job and the local pre-push hook. Separate blocking steps audit `tools/semgrep/uv.lock` and `tools/phi-scan/uv.lock`; the weekly `dependency-audit` workflow repeats all of them. (The former main-only `safety scan` cloud job was removed with the `safety` dev dependency; it duplicated the OSV/PyPA advisory data both auditors already query.) |
| PR coverage gate | Ubuntu `coverage-pr` on pull requests after `privacy-gates`: combined non-GUI+GUI `coverage` ≥80% of `src/guiskindose/*`, plus `diff-cover` ≥80% of lines changed vs the PR base (base branch fetched with full history so merge-base stays valid when `main` moves). This is the single coverage standard (80%); the matrix `build` job runs tests only (no coverage gate), and `sonar-scan` enforces ≥80% new-code coverage on `main`. |
| `python scripts/check_licenses.py` | Ubuntu `static-analysis` job (forbidden licenses; `--check-notices`) |
| CodeRabbit | Auto-review off (`.coderabbit.yaml`); sensitive path filters retained. The obsolete CI bot-comment request job is removed. Maintainers use a supported review action after the exact head passes privacy admission; filters are defense in depth, not an admission boundary. |
| pre-commit (local) | `.pre-commit-config.yaml` — commit: ruff, gitleaks, shellcheck, bandit, doc/help checks, backup cleanup; pre-push: basedpyright, semgrep, check-changelog |

Release publishing runs in `.github/workflows/release.yml` on release publication: a no-OIDC `build-verify` job runs `uv build`, grype, the installed-distribution proof, and the clean wheel/sdist smoke; a separate `publish-pypi` job with `id-token: write` uploads the verified `dist/` to PyPI.

**Lint policy:** `ruff` is the primary style linter (120-column, matches `pyproject.toml`). CI `flake8` runs only `E9,F63,F7,F82` (syntax errors and undefined names).

## PR checklist

Every PR should answer:

- What changed?
- Which user workflow is affected?
- Which files are the source of truth for this behavior?
- Which commands were run?
- Were docs updated with code behavior?
- Are there new clinical-data assumptions, unit conversions, or normalization rules?
- Are dependencies still correctly classified as core vs optional extras?

## Known alignment gaps

Tracked in `dev-docs/plans/archive/HARNESS_ENGINEERING_IMPROVEMENT_PLAN.md` and `dev-docs/TO_DO.md`:

- Tabular input Phases 1–5 shipped; Qaelum/DoseMonitor/DoseWatch adapters remain stubs pending real export fixtures (`TABULAR_RDSR_INPUT_PLAN.md`, `FEATURE_INVENTORY.md`).
- Stale-pattern doc-freshness scan is advisory only (not yet CI-blocking before release).
- Execution plan template and lifecycle partially documented; see `TO_DO.md` § Documentation / plans.
