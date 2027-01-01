# Microsoft Store MSIX spike (Windows Light)

Phase 1 packaging scaffold for the Microsoft Store MSIX channel. See
[`dev-docs/plans/WINDOWS_STORE_MSIX_PLAN.md`](../../dev-docs/plans/WINDOWS_STORE_MSIX_PLAN.md)
for the plan, open questions, and validation checklist.

## Files

| File | Purpose |
| --- | --- |
| `AppxManifest.xml.template` | Full-trust packaged desktop manifest template (`runFullTrust`, `Windows.Desktop`, `packagedClassicApp`/`mediumIL`) |
| `build_msix.py` | Stages the frozen PyInstaller onedir + manifest + logos under `tmp/msix/` and runs `makeappx pack` |
| `generate_msix_icons.py` | Regenerates the MSIX logo PNGs from the shared icon SVG using Playwright |
| `assets/*.png` | Committed, hash-pinned manifest logos (StoreLogo, Square44x44, Square71x71, Square150x150, Square310x310, Wide310x150) |

## Identity

The manifest is rendered from GitHub Actions repository variables, never hard-coded in source:

- `MSIX_IDENTITY_NAME` (Partner Center `Package/Identity/Name`)
- `MSIX_IDENTITY_PUBLISHER` (Partner Center `Package/Identity/Publisher`)
- `MSIX_PUBLISHER_DISPLAY_NAME` (Partner Center `Package/Properties/PublisherDisplayName`)

The package version comes from `pyproject.toml`; `X.Y.Z` maps to MSIX `X.Y.Z.0` (the fourth field must be `0`).

## Build locally on Windows

```powershell
uv sync --locked --extra gui-native --group portable
$env:GUISKINDOSE_PORTABLE_EDITION = "light"
uv run --no-sync pyinstaller packaging/portable/guiskindose.spec --noconfirm `
  --distpath tmp/portable/dist --workpath tmp/portable/work
uv run --no-sync python packaging/msix/build_msix.py --app-dir tmp/portable/dist/GUISkinDose --out-dir tmp/msix
```

`makeappx.exe` comes from the Windows SDK; pass `--makeappx <path>` or set `MAKEAPPX` if it is not on
`PATH`. The output is an **unsigned** `.msix` (Store submissions do not require a signing certificate;
Microsoft re-signs after certification). Sideloading locally needs a trusted test certificate matching
`Identity/@Publisher`.

Staging omits payloads that collide with OPC package metadata (MakeAppx fails with `0x8007007b` on
`[Content_Types].xml` and `_rels/` relationship parts anywhere). In particular python-docx's unused unpacked
`docx/templates/default-docx-template/` tree is skipped while `docx/templates/default.docx` is retained
for DOCX export; any `[Content_Types].xml` or `_rels/` directory elsewhere is also skipped.

## Manual CI workflow

[`.github/workflows/msix-spike.yml`](../../.github/workflows/msix-spike.yml) is `workflow_dispatch`
plus pushes to `feat/msix-*` / `msix/**` spike branches only (never routine PRs or `main` pushes). It
freezes Windows Light, runs `--self-check`, `--gui-check`, and the native launch smoke, builds the
unsigned `.msix`, writes a SHA-256 sidecar, and uploads a 7-day artifact. It then signs a test copy with
a temporary self-signed certificate matching the Store publisher identity, installs it, runs the
installed `--self-check`, `--gui-check`, package-activation smoke, an AppData write-redirection probe,
and the frozen Playwright GUI E2E, followed by WACK with a triaged gate for known PyInstaller/runtime
warnings and uninstall/trust-setting cleanup. Only value-free report JSON files and a path-free WACK
summary are uploaded (no full exports or raw WACK XML).

## Next validation steps (manual)

1. Run WACK (`appcert.exe`) on a clean Windows 10/11 VM when it is unavailable or best-effort on the
   runner; record a Defender scan.
2. Complete the app journey under package activation: onboarding, example calculation, exports, phantom
   pack install/download, equipment-profile store, preferences, and run state. Note that the phantom
   library is under `%LOCALAPPDATA%\GUISkinDose\phantoms` (MSIX-redirected), while GUI preferences and
   equipment profiles use `~/.guiskindose` (outside AppData, so not MSIX-redirected).
3. Upload the `.msix` on the Partner Center **Packages** page and submit a private flight before public
   release; use **Submission options → Publishing hold options** to avoid automatic publication.
