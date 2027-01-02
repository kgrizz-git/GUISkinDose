# Releases and distribution

_Hub for how GUISkinDose is versioned, published, and (optionally) packaged for end users._  
_Created: 2026-07-30._

This page is the map. Detailed how-tos stay in the linked sources of truth.

## Distribution channels

| Channel | Status | Source of truth |
|---------|--------|-----------------|
| **Python package** (`pip install guiskindose`) | Primary path; published to PyPI from `1.1.0` | [PUBLISHING.md](../PUBLISHING.md), `.github/workflows/release.yml` |
| **GitHub Release** (tag + notes + optional assets) | Maintainer-triggered; drives the PyPI workflow when a Release is published | This page § Cutting a release; [FORK_MAINTAINER_GUIDE.md](FORK_MAINTAINER_GUIDE.md) §6 |
| **Source / editable install** | Developer path; users install from PyPI | [README.md](../README.md), [AGENTS.md](../AGENTS.md) |
| **Portable GUI executable** (PyInstaller / `nicegui-pack`) | Partially shipped — signed Light/Full **macOS** zips via `portable-macos-release.yml` (e.g. [v1.1.2](https://github.com/kgrizz-git/GUISkinDose/releases/tag/v1.1.2)); unsigned **Light Windows/Linux** via draft-then-publish `portable-windows-linux-release.yml` ([v1.2.0](https://github.com/kgrizz-git/GUISkinDose/releases/tag/v1.2.0) first); spikes in `portable-spike.yml` | [plans/PORTABLE_APP_PLAN.md](plans/PORTABLE_APP_PLAN.md) |
| **Microsoft Store MSIX** (Phase 1 scaffold) | Individual Store developer account/name reserved; Store listing/artwork done; manifest/build script/manual `msix-spike` workflow added and CI-installed validation run passed; clean-VM/WACK flight validation pending; Microsoft re-signs MSIX after certification | [plans/WINDOWS_STORE_MSIX_PLAN.md](plans/WINDOWS_STORE_MSIX_PLAN.md) |
| **Donations / tips** (Phase 1 shipped; in-app/Store proposed) | GitHub Sponsors via inherited account-level funding configuration (button confirmed by maintainer); no in-app support link or Store tips yet; license review found no blockers | [plans/DONATIONS_AND_TIPS_PLAN.md](plans/DONATIONS_AND_TIPS_PLAN.md) |

**Non-goals:** a single binary for all OSes; committing built executables to git; wrapping the stack for the JVM (call CLI/API from Java instead — see the portable-exec note).

## Changelogs vs Maintenance Log

These serve different audiences.

| Artifact | Audience | What goes in it |
|----------|----------|-----------------|
| **`CHANGELOG.md`** | Users | Curated **notable** user-facing changes for the version: features, fixes, UI updates, breaking changes. Keep a Changelog categories (`Added` / `Changed` / `Fixed` / …). |
| **`dev-docs/MAINTENANCE_LOG.md`** | Maintainers/contributors | Under-the-hood work: significant CI/harness/refactor/privacy work, testing, and documentation updates that do not directly affect end-users. |
| **GitHub Release notes** | People upgrading or downloading the release | **User-facing** summary: what they can do differently, upgrade steps, known limits, credits. Prefer features, bug fixes, and breaking changes. Generated from `CHANGELOG.md`. |

**Do not paste the entire Unreleased CHANGELOG into GitHub Release notes.** CI cleanups, coverage gates, Sonar remediations, and pure refactors belong in `dev-docs/MAINTENANCE_LOG.md` so the repo history stays honest, and they are usually noise for end users.

### Suggested Release notes recipe

1. Move `[Unreleased]` into a new versioned section in `CHANGELOG.md` (Keep a Changelog).
2. Draft GitHub Release body from that section:
   - Lead with **Added** / **Fixed** / user-visible **Changed** / **Removed** / **Security**.
3. Add upgrade notes, intended-use reminder (not FDA-cleared), and any privacy/validation caveats.

`GOVERNANCE.md` still expects calculation-, privacy-, security-, and release-affecting work to be recorded in `CHANGELOG.md` (or `MAINTENANCE_LOG.md` as appropriate).

## Versioning

- **SemVer** via `pyproject.toml` (source of truth for the package version).
- **Live package today:** GUISkinDose / `guiskindose` **`1.2.0`** on PyPI and [GitHub Releases](https://github.com/kgrizz-git/GUISkinDose/releases) ([v1.2.0 notes](https://github.com/kgrizz-git/GUISkinDose/releases/tag/v1.2.0), published 2026-12-07). `1.1.0` was the first version published to PyPI.
  `1.0.0` was the unpublished rename point (formerly MyPySkinDose `25.2.0` / a fork of PySkinDose).
- **First GUISkinDose / `guiskindose` version (locked): `1.0.0`.** New distribution identity;
  not `26.0.0`, not a patch on `25.2.0`, and not an imitation of upstream PySkinDose.
  Changelog `[1.0.0]` and the `1.1.0` GitHub Release notes must say it was formerly MyPySkinDose `25.2.0` / a fork
  of PySkinDose. Details: [plans/archive/GUISKINDOSE_RENAME_PLAN.md](plans/archive/GUISKINDOSE_RENAME_PLAN.md).
- Bump at release time (not on every docs PR). Document SemVer impact in Unreleased notes when shipping user-visible library/GUI changes.
- `scripts/check_changelog.py` requires an Unreleased touch when `src/` or `tests/` change (pre-push).

## Cutting a release (checklist)

Use a release PR or written checklist. Condensed from [FORK_MAINTAINER_GUIDE.md](FORK_MAINTAINER_GUIDE.md) §6:

When the library version in `pyproject.toml` changes, rebuild the maintainer phantom pack and refresh the committed pin: run `scripts/build_phantom_pack.py`, set `EXPECTED_PHANTOM_PACK_SHA256` in `phantom_pack_pin.py`, then confirm with `scripts/build_phantom_pack.py --check`.

Every stable `vX.Y.Z` release also publishes `guiskindose-phantom-pack-<version>.zip` and its `.zip.sha256` on the **draft** release, before publishing. A per-release pack is required even when no mesh changed, because the pack manifest is version-scoped; it does **not** imply new meshes. Run `.github/workflows/phantom-pack-release.yml` by `workflow_dispatch` with the draft's tag, then attach unsigned Light Windows/Linux zips with `.github/workflows/portable-windows-linux-release.yml` (same `workflow_dispatch` + tag on the draft). Attach signed macOS portable zips from `portable-macos-release.yml` on the draft as well when that workflow is used. **Publish only after** those assets are on the draft; a published immutable release cannot gain assets. After publication, `phantom-pack-release.yml` and `portable-windows-linux-release.yml` run read-only jobs on `release: published` to re-download public assets and verify pins or sha256 sidecars.

1. Compare/sync upstream intent; record in the fork guide if you sync.
2. Confirm `main` is green for the exact commit you will tag.
3. Bump the version on a `release/x.y.z` branch. The version lives only in `pyproject.toml`: the
   Sphinx `release` in `docs/source/conf.py` and the GUI header (`GUI_VERSION`) read it, and the tests compare the installed
   version against it. Then:
   - run `uv lock` so `uv.lock` records the new version (the `--locked` hooks fail if you forget), then
     `uv sync` so the local install reports it (the packaging version test fails otherwise);
   - fold `CHANGELOG.md` `[Unreleased]` into `## [x.y.z] - YYYY-MM-DD`, leave an empty `[Unreleased]`,
     and update the link references at the bottom (`[Unreleased]` compares from `vx.y.z`, add `[x.y.z]`);
   - run `git grep -n "<old version>"` and update docs that name the live version (for example this
     page and `info/PACKAGE_INSTALL.md`). Leave historical mentions and third-party dependency versions alone;
   - update citation/support bits if needed;
   - release notes name the in-app phantom-pack download, the manual `…zip` asset, the offline fallback (installed meshes and local zip), and state that the pack is optional data.
4. Run full tests and documented privacy, secret, dependency, license, type, build, and doc checks. Confirm the documentation assessment is current — the matrix in [assessments/DOCUMENTATION_ASSESSMENT_2026-09-07.md](assessments/DOCUMENTATION_ASSESSMENT_2026-09-07.md) was touched this cycle, or note N/A with a reason.
5. Locally `uv build` (or equivalent); inspect wheel/sdist contents. CI runs the
   installed-distribution proof (`python scripts/verify_distribution.py --skip-build`) and the
   clean wheel/sdist CLI smoke (`python scripts/smoke_dist_cli.py`) in `ci.yml`'s `build` job and
   in `release.yml`; for correction-data changes you can still run them locally and attach the
   PASS report.
6. Privacy: no identifiers, private paths, or unapproved assets in fixtures, logs, or artifacts.
7. Open a PR from `release/x.y.z` to `main`, wait for CI, and merge it (`main` is protected, so never push the
   bump directly).
8. Wait for the `ci.yml` run on the merge commit on `main` to succeed; `release.yml` refuses a commit without one. Then publish a **GitHub Release** on that commit (user-facing notes per above). Publishing runs `release.yml`; saving a draft does not.
9. Verify workflow: privacy gates → build → grype → distribution proof + clean-install smoke → PyPI publish from the separate OIDC job through the registered Trusted Publisher (see `PUBLISHING.md`).

If the Trusted Publisher registration is ever removed, the publish step fails rather than publishing silently.

## Latest shipped release (`1.2.0`)

Replace this block when the next version publishes; durable checklist stays in **Cutting a release** and **Draft → dispatch attach → publish → verify** below.

**[v1.2.0](https://github.com/kgrizz-git/GUISkinDose/releases/tag/v1.2.0)** (changelog dated 2026-12-05, published 2026-12-07):

- **Tag / PyPI:** `v1.2.0` → `39e9d3ab` (PR #259); PyPI **`1.2.0`**.
- **Assets:** phantom pack zip + sidecar; unsigned Light Windows/Linux zips + sidecars.
- **Not on this release:** macOS portable zips (see [v1.1.2](https://github.com/kgrizz-git/GUISkinDose/releases/tag/v1.1.2)).
- **Attach note:** tag does not include PR [#260](https://github.com/kgrizz-git/GUISkinDose/pull/260) (`release-draft-metadata` needs `contents: write` to read drafts). #260 merged on `main` immediately before the successful attach dispatch; builds check out the tag while the workflow on `main` supplies the fix.

Practice-only: run **`phantom-pack-release`** or **`portable-spike`** dispatches against throwaway tags without publishing. Do **not** publish a prerelease draft whose tag does not match `v{pyproject.toml version}` — portable attach preflight fails, and publishing any release still runs `release.yml` (PyPI uploads the library version in `pyproject.toml`).

## Draft → dispatch attach → publish → verify

Immutable GitHub Releases cannot gain assets after **Publish**. Order matters.

| Step | Action | Success signal |
|------|--------|----------------|
| 1 | On the **tag commit**, confirm latest `ci.yml` = `completed:success` | Matches `ci_release_preflight.sh` / attach preflight |
| 2 | GitHub **Releases → Draft a new release**: tag `vX.Y.Z`, **draft**, not prerelease (for full portable attach) | Draft exists; tag points at release commit |
| 3 | Actions → **`phantom-pack-release`** → `workflow_dispatch`, input **tag** = `vX.Y.Z` | Pack + `.sha256` on draft; job green |
| 4 | Actions → **`portable-windows-linux-release`** → `workflow_dispatch`, **tag** = `vX.Y.Z` | `windows-light` + `linux-light` green; draft lists `GUISkinDose-light-windows-x64.zip`, `GUISkinDose-light-linux-x64.zip`, each `.sha256` |
| 5 | (Optional) **`portable-macos-release`** dispatch with `attach_to_tag` = `vX.Y.Z` | Signed macOS zips + sidecars on draft |
| 6 | Visually confirm **all** draft assets (phantom pack, Light zips, macOS if used) | No missing sidecars |
| 7 | **Publish release** | `release.yml` → PyPI; `phantom-pack-release` + `portable-windows-linux-release` **verify** jobs on `release: published` |
| 8 | Confirm verify workflows re-download public URLs and `sha256sum -c` passes | Green verify jobs |
| 9 | Manual spot-check (recommended): download one Light zip, extract, launch; Windows needs WebView2 121+ | App opens / self-check OK |

**Partial attach failure:** if only one OS attach succeeds, delete that zip and sidecar from the **draft**, then re-run step 4 (`ci_attach_github_release.sh` does not clobber).

**Workflow inputs:** portable Windows/Linux uses input name **`tag`** (not `attach_to_tag`). Preflight checks out the tag; attach jobs build from the same commit SHA recorded in preflight.

## Portable executables (partially shipped)

Frozen desktop apps are an optional channel for non-Python users. The execution plan is
[plans/PORTABLE_APP_PLAN.md](plans/PORTABLE_APP_PLAN.md): a per-OS onedir zip, a Light build and a Full build, then a user phantom library. Feasibility and the Java non-goal stay in
[references/PORTABLE_EXECUTABLE_PACKAGING.md](references/PORTABLE_EXECUTABLE_PACKAGING.md). Phase 0 (a Windows freeze spike with a CI self-check) has landed.

**macOS release downloads:** when a GitHub Release lists them, the assets are Developer ID signed,
notarized, stapled zips from [.github/workflows/portable-macos-release.yml](../.github/workflows/portable-macos-release.yml)
(`GUISkinDose-<edition>-macos-arm64.zip` plus a `.sha256` sidecar). Spike workflow artifacts are ad-hoc signed and expire after seven days — they are not release substitutes.

**Windows and Linux Light downloads:** unsigned `GUISkinDose-light-windows-x64.zip` and
`GUISkinDose-light-linux-x64.zip` (each with a `.sha256` sidecar) are attached to the **draft**
release by `workflow_dispatch` with the release tag in
[.github/workflows/portable-windows-linux-release.yml](../.github/workflows/portable-windows-linux-release.yml).
The `release: published` trigger on that workflow only re-downloads the public files and checks the
sidecars. On `release: published`, the verify job checks out `refs/tags/<tag>` from the event (attach builds still use the preflight commit SHA on dispatch). If `windows-light` attaches but `linux-light` fails (or the reverse), delete the
already-uploaded Light zip and `.sha256` sidecar from the **draft** release, then re-run the same
`workflow_dispatch` — `ci_attach_github_release.sh` refuses `--clobber` by design. Light Windows
needs WebView2 121+ already installed; Linux opens in the system browser.
Release artifacts are verified before attach: macOS runs Full `--self-check`, `--gui-check`, and the
native launch smoke; Windows/Linux run `--gui-check` plus the Windows native-window and Linux
browser-mode loopback smokes (`packaging/portable/guicheck.py`, `gui_launch_smoke.py`). The signed
macOS zips and Light Windows/Linux zips also run the frozen Playwright GUI E2E (`scripts/portable_gui_e2e.py`)
before attach, after moving macOS attach out of the secrets-bearing signing job into a non-secret job;
published-release verification re-downloads and runs it on the public assets. `portable-spike.yml` runs the
weekly (Wed 07:23 UTC), `v[0-9]*` tag, and explicit dispatch matrix; none of this runs on PRs or ordinary main
pushes. A green release attach depends on the E2E report; a missing macOS pageerror allowance/failure is
tracked in `TO_DO.md`.
Public Full Windows waits for Phase 5 signing in [plans/PORTABLE_APP_PLAN.md](plans/PORTABLE_APP_PLAN.md).

**Microsoft Store (proposed):** an individual Microsoft Store developer account is registered. Store
MSIX submission is free and Microsoft re-signs certified MSIX packages, removing the SmartScreen
warning without a CA certificate; a Windows **Light**-first MSIX spike is proposed in
[plans/WINDOWS_STORE_MSIX_PLAN.md](plans/WINDOWS_STORE_MSIX_PLAN.md). Store does not replace direct
GitHub zips, winget, or Phase 5 Authenticode for direct-download Windows zips (Light and Full).

**Donations and tips (Phase 1 shipped):** the maintainer's account-level funding configuration points to the
approved [GitHub Sponsors](https://github.com/sponsors/kgrizz-git) account, with optional-support
sections in README and SUPPORT and a matching PRIVACY.md disclosure. Donations remain optional and
never unlock features. An optional in-app support link and Store tip/donation options remain
proposed in [plans/DONATIONS_AND_TIPS_PLAN.md](plans/DONATIONS_AND_TIPS_PLAN.md). The 2026-12-27
license review found no blocker (MIT app; permissive runtime dependencies; CC0 MPFB meshes;
Material Symbols notices in all editions and Chromium notices in Full); Store policy 10.8.2 adds
payment-provider/disclosure requirements for tips.

## Related docs

| Doc | Role |
|-----|------|
| [PUBLISHING.md](../PUBLISHING.md) | PyPI Trusted Publishing detail |
| [plans/archive/GUISKINDOSE_RENAME_PLAN.md](plans/archive/GUISKINDOSE_RENAME_PLAN.md) | In-repo package rename; first `guiskindose` version `1.0.0` |
| [plans/WINDOWS_STORE_MSIX_PLAN.md](plans/WINDOWS_STORE_MSIX_PLAN.md) | Microsoft Store MSIX channel plan (Light-first) |
| [plans/DONATIONS_AND_TIPS_PLAN.md](plans/DONATIONS_AND_TIPS_PLAN.md) | GitHub funding links, optional in-app support, Store tips, and license/policy review |
| [plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md](plans/archive/GUISKINDOSE_GITHUB_RENAME_PLAN.md) | GitHub fork → `GUISkinDose`, then SonarCloud, then live URLs |
| [FORK_MAINTAINER_GUIDE.md](FORK_MAINTAINER_GUIDE.md) | Full maintainer release + monthly ops rhythm |
| [PRIVACY_INCIDENT_RESPONSE.md](PRIVACY_INCIDENT_RESPONSE.md) | Privacy release / history audit checklist |
| [HARNESS_ENGINEERING.md](HARNESS_ENGINEERING.md) | CI gates that must stay green before release |
| [GOVERNANCE.md](../GOVERNANCE.md) | Who owns releases |
| [CHANGELOG.md](../CHANGELOG.md) | Notable changes per version |
