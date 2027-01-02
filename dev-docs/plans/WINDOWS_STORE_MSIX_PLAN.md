# Microsoft Store MSIX plan — GUISkinDose

_Status: In progress — individual Microsoft Store account/name reserved and listing mostly complete; Phase 1 MSIX spike scaffold landed (manifest, packager, manifest logos, manual workflow); unsigned package build validated and CI install/E2E validation running._
_Created: 2026-12-27._
_Follows: [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md) § Future distribution channels; [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md)._
_Research: [references/WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md)._

The Microsoft Store is a separate distribution channel, not Phase 6 of the portable-app plan. It does
not replace the GitHub Release zips or Phase 5 Authenticode for direct downloads; it adds a Store
install path where IT blocks unsigned direct downloads but allows the Store. The free individual
developer account and Microsoft re-signing make it especially appealing for Windows releases.

## Related release and monetization status

- **macOS signing is complete** — Developer ID signing, notarization, and stapling shipped via
  [archive/PORTABLE_MACOS_RELEASE_SIGNING_PLAN.md](archive/PORTABLE_MACOS_RELEASE_SIGNING_PLAN.md)
  and [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md) (Phase 0b/1); `.github/workflows/portable-macos-release.yml`
  signs and notarizes release zips (run [42653026211](https://github.com/kgrizz-git/GUISkinDose/actions/runs/42653026211),
  2026-11-09). No new macOS signing plan is needed; dispatch the macOS release workflow on future
  releases when signed zips are wanted (v1.2.0 did not include them). The Mac App Store remains
  out of scope.
- **Donations and Store tips** are covered separately in
  [DONATIONS_AND_TIPS_PLAN.md](DONATIONS_AND_TIPS_PLAN.md): the license review found no blocker, and
  Store policy 10.8.2 requires a secure third-party purchase API or Microsoft payment request API
  for pure donations (Store in-product purchase API when digital goods/services are returned),
  with Partner Center disclosure for third-party purchase APIs. Keep the Store listing free.

## Goal

Publish a free, full-trust Windows desktop app as an **MSIX** package in the Microsoft Store, starting
with **Light**:

- Installs and uninstalls cleanly per user without UAC/admin prompts.
- Launches under package identity, loads the bundled example, calculates, and exports HTML/JSON/CSV.
- The phantom library, profiles, and run state behave correctly under MSIX file/registry redirection.
- Microsoft re-signs the package; users see no SmartScreen download warning for Store installs.
- The listing is honest about research/QA intended use and is not presented as a clinical device.

## Non-goals

- Replacing direct-download zips, winget, or Phase 5 Authenticode for direct-download Windows zips
  (Light and Full).
- Mac App Store distribution (separate sandbox/policy problem).
- Bypassing AppLocker, WDAC, Store GPO, or hospital IT policy.
- Bundling a Store-only fork of the GUI or changing clinical behavior.
- Using Store submission as an excuse to skip privacy/release gates.

## Settled facts (re-verified 2026-12-27 unless noted)

- **Account and signing:** individual Store developer registration is free. Store submission accepts
  unsigned MSIX/AppX packages; Microsoft re-signs them after certification, so no CA certificate,
  `.pfx`/`.cer`, or HSM is needed for Store MSIX. MSI/EXE Store submissions are different: the Store
  does not re-sign them and requires Authenticode. Sources:
  [code signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options),
  [app package requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements).
- **Package format and limits:** submit `.msix`, `.msixbundle`, or `.msixupload`; `.msix` and
  `.msixbundle` are capped at 25 GB; SHA-256 block-map hashes; run the Windows App Certification Kit
  (WACK) before submitting. Source: same Microsoft Learn package-requirements page.
- **Package identity:** `Identity/@Name`, `Identity/@Publisher`, and `PublisherDisplayName` come from
  the name reserved in Partner Center; the fourth version field must be `0` (for example `1.2.0.0`).
  A local sideload requires a package signed by a certificate the machine trusts whose subject matches
  `Identity/@Publisher` (for example a test certificate installed in `TrustedPeople`); Developer Mode
  enables sideloading/loose layouts but does not by itself bypass trust. A Store submission can be
  unsigned.
- **Full-trust desktop manifest:** use `Windows.FullTrustApplication` with `rescap:runFullTrust`, or
  the packaged classic app equivalent (`uap10:RuntimeBehavior="packagedClassicApp"`,
  `uap10:TrustLevel="mediumIL"`), targeting `Windows.Desktop`, with required logos and visual
  elements. See [WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md#msix-packaging-of-the-pyinstaller-onedir).
- **Install layout:** MSIX installs under `WindowsApps` as a read-only package. New writes under
  `AppData\Local`, `Local\Microsoft`, `Roaming`, and `Roaming\Microsoft` are redirected to a private
  per-user, per-package location (`%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalCache\...`);
  writes next to the executable fail. The app already writes nothing next to its executable. The
  phantom library (`%LOCALAPPDATA%\GUISkinDose\phantoms`) falls under AppData redirection; GUI
  preferences and the equipment-profile store (`~/.guiskindose`, outside AppData) are not redirected
  and survive MSIX uninstall unless Windows changes that behavior or the app moves them under AppData.
- **Submission path and automation:** reserve the app name and create the first submission
  (including the age-rating questionnaire) manually in Partner Center; automated MSIX updates use
  the **Microsoft Store Developer CLI** (`msstore`), which calls Partner Center APIs. The CLI needs a
  Microsoft Entra ID tenant associated with the Partner Center account and a first published listing;
  individual accounts sign in with a personal Microsoft account by default, so Entra association is
  an extra account action. The older Store submission API is the MSI/EXE route, not the MSIX route.
  Sources:
  [Microsoft Store Developer CLI (MSIX)](https://learn.microsoft.com/en-us/windows/apps/publish/msstore-dev-cli/overview),
  [create an app submission for MSIX](https://learn.microsoft.com/en-us/windows/uwp/publish/app-submissions).
- **Listing basics:** accurate app name/description/category, Store logo/PNG logo assets, at least
  one screenshot, age rating, accurate limitations/legal disclaimers, and a **required privacy
  policy URL** (Win32/packaged desktop apps need one even when the app processes data locally and
  collects nothing). Sources:
  [Store readiness checklist](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist),
  [Store policies](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies) (policy
  10.5.1), [fix submission failures](https://learn.microsoft.com/en-us/windows/apps/publish/fix-submission-failures).
- **Privacy policy hosting and Partner Center placement (2026-12-28):** the public policy lives at
  [PRIVACY.md](../../PRIVACY.md) →
  `https://github.com/kgrizz-git/GUISkinDose/blob/main/PRIVACY.md`. No live docs site was confirmed
  on 2026-12-28: `https://guiskindose.readthedocs.io/en/latest/` returned HTTP 404 despite the
  repo's `.readthedocs.yml` and old code references; use the repository URL until a docs site is
  verified/activated. Enter that HTTPS URL in **Partner Center → app submission → Properties page
  → Privacy policy**; the Support info page carries separate privacy-policy and support-contact
  fields. Keep the policy URL publicly reachable and current for all published markets. On
  Properties, indicate whether the app accesses/collects/transmits personal information and
  provide the URL; Microsoft's
  [fix submission failures](https://learn.microsoft.com/en-us/windows/apps/publish/fix-submission-failures)
  guidance says Win32/Desktop Bridge packaged apps always need a privacy policy URL on Properties
  even when processing is local-only. References:
  [Enter app properties for MSIX](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/enter-app-properties),
  [Support info for MSIX](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/support-info).
- **Submission automation in this plan:** manual first listing/flight in Partner Center is the
  starting path; automate packaging in CI, and add Microsoft Store Developer CLI updates only after
  the first publication and Entra tenant association.
- **WebView2 on Store targets:** Evergreen WebView2 is preinstalled on Windows 11 and delivered to
  eligible Windows 10 devices; Microsoft recommends Evergreen for most apps. The existing WebView2
  121+ native pre-check runs in **every edition** that relies on Evergreen, including Full until
  Phase 4 bundles a Fixed Version runtime.
  Source: [Evergreen vs Fixed Version](https://learn.microsoft.com/en-us/Microsoft-Edge/webview2/concepts/evergreen-vs-fixed-version).
- **Voluntary donations/tips (Store policy 10.8.2):** pure donations must use the Microsoft payment
  request API or a secure third-party purchase API (not a reward); if users receive digital goods
  or services in return, use the Microsoft Store in-product purchase API. Third-party purchase API
  use must be disclosed in Partner Center; after install users may be directed to a browser to
  complete transactions. See [DONATIONS_AND_TIPS_PLAN.md](DONATIONS_AND_TIPS_PLAN.md) for the open
  Store-link/consumable-tip questions.

## Open questions

| # | Question | Status | How to settle |
|---|----------|--------|---------------|
| 1 | Is the individual developer identity verification complete, and what exact Partner Center app identity (`Name`, `Publisher`, `PublisherDisplayName`) should the manifest use? | **Settled — identity reserved** | Partner Center individual account approved and app name reserved; exact identity values stored in GitHub Actions repository variables `MSIX_IDENTITY_NAME`, `MSIX_IDENTITY_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME` (not in source). |
| 2 | Does a PyInstaller full-trust MSIX for Light pass WACK and Store certification, including Defender/AV scans? | **Partially validated — clean-VM/Defender/flight open** | CI built and installed the package and ran the installed journey; WACK returned `WARNING` with triaged optional/runtime findings (`Debug configuration`, `Archive files usage`, `Blocked executables`, `DPIAwarenessValidation`). Run Defender and a clean-VM check, then submit to a private flight and record certification findings. |
| 3 | Is the Store listing Light-only at launch, or Light + Full? | **Proposed: Light first** | Confirm after questions 4-6; keep Full out of the first Store submission unless the spike resolves its risks. |
| 4 | For Full inside MSIX, should we rely on Evergreen WebView2 with the existing check, or bundle the Fixed Version runtime? Fixed Version + packaged/UWP certification has community-reported WACK problems, and the package is read-only. | **Open — only matters if Full goes to Store** | Spike a Full MSIX with Evergreen first; only pursue bundled Fixed Version if a Store requirement or clean-VM matrix demands it. |
| 5 | Does Store certification accept the bundled ungoogled-chromium in Full? Store policy 10.2.1 requires Chromium or Gecko and updates within two major versions for products that browse the web; GUISkinDose is not a browser product, so applicability is unclear. | **Partially settled — policy text known, applicability open** | Keep first submission Light-only; if Full is pursued, verify the current Chromium pin is within policy expectations and ask Store review in a flight submission. |
| 6 | Do MSIX virtualization and read-only install behavior break the phantom library, phantom-pack downloads, equipment-profile store, preferences, run state, or logs? | **Partially tested — manual app-data journey open** | CI installs the signed test package and verifies AppData writes redirect to `LocalCache` plus uninstall removal; the phantom library lives under `%LOCALAPPDATA%`, while preferences/profiles live under `~/.guiskindose` outside AppData. Still install a phantom pack, create a profile, reopen the app, and verify zip vs MSIX data separation on Windows. |
| 7 | Does the bundled Chromium child process inherit MSIX package identity/redirection well enough for Full PNG export? | **Open — only if Full goes to Store** | Run Full `--png-check` inside the packaged app once Full evaluation starts. |
| 8 | Which `TargetDeviceFamily` / `MinVersion` matches our supported Windows floor and the WebView2 121+ floor? | **Partially settled — manifest uses 19041 floor** | Manifest template targets `Windows.Desktop` `MinVersion="10.0.19041.0"` (Windows 10 2004) with `MaxVersionTested="10.0.26100.0"`; validate on matching clean VMs before publication. |
| 9 | Does Store review object to a research/QA dose-estimation tool as a medical/health app? | **Partially settled — no blanket ban found** | Keep listing copy non-clinical, state research/QA/educational intended use and "not FDA-cleared / not a medical device", include limitations and disclaimers, and get an early flight review; re-check current Store policy before submission. |
| 10 | What PNG logo/asset set and generation pipeline satisfy MSIX manifest and Store listing requirements? PNG assets are required; generation from the committed SVG is open. | **Settled — Store and manifest artwork committed** | Store listing 1:1 Store logo (2160×2160 centered icon-only on near-black navy), portrait poster art (1440×2160, top title + subtitle "Peak skin dose estimation / for research and QA" with shortened beam clearing the bottom third), app tile icon (300×300), and text-free 16:9 Super hero art (3840×2160, shortened beam) are committed under `packaging/store/` with `generate_store_logos.py`; MSIX manifest logos (StoreLogo 50, Square44x44, Square71x71, Square150x150, Square310x310, Wide310x150) live under `packaging/msix/assets/` with `generate_msix_icons.py`; all are hash-pinned in the approved-asset inventory. Remaining: WACK dimension verification and Store screenshots (capture Light at ≥1366×768). |

## Phases

### Phase 0 — Account, identity, and listing readiness

- [x] Confirm Partner Center individual account identity verification is complete and reserve the app
  name ("GUISkinDose").
- [x] Record the Store identity values (`Identity Name`, `Publisher`, `PublisherDisplayName`) in
  repository/CI variables, never hard-coded in the manifest source — `MSIX_IDENTITY_NAME`,
  `MSIX_IDENTITY_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`.
- [x] Decide the Store listing audience and markets; enter the public [PRIVACY.md](../../PRIVACY.md)
  URL (`https://github.com/kgrizz-git/GUISkinDose/blob/main/PRIVACY.md`) on the Partner Center
  submission **Properties** page → Privacy policy (and see Support info). Win32/packaged desktop apps
  need a privacy policy URL even when processing is local-only; keep the policy current for Store
  MSIX/donation-link disclosures. Maintainer reports listing complete except Packages and Submission
  options.
- [x] Draft listing copy: research/QA intended use, no clinical/diagnostic claims, not FDA-cleared,
  known limits (phantom coverage, dose-model assumptions, no PHI upload). Re-check Store policies at
  submission time.

### Phase 1 — MSIX spike on Windows Light

- [x] Build a full-trust MSIX from the existing Windows Light PyInstaller onedir with the Windows
  SDK's `makeappx` and validate it (no app-code changes unless the spike proves one is required).
  `msix-spike` run `53200753356` built `GUISkinDose-1.2.0-x64.msix` (125 MB, SHA-256
  `40d8eeaca771146a77eb82d629252d1aac4ada70d0460b05efd47982d269514a`).
- [x] Add a manifest template and packaging script under `packaging/msix/` with committed,
  hash-pinned PNG logo assets generated from the shared SVG, producing an unsigned `.msix` under
  `tmp/`; [`.github/workflows/msix-spike.yml`](../../.github/workflows/msix-spike.yml) is a
  `workflow_dispatch` / `feat/msix-*` spike-branch build job (never routine PRs).
- [ ] Validate with WACK, install on a clean Windows 10/11 VM (sideload via a trusted test
  certificate whose subject matches `Identity/@Publisher`), and confirm no UAC/admin prompt. The CI
  spike now signs a test copy, installs it on a hosted Windows runner, and runs best-effort WACK;
  clean-VM confirmation remains manual.
- [ ] Run the app journey: first-run onboarding, load bundled example, calculate, Results view,
  HTML/JSON/CSV export; CI runs frozen `--self-check`, `--gui-check`, native launch smoke, installed
  copies of `--self-check`/`--gui-check`, package-activation smoke, and the frozen Playwright GUI E2E
  against the installed MSIX executable; manual clean-VM onboarding/export confirmation remains.
- [ ] Test data persistence and redirection: CI probes package-identity AppData writes to `LocalCache`
  and uninstall cleanup; phantom-pack install/download, equipment-profile store, preferences, run
  state, and zip-vs-MSIX data separation remain manual.
- [ ] Run Defender scan and a private flight submission; record package size, certification
  findings, and any policy questions in the progress log.

### Phase 2 — Full Windows Store evaluation (only if Phase 1 is clean)

- [ ] Decide Evergreen vs Fixed Version WebView2 for Full, and resolve bundled-Chromium Store policy
  with an actual review/flight result.
- [ ] Measure Full MSIX size/startup; confirm `--png-check` works inside the packaged app.
- [ ] Record the decision: keep Store Light-only, or add Full as a second package/submission.

### Phase 3 — Release integration and documentation

- [ ] Add a Store/MSIX build job to Windows CI or a dedicated release workflow (manual/tag only, not
  routine PRs); map `pyproject.toml` version `X.Y.Z` to MSIX version `X.Y.Z.0`.
- [ ] Decide submission cadence and rollouts; document manual Partner Center steps and later
  Microsoft Store Developer CLI (`msstore`) automation after the first publication.
- [ ] Update [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md) with Store assets,
  listing/version mapping, and known limitations; update [TO_DO.md](../TO_DO.md) and
  [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md) links when the channel ships.
- [ ] Keep direct-download Phase 5 (SignPath Foundation / Artifact Signing) as the separate path for
  GitHub zips (Light and Full); do not weaken or delete it.

## Acceptance criteria for first Store release

1. A free Store listing for Windows Light is certified and publicly installable (or in a tested
   flight ready to publish), with no developer-owned signing certificate required.
2. On a clean Windows 11 VM (and one supported Windows 10 VM), Store install launches without UAC,
   runs the example calculation, and exports HTML/JSON/CSV.
3. Phantom-pack install/download, profile storage, preferences, and logs persist across app
   restarts and are removed cleanly on uninstall; no writes next to the executable.
4. WACK passes; Defender scan is recorded; certification findings are resolved or documented.
5. MSIX version tracks `pyproject.toml`; release docs and privacy/listing disclaimers are accurate.
6. Store policy/listing review outcomes for Full (WebView2, bundled Chromium) are recorded with an
   explicit keep-Light-only or add-Full decision.

## Progress log

- **2027-01-01 (MSIX installed-package workflow validated)** — `msix-spike` run `53214096845` on
  `94f4ab4c` passed freeze, signed test install, installed `--self-check`/`--gui-check`, package
  activation, the AppData redirection probe, the frozen Playwright GUI E2E, and uninstall cleanup.
  WACK returned `WARNING` with triaged non-pass tests `Debug configuration`, `Archive files usage`,
  `Blocked executables`, and `DPIAwarenessValidation`; the workflow now treats WACK as a required
  triaged gate (unexpected non-pass tests fail), uploads only value-free report JSON plus a path-free
  summary, and cleans up the temporary signing certificate and registry trust setting. Addressed the
  other Mistral review items (`_rels/` filtering anywhere, early MakeAppx error retention, stale log
  status). Clean-VM/Defender/flight validation remains open.
- **2027-01-01 (MSIX install/E2E workflow)** — `msix-spike` run `53200753356` passed freeze,
  frozen `--self-check`/`--gui-check`, native launch smoke, and `makeappx` on `7320ff4c`; its unsigned
  `GUISkinDose-1.2.0-x64.msix` matches the recorded SHA-256. Extended
  `.github/workflows/msix-spike.yml` to sign a test copy with a temporary certificate matching the
  Store publisher, install it, run installed `--self-check`/`--gui-check`, package-activation smoke,
  an `Invoke-CommandInDesktopPackage` AppData write-redirection probe, and the frozen Playwright GUI
  E2E, followed by best-effort WACK and verified uninstall cleanup. Added a static workflow test and
  updated the MSIX README; CI verification of the extended workflow is pending.
- **2027-01-01 (MSIX spike scaffold)** — Added `packaging/msix/` (`AppxManifest.xml.template`,
  `build_msix.py`, `generate_msix_icons.py`, committed manifest logo PNGs on the near-black navy
  icon background, README) and manual `.github/workflows/msix-spike.yml` (freeze Windows Light,
  `--self-check`/`--gui-check`/native smoke, `makeappx pack`, 7-day artifact; also runs on
  `feat/msix-*` / `msix/**` branch pushes). Manifest targets
  `Windows.Desktop` `MinVersion="10.0.19041.0"` / `MaxVersionTested="10.0.26100.0"`, `runFullTrust`,
  `packagedClassicApp`/`mediumIL`; output remains unsigned (Store re-signs). Added unit tests for
  manifest rendering, version mapping, staging, makeappx invocation, and logo dimensions. WACK,
  clean-VM sideload/data-redirection checks, and flight submission remain pending.
- **2027-01-01** — Reserved product identity captured in GitHub Actions variables
  (`MSIX_IDENTITY_NAME`, `MSIX_IDENTITY_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`; values not in
  source); Store listing artwork added under `packaging/store/` (centered icon-only 1:1 Store logo
  2160×2160, portrait poster 1440×2160 with title + subtitle "Peak skin dose estimation / for
  research and QA" at the top and shortened beam clearing the bottom third, 300×300 app tile icon,
  and text-free 3840×2160 16:9 Super hero art with shortened beam)
  on a near-black navy background with a Playwright generation script and hash-pinned
  approved-asset inventory entries. The shared SVG icon and ICO were refreshed to the same
  near-black navy background, brighter teal/indigo palette, and closed torso/table gap used in the
  Store art. Manifest logo assets and package build were added in the MSIX spike scaffold entry above and CI validation followed.
- **2026-12-27** — Plan created after the maintainer registered an individual Microsoft Store
  developer account. Settled Store signing/package/identity facts from Microsoft Learn; listed open
  questions for the Phase 1 Light MSIX spike. No packaging code or Store submission yet.
