# Microsoft Store MSIX plan — GUISkinDose

_Status: Proposed — individual Microsoft Store developer account registered (2026-12-27); MSIX spike not started._
_Created: 2026-12-27._
_Follows: [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md) § Future distribution channels; [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md)._
_Research: [references/WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md)._

The Microsoft Store is a separate distribution channel, not Phase 6 of the portable-app plan. It does
not replace the GitHub Release zips or Phase 5 Authenticode for direct downloads; it adds a Store
install path where IT blocks unsigned direct downloads but allows the Store. The free individual
developer account and Microsoft re-signing make it especially appealing for Windows releases.

## Goal

Publish a free, full-trust Windows desktop app as an **MSIX** package in the Microsoft Store, starting
with **Light**:

- Installs and uninstalls cleanly per user without UAC/admin prompts.
- Launches under package identity, loads the bundled example, calculates, and exports HTML/JSON/CSV.
- The phantom library, profiles, and run state behave correctly under MSIX file/registry redirection.
- Microsoft re-signs the package; users see no SmartScreen download warning for Store installs.
- The listing is honest about research/QA intended use and is not presented as a clinical device.

## Non-goals

- Replacing direct-download zips, winget, or Phase 5 Authenticode for Full Windows.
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
  A local sideload needs Developer Mode or a test certificate matching the manifest publisher; a
  Store submission can be unsigned.
- **Full-trust desktop manifest:** use `Windows.FullTrustApplication` with `rescap:runFullTrust`, or
  the packaged classic app equivalent (`uap10:RuntimeBehavior="packagedClassicApp"`,
  `uap10:TrustLevel="mediumIL"`), targeting `Windows.Desktop`, with required logos and visual
  elements. See [WINDOWS_CODE_SIGNING.md](../references/WINDOWS_CODE_SIGNING.md#msix-packaging-of-the-pyinstaller-onedir).
- **Install layout:** MSIX installs under `WindowsApps` as a read-only package. New writes under
  `AppData\Local`, `Local\Microsoft`, `Roaming`, and `Roaming\Microsoft` are redirected to a private
  per-user, per-package location (`%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalCache\...`);
  writes next to the executable fail. The app already writes nothing next to its executable, but the
  exact redirection behavior still needs a Windows spike.
- **Submission path:** reserve the app name and create the first submission (including age-rating
  questionnaire) in Partner Center manually. After that, the Microsoft Store submission API or
  Microsoft Store Developer CLI can automate later submissions with Microsoft Entra ID
  authentication. Sources:
  [Store submission API](https://learn.microsoft.com/en-us/windows/apps/publish/store-submission-api),
  [create an app submission for MSIX](https://learn.microsoft.com/en-us/windows/uwp/publish/app-submissions).
- **Listing basics:** accurate app name/description/category, Store logo, at least one screenshot,
  privacy policy URL (strongly recommended even for local-only processing), age rating, and
  accurate limitations/legal disclaimers. Sources: [Store readiness checklist](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist),
  [Store policies](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies).
- **WebView2 on Store targets:** Evergreen WebView2 is preinstalled on Windows 11 and delivered to
  eligible Windows 10 devices; Microsoft recommends Evergreen for most apps. The existing WebView2
  121+ pre-check remains required for Light on machines where the runtime is missing or too old.
  Source: [Evergreen vs Fixed Version](https://learn.microsoft.com/en-us/Microsoft-Edge/webview2/concepts/evergreen-vs-fixed-version).

## Open questions

| # | Question | Status | How to settle |
|---|----------|--------|---------------|
| 1 | Is the individual developer identity verification complete, and what exact Partner Center app identity (`Name`, `Publisher`, `PublisherDisplayName`) should the manifest use? | **Open — account action** | Check Partner Center account status and reserve the app name; record values in CI variables, not code. |
| 2 | Does a PyInstaller full-trust MSIX for Light pass WACK and Store certification, including Defender/AV scans? | **Open — Phase 1 spike + flight submission** | Build the MSIX, run WACK and a Defender scan on a clean VM, then submit to a private flight and record certification findings. |
| 3 | Is the Store listing Light-only at launch, or Light + Full? | **Proposed: Light first** | Confirm after questions 4-6; keep Full out of the first Store submission unless the spike resolves its risks. |
| 4 | For Full inside MSIX, should we rely on Evergreen WebView2 with the existing check, or bundle the Fixed Version runtime? Fixed Version + packaged/UWP certification has community-reported WACK problems, and the package is read-only. | **Open — only matters if Full goes to Store** | Spike a Full MSIX with Evergreen first; only pursue bundled Fixed Version if a Store requirement or clean-VM matrix demands it. |
| 5 | Does Store certification accept the bundled ungoogled-chromium in Full? Store policy 10.2.1 requires Chromium or Gecko and updates within two major versions for products that browse the web; GUISkinDose is not a browser product, so applicability is unclear. | **Partially settled — policy text known, applicability open** | Keep first submission Light-only; if Full is pursued, verify the current Chromium pin is within policy expectations and ask Store review in a flight submission. |
| 6 | Do MSIX virtualization and read-only install behavior break the phantom library, phantom-pack downloads, equipment-profile store, preferences, run state, or logs? | **Open — must test** | In the Phase 1 spike, install a phantom pack, create a profile, and reopen the app; confirm data persists under the package local cache and uninstall removes it cleanly. Also verify a zip copy and an MSIX copy keep separate user data. |
| 7 | Does the bundled Chromium child process inherit MSIX package identity/redirection well enough for Full PNG export? | **Open — only if Full goes to Store** | Run Full `--png-check` inside the packaged app once Full evaluation starts. |
| 8 | Which `TargetDeviceFamily` / `MinVersion` matches our supported Windows floor and the WebView2 121+ floor? | **Open — decide in Phase 1** | Pick a concrete minimum (current candidate: Windows 10 1903/19041 or later) and test on a matching clean VM; keep `MaxVersionTested` current. |
| 9 | Does Store review object to a research/QA dose-estimation tool as a medical/health app? | **Partially settled — no blanket ban found** | Keep listing copy non-clinical, state research/QA/educational intended use and "not FDA-cleared / not a medical device", include limitations and disclaimers, and get an early flight review; re-check current Store policy before submission. |
| 10 | Do we need PNG logo assets (44/50/150/300 px and Store logos) generated from the committed SVG icon? | **Open — Phase 1 implementation** | Generate required PNG assets from `gui/static/guiskindose_icon.svg` (or its AppKit-rendered master) in a packaging script; verify dimensions with WACK. |
| 11 | Is Store submission automation part of the first release? | **Settled path: manual first, API later** | Do the first listing/flight manually in Partner Center; automate packaging in CI, and add submission API/CLI only after the first accepted submission proves the package/listing. |

## Phases

### Phase 0 — Account, identity, and listing readiness

- [ ] Confirm Partner Center individual account identity verification is complete and reserve the app
  name (e.g. "GUISkinDose").
- [ ] Record the Store identity values (`Identity Name`, `Publisher`, `PublisherDisplayName`) in
  repository/CI variables, never hard-coded in the manifest source.
- [ ] Decide the Store listing audience and markets; prepare a privacy policy URL/statement that
  describes local-only processing and no exam-data upload.
- [ ] Draft listing copy: research/QA intended use, no clinical/diagnostic claims, not FDA-cleared,
  known limits (phantom coverage, dose-model assumptions, no PHI upload). Re-check Store policies at
  submission time.

### Phase 1 — MSIX spike on Windows Light

- [ ] Build a full-trust MSIX from the existing Windows Light PyInstaller onedir with the Windows
  SDK's `makeappx` (no app-code changes unless the spike proves one is required).
- [ ] Add a manifest template and packaging script under `packaging/` (with PNG logo assets),
  producing `.msix` and optionally `.msixupload` for Partner Center; keep output under `tmp/`.
- [ ] Validate with WACK, install on a clean Windows 10/11 VM (sideload via test certificate or
  Developer Mode), and confirm no UAC/admin prompt.
- [ ] Run the app journey: first-run onboarding, load bundled example, calculate, Results view,
  HTML/JSON/CSV export; run frozen `--self-check`, `--gui-check`, native launch smoke, and the
  frozen Playwright GUI E2E against the packaged executable if the entry path allows it.
- [ ] Test data persistence and redirection: phantom-pack install/download, equipment-profile store,
  preferences, run state, and logs under MSIX; confirm zip and MSIX copies keep separate data.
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
  submission API/CLI automation.
- [ ] Update [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md) with Store assets,
  listing/version mapping, and known limitations; update [TO_DO.md](../TO_DO.md) and
  [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md) links when the channel ships.
- [ ] Keep direct-download Phase 5 (SignPath Foundation / Artifact Signing) as the separate path for
  GitHub zips and Full Windows; do not weaken or delete it.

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

- **2026-12-27** — Plan created after the maintainer registered an individual Microsoft Store
  developer account. Settled Store signing/package/identity facts from Microsoft Learn; listed open
  questions for the Phase 1 Light MSIX spike. No packaging code or Store submission yet.
