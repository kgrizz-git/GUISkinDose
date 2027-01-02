# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

**Version source of truth:** the package version in `pyproject.toml`. `docs/source/conf.py` and the GUI header read it.
**First GUISkinDose version is `1.0.0`** — a new distribution identity, formerly
MyPySkinDose `25.2.0` / a fork of PySkinDose. Historical sections through `[25.2.0]`
remain MyPySkinDose history. Bump `pyproject.toml` when releasing.

This file records **notable** user-facing changes (features, fixes, UI updates).
For maintainer-facing changes (CI/harness, refactors, privacy gates, tests), see [dev-docs/MAINTENANCE_LOG.md](dev-docs/MAINTENANCE_LOG.md).
That keeps SemVer and contributor history organized.

**GitHub Release notes are narrower:** summarize what end users need when upgrading; point readers here for the full user-facing list. See
[dev-docs/RELEASES_AND_DISTRIBUTION.md](dev-docs/RELEASES_AND_DISTRIBUTION.md).

## [Unreleased]

### Added

- **GitHub Sponsors funding links** (2027-01-01) — use the existing account-level funding configuration and add short
  optional-support sections in [README.md](README.md) and [SUPPORT.md](SUPPORT.md) pointing to
  [GitHub Sponsors](https://github.com/sponsors/kgrizz-git), with a matching donation-provider
  disclosure in [PRIVACY.md](PRIVACY.md). The app remains free and fully functional without
  donations; no in-app support control or Store tip is included yet.

- **Public privacy policy** (2026-12-28) — added [PRIVACY.md](PRIVACY.md) covering local-only
  processing, no telemetry/uploads, loopback-only GUI networking, default logging, future optional
  Store/donation-link disclosures, and support/private-reporting contacts. Linked from
  README/SUPPORT and recorded as the Partner Center privacy policy URL source in the
  Store/donations plans.

- **Headless GUI server seam** (2026-12-21) — `guiskindose.gui.app.run_gui()` accepts
  `open_browser=False` (the launch URL is still printed, but no browser is opened), and the new
  `guiskindose.gui.server.start_gui_server()` starts browser-mode NiceGUI in a worker thread and
  returns a handle with the bound loopback port, the launch token, and an explicit `stop()`.
  `run_gui()` uses the same launch preparation. The portable app's hidden `--gui-check` mode uses
  it to fetch `/` and a bundled static asset with the token-bootstrapped session cookie and to
  reject unauthenticated requests; it is a verification mode, not a new user command.

- **Frozen portable GUI E2E verification** (2026-12-23) — the portable app gains a hidden
  `--gui-e2e-server <port>` mode with per-child token handoff, and `scripts/portable_gui_e2e.py`
  drives the frozen Light/Full browser UI through example load, calculation, Results, and JSON
  export on a weekly schedule, `v[0-9]*` tags, and release checks (never PR routine CI). It is
  a verification mode, not a new user command; normal GUI authentication is unchanged. The driver
  requires the launched process to own the listening port, stops only its own process tree, and
  requires a clean exit where SIGTERM exists (Windows reports graceful shutdown as not exercised).
  The psutil floor rises to 6.0 for `Process.net_connections`.

### Changed

- **Windows app-data location** (2027-01-01) — native window preferences and the default
  equipment-profile database path now live under `%LOCALAPPDATA%\GUISkinDose\` on Windows
  when `LOCALAPPDATA` is set, falling back to `~/.guiskindose/` otherwise (macOS and Linux
  stay at `~/.guiskindose/`). When the current preferences file is missing or invalid,
  older `~/.guiskindose/gui.json` and `~/.mypyskindose/gui.json` are read-only fallbacks;
  only invalid current preferences are backed up. Phantom mesh libraries were already under
  `%LOCALAPPDATA%\GUISkinDose\phantoms`. This keeps
  Microsoft Store MSIX writes inside AppData redirection for clean uninstall.

- **Refreshed app icon** (2027-01-01) — updated the app icon SVG/ICO with a darker navy
  background, brighter teal/indigo palette, and closed torso/table gap; the Microsoft Store
  listing artwork uses the same icon identity.

### Security

- **pypdf 7.2.0 and wcmatch 13.0.0** (2026-12-22) — raises the pypdf floor to 7.2.0 in the root
  and privacy-scan locks (clears GHSA-vxwm-8m4v-3m2w, excessive memory use via crafted CMap
  entries) and refreshes the isolated Semgrep lock to wcmatch 13.0.0 (clears
  GHSA-5fhc-4v76-7q52, polynomial-time ReDoS). Dose calculation is unchanged.

- **NiceGUI 4.2.0** (2026-12-15) — replaces `orjson 3.11.9` with `meteorjson 3.13.0` and clears
  PYSEC-2026-4403, PYSEC-2026-4405, and PYSEC-2026-4406 (orjson hash collisions, released-memoryview
  use-after-free, and compact-serializer out-of-bounds write), which had no fixed orjson release. The
  `gui` and `gui-native` extras now require `nicegui>=4.2.0,<5`. Dose calculation is unchanged.

### Fixed

- **phi-scan reviewed-baseline expiry** (2026-12-22) — extended the expired 90-day baseline entry
  for the synthetic `device_info.csv` header so the advisory CSV/TSV scan passes again; no raw
  values were added and the deterministic privacy gates are unchanged.

## [1.2.0] - 2026-12-05

Minor release: unsigned **Windows and Linux Light** portable zips attach to draft GitHub Releases before publish, and tabular re-parse correctly keeps per-exam offsets and coordinate flags when collapsing multi-study sheets to a single study.

### Added

- **Portable release assets for Windows and Linux Light** — `portable-windows-linux-release.yml`
  builds unsigned Light zips on `workflow_dispatch` and attaches them (and sha256 sidecars) to the
  **draft** release before publish; `release: published` on `v*` tags re-downloads the public
  assets for read-only verification only. Maintainer constraints: the dispatch tag must equal
  `v{pyproject version}` and its commit must be checked out; attach runs only while the release
  is still a **draft** (published releases cannot gain assets); prereleases skip attach and verify;
  frozen self-check compares PSD to the unfrozen build on the same runner within `1e-9` mGy.
  Preflight requires the **latest** green `ci.yml` run on the tag commit (not an older success
  after a later failure). Partial attach recovery: delete uploaded draft assets before re-dispatch.
- **Phantom pack `1.2.0`** — same clinical meshes as `1.1.2`; the version-scoped manifest and release asset
  `guiskindose-phantom-pack-1.2.0.zip` match this library version for download and offline install.

### Fixed

- **Multi→single tabular re-parse kept the wrong patient offset and coordinate flags.** Switching an
  Excel sheet (or otherwise re-parsing) from a multi-study table to a single-study sheet could zero the
  surviving exam's patient offset and apply another study's swap/flip flags. The normalized adapter now
  records a sole study id; re-parse matches preserved flags by that id; and a multi→single collapse
  promotes the matched per-exam offset into the single-exam globals the calculation reads. A
  single→single sheet change to a different study also clears the previous study's swap/flip flags
  and patient offset from both the exam meta and the globals. A sole preserved record is reused only
  when it or the re-parsed result has no stored study id.

## [1.1.2] - 2026-11-29

Minor release: **download the optional phantom pack** in the GUI or from the CLI, signed and notarized macOS
portable zips, dependency floors that make static PNG export work, and geometry fixes for per-exam patient offsets
and staged tabular coordinate flags.

### Added

- Signed and notarized **macOS portable app** zips (Light and Full for Apple silicon). They open from Finder after the standard "downloaded from the Internet" prompt.
- Optional **phantom pack** zip install for clinical meshes (headless `--install-phantom-pack` and Settings catalog UI). Shipped meshes take precedence over the per-user library.
- **Download the phantom pack** for the running release from Settings or with headless `--download-phantom-pack`. The HTTPS URL is fixed in code, redirects are limited to GitHub's release hosts, the existing manifest SHA-256 pin rejects a substituted or tampered pack, and cancel/retry/offline leave installed meshes unchanged. A complete catalog hides both pack actions; the local zip remains the offline path. `certifi` is now a core dependency so the CLI and GUI share one verified trust store.
- The pack is also published as a manual release asset, `guiskindose-phantom-pack-1.1.2.zip` with a `.zip.sha256` sidecar,
  which installs through the same Settings "install from zip" path or `--install-phantom-pack` when the computer is
  offline or the download is blocked. The pack is **optional data**: Full installs already ship the clinical meshes,
  and nothing changes for users who never install it. The pack manifest is version-scoped, so each release publishes
  its own pack even when no mesh changed.

### Fixed

- **Dependency floors for static export** — `plotly` now requires 6.3.1 and `kaleido` 1.1.0. The old floors
  (plotly 4.13.3 / kaleido 0.2.1) lack `plotly.io.defaults.plotlyjs`, `kaleido.calc_fig`, and
  `kaleido._page_generator`, so a lowest-version install could not render PNG exports. 6.3.1 is also the
  first plotly release whose `fig.to_image` resolves width and height the same way as the frozen path;
  kaleido 1.1.0 is the first release with `start_sync_server`, which the Light-edition guard tests rely on.
  Upgrade note: kaleido 0.2.1 bundled its own Chromium and 1.x does not, so an environment upgrading from 0.2.1
  needs an installed Chrome or Chromium for PNG export (for example via `plotly_get_chrome`).
- **GUI test-tool floor** — the `gui` extras now require `pytest-asyncio` 1.3.0, whose pytest 9 support lets the
  dependency-floors probe install pytest 9. With pytest 8.4, `caplog` missed records from GUISkinDose's
  non-propagating logger and GUI logging tests failed.
- **Actionable export-failure messages** — a missing report package now names the package and offers the exact `pip install ...` command; PNG export without Chrome offers `plotly_get_chrome -y` (or `BROWSER_PATH`) instead of blaming `kaleido`; event-table XLSX failures are reported instead of escaping; CLI exports print the same install hint. The portable app shows a re-extract instruction and never a pip command.
  `choreographer` is now a direct dependency at 1.3.0 or later, the first release with the read-only browser resolver that the missing-browser check uses.
- A failed **native save dialog** now reports that nothing was saved instead of silently doing nothing; cancelling still does nothing.
- A failed **native phantom-pack file dialog** now shows the install-failure message instead of doing nothing; a cancel stays silent.
- The Results dose-map spinner no longer disappears while a second overlapping redraw (for example a double-clicked REGENERATE PLOT) is still running.
- Exported HTML dose maps, CLI plots, and notebook plots now explicitly hide plotly's "Share chart" button, which
  uploads chart data to cloud.plotly.com. Standalone plotly.js 4.0 shows it by default.
- Clearing the kerma-meter correction table path or explicit equipment label, or leaving only spaces in it,
  now leaves that setting unset instead of an empty string.
- Missing **clinical** catalog meshes stay selected with an install hint instead of substituting another body. Other unavailable selections (demos off, unknown stems) still fall back to an installed replacement when possible.
- A saved human mesh that is not in the mesh list — unknown, or a demo while demos are off — is replaced with
  Hudfrid when that mesh is installed, otherwise the first installed mesh, and the change is explained. A
  preview-only name switches to its own full mesh instead. This happens when Settings opens and after a
  run-configuration import, including a successful tabular re-parse. The mesh list and the Settings phantom
  preview follow the selection. An installed mesh, including a legacy alias for one, is left as saved and is not
  announced. A clinical catalog mesh that this build does not ship is never replaced: it stays selected, and the
  note points at a phantom pack, the Full download (Light), or a reinstall (Full).
- **Ghost patient offsets from before any exam was loaded** — moving the patient-offset
  sliders with nothing loaded, then opening a file, used to store those numbers on the
  exam. A one-exam file calculated from the reset value (0) but kept the old numbers in
  its exam record, so adding a second file applied them. A file that already contained
  several exams applied them immediately. Either file now starts every exam at 0. Each exam keeps its own offset. A file
  added later starts that new exam at 0 and leaves the exams already loaded alone.
  Re-parsing a file keeps the offset stored on each exam it can match; a study that
  cannot be matched starts at 0. A staged run-config entry still supplies its own offsets.
- **Import Preview wiped staged tabular transform flags** — after a successful single-exam
  tabular upload, `ImportPreviewController.set_transform_defaults` forced
  `swap_lat_lon`/`flip_ap*` to false in globals and `meta[0]`, then re-derived the frame.
  Staged run-config geometry flags were undone before calculation, silently restoring raw
  coordinates. The hook now syncs toggles from the loaded exam and leaves the frame the
  loader already built alone.

### Changed

- The GUI now runs on **NiceGUI 4** (`nicegui>=4.0.0,<5`). It also raises the browser floor: Chrome or Edge
  121+, Safari 17.2+, and macOS 14.2+ for `--native` on macOS. Windows `--native` needs WebView2/Edge 121 or
  newer, and the pre-check now refuses an older runtime instead of opening a broken window. Python 3.11 or
  newer is required (the project already required it).
- The Results dose map now shows the selected phantom with no dose before a calculation runs, instead of empty axes.
- Portable Full builds for macOS and Linux can hand PNG export to bundled Chromium when a frozen build is
  available. CI recorded that path on Actions run 42339804464 (2026-11-07). No portable Linux
  download is published yet. macOS bundles the browser under `Contents/Helpers/Chromium.app` with notices
  under `Contents/Resources/chromium/`. Release signing on macOS is done (see Added). The optional Intel macOS Full leg passed on Actions run 42745712842. Proof that Linux
  PNG works on a clean machine without extra system libraries, and manual or VM validation remain open. Windows
  is unchanged.
- Installing the optional `gui-native` extra requires `pywebview>=6.1`. The lock already resolves 6.2.1.
  The `portable` dependency group already had the same floor.
- On Windows, the portable Full app now renders PNG dose maps with the Chromium bundled in the download, never a
  browser installed on the computer. When the bundled browser is missing or cannot start, the Export tab says so
  and suggests re-extracting the download. The pip install is unchanged.
- On Windows, `--mode gui --native` now checks for the Microsoft Edge WebView2 Runtime and .NET Framework 4.6.2
  or later before it opens the window. When either is missing, the app shows a message that points at Microsoft's
  Evergreen Bootstrapper and exits, instead of opening a broken window on the old MSHTML engine. The lookup uses
  the same registry view as pywebview 6.2.1 for this process: the native EdgeUpdate key for the current user, and
  for the local machine the native key on a 32-bit process or the `WOW6432Node` key otherwise. A runtime registered
  only on the other view does not count. Browser mode and other operating systems are unchanged.
- A human phantom whose STL file is not installed is now refused with a message that names it, instead of a
  generic "Unknown human mesh stem" error. The Settings tab says when a saved mesh is not installed and which mesh
  it selected instead, and Calculate refuses that mesh before it starts.

### Security

- **Release tooling only.** The maintainer scripts that build and verify the phantom-pack release asset now refuse
  any file argument outside the checkout or the CI temp directory, and the public-pack check builds its download URL
  from the release tag through the app's own release location instead of accepting a URL. Dose calculation, the GUI,
  and the CLI are unchanged.
- The PyPI release workflow now pins `pypa/gh-action-pypi-publish` v1.14.3 (was v1.14.2). Versions up to 1.14.2 bundled a `certifi` trust store that still trusted the compromised emSign root CA, which Sigstore relies on during Trusted Publishing and attestation ([GHSA-5xjx-3w67-w9x9](https://github.com/pypa/gh-action-pypi-publish/security/advisories/GHSA-5xjx-3w67-w9x9)).

- **mistune 3.4.0** (2026-11-20) closes GHSA-ww7q-mxrj-5ffg and GHSA-phmp-hrw4-r36r (quadratic-time Markdown
  parsing). mistune reaches the lock only through nbconvert in the `docs` and `notebooks` extras, which now carry
  a `mistune>=3.3.4` floor. Dose calculation and the GUI are unchanged.

## [1.1.1] - 2026-10-31

Patch release: ships the equipment-profile examples that 1.1.0 left out of the package, adds a
loadable example, and raises the pypdf floor for this week's advisories.

### Added

- A new `equipment_profile_loadable_example` (JSON and CSV) is an exact-model, coordinate-only profile that passes today's capability gate, so users have a filled example they can copy and load. A test keeps it loadable. The existing filled examples preview the full schema and are still rejected by the gate.

### Changed

- The README is shorter. It leads with a PyPI quick start, including a `uv tool install` / `pipx install` option. Launch, local-access, logging, and Tkinter details moved to a new *Running the GUI* page in the user docs.

### Fixed

- The wheel and sdist now include the equipment-profile templates, filled examples, and README under `example_data/equipment_profiles/`. Version 1.1.0 left them out of the package.
- In native mode, cancelling the Save As dialog for the example calibration file on the Corrections tab no longer falls through to a browser download.

### Security

- **pypdf 6.21.4** (2026-10-30) — closes seven pypdf parser advisories published this week. Four
  (GHSA-x3rh-gjgm-fmqc, GHSA-42gh-23hr-vphw, GHSA-4vqv-7265-gm2w, GHSA-62m5-6wh8-28x7) were already
  fixed in 6.21.3. The other three (GHSA-5849-834g-hvw5, GHSA-cggf-277g-3q54, GHSA-mfr5-77xh-9j7h) need
  6.21.4. The core dependency floor is now `pypdf>=6.21.4`. They are memory and loop issues when parsing a
  malformed PDF.

## [1.1.0] - 2026-10-29

First GUISkinDose release prepared for PyPI publication. Version `1.0.0` was the in-repo rename point
(formerly MyPySkinDose `25.2.0` / a fork of PySkinDose) and was never published.

### Fixed

- **PyPI upload** (2026-10-29) — PyPI rejected the first 1.1.0 upload attempt because the `privacy-scan` extra
  declared the spaCy model as a direct URL dependency. `privacy-scan` is now a uv dependency group
  (`uv sync --group privacy-scan`), so it no longer appears in package metadata. Installs from PyPI
  are unaffected; the group was never meant for end users.

### Security

- **tornado 6.6** (2026-10-29) — closes GHSA-pw9p-v7r6-gx4p, GHSA-r4j5-9xpp-3985, and
  GHSA-pcg2-g6cj-q92c. Tornado reaches the lock only through Jupyter in the `docs` and `notebooks`
  extras, which now carry a `tornado>=6.6` floor. Dose calculation and the GUI are unchanged.

- **msgpack 1.2.3** (2026-10-28) — closes GHSA-j586-36cw-2gc2 (memory leak in the C extension on
  `strict_map_key` failure). msgpack reaches the lock only through `pip-audit` → `cachecontrol` in the `dev`
  extra, which now carries a `msgpack>=1.2.3` floor. Dose calculation and the GUI are unchanged. Package
  version stays `1.0.0`.

- **Dev-tool advisories** (2026-10-23) — filelock 4.2.4, virtualenv 21.14.13, and setuptools
  84.2.1 close five advisories in packages used by development and the privacy scan
  (GHSA-v4x8-3wr5-3wq8, GHSA-9vhv-jxww-xfm5, GHSA-567q-5qvw-pf92, GHSA-cx6f-vjhg-g3cc,
  GHSA-xmj3-9gf7-h52w). Dose calculation and the GUI are unchanged.

- **certifi 2026.10.19 in the Semgrep tool lock** (2026-10-21) — `tools/semgrep/uv.lock` still pinned
  certifi 2026.7.22, which a critical Dependabot alert flagged; the main lock already had 2026.10.19.
  Only the isolated Semgrep scanner used the old CA bundle.
- **pypdf 6.21.2** (2026-10-21) — closes four pypdf advisories published today
  (GHSA-39mj-jf6j-2qj3, GHSA-7mh2-4gg2-979f, GHSA-9mx8-4j7g-633p, GHSA-qfv9-64jg-mh7p): infinite
  loops and large memory use on crafted PDFs. Only the maintainer privacy-admission scripts parse PDFs;
  dose calculation and the GUI do not. The core floor rises to `pypdf>=6.20.1`.

- **Dependency updates** (2026-10-20) — Pillow 13.0.0 fixes nine advisories in image handling,
  including GHSA-65qm-jvmh-6pqg. Most are in GIF, TIFF, JPEG, EPS, and PDF decoding; one is in the
  TIFF encoder and one in `ImageMorph`. certifi 2026.10.19 drops the emSign root CAs with
  compromised intermediate keys (GHSA-6q48-6c7w-9gw2). The GUI and CLI only decode PNG files the
  pipeline rendered, so dose calculation and exports are unchanged. `pyproject.toml` raises the Pillow floor to 13.0.0
  and the GUI extras' certifi floor to 2026.10.19, so `pip install` gets the fixes too, not only `uv sync`.

- **Pinned action check** (2026-10-19) — CI verifies each third-party GitHub Action pin is a
  real commit, including workflows that pull requests do not run. The weekly zizmor job only
  flags known-vulnerable actions. Quoted `uses` keys and single-line `{uses: ...}` mappings
  are checked too, and a `uses` value that is not one scalar fails the check instead of
  being ignored. Text inside a `|` or `>` script block is not treated as an action.
  A sibling `uses` key after a folded step field is still checked. An explicit
  block indent such as `|2` is still a script block, and an escaped quote in a
  flow field does not hide the action. A `#` with no space before it is part of the
  ref, not a comment, and a tag lookup that returns an unreadable body is reported as an
  API error rather than a missing tag.

- **Dependency updates** (2026-10-19) — aiohttp 3.14.5 closes three advisories in 3.14.3
  (GHSA-494j-54xm-rwp3, GHSA-5wr8-gcqf-gqf3, GHSA-2g87-pp6c-29x5). yarl moves to 1.25.1
  with that lock refresh. No dose-calculation or GUI behavior change. Package version
  stays `1.0.0`.

- **Dependency updates** (2026-10-17) — NiceGUI 3.18.0 rejects uploads to disabled or hidden
  `ui.upload` elements (GHSA-9mxh-cwxr-cxjj). Pandas 3.0.6, tqdm 4.70.1, kaleido 1.5.0,
  and reportlab 5.0.1 move forward with no dose-calculation or GUI behavior change.

### Fixed

- **Replacement workbook sheet** (2026-10-23) — Uploading another Excel file keeps the previously selected sheet when the new workbook contains that name, and uses the first sheet only when it does not. The sheet menu shows the sheet that was loaded. Dose calculation is unchanged.

- **Schema and sheet changes with no file** (2026-10-22) — Changing the input schema or workbook sheet when the selected file is no longer on disk keeps the new selection, skips the tabular load, and shows a notice to upload the file again. Dose calculation is unchanged. The dev extra now allows pytest 9.1 (`pytest>=7.0,<10`, locked at 9.1.1).

- **reportlab floor** (2026-10-22) — `reportlab` 4.0.0 hard-depends on `rlPyCairo`, which needs a system Cairo library to build `pycairo`. A lowest-direct install of `reportlab>=4.0` failed before PDF export could be imported. The floor is now 4.0.4, the first release that moves Cairo into an optional extra this package does not use. Locked installs stay on reportlab 5.0.1.

- **Dependency floors** (2026-10-21) — `pip install guiskindose` could pick versions the code
  does not run on. pydicom 2.0–2.2 failed when reading an RDSR, NiceGUI before 3.9 could not
  start the GUI, and `tqdm`, `psutil`, `rich`, `openpyxl`, and `kaleido` had no lower bound
  at all. The floors are now pydicom 2.3, NiceGUI 3.18 (the GUI needs 3.9; 3.18 also brings
  the upload fix for GHSA-9mxh-cwxr-cxjj to `pip install` users), tqdm 4.66, psutil 5.9,
  rich 13.0, openpyxl 3.1, and kaleido 0.2.1, and a weekly CI job runs the test suite at them. Installs
  from `uv.lock` are unchanged.

- **Export writes without Git** (2026-10-18) — Clinical and derived exports succeed when Git is not
  installed (the checkout-path guard is skipped instead of aborting the write). Frozen
  portable builds do not run the Git checkout-path check at all. The checkout check ignores
  inherited `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, and `GIT_CEILING_DIRECTORIES`, so
  it inspects the destination directory rather than another checkout or a search ceiling.
  On Windows the check does not open a console window.
- **phi-scan scheduled workflow** (2026-10-17) — Refreshed expired `.phi-scanbaseline`
  entries (90-day review window) so the advisory CSV/TSV scan passes again; the workflow
  now re-runs without `--quiet` when the scan fails so CI logs show findings, and runs
  on pull requests that change the baseline or phi-scan config (not all CSV edits).

- **Code scanning (CodeQL)** (2026-10-17) — Internal quality cleanup for open CodeQL alerts
  (unused test fixtures, GUI static-route idempotence guard, distribution proof reporting);
  no change to dose calculation or GUI behavior.

- **Sonar new-code quality gate** (2026-10-14) — Refactors and test adjustments so local
  SonarQube new-code violations stay at zero after equipment-profile UI work; no user-facing
  dose/GUI behavior change. Adds `scripts/check_sonarcloud_gate.py` for SonarCloud gate and
  new-code issue visibility; fixes SonarCloud new-code bug `pythonbugs:S2583` in `main()` receipt
  selection; agent docs separate freshness, quality-gate pass, and manual triage. Privacy harness
  allowlists common AI agent `Co-authored-by` noreply trailers so `main` push metadata scans match PR behavior.

### Added

- **Double-click launchers** (2026-10-19) — `GUISkinDose.command` starts the GUI from Finder on macOS.
  On first run, `run_gui.sh` / `run_gui.bat` give it the app icon (macOS) or create a git-ignored
  `GUISkinDose.lnk` (Windows) or `GUISkinDose.desktop` (Linux) with the icon. Set
  `GUISKINDOSE_NO_LAUNCHER_SETUP=1` to skip. The macOS window pauses on an error so it stays
  readable.

- **App icon** (2026-10-19) — The GUI now shows a GUISkinDose icon in the browser tab. Native mode
  uses it for the window and taskbar on Windows and Linux. macOS still shows the Python icon in the
  Dock. The README gains the icon, status badges, and clone-first install steps, and the custom
  equipment-profile reference moves to `docs/source/user/equipment_profiles.md`.

- **Equipment profile review surfaces (Phase 2)** (2026-10-14) — Calculate and
  Results show custom equipment-profile complete/partial match notices from staged
  captures or calculation output; HTML/XLSX/DOCX/PDF rich reports add an optional
  per-exam equipment-profile match table (export schema version 3 unchanged).

- **Run-configuration equipment captures (experimental)** (2026-10-13) —
  saved configurations always use schema version 2 with one equipment entry
  per exam (`null` or a captured coordinate authority); scanner maker/model
  are now stored unconditionally. Loading validates every entry before
  changing anything: mismatches refuse the whole import, unloaded exams
  stage entries that later raw loads consume in order, and older documents
  import as before with a warning when live equipment state exists. Saving
  is blocked while entries are still staged; re-parsing with staged or
  confirmed captures is refused. Staged entries validate fully (bounded
  values, immutable overrides); conflicting provenance refuses rather than
  silently keeping live authority. Pre-load multi-study restores and the
  atomic raw-replay transaction stay open.

- **GUI live custom-profile sessions (experimental)** (2026-10-13) — an
  assembled coordinate session can be bound before any data load
  (`bind_equipment_session`; binds with loaded exams, preview data, or an
  in-flight operation refuse closed). DICOM and tabular loads then resolve
  through the live session and mint one captured-coordinate authority plus a
  private per-exam baseline snapshot per accepted exam; failed loads publish
  nothing. Calculation consumes the captures through the existing capture
  APIs with the live session stripped; edited frames keep their authority
  and refuse loudly before dose instead of falling back silently. Captures
  survive result resets. Run-state v2 import/export stays open.

- **Settings-block equipment profiles in Python (experimental)** (2026-10-12) —
  `PyskindoseSettings` and `initialize_settings` accept an optional `equipment_profiles`
  block (`files` with `path`/`format`/`sheet`, `store` with `path`/`ids`), assembled
  during construction with a keyword-only `settings_base_dir` (working directory by
  default). Block+session conflicts refuse closed; invalid blocks raise value-free
  errors past the legacy fallback; request paths never serialize.

- **Settings-file equipment profiles on the CLI (experimental)** (2026-10-12) — settings
  files (and inline JSON/dict configs) accept an optional `equipment_profiles` block
  (`files` with `path`/`format`/`sheet`, `store` with `path`/`ids`; relative paths resolve
  against the settings file's directory). CLI flags and the block compose into one candidate
  assembled once and bound last; invalid blocks fail closed before any exam read; refused
  in `--mode gui`. Direct constructor wiring stays open.

- **Custom equipment-profile files on the CLI (experimental)** (2026-10-12) — repeatable
  `--equipment-profile PATH` (JSON, CSV, TSV, XLSX; relative paths resolve against the
  working directory) assembles one candidate session through the canonical file path and
  binds it before any exam input is read, with optional global `--equipment-profile-sheet`
  (sheet name or 0-based index; refused when no XLSX profile file is given) and explicit
  read-only store selection via `--equipment-profile-store` (never created) plus repeatable
  `--equipment-profile-id` (current revisions regardless of the enable flag; without IDs,
  all enabled current records apply). Source,
  conflict, and capability failures exit non-zero with a value-free error before any exam
  read; refused in `--mode gui`. Coordinate-only profiles apply; transmission content,
  wildcards without promotion, and alias maps are rejected by the initial gate. Store
  management commands, settings-JSON, GUI, and rich-report integration are not part of this slice.

- **Captured multi-file input through the public API (experimental)** (2026-10-12) —
  `analyze_multiple_input_files()` accepts positional `equipment_capture_contexts=` (one
  validated `CapturedCoordinates` or `None` per explicit file path — no globs — at most
  64 files and 10_000 aggregate retained events): every authority and session conflict
  is validated before any filesystem probe or read, set import options on non-tabular
  paths fail closed, multi-study splits refuse so one file stays one exam, retained
  events accumulate against the cap across null frames before the next load, and
  calculation runs only after all files load privately through the existing multi-exam
  capture path (isolated per-exam recipes, per-exam null baselines matching individual
  baseline runs, offsets, matches; null entries stay baseline). Captures verify recipe,
  geometry, identity, and count — not authenticity or full raw/dose content hashes.
  Run-state, GUI, CLI, rich reports, transmission, and filter expansion are not part
  of this slice.

- **Direct capture analysis in `analyze_data` (experimental)** (2026-10-11) — single-exam
  `analyze_data()` accepts a validated `CapturedCoordinates` via the keyword-only
  `equipment_capture_context=` parameter and calculates from an already transformed frame with
  no live session: caller settings are privately cloned, the captured recipe is prepared into
  the clone, and frame identity/count/geometry plus all 15 leaves are confirmed before anything
  calculates, with the stored match mapping reported under `equipment_profile_match`. Combining
  a capture with a bound session or receipt fails closed. Multi-exam, run-state, GUI, CLI, and
  rich-report integration are not part of this slice.

- **Direct capture analysis in multi-exam runs (experimental)** (2026-10-11) —
  `analyze_multiple_exams()` accepts positional `equipment_capture_contexts=` (one validated
  capture or `None` per exam): live sessions and receipts are rejected up front, every provided
  capture is validated against its own frame with isolated settings before any exam produces
  output, per-exam offsets and warning downgrades apply on top of each prepared candidate, and
  each `ExamResult` carries its stored match mapping. No raw replay, run-state, GUI, CLI, rich
  reports, version bumps, or settings-bound capture fields in this slice.

- **DICOM loader replay from captures (experimental)** (2026-10-11) —
  `read_and_normalise_rdsr_data()` accepts a validated `CapturedCoordinates` via the
  keyword-only `equipment_capture_context=` parameter for raw DICOM inputs: the captured
  recipe is applied to a private settings clone before concept validation, live bundled
  selection and session resolution are bypassed, and the post-filter frame is confirmed
  before it is returned. Conflicts, preparsed JSON, and mismatches fail closed; the returned
  frame feeds `analyze_data(...equipment_capture_context=...)` directly. No tabular replay,
  run-state, GUI, CLI, rich exports, version bumps, or settings-bound fields in this slice.

- **Raw tabular replay from captures (experimental)** (2026-10-11) —
  `read_and_normalize_input()` accepts a validated `CapturedCoordinates` via the keyword-only
  `equipment_capture_context=` parameter for raw `generic_rdsr_like`, `radimetrics`, and
  `dosetrack` inputs: full pre-load validation, `normalized`-schema refusal, recipe replay
  through the shared pipeline with bundled selection and session resolution bypassed, and
  final confirmation after import options with no live receipt attached. Failures are closed
  `CaptureError` codes that survive adapter wrapping. No main-flow, run-state, GUI, CLI, rich
  reports, version bumps, settings-bound fields, or transmission in this slice.

- **Optional shutter columns for generic tabular ASD** (2026-10-11) — the `generic_rdsr_like`
  adapter maps the four canonical collimator-shutter edges (`LeftShutter_mm`,
  `RightShutter_mm`, `TopShutter_mm`, `BottomShutter_mm`, millimetres) with numeric coercion,
  so `field_size_mode: "ASD"` custom profiles work on raw tabular input. The columns stay
  optional everywhere: absent or non-numeric edges fail closed only under ASD, and CFA inputs
  never need them.

- **Single-file captured input through the public API (experimental)** (2026-10-11) —
  `analyze_input_file()` and `main()` accept a validated `CapturedCoordinates` via the
  keyword-only `equipment_capture_context=` parameter for one raw file (DICOM or raw vendor
  tabular, with schema/sheet/import options carried): conflicts, preparsed JSON, normalized
  frames, multi-study splits, and plot setup fail closed before any source I/O, and the
  confirmed frame calculates with the stored match mapping. No aggregation, multi-file, CLI
  flags, run-state, GUI, rich reports, version bumps, or settings-bound fields in this slice.

- **Custom equipment profiles in Python API results (experimental)** (2026-10-11) — binding a frozen
  equipment-profile session on settings (`equipment_profile_session=`) applies matching custom
  coordinates during raw input normalization, with per-exam match records, inheritance notices, and
  session hashes reported under `equipment_profile_match` in dict/JSON results. Pre-transformed
  inputs refuse a nonempty session instead of silently skipping it. GUI management, CLI flags, and
  rich-report integration are not part of this slice.

- **Equipment-profile session assembly (experimental, internal only)** (2026-10-11) — the internal
  package gains a frozen multi-source session (file snapshots, in-memory documents, store snapshots)
  with cross-kind conflict checks, capability gating, a compiled index prepared once, and per-exam
  resolution without recompiling. **Inert like the rest of the package:** nothing reads a session
  from any feature path, so results, exports, and settings are unchanged.

- **Equipment-profile coordinate resolution core (experimental, internal only)** (2026-10-11) — the
  internal package gains immutable custom-exact coordinate resolution over compiled indexes (custom
  exact → bundled exact → bundled wildcard → Default, per-leaf inheritance, complete/partial
  notices) plus canonical bundled profiles converted from the shipped normalization settings.
  **Inert like the rest of the package:** nothing reads a resolution from any feature path, so
  results, exports, and settings are unchanged.

- **Equipment-profile XLSX reader (experimental, internal only)** — bounded workbook parsing
  now validates archive inflation, actual worksheet coordinates and typed cells before producing
  the same canonical profiles as JSON/CSV. Application activation remains outside this adapter slice.

- **Equipment-profile CSV/TSV readers (experimental, internal only)** — flat tables now parse
  into the same bounded, immutable canonical profiles as JSON. Application activation remains
  outside this adapter slice.

- **Equipment-profile starting files** (2026-10-10) — added synthetic JSON/CSV examples and blank
  templates with authoring guidance. These describe the planned schema; equipment-profile loading,
  activation, and GUI downloads are not implemented yet.

- **Equipment-profile core library (experimental, inert)** (2026-10-10) — a new internal package
  `guiskindose.equipment_profiles` parses and validates the planned equipment-profile JSON and
  in-memory documents: immutable canonical models, structural validation, canonical serialization
  and content hashing, duplicate and conflict detection, match-record types, and an initial
  capability gate. **Nothing is wired to any feature.** No dose, normalization, GUI, CLI, or store
  path reads this package yet, so results, exports, and settings are unchanged, and there is no way
  to load or activate a profile from the application. It is scaffolding for the planned custom
  equipment-profile feature described in
  `dev-docs/plans/CUSTOM_EQUIPMENT_PROFILES_SPEC.md`.

- **Equipment-profile lookup indexes (experimental, internal only)** (2026-10-11) — the same internal
  package gains immutable compiled coordinate/transmission indexes: single-compilation lookup by canonical
  manufacturer/model and model/literal plane, with aliases and wildcards stored and global conflicts
  detected before publishing. Entries are strictly bounded, structurally re-validated through the existing
  boundary with claimed hashes verified, and all public reprs are value-free. **Inert like the rest of the
  package:** nothing reads an index from any feature path, so results, exports, and settings are unchanged.

- **Equipment-profile local store (experimental, internal only)** (2026-10-11) — the same internal package
  gains a transactional SQLite user profile store (`equipment_profiles.sqlite3` under `~/.guiskindose/`):
  immutable per-profile revisions with canonical payloads and content hashes, optimistic-concurrency checks,
  and immutable selected snapshots with a locked revision-set source hash. **Inert like the rest of the
  package:** nothing reads or writes a store from any feature path, so results, exports, and settings are
  unchanged.

### Changed

- **Dependabot runs monthly** (2026-10-21) — version-update PRs now open on the 21st at 4pm US Eastern
  instead of every Monday. Security updates are unaffected and still open as advisories land.
- **Run-config export with many exams** — saving a run configuration with more than 64 loaded exams
  and no equipment captures no longer fails the equipment emission path; the equipment section stays
  ``null`` until at least one exam carries a capture.

- **Equipment-profile store revision retention** — saving a new profile revision when 64 rows are already
  retained deletes the oldest revision number in the same transaction (never the current pointer) so
  ``current_revision`` can keep advancing; historical revision numbers may no longer be readable via
  ``read_revision``.

- Custom negative table-angle and third positioner-angle direction signs now preserve the zero-angle
  arrays instead of causing a row-length error during normalization.

- **GUI upload examples** — loading a bundled DICOM or tabular example now clears the exam list,
  abandons staged run-configuration equipment entries (with the same warning as exam removal), and
  rolls staged entries back if the example load fails.

- **Single-exam staged run-config offsets** — when a staged v2 pending slot is consumed on load
  for a single-exam session, per-exam geometry flags and patient offsets from
  `loaded_exam_meta` mirror into the global fields used by single-exam dose calculation
  (multi-exam already read per-exam meta; ordinary loads without pending still reset globals).

- **Equipment maker identity in normalized data** (2026-10-11) — every normalized event frame now
  carries a `manufacturer` column with the exact equipment-maker spelling (`None` when the source
  carries none). The `normalized` tabular schema accepts an optional `manufacturer` column; tables
  without it load with a warning giving the event count. An exam carrying anything but one
  maker/model pair is rejected with a value-free error instead of silently using the first pair;
  the normalized tabular adapter propagates ``RdsrInputError`` so the GUI and CLI surface that
  message instead of a generic read failure. Dose results, coordinates, and exports are unchanged
  (maker/model were already default-safe in reports).

- **Upload auto-detect failure hint** (2026-10-09) — when auto-detect cannot choose, the Upload
  message says it needs one source's own column and at least two recognized columns, and that it
  stops when two sources both fit. It still asks you to choose a format and upload again.
  Wording only; `pyproject.toml` stays at `1.0.0`.

- **Import preview schema notice** (2026-10-09) — the import preview states that an auto-detected
  format was read from this file's column headers and that changing **Input schema** re-reads this
  file; a two-column match also asks you to confirm the format before calculating.

- **Input-format help** (2026-10-09) — an info icon beside **Input schema** opens a description of
  how a DICOM RDSR, Radimetrics, DoseTrack, a raw RDSR-like table, and a normalized table are
  recognized, and what each choice changes. The same page is in the user guide. Qaelum,
  DoseMonitor, and DoseWatch are described as not yet implemented, and as absent from the Upload
  menu and from `--input-schema`. The bundled Upload examples are described as DICOM RDSR files
  plus two Radimetrics CSV exports. `--input-schema auto` help text says to pass an explicit
  schema when detection cannot choose. The maintainer schema page no longer presents fingerprint
  examples as the columns that elect a schema.

- **CLI preview and dispatch** (2026-10-08) — `--input-preview-only` is tabular-only (DICOM/JSON
  is a usage error, not a silent calculation), expands `--file-path` globs like other headless
  paths, and cannot be combined with `--aggregate`. `python -m guiskindose.main` uses the same
  CLI as `python -m guiskindose`. `--mode gui` with `--export-format` still launches the GUI.

- **The correction dialog now shows exactly what the calculation applies** (2026-10-07) — Confirm stores the
  calibration period the dialog displayed for the first exam (later exams follow it), so a pair with no row in
  that period shows and applies the default rather than silently using its own latest row. A manual factor is
  inherited by the next exam only when the immediately preceding exam holds it and both exams are in the same
  calibration period (old, new, old no longer carries an old-period value across the new one). The dialog and
  the engine use one shared function, covered by a parametrized dialog-versus-engine consistency test.
  Clearing a multi-exam result now also clears the exam count, totals, and rotational badge, and the Calculate
  tube-identity audit line uses the same gate as the export.

- **Patient-support transmission has three modes, and the default changed** (2026-10-07) — the
  `estimate_k_tab` boolean is replaced by `k_tab_mode`: `measured_with_fallback` (new default), `estimate`
  (today's flat `k_tab_val`), and `measured_only` (today's measured lookup, 1.0 where missing). The new default
  looks each event up in the bundled measured table and uses `k_tab_val` (default 0.8) where there is no usable
  measured data (unknown model or plane, or the invalid all-zero AlluraClarity Plane B rows), with one warning
  listing the event indices. **The default can change the peak skin dose on the few models with measured data**:
  for the bundled Siemens AXIOM Artis example the peak fell about 10% (about 7% on the dose-map sum) compared
  with the flat 0.8. The legacy `estimate_k_tab` key is still read (`true` is `estimate`, `false` is
  `measured_only`) with a deprecation warning when `k_tab_mode` is absent, an explicit `k_tab_mode` wins, and
  only `k_tab_mode` is written. The Corrections tab now has a mode select, and the info icon describes all three.

### Fixed

- Experimental equipment captures reject non-string envelope modes and
  non-string object keys before comparisons, with value-free errors.

- **Raw RDSR-like auto-detect no longer elects on station or serial alone** (2026-10-09) —
  `StationName` and `DeviceSerialNumber` still count toward recall but no longer elect a raw
  RDSR-like table by themselves; a parser column such as `DoseRP_Gy` still can. Patch-level fix;
  `pyproject.toml` stays at `1.0.0` until the next release.

- **Tabular auto-detect asks when only one known column matches** (2026-10-09) — a schema is
  elected only when a distinctive marker is present and at least two of that schema's known
  columns are in the header. One column, including `Equipment Name`, `Plane Code`, `K_IRP`, or
  `Primary Angle (RF)`, stops and asks for an explicit schema (the CLI says to pass
  `--input-schema`; the Upload tab asks you to choose a format and upload again). `(RF)` counts
  only when the column text up to `(RF)` is a known Radimetrics column, so `Modality (RF)` is
  not treated as Radimetrics. `DAP (Total)` and `Reference Point Dose (Total)` are unchanged.
  Patch-level fix; `pyproject.toml` stays at `1.0.0` until the next release.

- **Tabular auto-detect no longer labels a generic dose table as Radimetrics** (2026-10-08) —
  a schema is chosen only when the header contains a marker specific to that source. For
  Radimetrics that is an `(RF)` column, `DAP (Total)`, or `Reference Point Dose (Total)`.
  DoseTrack needs `Equipment Name`, `Plane Code`, or `Tube Voltage Peak (kV)`. A raw RDSR-like
  table needs a parser column such as `DoseRP_Gy`, and the normalized table needs an internal
  column such as `K_IRP`. Shared names (`Device`, `kVp`, table position, a bare reference-point
  dose) still help score a real export and cannot win by themselves. DICOM RDSR files are still
  recognized by the `.dcm` suffix and are not part of this scorer. A weak or unfamiliar table
  asks for an explicit schema instead of guessing. Patch-level fix; `pyproject.toml` stays at
  `1.0.0` until the next release.

### Added

- **Tabular import coordinate overrides on CLI and Python API** (2026-10-08) — headless runs and
  library callers can apply the same post-normalization expert overrides as the GUI upload preview:
  `Tx ↔ Tz` (`--swap-lat-lon` / `swap_lat_lon`), `Ap1×−1` (`--flip-ap1` / `flip_ap1`), and
  `Ap2×−1` (`--flip-ap2` / `flip_ap2`). Flags apply only to tabular inputs; combining any flag with
  a DICOM RDSR or JSON event file, or with `--mode gui`, exits with a usage error before work starts.
- **Corrections tab and clearer transmission setting** (2026-10-07) — the long Settings tab is split in two.
  Settings keeps the run configuration, phantom, per-exam offsets and coordinate fixes, and visual options.
  The new Corrections tab (tab 4; Geometry, Calculate, Results, and Export move to 5 to 8) holds dose-physics
  settings and kerma-meter correction. An info icon next to the three-mode "Patient-support transmission
  factor" select explains each mode (measured with estimate fallback, estimate, measured only).
- **Bundled Radimetrics examples** (2026-10-07) — the Upload tab's example drop-down now also offers two
  synthetic Radimetrics files ("older export, biplane" and "newer export, single tube") that load through the
  normal tabular import path. The example values are invented.
- **Example calibration download works in the native window** (2026-10-07) — "Download example calibration
  file" opens a Save As dialog in the pywebview window, and still downloads in the browser.

- **Exports show the kerma-meter factors used per tube and exam** (2026-10-06) — whenever kerma-meter
  correction is on, the "Dose by tube" section (HTML, XLSX, DOCX, PDF, Results tab, and `tube_summary` in
  dict/JSON) now appears even for a single-plane exam, with one row per exam and tube. Each row gives the
  applied correction factor (a min-max range plus the kerma-weighted value when a tube's events used more than
  one factor) and its source (`manual`, `file`, `default`, or `mixed`). With correction off the factor reads
  "not applied" for studies that still show the section. No equipment names are included.
- **Example kerma-meter calibration file** (2026-10-06) — a fictional starter CSV
  (`calibration_factors_example.csv`) with a README explaining the columns, factor definition, tube values,
  and calibration periods now ships as package data. It includes one unit and tube with two dated
  calibration periods. The Corrections tab has a "Download example calibration file" button, and
  `guiskindose.get_path_to_example_kerma_meter_file()` returns its path.
- **Per-exam kerma-meter factors and calibration periods** (2026-10-06) — a dose meter recalibrated between
  exams can now have a different factor per exam: manual entries are keyed by exam, unit, and tube, and each
  exam resolves manual entry, then the file row for its calibration period, then the default factor. In the
  dialog, Exam 2 and later start from the previous exam's value and say "follows Exam N" until edited, but only
  while both exams use the same calibration period; editing an earlier exam updates only the exams still
  following it. The calibration file may add optional
  `valid_from` / `valid_to` ISO-date columns (overlapping periods for one unit and tube are a load error);
  with dated rows, each exam gets a *Calibration period* selector (Exam 1 defaults to the most recent period and
  Confirm saves the period shown, later exams follow the previous choice). Dates are never read from the exam data. The new
  `--kerma-meter-calibration-date YYYY-MM-DD` flag picks the period for every exam in non-GUI runs; without it
  the current or most recent period is used and a count-only warning is logged. Per-exam factors and period
  choices are saved with the run configuration only when identifiers are included.
- **Kerma-meter factors: load-time dialog and per-exam unit choice** (2026-10-06) — when correction is
  enabled, loading events lists every detected unit and tube and opens a dialog if any pair has no factor.
  Rows are grouped by exam and pre-filled from earlier entries, then the calibration file, then the default
  factor, each labelled with its source. Cancel never blocks: it keeps file values and earlier entries, and
  unanswered pairs use the default factor. Calculate re-opens the dialog once if pairs are still unanswered.
  An exam whose events carry no equipment identity gets a per-exam unit chooser (detected unit, file unit, or
  free text), saved with the run configuration only when identifiers are included. Command-line runs never
  prompt and log one warning per exam with the count of pairs without a factor, never the labels. Each pair
  appears once in the dialog (listing the exams that use it), Confirm is blocked until every factor is a number
  above zero, and a result is discarded with a notice if the loaded data changed while the dialog was open.
  The Corrections tab has a "Review correction factors…" button to reopen the dialog at any time.
- **Dose by tube for biplane studies** (2026-10-06) — one partial dose map per tube (`single` / `A` / `B` /
  `unknown`) is accumulated beside the combined map and sums to it cell by cell; the peak skin dose is
  unchanged. The new `tube_summary` output (also in dict/JSON) gives each tube's reported kerma, corrected
  kerma, applied correction factor, and partial-map peak, shown in Results and in the HTML, XLSX, DOCX, and
  PDF exports. Per-tube peaks do not add up to the peak skin dose. No equipment labels appear in these outputs.
- **PSD severity colour-coding on every readout** (2026-09-30) — all four
  peak-skin-dose readouts (sidebar, Results single-exam metric, aggregate
  metric, per-exam accordion) now share one band helper
  (`gui/dose_severity.py`): grey "pending" before a run (the misleading
  `PSD: 0.00 mGy` placeholder is now `PSD: —`), green below 5000 mGy, yellow
  from 5000 to just under 10000, red at 10000 and above — edges live in named
  constants. Colour is never the only carrier: each banded readout carries a
  band-keyed Material symbol and a tooltip naming the band and its range, so
  the bands stay readable with colour-vision deficiencies. Also an
  accessibility fix: the old `text-aurora-purple` readouts measured 2.44:1 on
  the near-black background, failing WCAG AA even for large text; all four new
  tokens clear AA for normal text. Design:
  `dev-docs/plans/archive/PSD_SEVERITY_COLOR_CODING_PLAN.md`.
- **Intended-use notice on the Results tab and in every export** (2026-09-27) —
  the Results tab now keeps a short line that GUISkinDose is not FDA-cleared
  and that a qualified medical physicist or physician must review skin dose
  estimates. It stays visible even after the welcome dialog is dismissed. The
  rich report (XLSX, PDF, HTML, DOCX) states the full notice in its header.
  The dict/JSON calculation output (GUI JSON export, `main()`, and CLI
  multi-file output) gains an additive top-level `intended_use` field. Exported
  dose-map images (HTML, PNG, and the rich report's embedded views) show the
  short notice in the corner.
- **Intended-use disclaimer at startup and in the docs** (2026-09-27) — the
  GUI's welcome dialog now opens with a notice that GUISkinDose is not
  FDA-cleared or otherwise certified as a medical device, and that qualified
  medical physicists and physicians are responsible for reviewing its inputs
  and outputs and evaluating patient skin dose. The same notice now heads the
  documentation site and the "What is GUISkinDose?" page. Installs that
  already turned off the welcome dialog see it once more after upgrading, so
  the notice is shown at least once.
- **Reproducible run configuration (settings export/import)** (2026-09-24) —
  the Settings tab can save the full GUI run state (settings, normalization
  profiles, phantom geometry, corrections, per-exam offsets) as a versioned
  JSON document and load it back to reproduce a run exactly. Source
  identifiers are redacted by default behind an explicit opt-in checkbox;
  file mismatches warn loudly without touching the live session; tabular
  inputs re-parse before per-exam offsets are restored; unknown future keys
  survive re-export. Programmatic API: `PyskindoseSettings.to_settings_dict()`
  / `to_json()`. Design: `dev-docs/plans/archive/SETTINGS_EXPORT_PLAN.md`.

- **Rotational coverage envelope (estimate-grade)** (2026-09-22) — events
  detected as rotational are evaluated as conditional upper coverage
  envelopes (full event kerma per candidate pose, cellwise maximum kept)
  instead of silently collapsing to one static pose; `rotational_handling`
  setting (`coverage`/`static`, `scenarios` deferred), pre-calculation
  prompt, handling ledger in outputs, and methodology disclosures. Design:
  `dev-docs/plans/ROTATIONAL_COVERAGE_ENVELOPE_PLAN.md`. Exports carry the
  handling ledger and methodology (DOCX/XLSX sections, dict/JSON fields);
  the Results tab shows a handling badge.

### Changed

- **Kerma-meter settings unified; `mode` and `prompt_at_calc` replaced** (2026-10-06) — correction factors
  now resolve as manual entry, then calibration file, then default factor, and a set file always loads. The
  exclusive `mode` setting (`file` / `prompt`) is deprecated: it still loads from settings files and the
  `--kerma-meter-correction-mode` flag still parses, with a deprecation warning, and `prompt` maps to the new
  `ask_for_missing` setting (default on, "Ask for missing correction factors" in the Corrections tab). `ask_for_missing`
  replaces `prompt_at_calc`; a legacy `prompt_at_calc: true` maps to it, `false` was the old default and is
  ignored. `mode` and `prompt_at_calc` are no longer written. "Don't ask again until the loaded data changes"
  suppresses the dialog for the session.
- **Radimetrics biplane exports are split into tube A and tube B events** (2026-10-06) — when a Radimetrics
  file carries per-plane `Reference Point Dose (A)` / `(B)` columns, each total-kerma row is replaced by a
  `Plane A` and a `Plane B` event whose kerma sums to the original total (previously only the total was read
  and every event looked like one tube); rows with kerma on one plane only become a single event of that plane.
  Rows that cannot be split keep a valid plane code from the export. Real exports put each event on one plane (the other plane cell is blank), so they load as one event per row on that plane; the both-planes-filled split is defensive. A biplane export without a plane column now resolves to an unknown
  tube instead of `Single Plane`. Single-plane Radimetrics exports are unchanged. Details:
  [dev-docs/INPUT_DATA_FLOW_AND_OFFSETS.md](dev-docs/INPUT_DATA_FLOW_AND_OFFSETS.md).

- **Rotational events now report candidate-level progress** (2026-10-02) —
  Phase 3 of the envelope performance plan: a long rotational event advances
  the progress bar as its candidate poses complete (fractional per-candidate
  advances throttled to ~50 updates per event, snapped to the exact
  finished-event count at every event boundary so the count never drifts; the
  static path keeps its single per-event update). The CLI counter stays
  integer on both the terminal and notebook bars (`0/10` mid-event, `3/10` at
  boundaries; the percentage still tracks sub-event progress), and the GUI label reads
  `Event k / total` at boundaries with a `(rotational poses NN%)` suffix
  mid-event. No dose change: both committed goldens pass untouched. Design:
  `dev-docs/plans/archive/ROTATIONAL_ENVELOPE_PERFORMANCE_PLAN.md` (§3.1).
- **Rotational candidate dedup is O(N), semantics unchanged** (2026-10-02) —
  Phase 3 of the envelope performance plan: `_deduplicate` uses a wrap-around
  spatial hash that tiles the circle exactly instead of the O(N²) pairwise
  scan — measured ~0.52 s -> ~0.005 s on a 4954-pose coupled domain — while
  remaining an exact pairwise-tolerance test (NOT the lossy quantized-key
  variant the plan offered; a frozen copy of the old loop is kept as an
  oracle in the dedup unit tests, including a 0/360-seam regression case).
  No dose change: both committed goldens pass untouched. Design:
  `dev-docs/plans/archive/ROTATIONAL_ENVELOPE_PERFORMANCE_PLAN.md` (§3.1).
- **Rotational coverage envelopes are a further ~1.5x faster, bit-identical**
  (2026-10-02) — Phase 2 of the envelope performance plan: the six beam
  scalars a geometry needs are resolved once per event into a frozen record
  instead of re-read from the event table for every candidate pose, and the
  four beam-face normals are built with one batched cross product instead of
  four scalar calls. Measured 0.175 s -> 0.119 s (-32%) for a 360-pose
  cylinder-phantom envelope; `max |before - after|` dose map is exactly zero
  and both committed goldens pass without regeneration. `Beam`'s existing
  `Beam(data_norm=..., event=...)` constructor is unchanged and still the
  public surface; the new `BeamGeometryInputs` / `Beam.from_inputs` sit
  beside it and are deliberately not exported from the package root.
  Design: `dev-docs/plans/archive/ROTATIONAL_ENVELOPE_PERFORMANCE_PLAN.md` (§2).
- **Rotational coverage envelopes are ~8x faster, bit-identical** (2026-10-01)
  — Phase 1 of the envelope performance plan: phantoms are positioned once
  per rotational event instead of once per candidate pose (with a
  once-per-event pose-invariant guard), hit masks travel as boolean ndarrays
  in the hot loop, `scale_field_area` and the entrance-cell filter are
  vectorized, envelope bookkeeping (union fold, hit counts, cellwise maximum)
  is vectorized with an in-place fold, the candidate frame is built once per
  event, and `k_med` lookups are memoized per (kVp, HVL, snapped field side
  length) for the packaged source — explicit databases are read on every
  call, since their content can change on disk at the same path between
  calls — with source-resolution warnings deliberately kept
  outside the memo so a suppressed candidate pass cannot swallow a later
  warning. Measured 1.442 s -> ~0.17-0.18 s for a 360-pose cylinder-phantom
  envelope (~8.3x; the plan's 19x headline was measured on a 41k-cell human
  phantom); `max |before - after|` dose map is exactly zero on the generating
  platform, gated by a new committed rotational-envelope golden (cylinder, so
  the entrance filter actually executes) alongside the existing static golden,
  both passing without regeneration. The rotational chain was never bit-portable
  across BLAS flavours — measured: even the pre-Phase-1 code drifts 1-2 ulps in
  ~0.5% of cells off the generating platform (50 cells CI Ubuntu, 19 Windows,
  48 in a Linux container probe of the old code), through BLAS-backed steps
  Phase 1 did not touch — so that golden pins the integer counts and the
  published list/bool contracts exactly, and bounds the dose values and
  psd/sum scalars at rtol=1e-12 with atol=0 (a hit flip is a 0 <-> dose or
  full-contribution change and always fails; the measured floor of the
  smallest real regression is ~7.5e-6 relative, the BLAS drift ~1e-15), while
  the static golden stays bit-exact everywhere. No default, contract, disclosure
  field, candidate
  domain, or aggregation rule changed; `angular_step_deg` stays 1.0. Design:
  `dev-docs/plans/archive/ROTATIONAL_ENVELOPE_PERFORMANCE_PLAN.md` (Phase 2, hoisting
  `Beam`'s per-event scalars, follows in its own PR).

### Fixed

- **Real-world RDSRs no longer crash normalization with raw pandas errors** (2026-10-08) — reports that leave out
  required geometry, contain no irradiation events, or report a quantity twice with different values now end in one
  clear message listing what is missing and in how many events, in both the GUI and the CLI. GUISkinDose still does
  not guess missing geometry. Reference-point dose in mGy and distances in cm or m are now converted. A value
  repeated within one event is used once when every copy agrees. Zero-dose events that lack geometry are dropped,
  since they add no dose. Found by surveying OpenREM's upstream RF test files (none vendored): a Philips Azurion
  report now calculates end to end, and the others name their missing data.

- **Fixes from the manual smoke run** (2026-10-07) — after results are invalidated or a new file is loaded, the
  single-exam Results tab now shows `—` for Total Air Kerma, Events, DAP and fluoro time and clears the per-event
  correction table, instead of keeping the previous run's numbers. Multi-exam reports no longer print "Exam Exam
  1" in headings. `--input-preview-only` now honours `--plane-code-map`. The Results text for a tube with no
  correction factor reads "CF not applied" once.

- **Clearer audit lines in reports** (2026-10-07) — the import warning no longer lists columns the adapter does
  use (the Radimetrics per-plane dose columns, the plane-code column, and the procedure DAP total) as ignored. The
  report's plane-identity rows are labelled as the coded (CID 10003) identity, and a new "Tube identity used"
  row shows the A / B / single / unknown counts the dose calculation actually used, so tabular exports no longer
  read as if tube identity failed. The Radimetrics per-plane columns are listed as ignored when the split does not
  run (plane B empty everywhere), the `PlaneCode` plane column is recognised, and a non-numeric per-plane dose
  cell (for example `n/a`) is no longer treated as zero. An exam whose default calibration period was accepted in
  the dialog no longer logs the "unselected period" warning.

- **Sidebar peak skin dose clears when results are invalidated** (2026-10-07) — changing a correction factor in
  the kerma-meter dialog, or any Settings or Corrections control that resets results (for example the
  transmission mode), now also returns the left sidebar status to "PSD: —" instead of leaving the old value
  until the next calculation. The kerma-meter dialog shows equipment names in their original spelling.

- **Review fixes for the CLI and the kerma-meter dialog** (2026-10-07) — a multi-exam tabular run now prints the
  structured, privacy-safe result (no source file names), and multi-file runs honour `--aggregate` through the
  same printer. A `--settings` string that is not a JSON object is treated as a path and gives a clean
  not-found error. In the dialog, rows that follow an earlier exam (and calibration periods) are no longer
  copied into independent entries on Confirm, so they keep following after reopening; a default row confirmed
  without a change is remembered as answered instead of stored as a factor, so a calibration file row added
  later still wins. `settings.estimate_k_tab = ...` assignment works again (with the deprecation warning), and a
  `calibration_date` in a settings dict is validated as an ISO date.

- **CLI fixes found by smoke-testing** (2026-10-07) — `--settings` now reads the settings file (the path was
  silently ignored and the example settings were used). `python -m guiskindose` and the console script now apply
  the kerma-meter flags (including `--kerma-meter-calibration-date`) and `--plane-code-map`, as
  `python -m guiskindose.main` already did. A single-file run can print its full result with the new
  `--output-format json` (or `dict`).

- **Kerma-meter dialog review fixes** (2026-10-06) — confirming changed factors, units, or calibration periods
  now clears earlier calculation results, so a stale peak skin dose or export cannot stay active (an unchanged
  confirm keeps them). A calibration file with dated rows now opens the dialog at load even when every factor is
  covered, so the period is chosen deliberately. The per-exam unit chooser stays available after a unit is
  chosen (pre-selected, clearable), including when reopened from Settings.

- **Coordinate-frame note no longer runs off narrow dose maps** (2026-09-27)
  — the bottom-left note on 3D plots ended with a ~100-character line that
  ran past the right edge and under the colorbar in narrow views. Plotly never
  wraps annotation text, so that line is now split into two short ones and the
  note uses a 10 px font.
- **GUI launch URL only auto-opens on the real GUI server** (2026-09-26) —
  before opening the token URL, the launcher checked that the port returned
  the GUI's public "forbidden" page, which any local program could copy. It
  now sends a random challenge that only the running GUI can answer, using a
  per-launch key that never leaves the process. After token login, the
  redirect can no longer be turned into a `//other-host` link that leaves
  loopback.
- **Float-equality checks in dose validation and rotational paths** (2026-09-25) —
  `check_support_transmission()` now builds its zero-row advisory from the same
  `<= 0` test the runtime uses to neutralize values, instead of float `== 0.0`
  (negatives remain hard errors). `_path_labels()` treated a wrapped displacement as a half turn only on
  exact `== 180.0`, which float drift can miss; it now keeps both signed directions
  within `1e-9` degrees (the conservative envelope choice). Flagged by local
  SonarQube as major bugs (S1244); no numerical change on well-formed inputs.
- **RDSR parser fail-soft on malformed inputs** (2026-09-22) — two upstream
  OpenREM patterns crashed `rdsr_parser` outright: a missing top-level
  `Manufacturer` or `ManufacturerModelName` (`AttributeError`) and valueless
  `MeasuredValueSequence`/units (`IndexError`). Both top-level tags now read
  `None` when absent and empty value sequences record `None` without
  overwriting a populated value from a duplicate content item, with synthetic
  regression tests (no fixture vendoring). Numerical results on parseable
  files are unchanged.
- **GUI default-port fallback** (2026-09-26) — launching while another app
  held port 8765 failed with "address already in use". Without `--port`, the
  GUI now tries 8766-8774 and then an OS-assigned port, and prints the port it
  chose. It still binds only to 127.0.0.1, and the token, Host, and Origin
  checks follow the chosen port. An explicit `--port` is never substituted.
- **GUI `--port` flag** (2026-09-22) — the loopback port was fixed at 8765
  with no override. `--port <n>` selects a loopback port, `--port 0` takes
  an OS-assigned free port (printed in the console launch URL); the token,
  Host, and Origin controls are scoped to the effective port. Default stays
  8765 so bookmarks and docs survive.
- **GUI works from non-editable installs** (2026-09-22) — in-app copy
  (`copy_text()`, including the onboarding privacy notice and every help
  tooltip) was read from `dev-docs/ui_copy.json`, which never ships in
  wheels, so a `pip`-installed GUI raised `FileNotFoundError` on every page.
  The catalog is now mirrored into the package (`scripts/sync_ui_copy.py`,
  enforced by pre-commit + CI) and read from the installed copy with repo
  fallback. Proven with a wheel-install reproduction.

### Security

- **Repository scripts refuse paths outside the checkout** (2026-09-26) —
  `scripts/check_sonar_freshness.py --state` now rejects a path outside the
  repository, and `scripts/sync_ui_copy.py` no longer accepts `--repo-root`
  (it always mirrors within its own checkout). The GUI's bundled icon font
  also declares a generic fallback family.

- **Per-launch token + Host/Origin enforcement for the GUI** (2026-09-22) —
  browser mode prints a launch URL (random per-launch token, valid until
  restart, bootstrapping an `HttpOnly; SameSite=Strict` session cookie
  required on HTTP and websocket traffic) and enforces strict Host
  validation plus Origin checks on websockets and cross-site requests,
  closing DNS-rebinding and drive-by vectors; the browser auto-opens the
  launch URL instead of the bare address. Native mode keeps Host/Origin
  checks without the token. Stale tabs and old URLs stop working after each
  restart. See `src/guiskindose/gui/loopback_security.py`.
- **Bundled icon font; no third-party requests** (2026-09-22) — the GUI served
  its Material Symbols icon font from Google Fonts on every fresh page load
  (IP + `Referer` to Google, broken icons on air-gapped networks). The font
  (Apache 2.0, attributed in-package) is now vendored under
  `gui/static/fonts/` and served locally; a regression test pins the absence
  of remote font URLs.
- **GUI refuses non-loopback bindings** (2026-09-22) — the GUI always binds
  `127.0.0.1` and raises `non_loopback_gui_binding_refused` on any other host
  (`localhost` is normalized to the literal, never resolved). The `--host` and
  `--allow-network` CLI flags are removed: there is no LAN/remote mode. Anyone
  on the same machine can still reach the port (no authentication), so shared
  workstations need their own access story — see README "Privacy / network".

### Changed

- **Packaged correction data by default; explicit opt-in for custom databases**
  (2026-09-18) — correction lookup now reads the packaged CSVs with no working-
  directory writes, and an implicitly present root/CWD `corrections.db` is
  ignored (warned once, not loaded). Users with an intentional custom database
  must point `corrections_db_path` at it explicitly (absolute path preferred;
  relative paths warn); it is validated read-only and fails closed on drift.
  Exports now record a source descriptor plus hash instead of a raw filesystem
  path, and `RICH_EXPORT_SCHEMA_VERSION` is 2. Numerical results are unchanged.
  Detail in `dev-docs/MAINTENANCE_LOG.md`.

### Added

- **Correction-data manifest** (2026-09-18) — new machine-readable
  `src/guiskindose/table_data/correction_data_manifest.json` inventorying every
  correction CSV (schema, units, ranges, runtime consumer, provenance with
  explicit unknowns, SHA-256 hashes), shipped in the wheel. Upstream-inherited
  equipment/site identifiers in `device_info.csv` are replaced with
  obviously-synthetic tokens (pad thickness and all other values unchanged).
  No calculation behavior changes. Detail in `dev-docs/MAINTENANCE_LOG.md`.

- **PyData Sphinx Theme** (2026-09-11) — user docs restyle per the [tooling
  decision](dev-docs/assessments/DOCUMENTATION_TOOLING_DECISION_2026-09-11.md):
  `docs/source/conf.py` uses `pydata_sphinx_theme` (stale `sphinx_rtd_theme`
  extension entry removed), `pydata-sphinx-theme` added to the `docs` extra
  (`sphinx-rtd-theme` retained as fallback), `uv.lock` updated. Verified with a
  local Sphinx build (theme assets render; the 21 warnings and the
  getting-started notebook execution failure are pre-existing and unchanged).

- **PSD algorithm flow diagrams** (2026-09-11) — `dev-docs/PSD_CALCULATION_ALGORITHM.md`
  gains a Flow diagram section (Mermaid flowchart + sequence diagram, node labels
  naming the real modules), pinned by a `test_flow_diagrams_present` invariant.
  This supersedes the prior entry's "flow-diagram item remains open" note.

- **Canonical PSD calculation algorithm doc** (2026-09-10) — new
  `dev-docs/PSD_CALCULATION_ALGORITHM.md` describing the dose pipeline in
  execution order (events → transforms/offsets → corrections → projection →
  accumulation → PSD), with an implementation-deviations section and a
  machine-checked companion test (`tests/unittests/test_psd_algorithm_doc.py`).
  Registered in `dev-docs/index.md`, the harness source-of-truth map,
  `AGENTS.md`, and `feature_doc_matrix.json` (`psd_algorithm`); short pointer
  added to the user guide. The PSD flow-diagram item in `TO_DO.md` remains open.

- **Plan 1 archive** (2026-09-10) — `CORRECTION_SAFETY_AND_TUBE_IDENTITY_PLAN.md`
  is completed and moved to `dev-docs/plans/archive/`. All remaining closure
  items (plane-identity audit/export parity, structured `k_tab` invalid-source
  status, pre-calc match preview) landed in prior chunks. Next up is
  `CORRECTION_DATA_PACKAGING_AND_PROVENANCE_PLAN.md`. Updated `dev-docs/index.md`,
  `TO_DO.md`, `MAINTENANCE_LOG.md`, and cross-plan links.

- **Structured per-event `k_tab` lookup status** (2026-09-10) — `calculate_k_tab()`
  now returns a `KTabResult` dataclass with `.values` and `.statuses` instead of a
  plain list (call sites that assumed a bare ``list[float]`` must use ``.values``;
  ``len`` / indexing still work). Status vocabulary: `estimated`, `exact`,
  `interpolated`, `clamped`, `no_device`, `invalid_inherited`. The logger warnings
  are preserved unchanged. Statuses are carried through `calculate_dose` into
  dict/JSON exports (`corrections.table_statuses` and `events.k_tab_statuses`,
  additive, `EXPORT_SCHEMA_VERSION` unchanged) and rich-export settings sections
  (HTML/DOCX/PDF/XLSX). The Calculate tab shows a compact `k_tab:` count summary
  after a successful run (reads nested `events.k_tab_statuses` / multi-exam
  outputs) and a Measured/Estimated dry-run preview before the first calculation
  (cached; `emit_warnings=False`).

- **Normalized frame plane-identity audit fields** (2026-09-09) —
  ``acquisition_plane_source_kind`` (``dicom_cid`` / ``dicom_code`` /
  ``tabular_raw_code`` / ``meaning_only`` / ``none``) and ``acquisition_plane_resolution``
  (``code-backed`` / ``inferred`` / ``ambiguous`` reserved / ``unknown``).
  ``dicom_code`` means a DICOM CodeValue is present but not DCM-CID-backed (not
  ``meaning_only``). Tabular CID-looking integers are ``inferred`` only when they
  resolve; missing or unmapped raw codes and blank meanings fall back per-row.
  Dose math, ``k_tab`` lookup, and legacy ``acquisition_plane`` are unchanged.

- **Plane-identity audit fields surfaced in API/dict/JSON export and rich export** (2026-09-10) —
  ``acquisition_plane_source_kind``, ``acquisition_plane_resolution``, and
  ``acquisition_plane_canonical`` are now included in ``events`` dict/JSON output
  (additive, ``EXPORT_SCHEMA_VERSION`` unchanged) and in the rich report
  ``ExamSection.plane_identity_audit`` (rendered in HTML/DOCX/PDF/XLSX settings).
  Missing normalized columns degrade safely to empty lists / ``"unknown"``. The
  Calculate tab also shows a compact plane-identity audit line with per-kind /
  per-resolution counts.

### Fixed

- **Correction-data distribution proof (Phase D)** (2026-09-19) — the
  packaged-correction-data behavior is now proven from a real installed
  distribution: wheel/sdist content assertions pin every runtime lookup CSV
  plus the manifest, and new `scripts/verify_distribution.py` installs the
  wheel into a hermetic venv and reproduces checkout results (PSD, dose sum,
  air kerma, events) with no working-directory writes, ignored sentinel DB,
  and leak-free exports in packaged and explicit-SQLite modes. No behavior
  changes. Detail in `dev-docs/MAINTENANCE_LOG.md`.

- **Plot modes no longer raise in HTML output format** (2026-09-18) —
  `plot_setup` / `plot_event` / `plot_procedure` with the default `html` format
  returned no output by design but raised `RuntimeError` (regression from
  June, breaking the getting-started notebook). Only dose modes with genuinely
  missing output still raise. Detail in `dev-docs/MAINTENANCE_LOG.md`.

- **Correction-data docstring/comment accuracy follow-ups** (2026-09-18) —
  validator module docstring reflects Phase B runtime wiring, the test-suite
  artifact comment matches the packaged-data default, and the manifest
  description no longer references the removed SQLite bootstrap. No behavior
  changes.

- **Same-PR TO_DO cleanup enforcement** (2026-09-15) — backlog lifecycle is
  now part of the PR Definition of Done (remove completed items in the same
  PR, not post-merge); new advisory pre-push reminder flags open items
  touching branch files. Detail in `dev-docs/MAINTENANCE_LOG.md`.

- **Data tab RAW view no longer crashes socket serialization** (2026-09-15) —
  the parsed pre-normalization frame carries pydicom natives (``DSdecimal``,
  ``PersonName``), ``Timestamp``, numpy scalars, and nested tuples that
  ``DataFrame.to_dict("records")`` passes through to NiceGUI's orjson emit,
  raising ``TypeError`` on every refresh. Rows are now coerced at the boundary
  (``to_json_safe_records``): numbers stay numeric so sortable columns keep
  sorting, everything else becomes text or ``null``. Pinned by premise-guarded
  unit tests plus a boundary regression test.

- **GUI launcher robustness** (2026-09-13) — `run_gui.sh` / `run_gui.bat`
  hardening: every interactive branch reaches the mode prompt or exits with an
  intentional code (no silent `set -e` deaths); skip-install exits 0 with a
  rerun hint on both launchers; a broken `.venv` errors with a delete-and-rerun
  hint instead of silently falling back; a failed app launch exits nonzero; a
  good `.venv` is never rejected over an older system interpreter; garbage
  version output is rejected loudly; install menus reject invalid choices
  instead of silently installing, and interpreter startup is probed before any
  `.venv` binary is accepted. Covered by
  `tests/unittests/test_launchers.py` (static pins plus executable Windows
  branch tests).

- **Opus whole-branch review follow-ups** (2026-09-10) — Calculate `k_tab`
  preview catches all exceptions (not only `ValueError`) so NiceGUI bindings
  cannot freeze; preview uses `emit_warnings=False` instead of a process-global
  logger level; fingerprint uses `input_revision`; plane-identity audit text is
  cached; DICOM CodeValue with non-DCM scheme is `dicom_code` (not
  `meaning_only`); rich-export writers render plane-identity and `k_tab` status
  counts; `k_tab_statuses` length is validated; glossary terms added; CHANGELOG
  indent nit fixed; MAINTENANCE_LOG Unreleased headings consolidated.

- **Calculate `k_tab` preview cache + quiet dry-run** (2026-09-10) — pre-calc
  status summary no longer re-reads the corrections DB or re-emits
  `guiskindose.corrections` warnings on every NiceGUI `bind_text_from` refresh;
  invalid estimated `k_tab_val` shows a safe label instead of raising in the UI
  binding. Dict/JSON `EventOutput` plane-identity columns now `fillna("unknown")`
  like the rich export. Duplicate Unreleased `### Added` headings merged.

- **Settings and Calculate Fallback badge visibility** — both tabs now bind the
  "Default profile active" badge to non-empty `state.normalization_warnings`
  (same pattern as the Upload tab) instead of global `normalization_method ==
  "Fallback"`. Multi-exam remove no longer leaves stale badges when a Matched
  exam is removed while Fallback warnings remain. `restore_globals_from_exam_meta`
  now restores `normalization_method` from the sole remaining exam meta for
  defense in depth.

- **Measured `k_tab` exact-match duplicate rows warn once** — when the attenuation
  table contains multiple rows matching the same `(model, plane, kVp, Cu, Al)`,
  `calculate_k_tab()` emits a single `logger.warning` with the duplicate count
  and continues to use the first row (`iloc[0]`) so unique-row behavior is
  unchanged. Unique exact matches are unaffected.

- CodeRabbit follow-ups on correction-safety PR (2026-09-09) — inherited
  ``k_tab`` coercion treats non-numeric table cells as warned-neutral ``1.0``;
  GE-family Geometry notices use a manufacturer allow-list (not substring
  ``"ge"``) and honor the explicit ``normalization_method`` argument; DoseTrack
  ``plane_code_map`` rejects duplicate integer codes (e.g. ``1`` / ``01``);
  kerma-meter CF tables reject empty/unrecognized tube labels at load;
  DICOM plane canonicalization requires coding scheme ``DCM``; removing an exam
  refreshes normalization warning banners. Docstrings / ``FEATURE_INVENTORY`` /
  ``CODEBASE_OVERVIEW`` now state when measured ``k_tab`` runs, that Allura
  Plane B zeros are neutralized, and that transmission applies only to
  table-hit cells (RDSR and tabular share the path after normalization).
  Review nits: shared ``is_ge_manufacturer()`` helper; JSON plane-map duplicate
  coverage; direct ``_coerce_inherited_transmission`` tests; remove-exam warning
  refresh coverage. Upload normalization alert visibility binds to non-empty
  ``normalization_warnings`` (not global ``normalization_method``) so multi-exam
  Fallback warnings stay visible after Matched exams are removed. CodeQL: use ``backward=bool`` for the visibility binding.
  Muse review follow-ups: Geometry vendor notice prefers the active exam's
  ``normalization_method``; Upload alert joins all normalization warnings;
  ``plane_code_map`` reports non-integer codes clearly; DoseTrack partial maps
  list missing vs provided codes; Philips Geometry notices use
  ``is_philips_manufacturer`` allow-list. Dots3 nits: ``plane_code_map`` accepts
  decimal integers only; DoseTrack warns on mixed Single+biplane CID subsets;
  tabular raw-code canonical audit gap tracked for Plan 1 archive leftovers.
  CodeRabbit: JSON ``plane_code_map`` rejects duplicate object member names via
  ``object_pairs_hook`` (``json.loads`` would otherwise keep the last value).

- **Invalid patient-support transmission no longer silently zeroes or inflates dose**
  (2026-09-09) — ``calculate_k_tab()`` now validates transmission factors. Explicit
  ``estimate_k_tab`` / ``k_tab_val`` values must be finite and in ``(0, 1]`` or
  calculation raises ``ValueError``. Invalid inherited table-lookup values
  (including Allura Clarity Plane B zeros) fall back to warned-neutral ``1.0``
  with a privacy-safe event-index warning. The Settings slider lower bound is
  ``0.01`` so users cannot select ``0.0``.

- **Ambiguous tube identity no longer silently selects a real single-plane calibration**
  (2026-09-09) — ``normalize_tube()`` now returns ``"unknown"`` for unrecognized
  acquisition-plane text instead of silently mapping to ``"single"``. Kerma-meter
  correction resolution treats ``"unknown"`` as unresolved and falls back to
  ``default_factor``, so ambiguous input can never silently apply a real
  single-tube CF. DICOM CID 10003 tube codes (113620 A, 113621 B, 113622 single)
  are preserved additively during parse and normalized into a new
  ``acquisition_plane_canonical`` column without rewriting the legacy
  ``acquisition_plane`` column that ``_match_device_rows`` compares verbatim
  against the CSV. DoseTrack plane-code normalization now maps CID 10003 codes
  directly and raises ``ValueError`` for 1–2 unknown integer codes instead of
  silently inferring A/B from sort order; provide an explicit map via settings
  ``dosetrack_plane_code_map`` or CLI ``--plane-code-map`` (e.g.
  ``1:Single Plane`` or ``1:Plane A,2:Plane B``). 3+ distinct codes retain the
  existing hard error.

- **Unmatched scanner identity is now shown correctly in Upload and Geometry warnings**
  (2026-09-09) — the GUI retains the actual input ``ManufacturerModelName``
  separately from the matched normalization profile. Fallback warnings name the
  real unmatched scanner and identify the active profile as Default. In multi-exam
  mode, each exam's fallback status is attributed per-exam. The Calculate tab
  summary shows the selected normalization profile, table origin offsets, and
  estimated-vs-measured patient-support transmission status before calculation
  (per-event table-lookup match/fallback preview remains open). GE/Philips-family
  input that falls back to Default no longer claims vendor auto-axis handling was
  applied; the Geometry notice says Default is active and GE Tx/Tz auto-swap (or
  Philips offsets) were not applied. Kerma-meter tube resolution prefers
  CID-backed ``acquisition_plane_canonical`` when present, otherwise the legacy
  meaning string.

- **Geometry exam switch left stale dose results after a pending table-origin commit**
  (2026-09-06) — switching the selected exam now calls ``reset_results()`` when a staged
  table-origin transform is committed for the previous exam, matching the debounced-render
  and calculate paths so the UI no longer shows an outdated dose map.

- **Multi-exam export paired surviving exams with the wrong input after exclusions**
  (2026-09-05) — GUI/CLI export builders indexed ``loaded_exams`` / ``inputs`` by
  position in ``MultiExamResult.exams``. When a middle exam was excluded, later
  successful exams silently received another exam's normalized frame, provenance,
  and transform metadata in the report. Matching now uses the opaque ``Exam N``
   label (original load index). Supersedes conflicted Cursor automation PR #72
   after the ``mypyskindose`` → ``guiskindose`` rename.

- **GUI launcher Python-floor and install-flow fixes** (2026-09-12) —
  ``run_gui.sh`` / ``run_gui.bat`` now enforce Python 3.11+ (matching
  ``requires-python``), re-validate the selected ``.venv`` interpreter so a stale
  venv cannot reach launch, prefer an existing ``.venv`` over an older PATH
  interpreter, exit with rerun instructions on skip-install instead of launching
  an uninstalled module, and qualify install hints with the selected interpreter.
  The install menu now defaults to Core + GUI + Native window (``.[gui-native]``,
  extra native-window dependencies noted) to match the native run default;
  invalid install choices are rejected instead of silently installing native,
  and an executable-but-broken ``.venv`` interpreter routes to the repair hint
  instead of the generic version error on both launchers.

### Changed

- **Terminology: "patient-support transmission factor" replaces informal "k_tab" labels**
  (2026-09-09) — the Settings physics section, Calculate tab summary, results
  correction table, exports, glossary, and feature inventory now use
  "patient-support transmission factor" for the ``k_tab`` correction.
  "Attenuation" is reserved for physical dose reduction; where needed, prose uses
  "transmission correction for attenuation." ``attenuation fraction = 1 -
  transmission factor`` is defined in the glossary. The export label changes from
  "Table (k_tab)" to "Patient-support transmission (k_tab)". The glossary preferred
  term for ``k_tab`` is now "patient-support transmission factor" with "table
  transmission correction" and "table transmission" retained as aliases.

- **Getting-started notebook refresh and safe local launcher (Phase 3.5)** (2026-09-07) — refreshed
  the Python API tutorial for GUISkinDose and current result fields, cleared stale rendered outputs,
  and added `python scripts/open_getting_started_notebook.py`. The launcher opens an ignored local
  notebook copy under `tmp/notebooks/`, so users can run and save interactive results without
  modifying the tracked documentation source; `--reset` refreshes that local copy deliberately.
  A pre-commit/CI guard rejects stored outputs or execution counts in the canonical notebook.

- **In-app help accuracy (Phase 3 cross-check)** (2026-09-06) — corrected Upload, Geometry,
  Calculate, Results, Settings positioning, kerma-meter, and below-floor kVp help pages where
  prose drifted from current GUI behavior (coordinate toggle scope, example auto-load, 1-based event
  stepper, table-origin metadata key names, below-floor kVp setting name, dose-map dialog sizing,
  kerma corrected vs uncorrected display). Aligned help-token regression test with actual setting
  names. FEATURE_INVENTORY §9.5 dose-map dialog wording aligned with Results UI. Sphinx user docs
  (`install`, `user_guide`, `description`, `contribute`, `background`) refreshed for GUISkinDose
  product identity while preserving PySkinDose upstream attribution where appropriate.
  README CLI flags section; LICENSE_COMPLIANCE demo-mesh path corrected; README and
  privacy policy logging/network examples aligned with `configure_logging()` and
  `--allow-network` behavior. Native GUI file logging tracked in `TO_DO.md` (optional
  implementation). Phase 3 §5 dev-docs pass: `INPUT_SCHEMA_DETECTION.md` margin wording aligned
  with `registry.py`; `VENDOR_COORDINATE_SYSTEMS.md` separates shipped GUI coordinate toggles
  from backlog `TabularImportOptions`/CLI flags (gap filed in `TO_DO.md`). No calculation or UI
  behavior change.

- **Public docstring coverage under `src/guiskindose/` (maintainer-facing)** (2026-09-06) —
  Phase 2 of the documentation-assessment plan adds module and public-symbol docstrings
  across settings, pipeline, plotting, and GUI modules (175 gaps closed; inventory now
  reports zero missing). No end-user behavior change.
- **Added docstring inventory tooling (maintainer-facing)** (2026-09-06) — new advisory
  `scripts/check_docstring_inventory.py` reports public symbols under `src/` missing
  docstrings, backing the phased documentation-assessment sweep. No end-user behavior change.
- **GitHub repository renamed to `GUISkinDose`** (2026-09-04) — the fork (still `rvbCMTS/PySkinDose` upstream)
  and the SonarCloud project (key flipped automatically) now carry the product name. Live URLs, `pyproject.toml`
  `[project.urls]`, `CITATION.cff`, community files, issue templates, the changelog footer links, and
  `sonar-project.properties` now point at `github.com/kgrizz-git/GUISkinDose` /
  `kgrizz-git_GUISkinDose`; the stale-brand gate rejects the old live URLs/keys instead of allowlisting them.
  Old GitHub links keep working via redirects. Historical `[25.x]` changelog prose and upstream links are unchanged.

## [1.0.0] - 2026-09-03

> **Identity lock:** `pyproject.toml` is `guiskindose` **`1.0.0`**. This is a new
> distribution identity, formerly MyPySkinDose `25.2.0` / a fork of PySkinDose.
> Historical sections through `[25.2.0]` below remain MyPySkinDose history.

### Added

### Fixed

- **GHSA-763m-79hh-57f2 / GHSA-23w6-3w8w-8484 / GHSA-jp53-mhqp-8xcg: bumped core `pypdf`** (2026-09-01) —
  raised the minimum to `pypdf>=6.16.1` so the lockfile no longer pins the vulnerable `6.15.0`
  (resolved `6.16.2`).
  Privacy admission uses `pypdf` to parse PDFs (`PdfReader`, text/metadata/attachments); runtime
  export PDFs still use reportlab. The pin is project-visible in `pyproject.toml` and survives
  future `uv lock --upgrade` runs.

- **GHSA-8423-8fgw-73vq / GHSA-wwv5-g3v4-889x / GHSA-mpf4-983q-p7j4: bumped transitive `tornado`**
  (2026-09-01) — added explicit `tornado>=6.5.8` to the `docs` and `notebooks` extras (pulled by
  `ipykernel` / JupyterLab, not the NiceGUI GUI server) so the lockfile no longer pins `6.5.7`.
  The pin is project-visible in `pyproject.toml` and survives future `uv lock --upgrade` runs.

- **PYSEC-2026-3726 / GHSA-vp2x-qp44-57v7: bumped transitive dev-only `nltk`** (2026-08-30) — added
  explicit `nltk>=3.10.3` minimum-version constraint to `[project.optional-dependencies].dev` so the
  lockfile no longer pins the vulnerable `3.10.0` (transitive via `safety`; `3.10.2` remains vulnerable).
  The pin is project-visible in `pyproject.toml` and survives future `uv lock --upgrade` runs.
  Superseded in this release: `safety` was removed from the dev extra on 2026-09-03, taking `nltk` and
  the pin with it (see `### Removed` below).

- **Basedpyright `corrections.py` type error** (2026-08-30) — replaced
  `min(fsl_tab, key=lambda x: abs(x - fsl_mean))` with an `np.argmin` idiom
  to eliminate a `SupportsAbs` typing friction between `numpy.floating` and
  stdlib `abs()`. Semantically identical; no behavior change.

### Changed

- **GHSA-8mgp-746c-j5xp / CVE-2026-81726: `nltk` still unpatched** (2026-09-02) —
  added `[tool.uv.audit] ignore-until-fixed` for the new model-artifact pathsec bypass
  in transitive dev-only `nltk` 3.10.3 (via `safety`). Superseded in this release: `safety` was
  dropped from the dev extra on 2026-09-03, which removed `nltk` — and both the ignore and the
  pin — entirely (see `### Removed` below).

- **Stale-brand CHANGELOG scan tightened** (2026-09-02) — `CHANGELOG.md` is no longer a
  whole-file stale-brand exemption. Unreleased is scanned (rename-prose patterns allowed);
  historical `## [25.` sections remain skipped. Sphinx `docs/source/user/install.md` now
  leads with GitHub install until PyPI exists; `PACKAGE_INSTALL.md` examples use `1.0.0`.
  Dropped leftover `pyskindose.egg-info*` from setuptools `exclude`.

- **First `guiskindose` package version is `1.0.0`** (2026-09-02) — `pyproject.toml`
  `version` and Sphinx `release` set together; `[project.scripts] guiskindose` points at
  `guiskindose.__main__:cli`. `LIVE_PACKAGE_NAME` is `guiskindose` so leftover pre-rename
  brand strings fail CI. Dual-read of `~/.mypyskindose/` and
  `MYPYSKINDOSE_SHOW_DEMO_PHANTOMS` remains. Formerly MyPySkinDose `25.2.0` / a fork of
  PySkinDose.

- **First GUISkinDose version locked at `1.0.0`** (2026-09-02) — new PyPI/import identity,
  not MyPySkinDose `26.0.0`, not a patch on `25.2.0`, and not an imitation of upstream
  PySkinDose. Package `name` was already `guiskindose`; version was `25.2.0` until the
  packaging commit in this PR set `1.0.0`. GitHub Release notes and the `[1.0.0]` changelog
  section must say this was formerly MyPySkinDose `25.2.0` / a fork of PySkinDose. Plan:
  [dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md](dev-docs/plans/archive/GUISKINDOSE_RENAME_PLAN.md).

- **GitHub/Sonar/URL follow-up plan** (2026-09-02) — after the in-repo package rename is on
  `main`, rename the GitHub fork to `GUISkinDose`, then SonarCloud, then live URLs/`origin`.
  Not blocked on PyPI; not part of the mechanical-rename PR. Plan:
  [dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md](dev-docs/plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md).

- **Package directory and import path are `guiskindose`** (2026-09-02) — `git mv src/mypyskindose
  src/guiskindose`; `pyproject.toml` `name` / `packages.find` follow. Version was `25.2.0`
  until the packaging commit in this PR set `1.0.0`. Legacy config reads still use
  `~/.mypyskindose/gui.json` and `.mypyskindose.local.json` when the new files are absent.
  Markdown links and backtick paths that pointed at `src/mypyskindose` now point at
  `src/guiskindose`. User-facing brand (GUI title, CLI description, export `APP_NAME`,
  launchers, Sphinx, install guide, issue templates) is **GUISkinDose** / `guiskindose`.
  Tests now import `guiskindose` so the suite can collect. The console script and
  `LIVE_PACKAGE_NAME = "guiskindose"` landed in later commits of this PR.
  Semgrep rule IDs and live GitHub/Sonar URLs are unchanged.
  Bandit pre-commit `files:` and CI bandit/compileall/coverage now scan `src/guiskindose`.
  Blocking Semgrep `paths.include` filters and `.phi-scanner.yml` HVL exclusions now
  point at `src/guiskindose` (rule IDs stay `mypyskindose-*`). `.phi-scanbaseline`
  `file_path` entries for correction CSVs were path-rewritten; hashes unchanged.

- **GUI config saves now write `~/.guiskindose/gui.json`** (2026-09-02) — `save_gui_config()`
  persists to the new home path (creating the directory as needed). Reads still fall back to
  `~/.mypyskindose/gui.json` when the new file is absent. When both exist, load–modify–save
  (onboarding dismiss, native-window prefs) updates the new file. The legacy directory is not
  deleted.

- **PySkinDoseOutput canonical lowercase API** (2026-08-05) — multi-exam and rich-export
  consumers now use lowercase object attributes (`psd`, `air_kerma`, `dose_map`, correction
  arrays, `events`) plus `patient_export()` and `sparse_hit_indices()`. The former uppercase
  object attributes have been deliberately removed to eliminate case-insensitive field
  collisions. `kerma_meter_correction` and `kerma_corrected` are now normalized to
  `list[float]` after construction; when both are omitted, the object populates unmetered
  defaults. Dict/JSON export keys, values, and schema version are unchanged.
### Fixed

- **AppSec: spreadsheet formula injection via export headers** (2026-08-03) —
  `neutralize_dataframe()` now prefixes dangerous formula characters on column
  names and index labels (not only cell values), so Data-tab CSV/XLSX/TXT exports
  cannot emit live Excel formulas from attacker-controlled tabular headers
  (CWE-1236).
- **AppSec: `human_mesh` path traversal** (2026-08-03) — string mesh stems are
  allow-listed as simple basenames and resolved with `Path.resolve()` +
  `is_relative_to(phantom_data/)`; unknown or escaping stems are rejected before
  STL load (custom meshes remain the trusted tuple form).
- **AppSec: XLSX decompression bomb bypass of upload size cap** (2026-08-03) —
  tabular Excel reads enforce uncompressed ZIP member/total budgets (declared
  sizes plus streamed inflate-byte counts) and a streamed row×column/cell budget
  before full sheet materialization, so a crafted workbook cannot OOM the process
  solely by high compression ratio or forged ZIP size metadata (CWE-409).
- **Below-floor kVp `skip` export length desync** (2026-08-02) — when
  `below_floor_kvp_policy=skip` dropped events inside `calculate_dose`, dict/JSON
  export still passed the pre-skip `data_norm` into `PySkinDoseOutput`. Single-exam
  GUI/API runs raised a Hits length `ValueError`; multi-exam runs caught that error
  and silently omitted the exam from aggregate PSD. `calculate_dose` now returns the
  post-policy event frame as a third value for `analyze_data` / `_process_exam` export
  packaging (no internal `_effective_data_norm` key on the output dict).
- **Below-floor kVp `skip` of all events** (2026-08-03) — dict/JSON export crashed in
  `EventOutput` (`zip(*[])` / event-0 setup beam) when every irradiation event was
  dropped. Empty post-skip frames now export as zero-event results (PSD / air kerma
  0) instead of raising.
- **Multi-exam calculation failure warnings** (2026-08-03) — when one exam raises during
  a multi-exam run, warnings now state that the exam was excluded from the aggregate
  PSD (with exception class), no-output exclusions use distinct wording, Calculate
  reports `N of M` successes, and the Results tab surfaces the run-warning list.
  `MultiExamResult` exposes `exams_attempted` / `exams_excluded` so GUI/export do not
  recompute those counts from warning text. Import / per-exam warnings for excluded
  exams are preserved on the run warning list (they previously dropped because no
  `ExamResult` was created).

### Removed

- **`safety` development dependency removed** (2026-09-03) — dropping unused `safety` from the
  `dev` extra also removes its unpatched transitive `nltk` exposure
  (`GHSA-8mgp-746c-j5xp` / CVE-2026-81726 and the earlier `nltk` pin for PYSEC-2026-3726).
  Dependency auditing continues via `uv audit` and `pip-audit`.

### Changed

- **CLI `--help` corrected** (2026-07-27) — `prog` was still `"PySkinDose"` (upstream name) and
  the description said "Python version 3.8"; now reads `mypyskindose` and "Python 3.11+" with an
  expanded description that lists accepted input types (RDSR, JSON, tabular). Pure user-facing text;
  no behaviour change.

- **Fail-fast CLI export** (2026-07-27) — `run_cli_export` now validates the destination
  (exists / directory / tracked / ignored) via `validate_output_path` *before* the dose
  calculation and report render, so an existing-file/`--force` error returns immediately instead
  of after a full compute. `write_report` still re-validates atomically.
- **PHI-filename name list expanded** (2026-07-27) — grew `phi_filename.name_tokens` from ~132 to
  269 curated given/surname tokens (modern SSA names + distinct US/international surnames), deliberately
  excluding the worst English/code collisions to limit false positives on a blocking gate; the latest
  batch folded in common UK/Indian surnames (e.g. `davies`, `hughes`, `kumar`, `sharma`); verified zero
  collisions across the current tree.
- **PHI-filename accession floor tightened** (2026-07-27) — split the accession structural pattern
  so the abbreviation `acc` requires a 5-digit run (avoids year-tag false positives like `acc-2024`),
  while the unambiguous full word `accession` keeps a 1-digit floor. Documented the deliberate
  decision to scan name tokens over the full path (directory components included) for maximal PHI
  recall in a medical-imaging repo, with `allowlist_patterns` as the org-directory escape hatch.
  Verified still zero hits across the tree.

### Fixed

- **PHI-filename allowlist case-insensitivity** (2026-07-27) — `phi_filename_findings` now matches
  `allowlist_patterns` with `fnmatch.fnmatchcase` over lowercased path and pattern, so exemptions
  are deterministically case-insensitive on every OS (`fnmatch.fnmatch` applied `os.path.normcase`,
  which is case-sensitive on Linux). Reported by CodeRabbit on PR #37.

### Added

- **Kerma-meter correction factors** (2026-07-26) — optional per-(equipment × tube)
  calibration `CF = (real measured dose) / (unit reported dose)` applied to reported
  `K_IRP` before physics corrections. Lookup via CSV/TSV/XLSX/JSON or GUI prompt;
  fail-soft to `default_factor` (1.0). Reported `air_kerma` / `OUTPUT_KEY_KERMA` stay
  backward-compatible; corrected values are additive (`air_kerma_corrected`,
  `kerma_corrected`, `k_meter`). CLI: `--kerma-meter-correction`,
  `--kerma-meter-correction-file`, `--kerma-meter-correction-mode`,
  `--kerma-meter-explicit-label`. When CF is enabled, kerma-weighted export correction
  stats use corrected K_IRP (see footnote in Rich Export corrections section).
- **Fork maintainer community baseline** (2026-07-26) — `CONTRIBUTING.md`,
  `SECURITY.md`, `SUPPORT.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md`,
  `CITATION.cff`, privacy-aware GitHub issue forms, and a PR template. README
  states research/education/QA intended use, **not FDA-cleared**, and that
  physicists/physicians remain responsible for reviewing results and patient-care
  decisions. Issues and Discussions enabled; ideas and submissions welcome there
  (prefer those channels over cold PRs). Private intake for security, privacy
  incidents, and CoC reports is GitHub private vulnerability reporting. See
  `dev-docs/FORK_MAINTAINER_GUIDE.md`.
### Changed

### Security

### Fixed

- **Export kerma-array validation** (2026-07-26) — `PySkinDoseOutput` uses `len(data_norm)` as
  the event count, rejects hits/kerma length mismatches, and requires
  `kerma_meter_correction` / `kerma_corrected` to be both provided or both omitted.
### Added

- **`_reduced_3000t` phantom preview companions** (2026-07-24) — ~3k-face reduced STLs for all
  shipped clinical human meshes (alongside existing `_reduced_1000t`). Settings preview and
  `plot_procedure` prefer `_reduced_3000t` when present; dose still uses the full STL.
  `generate_reduced` default target is 3000 faces. SemVer: **patch** on release (preview assets).

### Changed

- **Settings phantom preview caption** (2026-07-24) — Notes that the panel uses a reduced mesh for
  display speed while dose calculation and Geometry setup/event plots use the full mesh.

### Removed

- **Demo / non-clinical phantoms unshipped** (2026-07-24) — `demo_cosmic_buddha`,
  `demo_ramesses_ii`, and `demo_steamboat_willie` (and reduced companions / NOTICE sidecars)
  removed from `phantom_data/`. Local recovery stash (gitignored) with attribution notes:
  `tmp/phantom_data_demo_stash/README.md`. SemVer: **minor** on release (library surface shrinks).

### Changed

- **Demo phantoms enable sources** (2026-07-23) — `show_demo_phantoms_enabled()` now checks, in
  order: process env / repo `.env` (`MYPYSKINDOSE_SHOW_DEMO_PHANTOMS`), gitignored
  `.mypyskindose.local.json`, then `~/.mypyskindose/gui.json`. Default remains off.

- **Pediatric 5y male reinstalled face-up** (2026-07-22) — Replaced a drifted shipped STL with a
  fresh catalog regenerate; head now rests near the table like the female peer. `run_catalog`
  enforces a clinical `face_up_ok` gate after transform. See
  `dev-docs/assessments/PEDIATRIC_5Y_MALE_ORIENTATION_FIX_2026-07-22.md`.

- **Steamboat Willie face-up correction** (2026-07-23) — Locked `rotate_deg=[0,0,-90]` with
  `flip_y=true` after visual anterior review (prior Rz +90 left the character face-down; ears can
  fool the headband face-up gate). Inventory hashes updated.

- **Steamboat Willie re-oriented supine** (2026-07-22) — Re-ingest with `rotate_deg=[0,0,90]`
  (Rz +90) so the figure is not right-side-lying. Fun validate adds a `not_side_lying` headband
  gate. Inventory hashes updated.

- **Demo phantoms gated behind local prefs** (2026-07-22) — Settings mesh dropdown lists
  clinical phantoms only by default. Opt in with `"show_demo_phantoms": true` in
  `~/.mypyskindose/gui.json` to append a **Demo** section (Cosmic Buddha headless + Steamboat
  Willie). `ramesses_ii` stays on disk but is never listed in the GUI. Separator key is
  non-selectable.

- **Demo phantoms v1 plan archived** (2026-07-22) — Moved
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md` after shipping Cosmic Buddha,
  Ramesses II, and Steamboat Willie. Petite Herculanaise remains blocked; Venus/David and Phase 2
  cartoons stay on `FUN_DEMO_PHANTOMS_PLAN.md`. SemVer: **minor** on release (new demo meshes).

### Added

- **Phantom mesh naming convention** (2026-07-23) — Canonical stems `ped_*`, `adult_ecto/endo_*`,
  `adult_bariatric_{sex}_{1,2,3}`, `demo_*`; legacy aliases resolve in Phantom / preview / Settings.
  Kept `adult_male` / `junior_*` / `hudfrid`. SemVer: **minor** on release.

- **Pediatric preschool meshes + stature relabel** (2026-07-23) — Option-2 keep-all
  relabel: former short 5y (~74–78 cm) kept as `ped_preschool_*`; former 10y (~101–108 cm)
  promoted to `ped_5y_*`; new `ped_10y_*` near CDC median (~137–139 cm). SemVer: **minor**
  on release.

- **Bariatric series `_1/_2/_3`** (2026-07-23) — `adult_bariatric_{sex}_1` (abdomen), `_2`
  (thick extremities), `_3` (extra-thick). SemVer: **minor** on release.

- **Pediatric stature review** (2026-07-23) — Documented short pediatric SI heights; addressed by
  preschool relabel + new 10y regenerate. See
  `dev-docs/assessments/PEDIATRIC_PHANTOM_STATURE_REVIEW_2026-07-23.md`.

- **Louvre Cults / Scan the World license review** (2026-07-23) — Documented local
  `tmp/STL-downloads-and-links/` candidates (Socrates, Mattei Athena, Childebert, Draped Woman):
  Cults labels are **CULTS PU** or **CC BY-SA**, while Zenodo Scan the World mirrors are
  **CC BY-NC-SA 4.0**. None are shippable under current redistributable (non-NC) policy; recorded in
  `dev-docs/references/fun_phantom_provenance.md` and the character/mesh sources survey.

- **TO_DO: phantom mesh naming convention** (2026-07-23) — Decisions locked: keep
  `adult_male` / `junior_*` / `hudfrid`; rename MPFB pediatrics to `ped_*`; ecto/endo to
  `adult_ecto_*` / `adult_endo_*`; bariatrics to `adult_bariatric_{sex}_{1,2,3}`; demos to
  `demo_*`. Migrate later with aliases. See
  `dev-docs/plans/archive/PHANTOM_MESH_NAMING_CONVENTION_PLAN.md`.

- **Arms-down clinical variants** (2026-07-23) — Additive `*_arms_down` meshes for all clinical
  stems (23 twins), including MPFB stature approximations of legacy `junior_*` / `adult_male|female` /
  `senior_*` / `hudfrid`. A-pose originals unchanged. Pose: `scripts/phantom_gen/poses/arms_down_default_fk.json`.
  SemVer: **minor** on release. See `dev-docs/plans/archive/ARMS_DOWN_PHANTOM_VARIANTS_PLAN.md`.

- **Arms-down spike** (2026-07-23) — `ped_5y_male_arms_down` generated in tmp via catalog
  `"pose": "arms_down_default_fk"`; waist/chest lateral width collapses toward torso. Superseded by
  the full clinical wave above.

- **TO_DO: user-imported custom meshes** (2026-07-23) — Backlog item to consider a GUI/CLI pipeline
  for users to import their own STL (or similar) phantoms (local cache; validate/orient; not bundled).

- **Bariatric thick-extremities variants** (2026-07-22) — Keeps abdomen-dominant
  `bariatric_class2_{male,female}` and adds `bariatric_class2_{male,female}_thick_extremities`
  with additive MPFB arm/leg/neck/head detail targets. Catalog skips abdomen-vs-affine shape
  compare for the thick rows (limb bulk confounds that metric). SemVer: **minor** on release.

- **Demo phantom GUI labels + docs** (2026-07-22) — Task 6 of
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md`. Settings mesh selector uses NiceGUI
  `{stem: label}` options via `get_human_mesh_options()` with `(demo)` suffixes for shipped
  `cosmic_buddha`, `ramesses_ii`, `steamboat_willie`. Optional fun-manifest torso overrides wired into
  habitus baselines. Help + AGENTS / FEATURE_INVENTORY / ADDITIONAL / `demo_phantoms` feature matrix
  row. Petite Herculanaise remains blocked (not listed as shipped).

- **Steamboat Willie (demo) phantom** (2026-07-22) — Task 5 of
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md`. Ships `steamboat_willie` (Wikimedia
  Commons, Adrian Cojocaru, **CC BY 4.0**) with `NOTICE_steamboat_willie.txt`, locked transform
  (`rotate_deg=[0,0,0]`, `height_cm=120`, `flip_y=true`, `voxel_pitch=4.5`), ~5.7k-face full STL +
  `_reduced_1000t`. Trademark-safe labeling only (`steamboat_willie`). Fun-mode validate + anterior-beam
  smoke pass. Provenance + dual inventory hashes. **Minor** SemVer bump on release when demos ship.

- **Ramesses II (demo) phantom** (2026-07-22) — Task 4 of
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md`. Ships `ramesses_ii` (Wikimedia Commons,
  Dejp3, **CC BY 4.0**) with `NOTICE_ramesses_ii.txt`, locked transform (`rotate_deg=[90,0,0]`,
  `height_cm=185`, `flip_y=false`, `voxel_pitch=5.5`), ~5.6k-face full STL + `_reduced_1000t`. Raw scan
  was not watertight; ingest remeshes via solid voxel + marching cubes (`scikit-image` /
  `networkx` added to `.[phantom-gen]`). Fun-mode validate + anterior-beam smoke pass (entrance −Y).
  Provenance + dual inventory hashes. **Minor** SemVer bump on release when demos ship.

- **Cosmic Buddha (demo) phantom** (2026-07-22) — Task 2 of
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md`. First shipped demo / non-clinical
  phantom: `cosmic_buddha` (Smithsonian Institution, Freer Gallery of Art; **CC0**). Ingested from the
  ~150k-face Wikimedia Commons mirror via `ingest_fun_mesh.py` with a locked transform
  (`rotate_deg=[0,0,0]`, `height_axis=z`, `height_cm=151`, `flip_y=false`, headless face-up band
  `face_up_band_frac=0.20`), shipping `cosmic_buddha.stl` (6000 faces) + `cosmic_buddha_reduced_1000t.stl`.
  Full-mesh fun-mode validation passes (watertight `True`, ≤20k faces, face-up + outward-normal gates);
  anterior-beam smoke on `example_data/RDSR/siemens_axiom_example_procedure.dcm` confirms entrance on the
  anterior (−Y) side (PSD ≈ 16.3 mGy). The statue is **missing its head and hands** — expect odd habitus
  labels and a weaker face cue. Discoverable via `get_human_mesh_names()`; GUI `(demo)` labels land in
  Task 6. Provenance in `dev-docs/references/fun_phantom_provenance.md`; both STLs hash-pinned in
  `dev-docs/approved_asset_inventory.json`. CC0 → no `NOTICE_*.txt` sidecar and no
  `THIRD_PARTY_NOTICES.md` change. Shipping a new asset → **minor** SemVer bump on release.

- **Fun / demo phantom ingest scaffolding** (2026-07-22) — Task 1 of
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md`. New
  `scripts/phantom_gen/fun_mesh_manifest.json` (locked source URLs, licenses, placeholder
  `rotate_deg`/`flip_y`, heights, optional `face_up_frac`/torso overrides for the four demo IDs) and
  `scripts/phantom_gen/ingest_fun_mesh.py` CLI (Euler rotate → uniform scale → fill/cap → PSD anchor
  with `obj_y_up=False` + explicit flip → re-fix winding/normals → quadric decimate → validate).
  `validate_phantom.py` gains a `--require-trimesh` fun mode (hard watertight gate, ≤20k face ceiling,
  face-up band gate, dependency-free outward-normal ray gate). No demo STLs shipped yet
  (developer tooling only; no runtime or public API change).

- **Settings phantom preview** (2026-07-22) — live Plotly human-mesh preview on Settings (no RDSR).
  Prefers `_reduced_1000t` when present; dose still uses the full STL. Reflects habitus scales,
  patient orientation, and patient offsets (active exam in multi-exam mode). Debounced refresh via
  `ctx.refresh_phantom_preview` with stale-request guarding; `uirevision` preserves camera orbit
  across scale updates. Help: `docs/source/gui_help/phantom_preview.md`.

### Fixed

- **MPFB catalog reduced previews (Settings scatter)** (2026-07-22) — Settings uses
  ``*_reduced_1000t`` while Geometry uses the full STL. The 10 catalog reduced meshes had been
  regenerated without ``trimesh``/``fast-simplification``, so ``generate_reduced`` silently
  triangle-subsampled (~2700 unique verts / 1000 faces → disconnected beige fragments). Regenerated
  with quadric decimation (~502 unique verts); ``generate_reduced`` now requires real decimation by
  default (``--allow-subsample`` for tests only). Optional extra: ``pip install -e ".[phantom-gen]"``.

- **MPFB catalog phantoms face-up** (2026-07-22) — the 10 shipped parametric meshes
  (`pediatric_*`, `adult_ecto/endomorph_*`, `bariatric_class2_*`) were face-down on the table
  because `transform_to_psd_frame`’s Y-flip heuristic is a no-op on near-symmetric MPFB depth.
  Reoriented all 10 (Y-flip + winding fix), regenerated `_reduced_1000t`, refreshed inventory hashes.
  `run_catalog.py` now uses ``force_flip_y=True``; CLI adds ``--force-flip-y``.

### Added

- **Clothed + Steamboat demo phantoms plan** (2026-07-22) —
  `dev-docs/plans/archive/DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md` to ship Cosmic Buddha (**CC0**), Petite
  Herculanaise (**CC BY-SA**), Ramesses II (**CC BY 4.0**), and Steamboat Willie (**CC BY 4.0**) with
  scale/rotate ingest, watertight validate, NOTICE sidecars, and GUI `(demo)` labels. Linked from
  `TO_DO.md`, `index.md`, and `ADDITIONAL_PHANTOMS.md`. Broader fun-demo survey / Venus–David D1 backlog
  remains in `FUN_DEMO_PHANTOMS_PLAN.md`. Independent-review fold-in: NiceGUI `{stem: label}` options
  (not label→stem), re-fix normals after Y-flip, fun-mode `--require-trimesh` + ≤20k faces, tunable
  `face_up_frac`, `demo_phantoms` feature_doc_matrix row, validate full STL only; plus prior items
  (dual inventory, scale/`--no-unit-detect`, torso overrides, smoke on
  `example_data/RDSR/siemens_axiom_example_procedure.dcm`, NOTICE ≠ `THIRD_PARTY_NOTICES.md`).

- **Settings phantom preview plan** (2026-07-22) — `dev-docs/plans/SETTINGS_PHANTOM_PREVIEW_PLAN.md` for a
  live Plotly preview of the selected human mesh on Settings (no RDSR; prefer `_reduced_1000t`; **live
  habitus `scale_lat/ap/lon` + patient offsets**; orientation via `position_patient_phantom_on_table`).
  Revised after subagent review and assessments: async debounce + stale-id;
  `ctx.refresh_phantom_preview`; Plotly `uirevision`; lightweight hover text; `COLOR_*` styling;
  cylinder/plane preview deferred; **`PreviewSnapshot`** (no live `state` on worker); multi-exam
  **active-exam** offsets; cross-tab refresh call sites + mount-time paint; reuse
  `GEOMETRY_DEBOUNCE_SEC`; preview controller extraction; `copy_text` / `feature_doc_matrix`.

- **Fun demo phantoms plan** (2026-07-21) — `dev-docs/plans/FUN_DEMO_PHANTOMS_PLAN.md` to ship Venus de Milo
  (SMK **CC0**), Michelangelo’s David (Scan the World **CC BY-SA 4.0**), and Steamboat Willie (Commons **CC BY
  4.0**) as labeled non-clinical phantoms; linked from `TO_DO.md`, `index.md`, and phantom source docs. Updated
  after review: transform `--no-obj-y-up` contract, watertight/GUI/NOTICE fixes, nude-sculpture decision gate,
  Steamboat Willie alternates, **clothed full-body try trio** (Cosmic Buddha **CC0**, Petite Herculanaise
  **CC BY-SA**, Ramesses II **CC BY 4.0**; Lincoln bust fallback), and Phase 2 PD cartoons (Popeye, book Pooh).
  **2026-07-22:** v1 clothed+Steamboat execution split to `DEMO_PHANTOMS_CLOTHED_AND_STEAMBOAT_PLAN.md`
  (later archived under `plans/archive/`).

### Changed

- **Fun / public-domain phantom mesh survey** (2026-07-21) — added
  `dev-docs/references/CHARACTER_AND_PUBLIC_DOMAIN_MESH_SOURCES.md` (stylized CC0 characters, MakeHuman,
  classical sculpture scans, Smithsonian Open Access clothed full-body and busts, Mixamo/Daz shipping caveats)
  and a short summary section in `ADDITIONAL_PHANTOMS.md`; registered in `dev-docs/index.md`. Updated with
  Steamboat Willie / Mickey caveats, convertible format notes (`.obj`/`.ply`/… → STL), concrete **Venus de Milo**
  (SMK **CC0**) / **David** (Scan the World **CC BY-SA 4.0**) guidance, and **clothed full-body** statue leads
  (Cosmic Buddha, Petite Herculanaise; NC toga traps).

- **`ADDITIONAL_PHANTOMS.md` consolidated** (2026-07-21) — rewrote the layered review appendices into one reference:
  shipped mesh inventory, preferred MPFB path, external sources (with corrected XCAT/Mesh50 license notes),
  bariatric options, and a single integration checklist; registered in `dev-docs/index.md`.

- **Automated phantom library plan** (2026-07-21) — replaced the MakeHuman GUI generation master/sub-plans with
  `dev-docs/plans/archive/AUTOMATED_PHANTOM_LIBRARY_PLAN.md`: full-body **true shape variety** via headless MPFB/Blender
  parametric targets (affine stretch of existing STLs is out of scope for shipped meshes). MakeHuman GUI phase
  docs archived under `dev-docs/plans/archive/`. Phases 0–4 complete (spike, catalog, P0/P1 generation, install).

### Removed

## [25.2.0] - 2026-07-21

### Added

- **Parametric human phantom library (MPFB)** — ten new full-body meshes with male/female pairs:
  `pediatric_5y_*`, `pediatric_10y_*`, `adult_ectomorph_*`, `adult_endomorph_*`, `bariatric_class2_*`
  (plus `*_reduced_1000t` previews). Generated via headless Blender/MPFB true-shape targets
  (`scripts/phantom_gen/`), not affine stretch of existing STLs. Provenance: MakeHuman/MPFB core
  assets CC0; see `ADDITIONAL_PHANTOMS.md` and assessments `P0_PHANTOM_GENERATION_2026-07-21.md` /
  `P1_BARIATRIC_PHANTOM_GENERATION_2026-07-21.md`.

### Fixed

- **Worktree-aware commit message git hook** (2026-07-21) — updated `scripts/check_commit_message.py`'s `resolve_commit_message_path()` to inspect `--git-dir` and `--git-common-dir`, allowing git commits from linked worktrees to resolve `.git/worktrees/<name>/COMMIT_EDITMSG` without triggering false path containment errors. Reused test fixtures in `tests/unittests/test_gui_figures.py` and added `text` language tags to code blocks in `HTML_EXPORT_BACKGROUND_TASK_ERROR_20260719T123241.md`.

### Changed

- **Lean CI matrix and current Python support** (2026-07-20) — raised the supported Python minimum from 3.10 to
  3.11, added Python 3.14 coverage, and set Basedpyright's target accordingly. Pull requests now receive a fast
  Ubuntu/Python 3.14 check; `main` tests Python 3.11–3.14 on Ubuntu; the macOS/Windows oldest/newest compatibility
  matrix runs weekly only after a new `main` commit since the prior scheduled/manual compatibility sweep, or on
  manual dispatch. The latest-dependencies probe also uses Python 3.14. Presidio remains a weekly, value-suppressed
  secondary privacy review with manual dispatch instead of running on every text-only PR.

- **More diagnostic (still value-free) error logging** (2026-07-19) — `privacy.safe_error_event` now appends
  the value-free code location where an exception was raised (`path:lineno in func`) to its one-line summary,
  and — when DEBUG is enabled — emits a value-free traceback that walks the exception's `cause`/`context`
  chain (frame locations + exception class names only). Exception messages, source-line text, local values,
  and absolute paths are still never logged. This turns otherwise-opaque failures (e.g. a bare
  `multi_exam_analysis failed (error_type=RuntimeError)`) into something diagnosable without exposing clinical
  data. Successful HTML/PNG dose-map exports also now log a byte-count-only breadcrumb (previously silent).
- **Corrected misleading geometry-plot debug log** (2026-07-19) — `create_plot_and_save_to_file` logged
  "savint to file `<mode>.html`" although it never writes a file (it calls `Figure.show`, which the GUI
  intercepts to embed the figure); fixed the typo and the false file-write claim.
- **Sensitive-content scanner complexity refactoring (SonarQube Phase 5)** (2026-07-18) — extracted
  format-specific readers (notebook attachment/output inspection, PDF metadata/page/attachment
  extraction, and bounded archive/office-document member iteration) from `scripts/check_sensitive_content.py`
  into a new `scripts/check_sensitive_helpers.py` module; `run_checks` was split into small policy
  helpers (path/diagnostic checks, asset-inventory status, DICOM identifier warnings, and
  extracted-text/container-flag scanning) while keeping its public signature and return value
  unchanged. Behaviour-preserving: 37 targeted tests plus the full unit suite pass, direct CLI
  output is byte-identical to the pre-refactor script, and all four baseline `S3776` findings and
  their extracted helpers are now well under the complexity budget. No new dependencies; no
  embedded content is written to disk or logged.

- **CodeRabbit follow-ups (privacy / robustness)** (2026-07-18) — validate all per-exam offsets
  before multi-exam batch output; make GUI upload/example loads transactional with temp-file cleanup;
  show opaque exam aliases instead of source filenames on Upload/Settings/drawer surfaces; suppress
  CLI input-preview identifiers even with `--include-sensitive-preview`; archive completed GUI and
  privacy-scan complexity refactor plans under `dev-docs/plans/archive/`.

- **GUI complexity refactoring (SonarQube Phase 4)** (2026-07-18) — decomposed nine high-complexity GUI components
  into controller/builder modules: `geometry_builders.py`, `results_builders.py`, `upload_builders.py`, and extracted
  settings-summary builders in `calculate.py`. Each tab now has a thin public entry point and a sibling module owning
  the controller, view references, and layout builders. All 9 `S3776` cognitive-complexity findings resolved; 663 tests
  pass; basedpyright clean (0 errors); all pre-commit and pre-push hooks pass.

### Added

- **Header-aware unit detection for tabular input** (2026-07-19) — the `radimetrics` and `dosetrack`
  adapters now read each field's physical unit from its source column header (reference-point dose,
  collimated field area, tube current, exposure, source-to-detector/isocenter distances, table
  positions) and convert to internal units, generalizing the existing DAP helper via
  `convert_field_with_header_units()` and a unit registry in `input_adapters/base.py`. Correctly- or
  unlabelled exports produce identical results; mislabelled/atypical exports now convert by their
  declared header unit, with a confident read recorded in the provenance audit trail and an import warning when
  the token is unreadable. The unit-conversion audit trail is now surfaced in the GUI import preview and
  in rich exports (`ExamSection.unit_conversions` → all four writers + dict/JSON payload). DICOM RDSR
  unit mismatches now raise a clear, unit-naming `RdsrUnitError` (surfaced in the GUI) instead of a
  generic failure. Unit handling across all three input paths is documented in
  `dev-docs/INPUT_SCHEMA_DETECTION.md` ("Unit handling").

- **Content-bound privacy admission and local SonarQube** (2026-07-16) — protected `.gitignore` rules and never-track
  roots now block unsafe staged paths; a staged/range router requires value-free, expiring receipts for applicable
  Presidio, phi-scan, HoundDog, DICOM, and image-OCR scans. Receipts and raw reports stay below Git metadata or private
  temporary directories. Added local Tesseract+Presidio rendered-asset review, a safe `dicom-phi-scan` wrapper, and an
  optional loopback-only SonarQube Community Build runner with private digest/status tracking. Codecov and Safety cloud
  execution now occurs only on `main` after repository gates pass; PyPI release publishing requires a successful main
  CI run. A machine-checked privacy-tool inventory now records direct scanner/runtime versions, roles, execution
  boundaries, and output policies; ExifTool is recorded as a candidate rather than silently enabled.

- **End-to-end privacy hardening** (2026-07-16) — default result/report serialization now omits source identifiers;
  internal exams use opaque labels; CLI/GUI exports require an explicit destination/overwrite choice and use private,
  atomic, Git-aware writes; uploads use private random-name session storage with stale cleanup; runtime diagnostics
  suppress filenames, paths, exception messages, and tracebacks; tests fail if they modify or leave artifacts in the
  checkout. Added explicit identified-export and network-binding acknowledgements, onboarding/upload/export privacy
  notices, value-safe path tokens, CI metadata scanning, and strict approved-asset enforcement.

- **Layered PHI/PII scanner cadence** (2026-07-16) — project privacy Semgrep is now blocking with synthetic rule
  tests; phi-scan runs weekly and on CSV/TSV pull requests against a reviewed expiring baseline; calibrated Presidio
  runs weekly/PR with local models and value-suppressed output; HoundDog raw reports are ephemeral and its wrapper
  distinguishes clean, findings, and not-run states. The five public DICOM fixtures and all other opaque assets are
  hash-approved with reviewer initials; copied irradiation-event UIDs were replaced by deterministic test-only UIDs.

- **PHI/PII leak SAST + agent privacy guidance** (2026-07-15) — added project-specific semgrep rules
  (`.semgrep/mypyskindose-privacy.yml`) that flag patient/study/institution/physician identifiers and source
  filenames reaching stdout/loggers, wired as a blocking `semgrep-privacy` pre-push hook and CI step. Added an
  `AGENT_PLAYBOOK.md` "Privacy and
  sensitive data" section covering when to run each scanner and that advisory findings must be triaged, not ignored.

- **HoundDog dataflow scan + PII/PHI scanner runbook** (2026-07-15) — added an advisory, local-only pre-push hook
  (`scripts/run_hounddog_advisory.py`) that runs HoundDog's source-code dataflow scan when the standalone binary is
  installed and reports `NOT RUN` otherwise; completed scans fail on risky flows and never upload or invoke cloud/AI
  features. Documented exact
  run commands for all four scanners (phi-scan, Presidio, HoundDog, dicom-phi-scan) in
  `dev-docs/references/LOCAL_PII_MODELS.md`.

- **Private IPv6 detection in the sensitive-content gate** (2026-07-15) — the blocking gate now flags unique-local
  and link-local IPv6 addresses (the fc00/7 and fe80/10 prefix ranges) in tracked text alongside the existing
  private-IPv4 rule, without echoing the matched value. MAC addresses are excluded to avoid false positives.

- **Sensitive-content and asset-admission gate** (2026-07-13) — added a blocking pre-commit/CI scanner for
  tracked PII/PHI-like text and absolute local paths, plus SHA-256 inventory enforcement for every image, DICOM,
  opaque binary, and extensionless file. Existing assets are recorded as explicitly pending a maintainer's manual
  review; new or changed assets fail immediately. Added a pinned, report-free advisory `phi-scan` workflow and a
  documented DICOM/image review policy.

- **Local Presidio advisory scan** (2026-07-14) — added an optional `privacy-scan` dependency extra and a
  tracked-text-only runner. It suppresses matched values and does not upload inputs/findings; a calibrated weekly/PR
  workflow was added on 2026-07-16.

- **Local PII/PHI evaluation reference** (2026-07-14) — documented local GLiNER, Privacy Filter, Presidio,
  HoundDog, and DICOM-pixel-scanner options, including macOS/LM Studio limits, local-only boundaries, and a
  synthetic-fixture-only evaluation protocol.

- **Sensitive asset review inventory** (2026-07-14) — added a generated Markdown inventory with links to every
  guarded asset, human-readable approval state, and DICOM checklist. Pre-commit and CI reject drift from its JSON
  source of truth.

- **Privacy admission hardening** (2026-07-14) — added a commit-message gate; private-network and DICOM/PACS
  endpoint checks; hard rejection of diagnostic artifacts; and standard-preamble detection for extensionless DICOMs.
  Notebook-embedded image/PDF outputs, PDFs, and PostScript/EPS files now require hash-pinned human clearance;
  PDFs also receive fail-closed local page-text, metadata, and readable-attachment scanning. ZIP/TAR/GZIP and
  Office/iWork containers now receive bounded embedded-text scans and an embedded file/image/DICOM review checklist.
  Native diagnostic logs are now owner-only on POSIX systems, and GUI load failures no longer expose raw traceback or
  exception content.

- **Geometry per-exam event selection** (2026-07-12) — replaced the bare event selection box with an interactive 1-based chevron stepper showing context (e.g., "Event 6 / 23") in the Geometry tab. The stepper is disabled outside of "Single event" mode to improve user focus.

### Changed

- **Body-habitus scaling controls** (2026-07-13) — reorganized each scaling control so its label and live value sit directly above its slider. Labels now consistently use left-right width, anterior-posterior thickness, and superior-inferior length. The left-right readout measures torso width below the arms while its scale factor continues to resize the full lateral mesh axis.

- **gitleaks workflow permissions** (2026-07-18) — added an explicit least-privilege `permissions:` block
  (`contents: read`, `pull-requests: write`) to `.github/workflows/gitleaks.yml`, closing open GitHub Code
  Scanning alert #3 (`actions/missing-workflow-permissions`). The `pull-requests` scope is required by
  gitleaks-action to post PR review comments. Updated `dev-docs/FORK_MAINTAINER_GUIDE.md` to note gitleaks
  now declares permissions. Commented on Dependabot PR #13 (closed) that the `mcp` 1.23.3→1.27.2 bump is
  blocked by semgrep's exact pin and remains tracked via `dev-docs/TO_DO.md` and `[tool.uv.audit]` ignores.

### Fixed

- **Latest-dependency type-check compatibility** (2026-07-20) — narrowed the human-mesh annotation to match the mesh-loading helper's contract: tuple model names are strings and unsupported top-level `Path` values are no longer advertised, resolving the scheduled `ci-latest` Basedpyright failure.

- **HTML/PNG dose-map export error reporting (Phase 1)** (2026-07-19) — `make_dosemap_html`
  and `make_dosemap_png` no longer silently return `None` on failure, which `require_io_result`
  mislabeled as a cancelled background task; both now log via `safe_error_event` and re-raise.
  The `download_html` / `download_png` export handlers distinguish a genuine NiceGUI
  cancel/shutdown from a real render failure and show an actionable, dismissible notify for the
  latter (no PHI). Root cause of the underlying render failure is not yet identified (tracked as
  Phase 2 in `dev-docs/plans/HTML_EXPORT_BACKGROUND_TASK_FIX_PLAN.md`); this phase only fixes the
  misleading error message.

- **CI dirty-checkout and SonarCloud gate** (2026-07-17) — exclude regenerable `corrections.db` artifacts
  from the pytest checkout guard; confine commit-message and Sonar scanner CLI paths; rebuild Sonar host URLs
  from allowlisted components before `subprocess.run`; write privacy-tool inventory Markdown only to a fixed
  repo path; move workflow `contents: read` permissions to job level; and replace float equality in the
  Presidio advisory fake engine with `math.isclose`.

- **Semgrep-pinned mcp audit suppressions** (2026-07-17) — added tracked `[tool.uv.audit]`
  suppressions for GHSA-jpw9-pfvf-9f58, GHSA-hvrp-rf83-w775, and GHSA-vj7q-gjh5-988w while
  semgrep continues to pin `mcp==1.23.3` (fixes require mcp >=1.27.2 / >=1.28.1). mcp is a
  semgrep-only transitive dependency and is unused by MyPySkinDose runtime code. Also added
  `pytest.importorskip("nicegui")` to `test_exam_loader_privacy.py` so core CI can collect
  without the GUI extra, and refreshed `.phi-scanbaseline` after deterministic UID
  de-identification changed fixture finding hashes (14 reviewed synthetic/numeric entries).
  Follow-up CI fixes: install `coverage` in the build job, type-ignore optional `tldextract`
  in the Presidio advisory runner, and assert value-safe logging for corrupt STL mesh reads.

- **Generalized live-preview pause** (2026-07-12) — generalized the 30-event live-preview pause guard from composite procedures to all procedure modes (single-exam, non-composite, and composite), preventing expensive reactive re-renders on large datasets. Explicitly clicking "Full procedure" now correctly renders the Plotly procedure slider once even if the procedure is paused.

- **GUI loaded-file removal** (2026-07-11) — removing a bundled example from the GUI's loaded
  exams list no longer deletes the source `.dcm` fixture from the repository; only registered
  temporary upload copies are unlinked.
- **Pre-push dependency audit** (2026-07-09) — bumped transitive dev-only `nltk` 3.9.4 → 3.10.0
  (`uv.lock`) to clear PYSEC-2026-2078 / CVE-2026-54293 and removed the now-obsolete
  `[tool.uv.audit] ignore-until-fixed` entries for the prior nltk path-traversal advisory.

### Added

- **Multi-exam per-exam dose map controls** (2026-07-11) — added inline interactive 3D dose map checkboxes per exam row inside the multi-exam Results accordion (`results.py`), capped at 5 simultaneous inline maps via a memory guard (`MAX_INLINE_MAPS = 5`). Added a visible exams subset selector card allowing users to select specific exams (`All` / `None` / per-exam checkboxes) to dynamically recompute aggregate Peak Skin Dose and update the aggregate dose map plot for the selected subset.

- **Local CI gate and reproducible CI installs** (2026-07-07) — `scripts/ci_local.py` runs the CI
  static checks plus the tests in one command before pushing; its core-test step blocks `nicegui`
  (via `scripts/check_gui_test_placement.py --run`) to reproduce the no-`gui`-extra core matrix that
  local envs otherwise hide. The `ci` workflow's `static-analysis` and `gui-smoke` jobs now install
  the exact versions pinned in `uv.lock` (`uv sync --locked`), so PR/main runs are reproducible and
  an upstream release cannot turn an unrelated PR red. A new scheduled `ci-latest` workflow installs
  the **latest** dependencies weekly (and on demand) to surface upstream breakage deliberately. CI
  runner minutes reduced: the main-push matrix drops the priciest jobs (macOS/Windows only on the
  oldest+newest Python; 12 → 8 jobs) and `gitleaks` no longer double-scans PR-branch pushes.

- **Documentation/help harness checks** (2026-07-04) — added JSON metadata and CI/pre-commit checks for GUI help
  coverage (`dev-docs/help_registry.json`, `scripts/check_help_registry.py`), high-risk UI copy and glossary
  terminology (`dev-docs/ui_copy.json`, `dev-docs/glossary.json`, `scripts/check_ui_copy.py`), feature-to-doc
  traceability (`dev-docs/feature_doc_matrix.json`, `scripts/check_feature_doc_matrix.py`), and stale prose/backtick
  path references in active docs (`scripts/check_doc_freshness.py`). Added missing Upload/Data/Results/Export GUI
  help pages and registry ids on `HelpButton` uses.
- **Total DAP and fluoro time are now reported** (2026-07-03) — tabular inputs that carry per-event
  dose-area-product and fluoro-time columns (e.g. Radimetrics `DAP (Total) Gy-cm2` and
  `Fluoro time (Total) ms`) are now summed into procedure totals and shown in the **rich report**
  dosimetric summary (previously `N/A`) and on the **Results tab** (new *Total DAP* and *Total
  Fluoro Time* cards; the multi-exam aggregate banner gains a totals line). Fluoro time is displayed
  as minutes + seconds (e.g. `5 min 30.8 s (330.8 s)`). The input-adapter pipeline
  (`input_adapters/base.attach_procedure_dose_totals`) detects the DAP column's units from its
  header, converts to internal units, and records the interpretation in the provenance
  unit-conversions. **DAP units that cannot be confirmed from the header are assumed to be Gy·cm²
  and flagged with an import warning** (surfaced in the report's alert block and the GUI) so the
  operator can verify before clinical use; fluoro time is assumed to be milliseconds. As a
  side-effect, DoseTrack DAP totals (which were also dropped during normalization) now report too.
- **DAP unit handling is now uniform across tabular adapters** (2026-07-03) — the DoseTrack adapter
  previously hard-assumed Gy·cm² (unconditional `/10000`) regardless of the column header, and did
  not flag it. All adapters (Radimetrics, DoseTrack, generic capture) now route DAP through the
  shared `input_adapters/base.convert_dap_series_to_gym2`, which reads the unit from the source
  column header (Gy·cm², mGy·cm², cGy·cm², µGy·cm², Gy·m², µGy·m²), records the interpretation in
  provenance, and only falls back to an assumed Gy·cm² **with a flagged warning** when the header
  carries no recognisable unit. Files with a `Gy·cm²` header convert exactly as before.

### Fixed

- **GUI tests are now isolated from each other (fixes flaky `gui-smoke`)** (2026-07-08) —
  the geometry-slider "no render loop" tests failed intermittently in CI (and deterministically
  under some run orders) because GUI tests shared the module-level `AppState` singleton and left
  repeating `ui.timer`s (data/settings/results refresh loops) running after their page was torn
  down; the leaked timers starved the debounce/render timing later tests assert on. Added an
  autouse fixture in `tests/gui/conftest.py` that cancels all live NiceGUI timers and resets the
  `state` singleton in place before and after every GUI test.
- **Multi-exam plot-suppression fixture no longer breaks on Python 3.10** (2026-07-08) —
  `tests/unittests/test_multi_exam.py::_suppress_plots` patched via the string
  `"mypyskindose.analyze_data.create_geometry_plot"`, but the package re-exports a function
  named `analyze_data` that shadows the submodule of the same name; whether `mock` resolved the
  target to the module or the function depended on import order and surfaced as an
  `AttributeError` on the 3.10 build matrix. It now patches the module object obtained via
  `importlib.import_module`, which is unambiguous across Python versions.
- **GUI handlers now guard NiceGUI `run.io_bound` results against `None`** (2026-07-07) —
  NiceGUI 3.14 types `run.io_bound`/`run.cpu_bound` as returning `T | None` (it returns `None`
  when a call is cancelled or the app is shutting down), which surfaced 12 strict type errors in
  the upload/calculate/export/import-preview handlers that unpacked or used the result directly.
  Added `gui.concurrency.require_io_result()` to unwrap these results (failing fast with a clear
  message on the interim `None`) and applied it at every call site. Also suppressed the optional
  gui-native `AppKit`/`webview` import diagnostics (runtime-guarded, not installed in core/CI type
  environments). Restores a green `basedpyright` static-analysis job.
- **Backup cleanup no longer deletes in-progress backups with an old mtime** (2026-07-07) —
  `scripts/cleanup_old_backups.py` `_is_stale_backup` now treats pending staged/unstaged changes
  as an absolute keep signal before the commit-age *mtime fallback*. Previously a `backups/*.bak`
  file with local changes but a filesystem mtime older than `HEAD~max_commits` could be removed,
  causing backup data loss. Added `test_cleanup_keeps_*_with_old_mtime` regression tests.
- **GUI calculation failures no longer leak tracebacks to the UI** (2026-07-07) —
  `gui/helpers.run_calculation` now logs the exception (type + traceback via the logger) and
  returns a generic "Calculation failed. See the application log for details." message instead of
  returning `traceback.format_exc()`, which could expose internal filesystem paths and exception
  details in the interface.
- **Dose calculation no longer crashes over the notebook progress bar** (2026-07-07) —
  `calculate_dose` selected `tqdm_notebook` whenever `settings.plot.notebook_mode` was set (true in
  the bundled `settings_example.json`), which raises `ImportError: IProgress not found` in headless
  CLI/export runs without `ipywidgets`. It now falls back to the plain `tqdm` bar
  (`_make_progress_bar`) when the notebook widget backend is unavailable.
- **GUI unit tests relocated so core CI passes without the `gui` extra** (2026-07-07) —
  several GUI tests imported `nicegui` (directly or via `mypyskindose.gui.*`) at load but lived under
  `tests/unittests/`, which the core build matrix runs with `--ignore=tests/gui` and no `gui` extra,
  breaking collection/execution on every platform. Moved `test_gui_helpers`,
  `test_gui_operation_guard`, `test_gui_results_refresh`, and the `TestGui*` classes from
  `test_multi_exam.py` into `tests/gui/`. Added `scripts/check_gui_test_placement.py` (wired into CI
  and the pre-push hook) which blocks `nicegui` and collects the core suite, so a misplaced GUI test
  is caught locally in seconds instead of only in full CI.
- **`test_audit_dependencies` `--frozen` assertions made CI-independent** (2026-07-07) —
  `audit_dependencies.py` emits `--locked` when `CI` is set and `--frozen` otherwise; two tests
  asserted `--frozen` without pinning `CI`, so they passed locally but failed under GitHub Actions.
  They now pin `CI` to a falsy value.
- **Spreadsheet formula injection on Data tab exports** (2026-07-07) — RDSR and tabular
  event-table exports (CSV/XLSX/TXT on the Data tab, plus rich-report XLSX cells) now
  prefix attacker-controlled strings that start with formula trigger characters (`=`, `+`,
  `-`, `@`, tab, CR) so Excel and similar tools treat them as text instead of evaluating
  formulas (CWE-1236).
- **Native "Save As" dialog for exports** (2026-07-03) — in native (pywebview) window mode, the
  export/save-path helper (`gui/io_helpers._get_save_path`) called NiceGUI's async
  `create_file_dialog` without awaiting it, so the returned coroutine was passed to `Path(...)`
  and every save crashed with `TypeError: argument should be a str ... not 'coroutine'`. The
  helper is now an awaited coroutine (and uses the non-deprecated `webview.FileDialog.SAVE`),
  restoring the ability to choose the file location and name in native mode. All callers in the
  Export and Data tabs await it.

### Changed

- **CLI `--input-schema` now defaults to `auto`** (2026-07-03) — tabular inputs (.csv/.tsv/.xlsx)
  are detected from their column headers by default, matching the GUI (which already defaults to
  `auto`). Previously the CLI fell back to the `normalized` schema, so a Radimetrics or DoseTrack
  export run without an explicit `--input-schema` failed to locate a header row. Auto-detection
  scores every real schema (normalized, generic_rdsr_like, radimetrics, dosetrack) and errors with
  a clear "pass `--input-schema` explicitly" message if two schemas are ambiguous. The
  library-level `read_and_normalize_input(input_schema=None)` default is unchanged (`normalized`).
  Detection, per-schema fingerprints, and the DAP-unit / equipment-manufacturer caveat are now
  documented in `dev-docs/INPUT_SCHEMA_DETECTION.md`, kept in sync with the code by
  `tests/unittests/test_input_schema_doc.py`.
- **GUI toasts appear at the top and linger longer** (2026-07-03) — `gui/notifications.py` patches
  `ui.notify` once at startup so notifications default to `position="top"` and an 8 s timeout
  (up from Quasar's 5 s at the bottom). Explicit per-call `position`/`timeout` still win, so
  persistent (`timeout=0`) toasts are unaffected.
- **Native window is now the default GUI mode from the launchers** (2026-07-03) — `run_gui.sh` and
  `run_gui.bat` now default to option **[2] Native Window** when the user presses Enter without a
  choice (previously defaulted to browser). Browser mode remains selectable as **[1]**.
- **Rich report export dependencies are now core** (2026-07-03) — `reportlab` (PDF) and
  `python-docx` (DOCX) moved from the optional `export` extra into the main dependency list so
  every install can produce all report formats out of the box. The `export` extra is retained as a
  no-op alias for backward compatibility. If an export backend is ever missing (e.g. a partial
  install), `export.writers.render_bytes()` now raises `MissingExportDependencyError` — with a
  copy-pasteable `pip install` hint — instead of a bare `ModuleNotFoundError`; the GUI Export tab
  surfaces this as a persistent, actionable dialog (with a Copy-command button) rather than a brief
  error toast.

### Added

- **Rich Report Export** (2026-07-02) — new `mypyskindose.export` package produces a single
  self-contained audit document (**XLSX / PDF / HTML / DOCX**) from a completed dose calculation,
  bundling dosimetric results, effective settings, input provenance (DICOM RDSR + tabular
  branches), correction-factor statistics, warnings/discarded events, and dose-map images
  (whole-body context + a view zoomed to the irradiated region). `collect_export_payload()`
  normalizes single-exam (dict) and multi-exam (`MultiExamResult`) results into one payload;
  writers under `export/writers/` consume it. GUI: Export tab **"Rich report…"** modal
  (format + optional title; native save-path vs browser download). CLI: `--export-format`,
  `--export-path`, `--export-title` on the headless path (rejects `--aggregate` /
  `--input-preview-only`). `reportlab` added as a new optional `export` extra
  (`pip install -e '.[gui,export]'`); XLSX/images reuse core `openpyxl`/`kaleido`.
  `gui/figures.py` now delegates dose-map figure construction to the GUI-free
  `export/images.py`. DOCX writer uses `python-docx` (also in the `export` extra).
  Plan: `dev-docs/plans/RICH_EXPORT_PLAN.md`.

- **Vendor X/Z coordinate clarification** (2026-06-28) — Geometry and dose-map plots now label the
  normalized frame as `X - LON / PT L-R`, `Y - VER / PT A-P`, and `Z - LAT / PT S-I`;
  Data tab and Geometry/Per-exam controls use the same frame; Geometry and Calculate help explain
  Siemens/Philips DICOM/operator naming versus GE patient-anatomy raw naming. Plan:
  `dev-docs/plans/archive/VENDOR_XZ_CLARIFICATION_PLAN.md`.
- **Lockfile-based dependency auditing** (2026-06-28) — `scripts/audit_dependencies.py` wraps
  `uv audit` on `uv.lock` (requires `uv` >= 0.11.19; `--frozen` locally, `--locked` in CI) with
  fallback to `pip-audit` on the active environment. Pre-push hook and CI `static-analysis` job now
  call the wrapper; CI installs `uv` via `astral-sh/setup-uv@v8.2.0`. Tracked suppressions live in
  `[tool.uv.audit]` (`ignore-until-fixed` for dev-only `nltk` via `safety`, GHSA-p4gq-832x-fm9v).
  Plan: `dev-docs/plans/archive/DEPENDENCY_AUDIT_PLAN.md`.
- **One-command hook installer** (2026-06-27) — `scripts/setup-dev.sh` (macOS/Linux)
  and `scripts/setup-dev.bat` (Windows) run both `pre-commit install` and
  `pre-commit install --hook-type pre-push` in one step, ensuring all pre-push hooks
  (semgrep, pip-audit, basedpyright, check-changelog) fire automatically on `git push`.
  Added `pip-audit --desc on` as a pre-push hook in `.pre-commit-config.yaml` to match the
  existing CI gate. Expanded the CI shellcheck step to cover `scripts/setup-dev.sh`.
  `AGENTS.md` Development setup block simplified to reference the scripts. Plan:
  `dev-docs/plans/archive/ENABLE_SECURITY_HOOKS_DEFAULT_PLAN.md`.
- **Security tooling in CI and pre-push** (2026-06-27) — semgrep (OWASP Top 10 SAST) in
  the `static-analysis` CI job and as a pre-push hook, scanning `src`, `scripts`,
  `.github/workflows`, and `docs/source/conf.py`; safety dependency scan in CI (skipped when
  `SAFETY_API_KEY` is unset; `pip-audit` remains the no-key gate); shellcheck (`shellcheck-py`)
  pre-commit hook + CI step for shell scripts. Hardened `ci.yml` to avoid `${{ github.* }}`
  shell-injection by passing context through `env:` variables, and fixed latent `set -e`
  error-handling bugs in `run_gui.sh` surfaced by shellcheck. Plan:
  `dev-docs/plans/SECURITY_TOOLS_CI_PLAN.md`.
- **Body-habitus cm readouts** (2026-06-26) — Settings → Phantom body-habitus
  sliders now show the scaled human-mesh dimension in centimeters beside the
  scale factor, update on slider drag and mesh switch, and fail soft to `—` for
  unknown or unreadable STL meshes. Plan:
  `dev-docs/plans/archive/BODY_HABITUS_CM_DISPLAY_PLAN.md`.
- **First-run GUI onboarding** (2026-06-25) — first GUI page render shows a persistent onboarding
  modal explaining accepted input files, workflow steps, local-only processing, and result exports.
  Users can persist "Don't show this again" in `~/.mypyskindose/gui.json`; native window geometry
  preferences are preserved when the onboarding flag changes. Plan:
  `dev-docs/plans/archive/FIRST_RUN_ONBOARDING_PLAN.md`.
- **Native window geometry persistence** (2026-06-25) — `--native` mode restores window size,
  position, and maximized state from `~/.mypyskindose/gui.json`. First launch starts maximized
  with normal bounds at 75% of the primary screen (centered). Plan:
  `dev-docs/plans/archive/NATIVE_WINDOW_GEOMETRY_PLAN.md`.
- **Agent guidance playbook and advisory check** (2026-06-25): added `dev-docs/AGENT_PLAYBOOK.md`,
  thin `GEMINI.md` / `QWEN.md` pointer files, and `scripts/check_agent_guidance.py` (pre-commit advisory;
  `--strict` available) to flag duplicated or drifting agent instructions, overgrown `TO_DO.md`, and
  completed-looking active execution plans.
- **Beam-miss warnings** (2026-06-24) — when an irradiation event deposits zero dose (beam does not intersect the patient phantom), a per-event `WARNING` identifies the event index, kVp, filtration, and field area. Configurable via `beam_miss_warn` setting (`"per_event"` / `"summary"` / `"off"`; CLI default `"per_event"`, GUI default `"summary"`); an all-miss sentinel always fires. Multi-exam auto-downgrades per-event to `"summary"`. GUI toast throttle at 5 messages (`_MAX_TOASTS`). Plan: `dev-docs/plans/archive/NO_PATIENT_INTERSECTION_WARNING_PLAN.md`.
- **Interactive Geometry offset sliders** (2026-06-24) — single-exam **patient offset** sliders and **table-origin override** sliders in the Geometry tab with debounced live 3D preview; read-only auto-detected table offsets in Settings and Calculate tabs; reset buttons. Plan: `dev-docs/plans/archive/INTERACTIVE_TABLE_OFFSETS_PLAN.md`.
- **Human phantom body-habitus scaling** (2026-06-25) — human STL phantoms can be directionally scaled with `phantom.scale_lat`, `phantom.scale_ap`, and `phantom.scale_lon` (defaults `1.0`, clamped to `0.5–2.0`). Scaling is applied before patient/table positioning, non-uniform scaling recomputes normals, and Settings → Phantom exposes human-only sliders that refresh Geometry preview and invalidate prior results. Plan: `dev-docs/plans/archive/PATIENT_SIZE_SCALING_PLAN.md`.

### Fixed

- **Geometry slider label placement** (2026-06-26) — Geometry tab slider value
  labels now sit adjacent to their sliders instead of wrapping to the following
  row. Plan: `dev-docs/plans/archive/SLIDER_LABEL_REPOSITION_PLAN.md`.
- **Cross-tab slider sync in GUI** (2026-06-25) — table-origin spinbox changes in Settings → Per-exam corrections now refresh Geometry sliders; switching to the Geometry tab (via the tab strip or the left nav drawer) refreshes sliders, value labels, and the live preview figure. Plan: `dev-docs/plans/archive/CROSS_TAB_SLIDER_SYNC_PLAN.md`.
- **Geometry tab render loop** (2026-06-25) — stop Plotly re-rendering on a 0.25 s timer after slider drags or external refresh; break the cycle with an `_in_render_chain` closure flag. Plan: `dev-docs/plans/archive/GEO_TAB_SPINNING_WHEEL_PLAN.md`.
- **`_CalcWarningCollector` handler leak in GUI** (2026-06-24) — multi-exam `run_calculation` branch in `gui/helpers.py` never removed the temporary log handler, causing exponentially duplicated toasts across runs. Fixed by widening the `try/finally` to wrap both single-exam and multi-exam branches. (Phase 0 of no-patient-intersection warning plan.)
- **Single-exam Geometry preview pause regression** (2026-06-24) — `live_preview_allowed` no longer pauses single-exam `plot_procedure` at >30 events; composite multi-exam pause threshold unchanged (R12).
- **GUI offset display and state leaks** (2026-06-24) — Calculate tab patient/table offset summaries now update when any axis changes; per-exam corrections global-offset label refreshes after Settings edits; patient offsets and coordinate-correction flags reset on new file load; `_remove_exam` multi→single restores globals from surviving exam meta.
- **Dose map figure exports** (2026-06-24) — restore `make_dosemap_fig` / `make_dosemap_html` / `make_dosemap_png` in `gui/figures.py` (accidentally dropped during Part II `make_geometry_fig` refactor).

### Changed

- **Agent and backlog docs** (2026-06-25): `CLAUDE.md` now imports `AGENTS.md` and points to
  `dev-docs/AGENT_PLAYBOOK.md`; `dev-docs/TO_DO.md` is trimmed to an active backlog with completed history
  redirected to `CHANGELOG.md` and archived plans.
- **GUI module split for multi-exam geometry prep** (2026-06-24) — Part I of `MULTI_EXAM_GEOMETRY_OFFSETS_PLAN`: split `gui/helpers.py` into `settings_builder`, `exam_loaders`, `exam_transforms`, and `geometry_preview` (stub); `helpers.py` is now a thin facade under the CI line cap. Loader seeds per-exam `d_*` from globals before reset (T20); Settings per-exam offset edits refresh Geometry sliders (T25).
- **Multi-exam Geometry Phase 0** (2026-06-24) — Part II: `geometry_preview.py` lifecycle/slice helpers, `EXAM_INDEX_COLUMN` for stable preview slicing, C1 banner + exam selector, `make_geometry_fig` active-exam/composite args; `reset_results` no longer clears `active_exam_index` (T2).
- **Multi-exam table-origin sliders (Geometry)** (2026-06-24) — Part III: table-origin card visible per active exam in multi-exam mode; slider limits refresh on exam switch; reset commits `meta[active]` (T3, T5a).
- **Multi-exam patient-offset sliders (Geometry)** (2026-06-24) — Part IV: patient card in multi-exam; sliders write `meta[active].d_*` only; composite preview checkbox + C3/C4 captions (T4, T5b, T29, T31).
- **Multi-exam Geometry cross-cutting (Part V)** (2026-06-24) — Calculate per-exam patient-offset summary (`lon/ver/lat`); Settings hides global Phantom spinboxes in multi-exam (C6); `per_exam_offsets_version` refresh; Settings transform → Geometry refresh + event-index clamp (N4); Upload→Geometry exam click; help/docs updated (T10).
- **Fix Geometry exam selector startup** (2026-06-24) — avoid `Invalid value: 0` when no exams are loaded (NiceGUI select requires value in options or None).
- **Fix multi-exam Results stale UI after recalc** (2026-06-24) — rebuild per-exam PSD/metrics and dose-map dialogs when `calc_run_id` changes; clear cached aggregate dose map on each run.
- **GUI decomposition (refactor plan Phase 3, 2026-06-23):** `gui/app.py` slimmed from ~1275 to 245 lines — `index()` now orchestrates layout + `PageContext` and delegates to per-tab `build(ctx)` modules (`gui/tabs/{upload,data,settings,geometry,calculate,results,export}.py`). Shared upload widgets in `gui/widgets/{import_preview,event_table}.py`; concurrency guard and upload temp-file lifecycle in `gui/concurrency.py` and `gui/upload_temp_files.py`. Below-floor kVp pre-calc prompt moved to `gui/tabs/calculate.py`. `app.py` removed from the file-size CI whitelist. Plan archived as `dev-docs/plans/archive/refactor-execution.md`.
- **Export `schema_version` (refactor plan Phase 4.3, 2026-06-23):** JSON/dict exports from `PySkinDoseOutput.to_dict()` and `MultiExamResult.to_dict()` now include top-level `schema_version` (currently `1`) so downstream consumers can detect format changes without relying on package semver.
- **Plotly layout helpers (refactor plan Phase 4.2, 2026-06-23):** `plotting/plot_layout.py` centralizes shared `go.Layout` builders for CLI/notebook geometry, procedure, and dose-map plots; `create_setup_and_event_plot`, `plot_procedure`, and `create_layout_for_dose_map_plots` delegate to it (`gui/figures.py` unchanged).
- **GUI help single source of truth** (2026-06-24): in-app help markdown now lives in `docs/source/gui_help/` and is mirrored to `src/mypyskindose/gui/help/` by `scripts/sync_gui_help.py` (enforced by pre-commit + CI). `positioning_offsets.md` merged from the prior `docs/source/user_guide/` copy and the original GUI version (Overview + 6-step workflow + Tips from the GUI; Coordinate System, Troubleshooting, and Getting More Help from the docs version; 4-row Quick Reference with `Lateral/Longitudinal/Vertical/Rotation` and a MyST footnote). `geometry_workflow.md` and `below_floor_kvp.md` relocated unchanged. New Sphinx toctree entries between `user/user_guide.md` and `getting_started/`. `scripts/check_doc_freshness.py` extended to scan the new directory. `AGENTS.md` Conventions section documents the rule. Plans archived under `dev-docs/plans/archive/`.

### Added

- **Ignored asset advisory check** (2026-06-24): `scripts/check_ignored_asset_files.py` warns (pre-commit hook; `--strict` to fail) when `.png` or `.html` files outside `PlotOutputs/` are untracked or gitignored, including tracked-but-ignored paths that can be dropped from version control while `*.png` / `*.html` remain in `.gitignore`. Restored `wiki/*.png` illustrations after accidental untracking in commit `e856ccd`.

- **User options for below-floor kVp events** (2026-06-19): events with a kVp below the 25 kV HVL table floor can now be handled by an explicit policy instead of being silently clamped. A new setting `below_floor_kvp_policy ∈ {snap (default), skip, manual, exam_average}` (+ `below_floor_kvp_manual`) is applied per exam in `geom_calc.apply_below_floor_kvp_policy()`, called at the top of `calculate_dose()` before the HVL lookup: `snap` keeps the status quo (clamp + flag), `skip` drops the events, `manual` substitutes a fixed kVp, and `exam_average` substitutes that exam's mean in-floor kVp (falls back to `snap` + warns if an exam is all below floor). `geom_calc.count_below_floor_events()` detects affected events; every policy emits a `logger.warning` → `state.calc_warnings`. GUI: a "Below-floor kVp handling" control under Physics settings (`gui/tabs/settings.py`) holds the persistent default, and a pre-calc prompt (`gui/app.py`) appears only when sub-floor events are detected, offering the policy + "don't ask again". Defaults preserve existing results (`snap`). Wired through `PyskindoseSettings`, `settings_example.json`, and `gui/helpers.build_settings`. Tests in `tests/unittests/test_geom_calc.py` (per-policy transforms, detection, all-below fallback) and `tests/unittests/test_gui_below_floor_kvp.py` (detection sum, settings propagation). Completes `dev-docs/plans/archive/hvl-interpolation-and-below-floor-kvp.md`.

- **Multi-exam Data Table exam column** (2026-06-19): in multi-exam mode the normalized event table (`state.rdsr_df`) now tags every row with a display-only `Exam` column (`"#<n> · <file>"`) so it is clear which loaded exam a row came from. Centralized in `gui/helpers.rebuild_rdsr_df()` (replaces four inline `pd.concat` sites); single-exam frames stay untagged and the tag is stripped before the single-exam calculation, so dose output is unchanged. Pinned first in the Data Table; included in normalized CSV/XLSX exports, omitted from raw exports. Unit tests in `tests/unittests/test_gui_rdsr_df.py`.

- **Recursion-to-iteration prep** (2026-06-16): golden baseline test and pinned `dose_map` fixture for `siemens_axiom_artis.dcm` (cylinder phantom); 1100-event stress test; `tests/calculate_dose_recursion_helpers.py` for synthetic normalized events; `slow` pytest marker. Plan in `dev-docs/plans/recursion-to-iteration.md`.

### Changed

- **Dependencies unified into `pyproject.toml` extras** (2026-06-19): removed the legacy `requirements.txt`, `requirements-dev.txt`, and `docs/requirements.txt`, which had drifted out of sync with the `pyproject.toml` extras (e.g. `requirements-dev.txt` installed black/isort/pydocstyle — tools the project no longer runs — while omitting the actual CI toolchain). `pyproject.toml` is now the single source of truth: new `[docs]` (Sphinx, sphinx-rtd-theme, myst-parser, nbsphinx, ipykernel, ipywidgets, pandoc) and `[notebooks]` (JupyterLab) extras hold the previously-requirements-only toolchains, and the `[dev]` extra gained `pytest` and `ruff` to be a true superset of the CI lint/type/test stack. `.readthedocs.yml` now installs `.[docs]` via `extra_requirements`; README/AGENTS install instructions point at the extras. `scripts/check_licenses.py` inventories the full declared extra set (`dev,gui,gui-native,docs,notebooks`) and `dev-docs/THIRD_PARTY_NOTICES.md` is regenerated from `uv sync --all-extras` (pinned by `uv.lock`), making the notices reproducible regardless of which extras a venv installed; the `license-notices` pre-commit hook now also triggers on `uv.lock`. Also dropped the dead `[tool.black]` and `[tool.isort]` config blocks — ruff is the sole formatter/linter.

- **HVL lookup now interpolates off-grid filtration** (2026-06-19): `geom_calc.fetch_and_append_hvl()` replaces the exact-match-with-nearest-snap lookup with **2-D bilinear interpolation over (kVp, Cu)** on the selected `(inherent, Al)` grid slice (`scipy.interpolate.RegularGridInterpolator`, cached per slice). Off-grid copper filtration (tabulated gaps at 0.5/0.7/0.8 mmCu) is now linearly interpolated instead of snapped; out-of-range queries are **clamped** to the nearest grid edge (never extrapolated). Anode angle is **selected** (first-occurrence dedup ≈ 11° where present, else 8°), not interpolated — a discrete tube property. kVp is rounded to its nearest integer node (table is 1-kV dense), so **in-grid results are unchanged** (golden PSD identical; `test_fetch_hvl_from_database` characterization preserved). Per-event `interpolated`/`clamped` warnings flow through the `mypyskindose` logger to `state.calc_warnings` (calc-tab status line + toasts). New tests in `tests/unittests/test_geom_calc.py` (interpolation betweenness, edge clamping, on-grid silence). HVL drives `k_bs` and `k_med`. Shared 2-D clamped-interpolation helper extracted to `src/mypyskindose/grid_interp.py`. First slice of `dev-docs/plans/archive/hvl-interpolation-and-below-floor-kvp.md`; below-floor-kVp user options still pending.

- **k_tab table-attenuation lookup guarded + interpolated** (2026-06-19): `corrections.calculate_k_tab()` no longer crashes on off-grid or unknown beam/device parameters. The old exact-match SQL ending in `c.fetchone()[0]` raised `TypeError` (`None[0]`) and aborted the whole calculation on any untabulated `(kVp, Cu, Al)` tuple or unknown device/plane (e.g. a non-Siemens/Philips export such as GE). Now: exact match stays the primary path (in-table results bit-for-bit unchanged — `test_fetch_correct_table_correction_*` preserved); an unknown device/plane **fails soft to `k_tab=1.0`** with a warning; off-grid copper within a known device is **interpolated over (kVp, Cu)** (per-`(model, plane, Al)` slice, all complete grids) and out-of-range queries are **clamped** to the grid edge. Per-event `no-device`/`interpolated`/`clamped` warnings surface via `state.calc_warnings`. New robustness tests in `tests/unittests/test_corrections.py`. `k_med` intentionally left as nearest-tabulated (cannot crash; documented <1% field-size dependence).

### Fixed

- **Per-event dose loop** (2026-06-16): `calculate_irradiation_event_result()` no longer recurses once per irradiation event; uses an iterative loop so procedures with >1000 events (and future multi-exam runs) do not hit Python's recursion limit. Output verified bit-identical to the prior implementation via golden baseline test.

- **Tabular input Phase 1** (2026-06-09): `src/mypyskindose/input_adapters/` package — shared loader, column mapper, registry, `normalized` schema adapter; handles CSV/TSV/XLSX with encoding fallback (UTF-8/BOM/cp1252), delimiter sniffing, decimal-comma normalization, and offset header detection. CLI flags `--input-schema`, `--sheet-name`, `--input-preview-only`. Python API `analyze_input_file()` and `preview_input_file()`. Architecture layer tests. Full unit test suite with six fixture variants.
- **Tabular input Phase 2** (2026-06-09): `generic_rdsr_like` schema adapter — maps `rdsr_parser()`-style columns to `rdsr_normalizer()` input and produces the normalized DataFrame; `--input-schema auto` with ≥0.20 margin scoring. `GENERIC_RDSR_PATTERNS` and `GENERIC_RDSR_COLUMN_NAMES` in `column_mapper.py`; `NORMALIZED_COLUMN_CANONICAL` for proper-case output matching `rdsr_normalizer()`. Test fixture `generic_rdsr_events.csv` (21-event Siemens AXIOM-Artis).
- **Tabular input Phase 3** (2026-06-10): `radimetrics` schema adapter in `input_adapters/radimetrics.py`; `RADIMETRICS_PATTERNS` and `RADIMETRICS_COLUMN_NAMES` in `column_mapper.py`; unit conversions (reference dose mGy→Gy, field area cm²→m², exposure mAs→µAs) with provenance tracking; unknown model warning (non-blocking); auto-detection support; synthetic fixture `radimetrics_events.csv` (5-event Siemens AXIOM-Artis); 8 new tests (46 total for input_adapters). GUI schema selector updated to include "Radimetrics CSV".
- **Tabular input Phase 4** (2026-06-10): `dosetrack` schema adapter in `input_adapters/dosetrack.py`; `DOSETRACK_PATTERNS` and `DOSETRACK_COLUMN_NAMES` in `column_mapper.py`; Equipment Name → Manufacturer/ModelName inference via `MODEL2MANUF` (`AXIOM-Artis`→Siemens, `Azurion`/`Allura Clarity`→Philips); `ffill()` for hierarchical DoseTrack row format; integer Plane Code → "Single Plane"/"Plane A"/"Plane B"; unit conversions (Air Kerma mGy→Gy, DAP Gy·cm²→Gy·m², Tube Current µA→mA); `CollimatedFieldArea_m2` derived from `DAP / (DoseRP * ((DSI-150)/DSD)²)` formula; Siemens filter thickness max=min; Philips semicolon-split Al;Cu filter thickness; Philips lat/lon swap warning; registered in registry with auto-detection support; synthetic fixture `dosetrack_events.csv` (5-event AXIOM-Artis); 10 new tests (56 total for input_adapters).
- **Vendor adapter stubs** (2026-06-10): `qaelum.py`, `dosemonitor.py`, `dosewatch.py` — each has empty `VENDOR_COLUMN_NAMES`/`VENDOR_PATTERNS` with `TODO` notes and an `adapt()` that raises `NotImplementedError` with step-by-step implementation instructions. Wired into registry for explicit `--input-schema` selection; excluded from auto-detection until column maps are populated. Qaelum, DoseMonitor, and DoseWatch documented as Phase 5+ placeholders in `TABULAR_RDSR_INPUT_PLAN.md` and `FEATURE_INVENTORY.md`.
- **Header-row detection fix** (2026-06-10): `detect_header_row` threshold changed from fraction-based (`matched/total_cells ≥ 0.05`) to absolute hit count (`matched_columns ≥ 5`). Fixes false-negative on exports with 100+ columns where few columns are in the known set. `_score_row` now also normalizes `known_names` before comparison so underscore-containing entries in `GENERIC_RDSR_COLUMN_NAMES` (e.g. `"distancesourcetodetector_mm"`) correctly match normalized cell values (`"distancesourcetodetector mm"`). `_score_schema` (auto-detection) is unaffected — it uses its own `.lower()`-only normalization.
- **Tabular input Phase 5** (2026-06-10): GUI upload tab now accepts `.csv`, `.tsv`, `.xlsx`, `.xlsm` in addition to `.dcm`; routes to `load_tabular()` helper; schema selector dropdown (Auto-detect / Normalized / Raw RDSR-like / Radimetrics CSV / DoseTrack XLSX/CSV); import preview panel showing schema, encoding, delimiter, header row index, column mapping table, warnings, and first 5 normalized events; **individual coordinate correction toggles** (Swap lateral ↔ longitudinal `Tx↔Tz`, Flip primary angle `Ap1×−1`, Flip secondary angle `Ap2×−1`) with tooltips, each its own inverse applied live to `state.rdsr_df`; **intelligent transform defaults** auto-set from detected manufacturer (GE Radimetrics and Philips DoseTrack auto-enable lat/lon swap) with override hint label; **XLSX sheet picker** shown only for multi-sheet files, re-parses on change without overwriting user transform choices; Calculate tab blocked on import errors; Data Table tab shows source filename and schema. Tabular provenance now preserved in JSON exports (`tabular_input` key) and HTML exports (HTML comment in `<head>`).
- **Vendor coordinate documentation**: new "Tabular input coordinate handling" section in `VENDOR_COORDINATE_SYSTEMS.md`; `TabularImportOptions` plan (Phase 3+) documented in `TABULAR_RDSR_INPUT_PLAN.md`; DoseTrack Philips lat/lon swap finding added.
- **Reference implementations saved**: `dev-docs/references/` now contains `dhen2714_radimetrics.py`, `dhen2714_dosetrack.py` (from `github.com/dhen2714/PySkinDose`), and `psdcalcrework_io_utils.py` (from private repo) with findings summary.

- Harness docs: `TO_DO.md` cleanup (pending vs open questions vs completed); `FEATURE_INVENTORY.md` §0 harness/CI shipped features; GUI doc consolidation (`GUI_PLAN.md` §0 supersedes `UI_ANALYSIS.md`); `scripts/generate_ui_values.py` for auto-generated `UI_values.md`; `dev-docs/references/` stub; Phase 6 plan lifecycle closed.
- Harness docs: `check_doc_freshness.py` now scans `CHANGELOG.md` for `FEATURE_INVENTORY` contradictions; doc-gardening cadence documented in `HARNESS_ENGINEERING.md`.
- Harness CI: **basedpyright** `typecheck` job (strict — any type error fails); optional baseline helpers in `scripts/type_baseline.sh`; `[dev]` optional dependency.
- Harness CI: **gitleaks** secret scanning workflow on push/PR.
- Harness CI: **bandit** `bandit` job (Python SAST on `src/mypyskindose` + `scripts`; medium+ severity gate).
- Harness CI: **pip-audit** `dependency-audit` job (core + `[dev]` + `[gui]` extras; fails on known CVEs).
- Harness CI: **license compliance** — `scripts/check_licenses.py` in `dependency-audit` job; policy in `dev-docs/LICENSE_COMPLIANCE.md`; inventory in `dev-docs/THIRD_PARTY_NOTICES.md`.
- Harness local hooks: **pre-commit** config (commit: ruff, gitleaks, bandit, doc-freshness; pre-push: basedpyright).
- Harness Phase 5: GUI smoke tests (`tests/gui/`) with NiceGUI user simulation; `gui-smoke` CI job; `tests/scripts/launch_gui_headless.py`.
- Harness Phase 4: package layering documented in `CODEBASE_OVERVIEW.md`; structural layer tests in `tests/unittests/test_architecture_layers.py`.
- Harness Phase 3: `python -m build` in CI (`package-build` job on Ubuntu, Python 3.12); local full checks now match CI.
- Harness Phase 2: root `CHANGELOG.md`; `python -m compileall src/mypyskindose` in CI; GitHub Actions upgraded to current majors.
- Harness Phase 1: `scripts/check_doc_freshness.py` and Ubuntu CI job for broken internal markdown links and checkable `FEATURE_INVENTORY.md` contradictions.
- Harness Phase 0: `dev-docs/index.md` documentation catalog; expanded source-of-truth map in `dev-docs/HARNESS_ENGINEERING.md`; `design.md` renamed to `DESIGN.md`.

### Changed

- **Per-exam corrections moved to Settings tab** (2026-06-19): the editable per-exam controls (patient offsets, coordinate corrections, table-origin override, "Apply global to all") now live in a new **Settings → Per-exam corrections** section (`gui/tabs/_per_exam.py`, registered via `ctx.refresh_per_exam`) instead of the Upload tab, so each exam is edited separately and apart from the global settings. The Upload tab keeps a compact loaded-files summary (badges, event count, warnings, remove button) and points to Settings for edits. Trims `gui/app.py` by ~225 lines.
- Harness docs: document master vs execution vs archive plan conventions in `HARNESS_ENGINEERING.md`; add `dev-docs/plans/archive/` (basedpyright plan); sync `TO_DO.md` with shipped tabular Phases 3–5; update `dev-docs/index.md` catalog.
- Repository hygiene: stop tracking build artifacts (`dist/`), Jupyter checkpoint notebooks, legacy `phantom_data/old/` meshes, local `debug.json`, ad-hoc `_test_gui_import.py`, and duplicate `.windsurf/` rules; expand `.gitignore` for `PlotOutputs/`, coverage output, and local agent config.
- Type checking: resolved all 147 basedpyright errors; CI now runs strict `basedpyright` (no baseline). Optional incremental baseline workflow documented in `.basedpyright/README.md` with `scripts/type_baseline.sh`.
- Pre-commit: `cleanup-old-backups` hook removes `backups/*.bak` files last touched more than 5 commits ago; `backups/` added to `.gitignore`.
- Harness Phase 2: stop tracking generated `src/mypyskindose.egg-info/`; `.gitignore` covers egg-info and standard Python build artifacts.
- Harness Phase 2: CI `flake8` limited to syntax/fatal errors (`E9,F63,F7,F82`); style overlap with `ruff` (120-column) removed from CI.
- Harness Phase 2: `.github/workflows/ci.yml` and `release.yml` use `actions/checkout@v4` and `actions/setup-python@v5`.
- CI test matrix: full 3 OS × 4 Python on pull requests and `main` pushes only; other branch pushes run a single Ubuntu + Python 3.12 `build` cell (other jobs unchanged).
- Local hooks: **basedpyright** moved to pre-push only via pre-commit (`pre-commit install --hook-type pre-push`); removed manual `scripts/pre-push.sh`.

### Fixed

- Dose calculation: `calculate_k_isq` now returns one inverse-square-law factor per hit cell for any number of hits. A `len(cells) > 3` guard previously fell back to `norm(axis=0)` for events hitting ≤3 skin cells, which crashed (`operands could not be broadcast (2,) (3,)`) for 1–2 hits and silently mis-dosed exactly-3-hit events. Affected exports whose geometry clips the phantom at only a few cells.
- Dose output template: `k_med` placeholder aligned to scalar `float`; zero-hit events now write explicit correction slots (`k_bs` empty array, `k_med` 0.0 meaning not applied, real per-event `k_tab`) instead of leaking template placeholders. New-geometry zero-hit events no longer carry stale `k_isq` / `field_area` from the prior event.
- Pre-commit backup cleanup: new untracked `backups/*.bak` files are no longer deleted just because the same path was touched in older git history.
- Pre-commit backup cleanup: a backup whose path is still tracked in `HEAD` but was recreated/force-staged (or locally modified) with new content is now protected too — commit-age deletion is skipped when the path has pending staged/unstaged changes, deferring to the mtime fallback.
- Normalization settings: `update_translation_offset` and `update_rotation_direction` now apply vendor overrides from JSON/settings (previously no-ops when values were already initialized).
- Phantom: cylinder mesh resolution assertions run after resolution is assigned (basedpyright refactor had broken cylinder phantom creation).
- Type-check fixes for unit tests (2026-06-24): resolved 10 basedpyright errors blocking the pre-push type check. `tests/unittests/test_check_doc_pruning.py` now passes a structural lambda matching the `GitAgeProvider` protocol's `relative_path` parameter (and wrapping `dict.get`) instead of binding the `dict.get` bound method directly; `tests/unittests/test_plot_layout.py` reads margin values through `to_plotly_json()` to avoid basedpyright's spurious `tuple[Unknown, ...] | None` inference for the untyped plotly `Layout.margin` property. No behavior change.

## [25.1.1] - 2025-01-01

### Added

- MyPySkinDose fork baseline: peak skin dose estimation and 3D skin dose maps from fluoroscopic RDSR data.
- NiceGUI application (`python -m mypyskindose --mode gui`).

[Unreleased]: https://github.com/kgrizz-git/GUISkinDose/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/kgrizz-git/GUISkinDose/compare/v1.1.2...v1.2.0
[1.1.2]: https://github.com/kgrizz-git/GUISkinDose/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/kgrizz-git/GUISkinDose/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/kgrizz-git/GUISkinDose/releases/tag/v1.1.0
[1.0.0]: https://github.com/kgrizz-git/GUISkinDose/compare/v25.1.1...v1.0.0
[25.1.1]: https://github.com/kgrizz-git/GUISkinDose/releases/tag/v25.1.1
