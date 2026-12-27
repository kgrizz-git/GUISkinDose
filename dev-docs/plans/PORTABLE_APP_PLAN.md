# Portable desktop app — GUISkinDose

_Status: in progress. Phase 0 and Phase 0b are done apart from the manual window checks and a published signed Full macOS release. Phase 1 partial: editions, Light PNG gate, WebView2 pre-check, Windows edition matrix, `portable-spike.yml` macOS arm64 and Linux x86_64 jobs, and frozen Full `--png-check` on run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) (2026-11-07) are in. macOS release signing and the Intel macOS Full dispatch (run [42745712842](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42745712842), 2026-11-09) are done. Linux air-gapped proof and clean-VM smokes remain open._
_Created: 2026-10-17._
_Parent hub: [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md)._
_Feasibility note: [references/PORTABLE_EXECUTABLE_PACKAGING.md](../references/PORTABLE_EXECUTABLE_PACKAGING.md)._

## Goal

Ship a double-clickable desktop app for people who do not install Python: unzip (or open) a per-OS build, get the existing NiceGUI window, load an RDSR, calculate, and export. Processing stays on the machine. No exam data leaves the computer.

Two builds, same program. Full Windows becomes a public download only in Phase 5, once it is signed:

| Build | Who it is for | Phantom payload | PNG / browser | Windows window |
|-------|----------------|-----------------|----------------|-----------------|
| **Light** | First download, quick trials, smaller transfer | A small clinical starter set, installed and usable offline | No bundled browser. PNG dose-map export is not offered, including inside PDF and DOCX | Uses the WebView2 runtime already on the PC. If it is missing, a message explains how to get it (see Phase 1). Does not ship the 250 MB Fixed Version runtime |
| **Full** | Clinical library, air-gapped workstations | Every shipped clinical STL, including arms-down twins and the preferred preview | Bundled Chromium so Kaleido PNG export works offline | Ships the Fixed Version WebView2 runtime so the window opens with no admin install |

A later phase lets a Light install add the rest from a phantom pack: download when the network is allowed, or install a pack zip with no network. The pack is data, not a second application.

## What exists today

The GUI already runs as `python -m guiskindose --mode gui`, with `--native` opening a pywebview window. Source checkouts also have double-click launchers with the app icon ([DESKTOP_LAUNCHERS_PLAN.md](DESKTOP_LAUNCHERS_PLAN.md)); they still need Python. There is no freeze pipeline and no installer yet; Python users install from PyPI (from `1.1.0`). Mesh lookup is confined to the package directory `src/guiskindose/phantom_data/` (`resolve_human_mesh_stl_path`). A frozen bundle is often read-only and signed, so extra phantoms cannot be dropped into that directory. They need a separate user library.

## Measured sizes (2026-10-17, this tree)

`du` on `src/guiskindose/phantom_data/`: **67 MB**, 138 STL files. The class rows below are byte sums, which add to 70.1 MB.

| Class | Files | Size |
|-------|------:|-----:|
| Full clinical meshes | 23 | 30.1 MB |
| Arms-down twins | 23 | 30.8 MB |
| Reduced previews | 92 | 9.2 MB |
| of which `_reduced_3000t` | | 6.9 MB |
| of which `_reduced_1000t` | | 2.3 MB |

Each full mesh is about **1.3 MB** (`hudfrid.stl` is 0.68 MB). A starter of `adult_male`, `adult_female`, and `hudfrid`, both poses, both preview resolutions, is **8.6 MB**.

Other project data that a freeze must include. `corrections.db` is not on this list: the runtime reads the packaged CSVs and ignores a `corrections.db` in the working directory (`correction_data.resolve_corrections_source`).

| Data | Size |
|------|-----:|
| HVL / correction CSVs under `table_data/` | 6.3 MB |
| Example RDSR and tabular files under `example_data/` | 1.2 MB |
| GUI help | 72 KB |

The development virtualenv is about 1.1 GB and is the wrong number to quote. Most of it is tools that must not ship (Playwright and its Node wheel alone are about 336 MB, plus basedpyright, Jupyter, Sphinx, spaCy). Libraries the app actually imports, measured in that same environment:

| Package | Size |
|---------|-----:|
| scipy | 76.5 MB |
| pandas | 47.9 MB |
| plotly | 44.8 MB |
| nicegui | 27.1 MB |
| numpy | 23.2 MB |
| Pillow | 14.0 MB |
| pydicom | 10.6 MB |
| reportlab | 6.3 MB |

Those eight are about **250 MB** before their smaller transitive dependencies and the embedded Python runtime (the local 3.14 framework is 81 MB; a freeze ships a subset). PyInstaller onedir output is larger than the sum of inputs, then a zip compresses it. **Phase 0 must publish the real onedir and zip sizes for the Light shape and the Chromium-Full shape.** Phase 4 adds the WebView2 runtime delta for Full Windows. Until then, use these planning ranges only:

| Build | What dominates | Planning range (compressed zip) |
|-------|----------------|----------------------------------|
| **Light** | Scientific libraries. No Chromium, no WebView2 runtime. About 20 MB of meshes. | Low hundreds of MB |
| **Full** | The same libraries, plus Chromium (often 150 MB or more) and, on Windows, the Fixed Version WebView2 runtime (Microsoft documents it as over 250 MB) | Higher than Light by those runtimes plus ~45 MB of extra meshes |

A single "low hundreds of MB" figure fits Light. It is the wrong figure for Full.

**Phantoms are the largest project asset and a small slice of the app.** 67 MB against ~250 MB of named libraries is roughly a fifth of the library payload, and less of the zipped download. Dropping the catalog to an ~9–20 MB starter saves on the order of **50 MB uncompressed**. That is worth doing. It does not turn the download into a small utility.

PNG export is a separate payload from the meshes. Kaleido 1.5 in this environment is 328 KB and does not vendor a browser. `fig.to_image()` starts a Chromium-family browser through `choreographer` (a previously downloaded browser, then Google Chrome, Chromium, Edge, Brave, or Vivaldi). Safari and Firefox are not used. The native window uses the operating-system web view, and Kaleido does not drive that window. HTML dose maps do not need a browser.

The browser that choreographer would download on its own is **Chrome for Testing**, not open-source Chromium. The pin in this environment (`choreographer` `last_known_good_chrome.json`) points at `storage.googleapis.com/chrome-for-testing-public/` build 142.0.7444.175. That is Google's Chrome build. **Full does not ship Chrome for Testing.** The bundle candidate is a Chromium build, and Phase 0 records its license text and third-party notices before any Full zip is built. The candidate is a whole distribution directory, not one binary. On macOS it is a nested app bundle with helper apps. `chrome-headless-shell` is not an escape from that: it is published as part of Chrome for Testing, on the same `chrome-for-testing-public` host, so it faces the same redistribution stop. Kaleido 1.5 passes plain `--headless`, so the build must support headless mode.

choreographer 1.4.0 looks for a browser in this order: a browser it downloaded earlier, then `BROWSER_PATH`, then typical install paths. So `BROWSER_PATH` loses to a Chrome for Testing that `kaleido_get_chrome` once downloaded on that machine. Full must pass the bundled path explicitly instead, for example with `kaleido.start_sync_server(path=...)` in the process that renders. Kaleido also starts Chromium with `--no-sandbox` by default (`enable_sandbox=False`). Full records whether it turns the sandbox on.

Two more Kaleido behaviors break offline PNG in a freeze:

- On macOS and Linux, choreographer does not run Chromium directly. It runs `[sys.executable, _unix_pipe_chromium_wrapper.py, <browser path>]` (`choreographer/browsers/chromium.py`, `get_cli`). In a PyInstaller app, `sys.executable` is the app's own bootloader, not Python, so the upstream wrapper script never runs unless the frozen entry handles that argv shape. Windows skips the wrapper, so a Windows PNG success says nothing about macOS or Linux. The fix is implemented in `packaging/portable/entry.py` and `guiskindose/export/png_browser.py` ([archive/PORTABLE_BROWSER_WRAPPER_PLAN.md](archive/PORTABLE_BROWSER_WRAPPER_PLAN.md)). Frozen Full `--png-check` on macOS and Linux recorded on Actions run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) (2026-11-07).
- Kaleido's page template loads MathJax from `cdnjs.cloudflare.com` unless `mathjax=False`, and falls back to `cdn.plot.ly` when no local `plotly.min.js` is found (`kaleido/_page_generator.py`). Plotly's `to_image` options are ignored once the sync server is running. So Full starts the server itself with the browser path and `mathjax=False`.

Kaleido also writes each figure page into a temp directory before Chromium loads it (`kaleido.py`, `TmpDirectory`). A dose map is clinical data, so that directory follows the same purge, permission, and no-identifier rules as the log.

## Recommendation

1. **Ship Light and Full as two GitHub Release assets per OS.** Same code, different phantom payload. Full is the air-gapped clinical download. Light is the smaller first download.
2. **Add an in-app phantom library after the freeze works**, not before. The same signed manifest installs a pack from a zip (offline) or from the matching GitHub Release (online). Hospitals that block outbound traffic still get the full catalog by choosing the Full zip.
3. **Light omits PNG export and does not bundle a browser. Full bundles Chromium, not Chrome for Testing.** Both builds still export HTML, JSON, and CSV. PDF and DOCX still generate; in Light, embedded dose-map images are omitted with the existing "image unavailable" notice. Full passes the bundled Chromium path to Kaleido explicitly so PNG works with no system browser and no network. If that Chromium license does not allow redistribution, stop before Phase 1 and drop the air-gapped PNG promise. Full then uses a Chromium-family browser already installed on the machine, and the release notes say PNG does not work offline.
4. **Do not vendor a second copy of the meshes inside the Python wheel and the app.** The wheel can keep today's full `phantom_data/` for `pip` users. The Light freeze uses an explicit include list. Pip behavior does not change in v1. `pip install` keeps Kaleido and still uses whatever Chromium-family browser is on the machine.

### Proposed Light set (product choice, not locked)

Enough to run a real adult case, a pediatric case, and one larger habitus, offline, with arms at the side:

- `hudfrid`, `adult_male`, `adult_female`
- `ped_5y_male`, `ped_5y_female`
- `adult_bariatric_male_1`, `adult_bariatric_female_1`
- the `_arms_down` twin of each
- `_reduced_3000t` previews only (Settings already prefers these)

The 8.6 MB figure above is only `adult_male`, `adult_female`, and `hudfrid`. This seven-base set is about **20 MB** (byte sum) (full meshes near 1.3 MB, both poses, plus `_reduced_3000t`). It does **not** include ectomorph, endomorph, senior, junior, preschool, or 10-year meshes. A Light user who needs one of those installs a phantom pack (Phase 2) or downloads Full.

The Full build keeps the current 23 + 23 clinical meshes and their `_reduced_3000t` previews. Both app builds drop `_reduced_1000t` (2.3 MB). The pip wheel keeps those legacy previews until a separate cleanup, so a wheel and an app zip are not the same phantom tree. That divergence is intentional for v1 and is a follow-up, not part of the freeze.

Plane and cylinder phantoms are generated in code. They are in every build and are not part of the catalog.

## Non-goals

- One binary that runs on Windows, macOS, and Linux.
- Committing built executables, or putting PHI fixtures in a release zip.
- A Java / JVM wrap of the stack.
- An auto-updater, an update check, or crash reporting. Nothing phones home with usage, hostnames, or exam metadata. A new version is a new download. Uninstall is deleting the unzipped app. The user phantom library is outside that folder and stays until the user deletes it.
- Replacing `pip install` or the CLI. The frozen app is an extra channel.
- **No App Store distribution in v1** (neither macOS App Store nor Microsoft Store). Shipped channel is GitHub Release zips; Phase 5 adds Authenticode for direct download. **Future options** — Store MSIX, winget, and IT context — are documented in [Future distribution channels](#future-distribution-channels-post-v1) with [../references/WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md).
- Defeating AppLocker, WDAC, or other site allow-lists. Signing makes the publisher identifiable. It does not force a hospital policy to allow it. Maintainer anecdote only (UNVERIFIED): some sites may allow Store installs while blocking ad-hoc `.exe` downloads; many others block the Store via policy — see [Hospital IT and end-user trust](#hospital-it-and-end-user-trust).
- Stripping Mark of the Web, packing or obfuscating the executable, or asking the user to turn antivirus off.
- Trimming scipy/pandas to shrink the download. That is a different project, and it risks the dose path.

## Design

### Freeze

- Tooling: plain PyInstaller pinned at 6.15 or later (6.15.0 added Python 3.14), unless Phase 0b's decision-log entry switches macOS to Briefcase. `nicegui-pack --windowed` also produces a macOS `.app`, but it is skipped because the plan needs a custom entry and a post-build Chromium copy. The freeze names the native dependencies explicitly: `pythonnet` and its CLR loader on Windows, and the PyObjC frameworks pywebview uses on macOS (Cocoa, WebKit, Quartz, Security, UniformTypeIdentifiers). `gui/app.py` also imports `AppKit` directly. `ui.run(reload=False)`. On Windows and macOS the frozen entry calls `run_gui(native=True)`. On Linux v1 it calls `run_gui(native=False)` and opens the system browser on loopback. WebKit2GTK is a system package that needs root to install, so native Linux is not part of v1. On Windows, PyInstaller's `--windowed` switch only hides the console. On macOS it is the switch that produces the `.app` bundle.
- Entry: a dedicated frozen entry script, not `guiskindose.__main__:cli`. NiceGUI spawns the native window in a child process that re-executes the entry with `--multiprocessing-fork` arguments. On Unix, choreographer also re-execs the bootloader with `_unix_pipe_chromium_wrapper.py` in `argv`; the entry performs that pipe-wrapper handoff before it routes streams or calls `multiprocessing.freeze_support()` ([archive/PORTABLE_BROWSER_WRAPPER_PLAN.md](archive/PORTABLE_BROWSER_WRAPPER_PLAN.md)). The entry first points `sys.stdout` and `sys.stderr` at the log sink, then calls `multiprocessing.freeze_support()` at import time, before any project import. `freeze_support()` recognizes those arguments on every OS and hands the child to multiprocessing. Without it, the child runs `get_argument_parser`, exits, and pays the import cost of nicegui and pandas. The entry calls `run_gui` only under `if __name__ == "__main__":`, with no CLI parsing. `__mp_main__` is not needed, because the app runs with `reload=False`. The Windows and macOS freezes include `pywebview` (pin `>=6.1`; the lock has 6.2.1). Drop test-only packages such as `pytest-asyncio` from the freeze even though they sit in the `gui` extra.
- Layout: **onedir**, zipped for download. What the user double-clicks:
  - Windows: the `.exe` PyInstaller writes in the onedir.
  - macOS: the `GUISkinDose.app` that PyInstaller's onedir `--windowed` build writes (`Contents/MacOS`, `Contents/Frameworks`), with `--osx-bundle-identifier`. Do not hand-roll a wrapper. Archives are made with `ditto -c -k --keepParent`, because `zip -r` breaks the framework symlinks.
  - Linux: the executable (browser mode) plus a `.desktop` file in the zip.
- Architectures: Windows x64. macOS arm64 and x86_64 as separate builds on matching runners, unless Phase 0b shows a universal2 build is practical. Linux x86_64. PyInstaller does not cross-compile.
- Rebuild on each OS. Artifacts are GitHub Release assets only, after privacy and release gates. No binaries in git. Each fetched browser or runtime is pinned by version and sha256 in the CI job.
- Bundle: Python runtime, runtime dependencies, `table_data/` (collected as package data so `importlib.resources` resolves it), packaged GUI help, `gui/static/` (fonts), `gui/ui_copy.json`, `settings_example.json`, `normalization_settings.json`, the kerma-meter example under `example_data/kerma_meter/` (the in-app help already tells users that CSV is installed with the package), and the bundled examples the Upload tab lists: the synthetic RDSR files under `example_data/RDSR/` and the tabular CSVs under `example_data/tabular/`. It also bundles the equipment-profile templates under `example_data/equipment_profiles/` (`*.json`, `*.csv`, `*.md`), which users copy to write their own profiles. Each shipped DICOM already carries an approved-inventory hash. Full also bundles the Chromium build from Phase 0 and passes its executable path to Kaleido explicitly. On macOS that path is inside the bundle, such as `Chromium.app/Contents/MacOS/Chromium`. On macOS the browser bundle is copied into the built `.app` with `ditto` after PyInstaller runs, not through `--add-data`, so its helper apps and symlinks survive; it is then signed inside-out.
- Omit from the freeze: dev and docs extras, Playwright, Jupyter, Semgrep, `corrections.db`. Light also omits the Chromium binary and the WebView2 Fixed Version runtime.
- Edition is `guiskindose/_edition.py`. The committed source file is `EDITION = "full"`, and a test asserts that. `guiskindose/edition.py` reads it (`current_edition()`, `png_export_available()`) and holds the Light and Full phantom include lists that drive the spec. The freeze copies the package to `tmp/portable/stage/<edition>/`, rewrites that copy's `_edition.py`, and freezes the copy, never the source tree. `--add-data` cannot shadow a collected module. The frozen self-check reports the edition, and CI asserts it. An environment variable does not override it, and an unknown value reads as `light`. The GUI hides the PNG card when the edition is `light`. Every `to_image` caller checks the edition before it builds a figure: `export/images.render_dosemap_png` returns `None`, `gui/figures.make_dosemap_png` raises `PngExportUnavailableError` (it raised on every failure already), and the static writer in `plotting/create_dose_map_plot.py` prints a notice and stops. `gui/tabs/export.py` reaches PNG only through those functions. The rich report embeds these images too, so a Light build returns "image unavailable" without starting a browser. Windows ships Edge, and Kaleido would use it if those functions still ran.
- A windowed build has no console, so `sys.stdout` and `sys.stderr` can be `None`. `print()` and the console log handler then drop their output silently; nothing crashes, but nothing is recorded either. The frozen entry routes startup messages to the log sink, never to stdout. That sink is the Native GUI optional file logging item in [TO_DO.md](../TO_DO.md): a temp-path file with rotation, session purge, `0o600` permissions, and an opt-out for shared machines. It is implemented for the frozen entry only (`debug.default_native_log_path()`, opt-out `GUISKINDOSE_NO_FILE_LOG`). Source-checkout `--native` runs still have no file sink, and that remains open. A persistent log location is a privacy decision; if the freeze needs one, amend the TO_DO design and `PRIVACY_AND_SENSITIVE_ASSETS.md` in the same PR. The log has no filenames, no absolute paths, and no identifiers.

### Phantom library

Today the mesh list comes from globbing the package directory, and at least four places compute that directory from `__file__` (`gui/helpers.py`, `gui/phantom_preview.py`, `package_phantom_data_dir`, and the package `__init__`). `resolve_human_mesh_stl_path` checks a safe-stem pattern and file existence. It is not an allow-list. The GUI selector falls back to `hudfrid` when that mesh is installed, otherwise the first clinical mesh, and explains the change when a stem is not selectable (`canonicalize_human_mesh_selection`). Phase 2 replaces all of that with a canonical catalog constant and one resolution entry point, used by `Phantom`, the preview, mesh measurement, and the selector. It removes that replacement. A user mesh whose stem matches a shipped mesh is refused.

Lookup order, confined to known roots and safe stems:

1. Shipped payload inside the bundle (`phantom_data/` or the frozen equivalent).
2. User library (writable, outside the bundle), only for a clinical catalog stem this payload does not already contain.

A user-library file never shadows a shipped file of the same stem.

The user library for extra phantoms lives outside the bundle. Window geometry and the equipment-profile store already use `~/.guiskindose/` (`gui.json`, the profile store). Keep that directory. Do not invent a second scheme for those files. Uninstall notes name both `~/.guiskindose/` and the phantom directory.

| OS | Extra phantoms |
|----|----------------|
| macOS | `~/Library/Application Support/GUISkinDose/phantoms` |
| Windows | `%LOCALAPPDATA%\GUISkinDose\phantoms` |
| Linux | `$XDG_DATA_HOME/guiskindose/phantoms`, or `~/.local/share/guiskindose/phantoms` when `XDG_DATA_HOME` is unset |

Resolution must keep rejecting `..`, separators, and stems outside the safe pattern.

A **phantom pack** is a zip of `.stl` files plus a manifest. The manifest lists stem, byte size, sha256, pack version, and the app versions it is allowed to serve. Install verifies the hash against the manifest, and the manifest hash against a value shipped in the app (or a release asset the app was built to expect). Unknown stems, extra archive members, and path traversal fail closed. The pack contains meshes only.

Settings lists the whole clinical catalog. Installed meshes are selectable. Missing meshes are visible as not installed, with two actions: install from a pack zip, and download this mesh or the full catalog when a network fetch is enabled. Dose calculation refuses a missing mesh with that same explanation. It does not silently fall back to another body.

Pack version follows the app version. A pack from 1.2 is not assumed to fit a 1.3 geometry frame. The manifest says which app versions it matches.

### Network

Download URL is fixed at build time to that version's GitHub Release asset (HTTPS). The app does not accept an arbitrary URL from the user. GitHub release downloads redirect to its asset CDN (`release-assets.githubusercontent.com` today, `objects.githubusercontent.com` historically), so those hosts are allowed explicitly. Any other redirect is rejected. The sha256 pin is the real trust anchor. No identifiers, filenames, or absolute paths are logged. Failure is offline-safe: the meshes already installed keep working.

Fetching is off until the user asks. There is no background check.

### Trust and first launch

An unsigned Windows `.exe` gets a SmartScreen warning. An unsigned, quarantined macOS `.app` is blocked outright; since macOS 15 the user must go to System Settings → Privacy & Security to allow it. So public macOS zips are signed and notarized from Phase 1 on. A zip of an onedir is the v1 download. Phases 0–3 do **not** yet produce a Windows build that a standard user can open on every PC.

What Phases 0–3 do promise: no installer, no copy into `Program Files`, and no request for administrator rights. The user unzips into a folder they can write and double-clicks the `.exe`. On Windows, Full must sit on an NTFS folder in the user profile. A USB stick formatted FAT32 or exFAT cannot store the AppContainer permissions the Fixed Version runtime needs, and that runtime does not run from a network path. Phantom packs go in the per-OS phantom directory above. Uninstall is deleting the unzipped folder, plus `~/.guiskindose/` and the per-OS phantom directory if the user also wants preferences, profiles, and extra meshes gone.

What they do not promise, and later phases take on:

| Block | Why a standard user gets stuck | When it is handled |
|-------|--------------------------------|--------------------|
| Missing WebView2 runtime | pywebview 6.2.1 falls back to the old MSHTML engine when WebView2 is missing. NiceGUI does not run there, and the window process can fail while the server stays up. | **Phase 1** checks for WebView2 before `ui.run`, in every edition, and shows a message. No installer, no MSHTML fallback. **Phase 4** ships the Fixed Version runtime in the Full Windows zip only |
| Unknown publisher (SmartScreen, Gatekeeper) | Windows shows a warning. "Run anyway" is not an admin step, but many people stop there. A brand-new certificate still warns until it gains reputation. macOS blocks an unsigned download. | macOS: Phase 1 signs and notarizes. Windows: Phase 5 adds Authenticode |
| Antivirus heuristics | PyInstaller onedir builds, and a bundled browser, are often flagged. A packer makes that worse. | Phase 5 records a Defender scan of the signed zip. No packer, no "disable your antivirus" instruction |
| Hospital allow-lists (AppLocker, WDAC) | IT can block any publisher, signed or not. This project cannot bypass that. | Out of scope. Release notes say the site admin must allow the signed publisher |
| Mark of the Web | A browser download marks the zip. The app must not strip that mark. | Signing is the mitigation, not deleting `Zone.Identifier` |
| Network or UNC launch | Microsoft's Fixed Version runtime does not run from a network path. This applies to the Full Windows zip. | Phase 4 release notes say to copy the Full folder onto the PC first |

NiceGUI 4 sets the browser floor for every edition: WebView2/Edge 121 or newer on Windows,
macOS 14.2+ (Safari 17.2 WebKit) for `--native` on macOS, and Chrome/Edge 121+ or Safari
17.2+ in browser mode. The Phase 1 WebView2 pre-check rejects a runtime older than 121.

The frozen Windows manifest must not set `requireAdministrator`. Linux builds must not be setuid. macOS builds must not include a privileged helper. The macOS `Info.plist` sets `NSAppTransportSecurity` → `NSAllowsLocalNetworking`, because the native window loads `http://127.0.0.1` and App Transport Security can block that from macOS 14.

## Phases

Each phase is a separate PR. Do not start Phase 1 until Phase 0 and Phase 0b have written their sizes and the tool decision.

### Phase 0 — Spike on Windows

The failures that matter for a no-admin PC are Windows-only. Do this spike on Windows. Phase 0b is a macOS spike that runs alongside it. Linux checks belong to the Phase 1 Linux CI job.

- [x] Freeze `run_gui(native=True)` with the **full** phantom payload, `table_data/`, the Upload examples, `pywebview`, GUI help, `gui/static/`, `gui/ui_copy.json`, `normalization_settings.json`, and `example_data/kerma_meter/`.
- [x] Write the dedicated frozen entry as described under Freeze. Confirm the native window child starts. The entry is `packaging/portable/entry.py`. CI saw two `GUISkinDose.exe` processes 15 s after launch. A onedir build runs as one process, so the second one is the window child. Nobody has yet looked at the page the window renders.
- [x] Verify export with `git` absent. `safe_output` already catches `OSError`, uses `CREATE_NO_WINDOW`, and skips the checkout check when frozen (shipped 2026-10-18). Acceptance runs with `git` removed from `PATH` and still saves HTML.
- [x] Build the log sink from the TO_DO design. Confirm a windowed launch does not crash when `sys.stdout` is `None`, and that the log file is created. Only the frozen entry uses it so far. It calls `debug.default_native_log_path()` and reuses the existing purge, rotation, and `0o600` handler. Setting `GUISKINDOSE_NO_FILE_LOG` turns the file off. A source-checkout `--native` run still has no file sink, and that item stays in TO_DO.
- [x] Pick the exact Chromium artifact to fetch. Chosen: ungoogled-chromium for Windows `156.0.8078.73-1.1`, pinned by URL and sha256 in `portable-spike.yml`; the comparison, licences, and notices are in [`../references/PORTABLE_CHROMIUM_ARTIFACT.md`](../references/PORTABLE_CHROMIUM_ARTIFACT.md). The original note follows. It is not Chrome for Testing, which includes `chrome-headless-shell`. Record its provider, size, license, and the notices it must ship with. Stop the Full-bundle path if redistribution is not allowed. The spike workflow does not fetch a browser yet. The candidates to compare are a pinned upstream Chromium snapshot from `commondatastorage.googleapis.com/chromium-browser-snapshots` and a third-party Chromium build such as ungoogled-chromium. For each, record the version, the sha256, the BSD-3 and third-party notices, and whether `--headless` works. The Full job should then add a step that copies the browser into the onedir and passes its path to `kaleido.start_sync_server(path=..., mathjax=False)`.
- [x] Record onedir size, zip size, and cold-start time twice (Windows, run [41230921691](https://github.com/kgrizz-git/GUISkinDose/actions/runs/41230921691), table below). The original note follows: without that browser (Light shape) and with it (Full shape). Neither is recorded yet. The spike below froze all 138 STLs with no browser, which is a third shape. Its numbers bound Light from above, since Light keeps only ~20 MB of meshes. Full waits for the Chromium pick.
- [ ] Launch with the network disabled. Load a local RDSR, calculate, and export HTML, JSON, and CSV. The headless half is proven: HTML, JSON, and CSV exports ran with a Windows Firewall outbound block on the exe. Offline PNG from the bundled Chromium is proven headlessly in run [41230921691](https://github.com/kgrizz-git/GUISkinDose/actions/runs/41230921691) (see below). An interactive GUI calculation is still open. With Chromium bundled and its path passed explicitly, export PNG and record which binary launched. The run proved this with a system Chrome present and set as `BROWSER_PATH`, not on a machine with no Chrome installed. Fail the check if Kaleido's generated page references any `http` script URL.
- [x] Prove package data resolves inside the freeze by opening, from the frozen app, `phantom_data`, `table_data`, `gui/help`, `gui/static`, `gui/ui_copy.json`, `normalization_settings.json`, `settings_example.json`, and the kerma-meter example CSV. A list of `__file__` call sites is not the acceptance test. PyInstaller sets `__file__` for collected modules. Watch repo-root climbs such as the fun-mesh manifest path and the `ui_copy` repo-catalog fallback.
- [x] Document the hidden imports and data files that actually worked.

#### Phase 0 results so far (2026-10-30, `windows-latest`, full-mesh no-browser spike)

This spike is not the Light shape and not the Full shape. It bundles all 138 STLs and no browser. `.github/workflows/portable-spike.yml` exists only for this spike. Phase 1 replaces it with the release build jobs or deletes it.

Run [41124115603](https://github.com/kgrizz-git/GUISkinDose/actions/runs/41124115603) of `.github/workflows/portable-spike.yml` passed, with every check described below enforced. The earlier run [41098630145](https://github.com/kgrizz-git/GUISkinDose/actions/runs/41098630145) gave the same sizes. Its timings were slightly lower, which is within normal runner variation. It used Python 3.14.9 and PyInstaller 6.22.3, from the `portable` dependency group (`pyinstaller>=6.15`, `pywebview>=6.1`).

| Measure | Value |
|---------|------:|
| Onedir (full 138-STL phantom payload, no browser) | 312.6 MB, 1885 files |
| Zip (`7z -mx=9`) | 145 MB |
| Build time | 108 s |
| Self-check wall time, first and second run | 3.8 s and 3.8 s |
| Native launch to loopback port listening | 3.7 s |

The largest `_internal` entries are `guiskindose` at 74.4 MB (mostly meshes), scipy at 47.8 MB, nicegui at 23.7 MB, `numpy.libs` at 20.0 MB, `scipy.libs` at 19.3 MB, plotly at 17.7 MB, PIL at 12.9 MB, and pandas at 12.4 MB. The ~20 MB Light mesh set would remove about 50 MB from the onedir.

The self-check is `GUISkinDose.exe --self-check DIR`, implemented in `packaging/portable/selfcheck.py`. It ran from a freshly unzipped folder, with `git` off `PATH` and outbound traffic blocked for the exe. The workflow confirms the firewall rule with `Get-NetFirewallRule`, and the frozen exe's own `--network-probe` HTTPS request must fail before the self-check runs. It reported `frozen=true` and `stdout_was_none=true`. It opened every data root through `importlib.resources`. It imported nicegui, `guiskindose.gui.app`, pywebview, plotly, kaleido, reportlab, docx, and openpyxl. It ran a plane `calculate_dose` on `siemens_axiom_example_procedure.dcm` and got a PSD of 8.9542 mGy. The self-check asserts that value as a golden (`GOLDEN_PSD_MGY`, relative tolerance 1e-3). The workflow also runs the same self-check unfrozen on the runner first, and fails if the frozen PSD differs from it. It then wrote HTML, JSON, and CSV. It asserts that `guiskindose.__version__` is not `0.0.0+unknown` and that nicegui and plotly metadata resolve.

Two lookups climb `parents[3]` toward a source checkout. The self-check probes both. The UI copy must be read from the packaged catalog. The fun-mesh manifest must be absent from the bundle, and mesh measurement (`get_mesh_baseline_torso_width("hudfrid")`) must still return a positive width without it.

The self-check also counts the equipment-profile templates under `example_data/equipment_profiles/`, which users copy to write their own profiles.

The frozen entry also has a headless `--gui-check DIR` mode (`packaging/portable/guicheck.py`): through the shared `guiskindose.gui.server` seam it starts browser-mode NiceGUI on an ephemeral loopback port, bootstraps the session cookie from the launch token, fetches `/` and one bundled static asset, rejects unauthenticated requests, writes a value-free report, and shuts down. The spike and release workflows run it after `--self-check`. Release workflows also run `packaging/portable/gui_launch_smoke.py` on the final artifacts (native window on Windows/macOS, browser-mode loopback on Linux); the spike workflows run the native launch smoke on Windows and macOS arm64 (the Intel macOS and Linux spike jobs run only `--gui-check`).

These spec settings in `packaging/portable/guiskindose.spec` worked:

- Package data is an explicit glob list, placed under `guiskindose/` in the bundle. It covers `phantom_data/*.stl`, `table_data/*.csv|*.json`, `table_data/hvl_tables/*.csv`, `gui/help/*.md`, the `gui/static` icons and fonts, `gui/ui_copy.json`, `settings_example.json`, `normalization_settings.json`, the example RDSR `.dcm` files, the tabular CSVs, the kerma-meter CSV and README, and the equipment-profile templates (`example_data/equipment_profiles/*.json|*.csv|*.md`).
- `collect_data_files` covers nicegui, plotly, and kaleido. `copy_metadata` covers guiskindose (for `__version__`), nicegui, plotly, kaleido, pydicom, and pywebview.
- Hidden imports are `collect_submodules("guiskindose")` minus the `table_data` build scripts, plus `webview` and `selfcheck`. pyinstaller-hooks-contrib handled pythonnet, clr_loader, and pywebview with no extra hooks.
- The spec excludes pytest, playwright, Jupyter, Sphinx, Semgrep, Presidio, spaCy, and tkinter. The build warned only about absent optional modules (`scipy.special._cdflib` and the `pycparser` tables).

#### Light and Full shapes (2026-10-31, `windows-latest`, run [41230921691](https://github.com/kgrizz-git/GUISkinDose/actions/runs/41230921691))

The workflow is now a two-leg matrix, chosen by `GUISKINDOSE_PORTABLE_SHAPE` in the spec (Phase 1 renamed it `GUISKINDOSE_PORTABLE_EDITION`). Light freezes the 28 STLs of the proposed Light set and no browser. Full freezes 92 STLs (every clinical mesh except `_reduced_1000t`) and adds ungoogled-chromium `156.0.8078.73-1.1` in `GUISkinDose/chromium/`, after a fail-closed sha256 check.

| Measure | Light | Full |
|---------|------:|-----:|
| Onedir | 265.1 MB, 1782 files | 738.4 MB, 1924 files |
| of which bundled browser and notices | none | 427.9 MB, 78 files |
| Zip (`7z -mx=9`) | 117.5 MB | 330.1 MB |
| Build time (freeze only) | 60.6 s | 96.1 s |
| Self-check wall time, first and second run | 2.0 s and 2.0 s | 3.6 s and 3.5 s |
| Native launch to loopback port listening | 3.8 s | 3.1 s |
| Offline PNG check wall time | n/a | 11.6 s |

Both legs passed the frozen self-check with the golden PSD and the native GUI smoke. In Full, `GUISkinDose.exe --png-check` (`packaging/portable/pngcheck.py`) rendered 2 dose-map PNGs with outbound traffic firewalled for both the exe and `chromium/chrome.exe`. It passes the bundled path to `kaleido.start_sync_server(path=..., mathjax=False)`. `BROWSER_PATH` pointed at the runner's system Chrome as a decoy. All 7 browser processes ran from `chromium/chrome.exe`. Kaleido's page had no `http` script. The flags included `--no-sandbox`, so the sandbox stays off, as Kaleido defaults. The shipped notices are both BSD-3 licences and a `CREDITS.html` dumped from that build (497 products).

**Decision (maintainer, 2026-11-01): two builds, no Medium.** A Medium build (bundled browser plus the Light mesh set) was considered and rejected. The browser dominates size. The measured Windows zips are Light 118 MB and Full 330 MB, and a Medium would be about 285–300 MB, because Full's extra meshes add only about 30–45 MB. Keep two builds. In Phase 1, Full bundles WebView2 only if testing shows the window cannot open without admin rights. If size becomes a problem, Full can ship the starter meshes and fetch the rest as a Phase 2 phantom pack, rather than adding a third build.

The browser is not pruned. Dropping unused locales and the elevation services is a Phase 1 follow-up. Timings come from one run each.

Phase 0 still needs a person to confirm that the native window renders and calculates, on a PC that has never had Python installed.

**Acceptance:** a Windows zip runs calculate and HTML export with the network off and with `git` absent. The Chromium artifact's size and license are written down. No release workflow yet. The Light PNG gate is Phase 1, because the edition file is not in this spike.

### Phase 0b — macOS spike: sign, notarize, and compare Briefcase

Run this alongside Phase 0. The maintainer now has an Apple Developer account, so the macOS signing risk can be tested early instead of waiting for Phase 5. Signing and notarization often break a frozen layout, and that is cheaper to learn now.

- [x] Create a **Developer ID Application** certificate and an App Store Connect API key for `notarytool`. Keep both out of the repository. CI later reads them from GitHub secrets.
- [x] Freeze a Light-shape `GUISkinDose.app` with PyInstaller on an arm64 runner, and record whether an x86_64 or universal2 build is practical. Use the Light file list (the edition module can wait for Phase 1) and the Phase 0 frozen entry, with the app icon converted to `.icns` and the ATS key in `Info.plist`.
- [x] Sign every nested Mach-O file (dylibs, `.so` extensions, the Python framework) inside-out with the hardened runtime and a timestamp. Do not use `codesign --deep`. Record the entitlements that were actually needed, such as `allow-unsigned-executable-memory` or `disable-library-validation`, and keep the list minimal.
- [x] Notarize in this order: `ditto -c -k --keepParent GUISkinDose.app` → `xcrun notarytool submit --wait` → `xcrun stapler staple GUISkinDose.app` → re-zip the stapled app with `ditto` for download. `notarytool` takes a zip, not a bare `.app`, and a zip cannot be stapled. Record any rejected files from the notary log.
- [x] Verify with `codesign --verify --deep --strict`, `spctl -a -t exec -vv`, and `xcrun stapler validate`.
- [ ] Confirm the windowed `.app` does not crash when `sys.stdout` is `None`, and that the native window actually renders the page from `127.0.0.1`.
- [x] Sign and notarize a Full-shape app that contains the Chromium artifact chosen in Phase 0, copied with `ditto` into `GUISkinDose.app/Contents/Helpers/Chromium.app`, with license notices under `Contents/Resources/chromium/` (decision in [archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md](archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md); CI uses ad-hoc re-sign only until release signing). Sign it inside-out (binary, framework, helper apps) with the same identity, the hardened runtime, and a timestamp. Every nested binary, the browser included, is re-signed with our Developer ID for notarization, so the upstream signature does not matter on macOS. Record the entitlements Chromium needs. Confirm the helpers are still separate Mach-O images inside the stapled app. On the first signed Full build, run `codesign --verify --deep --strict`, `spctl -a -t exec -vv`, and review the notary log for the chosen Chromium location. Done: Actions run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211) on commit `151ca2ed` (2026-11-09); the verifier counted 340 Mach-O files with no Team ID mismatch and helper `allow-jit` present, and `spctl` reported `source=Notarized Developer ID`.
- [x] Frozen Full `--png-check` on macOS and Linux records bundled Chromium at `Helpers/Chromium.app/Contents/MacOS/Chromium` and `chromium/chrome` with `launched_outside_onedir` 0. Done: Actions run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) on commit `526d45af` (2026-11-07); see [archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md](archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md). The same proof on a signed, notarized Full build passed in run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211). A manual offline PNG from the macOS GUI remains open.
- [ ] Export PNG offline from a signed, notarized Full macOS app (not only the CI ad-hoc artifact). If that cannot be signed, notarized, or launched, drop offline PNG from Full macOS. Partly done: run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211) passed the Full PNG check on the Developer ID build with a decoy `BROWSER_PATH`, and a browser-downloaded Full arm64 zip exported PNG from the Finder-launched app. Both ran with the network on, so the offline export is still open.
- [x] On a second Mac or a clean user account, download the zip through a browser so it gets the quarantine flag. Confirm Gatekeeper opens it with no warning, including with the network off, which proves the ticket is stapled. Then load a local RDSR, calculate, and export HTML with the network off. Ticked with a caveat: the Gatekeeper prompt was confirmed with a simulated quarantine attribute on the build Mac. The network-off run is still open (see the Quarantine note below).
- [ ] Build the same Light app with **Briefcase** (`briefcase create`, `build`, `package macOS -p zip --identity ...`), recording the Briefcase version. Briefcase has supported Python 3.14 since 0.3.25. Briefcase ships a standalone Python and installs the dependency wheels instead of freezing, and it signs and notarizes as part of `package`. Record build time, bundle size, cold-start time, and every workaround each tool needed.
- [ ] Compare Briefcase against the plan constraints: pywebview's native child process, package data resolving through `importlib.resources`, and the choreographer wrapper launch. On Windows, try `briefcase package windows -p zip` for real; MSI is only the default. Briefcase has no portable Linux zip (its outputs are system packages, Flatpak, or AppImage), so browser-mode Linux is recorded as a gap.

**Acceptance:** a notarized, stapled Light `.app` opens with no Gatekeeper prompt on a clean Mac, then calculates and exports HTML offline. The Full app exports PNG offline from the bundled Chromium, or the progress log records why offline PNG is dropped on macOS. `codesign`, `spctl`, and `stapler validate` pass. The progress log records the entitlements (Light and Full), architectures, sizes, and a PyInstaller-versus-Briefcase recommendation. The Freeze design switches tools only through a decision-log entry.

#### Phase 0b results (2026-11-01, arm64 Mac, macOS 26, committed recipe)

The Light app is now reproduced from committed files. `guiskindose.spec` writes `GUISkinDose.app` on macOS, and `packaging/portable/macos_sign_notarize.sh` signs, notarizes, staples, and zips it. There is no macOS CI job yet, because the signing secrets come later.

| Measure | Light, arm64 |
|---------|------:|
| `.app` | 213 MB, 1032 files |
| Stapled `ditto` zip | 100.4 MB |
| Freeze time (PyInstaller 6.22.3, Python 3.12) | 65 s |
| Signing time, 210 Mach-O files plus bundles | 23 s |
| Notarization wait (`notarytool submit --wait`) | 2103 s, one submission |
| Frozen self-check from the signed app | 4 s, exit 0 |
| Native launch to loopback port listening | 2 s |

- **Build.** The `.icns` is generated at build time into `tmp/`. AppKit (through `osascript`) draws the SVG into a 1024 px RGBA bitmap with a clear background. The art fills 824 px in the center and is clipped to a rounded rect with a 185 px radius, following Apple's icon grid. `sips` then scales it, and `iconutil` packs it. The first build used a Quick Look thumbnail, which flattened the SVG onto white and gave square white corners in Finder. Freeze from a clean `uv sync --locked --extra gui-native --group portable`. A venv that also holds the dev extras gave a 236 MB app with 282 Mach-O files. `Info.plist` has the bundle id `io.github.kgrizz-git.guiskindose`, the package version, and `NSAppTransportSecurity` with `NSAllowsLocalNetworking` true and `NSAllowsArbitraryLoads` false.
- **Signing.** A Developer ID signature with the hardened runtime and a timestamp was applied to every nested Mach-O, then to each nested bundle with `find -depth`, then to the app. No `--deep` was used. No keychain prompt appeared.
- **Entitlements.** None. `macos_entitlements.plist` is an empty dictionary. The earlier ad-hoc spike needed `disable-library-validation` only because an ad-hoc signature has no Team ID.
- **Notarization.** The first submission was Accepted, with no rejected files. Stapling worked. `codesign --verify --deep --strict` passes, `xcrun stapler validate` passes, and `spctl -a -t exec -vv` reports `accepted, source=Notarized Developer ID`. `syspolicy_check distribution` also passes.
- **Runtime.** The signed app passed `--self-check` and `--network-probe`. Launched through LaunchServices, it listened on `127.0.0.1:8765`, and `com.apple.WebKit.Networking` held a connection to it. stdout is `/dev/null` under LaunchServices, not `None`, so the `None` path is still proven only on Windows.
- **Quarantine.** The zip was copied, given a Safari-style `com.apple.quarantine` attribute, and expanded with `ditto -x -k`. `spctl` accepts the expanded app as `Notarized Developer ID`, and `stapler validate` passes. The maintainer opened it and got the normal "downloaded from the Internet" confirmation, not a block. That prompt named the downloading app as "null". This comes from the hand-made attribute, which has no LaunchServices download record, so a real browser download should name the browser. This was the same Mac, not a clean account. The network-off launch and the offline calculate and HTML export are still untested.
- **Credentials.** The script resolves notary auth before signing, in this order. First, when `GUISKINDOSE_NOTARY_KEY` (the `.p8` path), `GUISKINDOSE_NOTARY_KEY_ID`, and `GUISKINDOSE_NOTARY_ISSUER` are all set, `notarytool` gets `--key`, `--key-id`, and `--issuer` for both submit and log. Setting only some of them is an error. Second, it uses the `--keychain-profile` profile when a silent `notarytool history` call accepts it. Third, it reads the env file named by `GUISKINDOSE_NOTARY_ENV` (default `~/.appstoreconnect/notary.env`). The file is opened once, and the open file must be a regular file (the path not a symlink), owned by the current user, and mode 600 or stricter. It is parsed, never sourced. Blank lines and `#` comments are skipped. Every other line must be `[export ]NAME=VALUE` for one of the three variables, with an optionally single- or double-quoted value. Only a leading `$HOME/`, `${HOME}/`, or `~/` in the key path is expanded. Any other `$`, `$(`, or backtick, an unknown name, or a line without `=` is refused. All three variables must be set, and API-key mode is then used. Any value holding `<...>` placeholder text, such as `<KEY_ID>` or `<IssuerID>`, is refused in every mode. Otherwise the script stops and explains how to recreate the profile with `xcrun notarytool store-credentials` or write the env file. The submit zip and the `notarytool` submit and log output go to mode-600 files in a private `mktemp -d` work directory (mode 700) inside the output directory, not to the terminal. A successful run removes that directory, so only the release zip remains. A failed run keeps it for diagnostics and prints only its name. The script checks that the key file is readable and warns if it is group- or world-readable. It never prints the values, the key path, or the env file contents. `GUISKINDOSE_NOTARY_DRY_RUN=1` prints the chosen mode and redacted arguments without submitting. Every branch and parser case (plain, `export` with `$HOME`, `$(...)` and backtick injection, other `$` expansions, unknown names, placeholders) was checked that way, with a temporary `HOME` or `GUISKINDOSE_NOTARY_ENV` under `tmp/`; only the profile branch reached Apple, through `notarytool history`. CI will later supply the same three values from a protected GitHub Environment (for example `macos-release`, with a required reviewer). That environment will also hold the Developer ID `.p12` and its password, which the job imports into a temporary keychain and deletes afterwards.
- **Architectures.** A universal2 build is impractical. The uv-managed Python is arm64-only, and scipy ships separate wheels per architecture. An x86_64 build needs an Intel runner.
- **Briefcase.** Unchanged from the 2026-10-30 local spike. Briefcase 0.4.7 gave a 455 MB app and a 137 MB zip, needed `min_os` 14.0, a locally built `proxy_tools` wheel, and a `multiprocessing.set_executable` fix, and its window never connected to the server. PyInstaller stays the macOS tool, so no decision-log entry is needed.
- **Full shape.** CI jobs copy the pinned macOS arm64 and Linux x86_64 ungoogled-chromium builds into the frozen tree and passed frozen Full `--png-check` on run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) (2026-11-07). See [archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md](archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md). Developer ID signing and notarization passed on run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211) (2026-11-09).

### Phase 1 — Light and Full payloads

- [x] Pin `pywebview>=6.1` in `pyproject.toml`. One include list for Light and one for Full. Done: the `gui-native` extra requires `pywebview>=6.1`, and Light and Full each already take their STL list from `edition.py` through `guiskindose.spec`.
- [x] The freeze staging copy gets `EDITION = "light"` or `"full"`. The committed file stays `"full"`. Light ships no Chromium and no WebView2 runtime. Full bundles Chromium only if Phase 0 cleared its license. Done: `guiskindose.spec` stamps `tmp/portable/stage/<edition>/guiskindose/_edition.py` and freezes that copy, and the frozen self-check reports the edition.
  - [x] The bundled browser path is passed to Kaleido explicitly inside the process that renders. Done for Windows Full: every PNG render goes through `guiskindose.export.png_browser.figure_to_png`, and `--png-check` now renders through the same path. See [archive/PORTABLE_PNG_BUNDLED_BROWSER_PLAN.md](archive/PORTABLE_PNG_BUNDLED_BROWSER_PLAN.md). On macOS and Linux, [archive/PORTABLE_BROWSER_WRAPPER_PLAN.md](archive/PORTABLE_BROWSER_WRAPPER_PLAN.md) adds the frozen entry pipe-wrapper gate, platform-specific bundled paths, and notice resolution; frozen Full `--png-check` on run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) (2026-11-07) recorded bundled paths and `launched_outside_onedir` 0. Open: manual offline PNG check in the macOS GUI. Windows Full run 42107015732 (2026-11-05) recorded `png_images` 2, `render_seconds` 9.92, `browser_processes` 14, and `launched_outside_onedir` 0.
- [x] PNG render functions return no image when the edition is `light`, before any browser lookup. A test on a machine that has Edge proves a Light rich report does not start a browser. The GUI hides the PNG card as well. Done: the Light Windows self-check renders with `Figure.to_image` counted and records zero calls on a runner that has Edge. `tests/unittests/test_edition.py` renders a Light rich report with `to_image`, Kaleido, and `subprocess.Popen` spied to fail.
- [x] Before `ui.run` on Windows, every edition checks for a usable WebView2 runtime. With no bundled runtime, it reads the same registry locations as pywebview's `_is_chromium()`, in both HKLM and HKCU, and checks for .NET Framework 4.6.2 or later. With a bundled runtime, it checks that the folder exists itself and stops if it does not. pywebview's `_is_chromium()` returns true as soon as the setting is non-empty, and the window then quietly falls back to a system runtime, so it cannot be used for this check. If no runtime is usable, show a message. Until Phase 5 publishes Full Windows, it points at Microsoft's Evergreen bootstrapper, which installs per-user without admin rights when run non-elevated; after that, it names the Full download. Do not fall back to MSHTML. Do not launch an installer. Acceptance is a VM without WebView2: a message, no broken window, no UAC prompt. Done for the registry path: `gui/webview2.py` reads both hives, selecting the EdgeUpdate view pywebview 6.2.1 uses for the process architecture, plus the .NET release, and `run_gui(native=True)` stops with the Evergreen message. The Windows self-check records a usable runtime on the runner.
  - [ ] Deferred to Phase 4: the bundled Fixed Version runtime folder check. Under the two-builds decision only Full would bundle that runtime, and no build bundles it yet. So a Full Windows zip still needs the Evergreen WebView2 runtime installed today. The registry probe does not treat a set WebView2 runtime path as installed. When the freeze points pywebview at the bundled folder, the probe has to accept that folder too, or a machine with no system runtime is still refused.
  - [ ] The acceptance run on a VM without WebView2 is still open.
- [x] Both builds run the same tests that do not need a missing mesh. A Light build test proves a starter mesh loads and a non-starter stem is reported missing. A Full test proves PNG bytes come back and launched binaries are the bundled `chromium/chrome.exe` plus any other `chromium/*` helper, with `BROWSER_PATH` set to the missing decoy `$env:RUNNER_TEMP\no-such-chrome\chrome.exe` before the render.
- [x] `_reduced_1000t` is absent from both app payloads. Previews still resolve to `_reduced_3000t`. Done: both payloads omit the 1000t files, and `--self-check` requires the `adult_male` preview stem `adult_male_reduced_3000t`.
- [x] macOS release zips are signed, notarized, and stapled with the Phase 0b recipe. Every nested binary, the bundled browser included, is re-signed with our Developer ID, so the upstream signature does not matter. Signing secrets are GitHub environment secrets read only by [`.github/workflows/portable-macos-release.yml`](../../.github/workflows/portable-macos-release.yml). Ad-hoc macOS builds remain in `portable-spike.yml`. Execution plan: [archive/PORTABLE_MACOS_RELEASE_SIGNING_PLAN.md](archive/PORTABLE_MACOS_RELEASE_SIGNING_PLAN.md). Done: Actions run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211) on commit `151ca2ed` (2026-11-09).
- [x] Windows CI builds the Light and Full editions from the edition lists (`portable-spike.yml`) and asserts each frozen edition.
- [x] CI builds Windows, macOS, and Linux onedir zips. Done for default matrix legs on Actions run [42339804464](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42339804464) (2026-11-07): Windows, macOS arm64, and Linux x86_64 Light and Full. Artifacts expire and are not committed. Pinned sha256 verified. Linux records sonames `ldd` resolved outside `chromium/`; the air-gapped PNG claim stays open while that list is non-zero. The optional Intel macOS Full leg (`workflow_dispatch`) passed on run [42745712842](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42745712842) (2026-11-09). See [archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md](archive/PORTABLE_MAC_LINUX_CI_BUILDS_PLAN.md).
- [ ] Public Full Windows waits for Phase 5 signing. A Phase 1 Full Windows zip may be kept as a size artifact and is labeled "needs WebView2 already installed." It is not the no-admin download.
- [x] Update [references/PORTABLE_EXECUTABLE_PACKAGING.md](../references/PORTABLE_EXECUTABLE_PACKAGING.md). Done: the note describes the Windows PyInstaller onedir, `entry.py`, the edition STL lists, packaged CSV tables, and Windows Full PNG smoke. It no longer says to freeze the CLI entry, ship `corrections.db`, or smoke PNG on every OS.
- [ ] Smoke tests use a zip that was downloaded through a browser, so Mark of the Web and macOS quarantine are actually present. Release notes name the downloads, say Light has no PNG dose map, say Linux opens in the browser, and state that the app is not FDA-cleared.

**Acceptance:** public zips are Light on three OSes, Full on macOS and Linux, and no public Full Windows yet. macOS zips are notarized. Each launches, calculates once, and exports HTML. macOS and Linux Full also export PNG offline when the license check passed and that OS's own run proved the bundled browser launched. Maintainer signs off the measured sizes.

### Phase 2 — User library and offline pack

- [x] Add the canonical catalog and one resolution entry point (shipped payload, then user library, with stem confinement). A shipped file cannot be shadowed. Move `Phantom`, the preview, mesh measurement, and the selector onto it. Remove the selector's silent fallback.
- [x] "Install phantom pack" picks a local zip, verifies the manifest, and copies only allow-listed STLs into the user library. Extract entry by entry into a temp directory with a running decompressed-byte cap, because central-directory sizes can lie. Reject symlinks, hardlinks, directories, and names that collide after case folding. Move only allow-listed `.stl` files into place.
- [x] Settings shows installed and not-installed catalog rows.
- [x] A missing mesh blocks calculation with an install hint.
- [x] Unit tests use a temp library and a tiny synthetic STL. They do not download anything.
- [x] Help text states that packs are optional data and that Full already contains the catalog.

**Acceptance:** a Light app plus a pack zip gains a mesh that was not in the Light payload, survives restart, and is used for a calculation. A tampered STL is rejected. An oversized zip is rejected before extraction finishes.

### Phase 3 — Download from the matching release

Execution plan: [PORTABLE_PHASE3_PACK_DOWNLOAD_PLAN.md](PORTABLE_PHASE3_PACK_DOWNLOAD_PLAN.md).

- [x] Download action fetches the pack (or one stem, if the release layout allows) from the build's pinned release URL.
- [x] Hash check is the same as Phase 2. Partial files are not treated as installed.
- [x] Cancel, retry, and offline failure leave the library unchanged.
- [x] No request carries exam data, file names, or machine identifiers beyond what HTTPS already sends.

**Acceptance:** on a machine with network, Light can grow to the full catalog without a second app download. With network disabled, installed meshes and the local zip path still work.

### Phase 4 — Full Windows runtime without an admin install

Light's missing-runtime message is Phase 1. This phase only adds the runtime to Full. NiceGUI applies native settings in the child process, so the path goes in `app.native.settings` as an absolute path under the `.exe` folder. Setting `webview.settings` in the parent process does not reach that child. This runtime is separate from the Chromium browser Full uses for PNG.

- [ ] Download Microsoft's **Fixed Version** WebView2 runtime for the build arch, not the Evergreen machine-wide installer. Pin the version and sha256. Record its size (Microsoft documents it as over 250 MB) and the redistribution terms in the progress log.
- [ ] Expand the Fixed Version `.cab` with `expand <package> -F:* <dest>`, as Microsoft documents. Do not extract it with Explorer. Place the expanded runtime inside the **Full** onedir only. Pass that absolute path through `app.native.settings['WEBVIEW2_RUNTIME_PATH']`. Light leaves it unset. `webview.settings` rejects unknown keys, and NiceGUI applies these settings in the window child, so a misspelled key kills the window.
- [ ] On Windows 10, Fixed Version 120 and later needs AppContainer read-execute on that folder (`ALL APPLICATION PACKAGES` and `ALL RESTRICTED APPLICATION PACKAGES`). A zip stores no NTFS ACLs, so the app grants them after extraction, on the runtime folder only. The grant is idempotent, runs without a console flash, and fails loudly with a message. The acceptance run must not show a UAC prompt. A FAT or exFAT USB stick is not a supported Full location.
- [ ] Keep the Full Windows zip internal. It goes public in Phase 5, once it carries an Authenticode signature.
- [ ] Smoke Full on a Windows VM that does **not** have WebView2 installed: unzip into the user profile on NTFS, launch, calculate, export HTML. Confirm Full does not launch from a UNC path, and say that in the release notes.
- [ ] Add the runtime size to the Full Windows zip estimate only. It dominates the phantom-catalog difference on Windows.
- [ ] A later release rebuilds when that pinned runtime or the pinned Chromium has a security fix. There is no auto-updater.

**Acceptance:** Full opens on Windows 10 without a preinstalled WebView2 and without a UAC prompt, from an NTFS folder in the user profile. Light's zip does not contain the runtime. The runtime is not fetched at launch.

### Phase 5 — Signing, and not tripping the usual blocks

- [ ] Windows: Authenticode on the executable users open. Since June 2023, code-signing keys must live on FIPS 140-2 hardware, so a `.pfx` in GitHub secrets is not allowed. Use a cloud signing service such as Azure Trusted Signing, DigiCert KeyLocker, or SSL.com eSigner, and record its cost and setup. Options, prices, and the recommendation (apply to SignPath Foundation first, Artifact Signing as the fallback) are in [../references/WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md). macOS signing already runs from Phase 1; re-verify it here.
- [ ] Document secret storage. Signing keys never enter the repo or the plan.
- [ ] Re-smoke the signed artifact. Signing can break a PyInstaller layout.
- [ ] On a clean Windows VM, scan the signed zip with Microsoft Defender and record the result. If it is blocked, fix the layout or the signature. Do not pack, obfuscate, or advise turning antivirus off.
- [ ] Release notes say a new certificate can still show SmartScreen until it has reputation, and that AppLocker or WDAC allow-lists are an IT decision. The app does not remove Mark of the Web.
- [ ] Authenticode-sign the bundled `chromium/chrome.exe` and its DLLs with the project certificate, along with our own binaries. ungoogled-chromium ships unsigned.
- [ ] Acceptance check: on Windows 11 with Smart App Control on, a downloaded, Mark-of-the-Web-tagged Full zip launches and exports a PNG.
- [ ] Publish the signed Full Windows zip. Change the Light missing-runtime message from Microsoft's Evergreen bootstrapper to the Full download.

Until Phase 5, Smart App Control or antivirus heuristics may block the unsigned bundled `chrome.exe`, which breaks PNG export in Full. The release notes of any Full Windows artifact built before Phase 5 must say so.

**Acceptance:** the Windows binary and the bundled `chrome.exe` with its DLLs have valid Authenticode signatures that show the publisher. On Windows 11 with Smart App Control on, a downloaded Full zip launches and exports a PNG. The macOS app is still notarized and opens without a Gatekeeper block. A new certificate can still show SmartScreen until it has reputation. Defender does not quarantine that build. The notes state the AppLocker limit in one sentence.

Phase 5 covers **direct-download** trust (SmartScreen, reputation, Defender heuristics). It does **not** replace institutional allow-lists or deliver a Store listing. For Microsoft Store / winget / MSIX and how they differ from buying Authenticode, see [Future distribution channels](#future-distribution-channels-post-v1).

## Hospital IT and end-user trust

Hospital and enterprise desktops often block software that is **unsigned**, **unknown to SmartScreen**, or **not on an IT allow-list** (AppLocker, WDAC, EPM, etc.). This plan never promises to bypass those policies.

| Barrier | What v1 does | What it does not do |
|---------|----------------|---------------------|
| **Unsigned Windows `.exe`** (e.g. Light **1.2.0** zips) | Ship with sha256 sidecars; document WebView2 requirement | No Authenticode until Phase 5; no publisher name on the binary today |
| **SmartScreen / MOTW** on browser download | Phase 5 signing + honest release notes about new-cert warnings | Instant reputation (even EV no longer skips SmartScreen) |
| **AppLocker / WDAC** | Phase 5 makes publisher **identifiable** for IT to allow by name/hash | Auto-allow; hospitals must still approve |
| **Antivirus heuristics** on PyInstaller + bundled Chromium | Phase 5 Defender smoke; no packers | Silence AV with "disable protection" instructions |

**Microsoft Store — maintainer background (anecdotal / UNVERIFIED):** A maintainer has seen **unsigned direct downloads** blocked on hospital PCs while a **Microsoft Store** install of another app still worked. That pattern is **not** documented by Microsoft, is **not** guaranteed, and can be inverted when IT blocks the Store (GPO or CSP; CSP store settings are Enterprise/Education — see [Configure access to the Store](https://learn.microsoft.com/en-us/windows/configuration/store/)). It is recorded here only as motivation to document Store/winget follow-ons, not as a product promise.

**Microsoft Store — sourced:** Certified **MSIX** packages are **re-signed by Microsoft**, so Store installs avoid the usual SmartScreen download warnings ([SmartScreen reputation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation), [WINDOWS_CODE_SIGNING.md § Microsoft Store](../references/WINDOWS_CODE_SIGNING.md#4-microsoft-store)). Store is **not** the v1 release path; MSIX repackaging and Partner Center are required. Confirm each institution's policy before relying on Store.

**macOS:** Gatekeeper is addressed today with **Developer ID + notarization** on direct-download zips ([Phase 0b / macOS release](archive/PORTABLE_MACOS_RELEASE_SIGNING_PLAN.md)). The **Mac App Store** is a different channel (sandbox, review, Apple entitlement rules). Bundled-browser policy for Store builds is **not researched here** (re-verify against Apple docs before listing Full). Not in scope for v1.

## Future distribution channels (post-v1)

These are **not** scheduled phases in this plan. They are documented so maintainers can choose a follow-on initiative if hospital IT or SmartScreen block direct zips. Canonical research (prices, MSIX, winget, Store rules) lives in **[../references/WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md)** (last researched 2026-11-07; Store MSIX submission/limits/policy re-verified 2026-12-27; re-verify before acting). High-level map:

| Channel | Fits frozen PyInstaller onedir? | Signing / cost (summary) | IT / SmartScreen notes |
|---------|--------------------------------|---------------------------|-------------------------|
| **GitHub zip (v1)** | Yes — Light Windows/Linux via `portable-windows-linux-release.yml`; signed Light/Full **macOS** via `portable-macos-release.yml`; Full Windows internal until Phase 5 | Windows unsigned until Phase 5; macOS Developer ID | MOTW + SmartScreen; allow-lists separate |
| **Phase 5 Authenticode** | Yes — same zip, signed `.exe` + bundled `chrome.exe` | SignPath / Artifact Signing / paid CA — [recommendation](../references/WINDOWS_CODE_SIGNING.md#recommendation) | Publisher visible; reputation still builds over time |
| **Microsoft Store + MSIX** | **Repackage** — wrap onedir as MSIX ([packaging notes](../references/WINDOWS_CODE_SIGNING.md#msix-packaging-of-the-pyinstaller-onedir)); raw zip not accepted as Store installer | Free individual dev registration; **Microsoft re-signs** Store MSIX | No SmartScreen on Store install (sourced); IT may still block Store (GPO). Maintainer anecdote on exe-vs-Store: UNVERIFIED |
| **Microsoft Store + EXE/MSI** | Poor fit — still need **your** cert; versioned HTTPS host; silent install; not the portable zip model | You Authenticode-sign; Store does not re-sign MSI/EXE ([MSI/EXE requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msi/app-package-requirements)) | **Store-mediated install** avoids SmartScreen prompts; UAC may still appear ([code signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)). Unlike unsigned GitHub zip direct download |
| **winget** | Yes with `InstallerType: zip` + nested portable — [detail](../references/WINDOWS_CODE_SIGNING.md#winget-in-detail) | Manifest submission; signing recommended | Trusted `winget` source can adjust MOTW; **not** a guarantee for Smart App Control or allow-lists |
| **Mac App Store** | **Different product** — sandbox, review (policy not researched in this note) | Apple Developer Program; not notarization-only | Separate from Developer ID zips; re-verify embedded-browser rules before Full |

**Store distribution is now being pursued as a separate plan** (not Phase 6 of this file; an
individual Store developer account was registered 2026-12-27):
[WINDOWS_STORE_MSIX_PLAN.md](WINDOWS_STORE_MSIX_PLAN.md) covers the MSIX spike on Windows Light, the
phantom library path under MSIX local cache vs `%LOCALAPPDATA%`
([WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md#msix-packaging-of-the-pyinstaller-onedir)),
Store certification for research/QA software, and whether Full + bundled Chromium is acceptable to
Store policy. **Do not** assume Store replaces Phase 5 for users who still download zips from GitHub.

**winget** is a lighter follow-on than Store: publish manifests after Windows signing so `winget install` can serve IT-managed machines; see the winget section in the research note.

Link hub: [PORTABLE_EXECUTABLE_PACKAGING.md](../references/PORTABLE_EXECUTABLE_PACKAGING.md) (packaging research), [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md) (what ships today).

## Progress log

- **2026-10-17** — Plan written from disk measurements. No freeze has been run, so compressed app size is still an estimate. The Kaleido browser binary has not been downloaded here, so its size is unmeasured.
- **2026-10-17** — Light omits PNG export and Chrome. Full bundles a Chromium for offline PNG, subject to the Phase 0 license check.
- **2026-10-17** — Review (`opencode-go/longcat-2.5-preview-free`) folded in: Chromium rather than Chrome for Testing, generated `_edition.py`, freeze path list, `pywebview`, per-OS double-click layout, separate Light/Full size ranges, and the Light mesh trade-off (~22 MB, not the 8.6 MB three-mesh starter).
- **2026-10-17** — Phases 0–3 are the zip. Phase 4 puts the WebView2 Fixed Version runtime in the Full Windows zip only. Light uses the runtime already on the PC. Phase 5 signs. AppLocker bypass, MOTW stripping, and packers are out of scope.
- **2026-10-18** — Review (Claude Opus 5.5 medium) folded in. Phase 0 is a Windows spike: missing `git` must not break export, `freeze_support` comes first, and the freeze proves data files open. Light checks for WebView2 before `ui.run` because pywebview otherwise falls back to MSHTML. Public Full Windows waits for Phase 4. Linux v1 is browser mode. PNG is gated in the render functions. Signing does not promise a SmartScreen-free first launch.
- **2026-10-19** — Added Phase 0b, a macOS spike that signs and notarizes a Light build early and compares Briefcase with PyInstaller.
- **2026-10-19** — Reviews (`opencode/deepseek-v4.1-flash-free`, `opencode-go/minimax-m3.1-flash-free`) folded in. The macOS notarize order uses `ditto` and staples before the final zip. Full macOS signs its Chromium. Kaleido gets the browser path explicitly, because `BROWSER_PATH` loses to a downloaded Chrome. The frozen entry is a dedicated script. `corrections.db` leaves the freeze. Upload examples ship. The git item is already shipped. The log sink follows the TO_DO design. Architectures, ATS, Windows cloud signing, the GitHub asset CDN redirect, zip extraction rules, and the phantom-resolution refactor are now explicit. Mesh sizes use byte sums.
- **2026-10-19** — Review (`cursor/grok-4.7`, high) folded in after each claim was checked against the installed packages or vendor docs. choreographer runs Chromium through `sys.executable` on macOS and Linux, which breaks in a PyInstaller freeze. Kaleido loads MathJax from a CDN unless told not to, and writes figure pages to a temp directory. `chrome-headless-shell` is Chrome for Testing. pywebview's `_is_chromium()` trusts a set runtime path, so the pre-check reads the folder itself. Briefcase supports a Windows zip and Python 3.14. PyInstaller must be 6.15 or later. The Fixed Version cab is expanded with `expand -F:*`. Two claims were corrected rather than adopted: `freeze_support()` works on every OS, and a `None` stdout drops output silently instead of crashing.
- **2026-10-30** — The Phase 0 Windows spike started. A full-mesh, no-browser onedir froze with PyInstaller 6.22.3 on Python 3.14. It passed a frozen self-check with `git` absent and outbound network blocked. A native launch reached a listening server and started a window child process. The onedir is 312.6 MB and the zip is 145 MB. The Chromium pick, the Full sizes, and PNG remain open.

- **2026-11-01** — Phase 0b Light reproduced from committed files on an arm64 Mac. The Developer ID build needed no entitlements, notarization was accepted on the first submission, and `spctl` reports `Notarized Developer ID`. The stdout `None` and window-render item stays open until a person sees the window, and the Full shape is not started.
- **2026-11-05** — First one-shot `figure_to_png` run on Windows Full (run 42107015732 on `main`): `png_images` 2, `render_seconds` 9.92, `browser_processes` 14, `launched_outside_onedir` 0. Compared to the Phase 0 shared-server run 41230921691 (2 PNGs in 9.9 s, 7 browser processes), 9.92 s is ~1.00x, well below the twice-as-slow threshold (19.8 s), so no batching follow-up was opened.
- **2026-12-07** — Documented [Hospital IT and end-user trust](#hospital-it-and-end-user-trust) and [Future distribution channels](#future-distribution-channels-post-v1) (Microsoft Store MSIX, winget, Mac App Store vs Developer ID). v1 non-goals now point here; Phase 5 remains direct-download Authenticode. Research: [WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md).
- **2026-12-07** — Hospital IT: maintainer Store-vs-exe anecdote labeled UNVERIFIED; EXE/MSI Store row aligned to Learn (SmartScreen on Store install vs unsigned zip). External re-check of Learn links (same day).

## Decision log

- **2026-10-17** — Light + Full zips are the v1 product. In-app download is Phase 3 because many target machines are offline.
- **2026-10-17** — Pip wheels keep the full phantom tree. Only the frozen Light build is reduced.
- **2026-10-17** — PNG export needs a Chromium-family browser (Kaleido 1.5 / choreographer), not the native GUI window. Light does not offer PNG and does not ship a browser. HTML export stays in both.
- **2026-10-17** — Full's bundled browser is Chromium. Chrome for Testing, which choreographer downloads from `chrome-for-testing-public`, is not a ship candidate. If Chromium cannot be redistributed, the air-gapped PNG claim is dropped before Phase 1.
- **2026-10-17** — Edition is `guiskindose/_edition.py`. The committed default is `full`. The freeze overwrites the staging copy only. Users cannot flip it with an environment variable. Light returns no PNG from the render functions, so a machine with Edge does not become a Light PNG host.
- **2026-10-18** — Linux v1 opens in the system browser. Native Linux needs WebKit2GTK, which is a root install.
- **2026-10-18** — Extra phantoms use the per-OS application-support directory. Window prefs and equipment profiles stay in `~/.guiskindose/`.
- **2026-10-18** — Full Windows is an NTFS folder in the user profile. The WebView2 path is set on `app.native.settings` with an absolute path. A new Authenticode certificate can still show SmartScreen.
- **2026-10-17** — No update check and no crash reporting. The user phantom library survives deleting the app folder.
- **2026-10-19** — macOS signing and notarization move into Phase 1, because an unsigned quarantined `.app` is blocked, not just warned. Phase 5 is Windows Authenticode plus re-verification.
- **2026-10-19** — The WebView2 pre-check runs in every edition, not only Light.
- **2026-10-18** — A no-admin Windows run is the Full zip after Phase 4 (Fixed Version WebView2 via `app.native.settings`, pywebview ≥ 6.1) and Phase 5 (Authenticode). Light omits that 250 MB runtime. Phase 1 already tells the user when WebView2 is missing, before the window starts. AppLocker/WDAC bypass is out of scope.
- **2026-10-20** — Public Full Windows waits for Phase 5 signing. It is the clinical download, and its unsigned PyInstaller layout plus bundled browser is the build most likely to be flagged by SmartScreen and Defender. Light Windows stays public, unsigned, from Phase 1. This supersedes the Phase 4 publish date in earlier entries.

## Related docs

| Doc | Role |
|-----|------|
| [archive/PORTABLE_PHASE1_PAYLOAD_CLEANUP_PLAN.md](archive/PORTABLE_PHASE1_PAYLOAD_CLEANUP_PLAN.md) | Phase 1 payload cleanup: pywebview floor, preview proof, packaging note, PNG gates and timing |
| [references/PORTABLE_EXECUTABLE_PACKAGING.md](../references/PORTABLE_EXECUTABLE_PACKAGING.md) | Packaging research (tooling, Java non-goal) |
| [references/WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md) | Windows Authenticode, Microsoft Store MSIX, winget (sourced 2026-11-07) |
| [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md) | Where release assets are described |
| [PORTABLE_GUI_E2E_PLAN.md](PORTABLE_GUI_E2E_PLAN.md) | Follow-up plan: interactive Playwright E2E against the frozen portable GUI, weekly and release/tag validation |
| [ADDITIONAL_PHANTOMS.md](../ADDITIONAL_PHANTOMS.md) | How the clinical library is produced |
| [PRIVACY_AND_SENSITIVE_ASSETS.md](../PRIVACY_AND_SENSITIVE_ASSETS.md) | STL hashes and what may ship |
