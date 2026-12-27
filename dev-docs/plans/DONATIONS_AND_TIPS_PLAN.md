# Donations, support links, and Store tips plan — GUISkinDose

_Status: Proposed — license and policy review complete (2026-12-27); no funding accounts, .github/FUNDING.yml, app links, or Store tip products configured yet._
_Created: 2026-12-27._
_Follows: [RELEASES_AND_DISTRIBUTION.md](../RELEASES_AND_DISTRIBUTION.md), [PORTABLE_APP_PLAN.md](PORTABLE_APP_PLAN.md), [WINDOWS_STORE_MSIX_PLAN.md](WINDOWS_STORE_MSIX_PLAN.md)._

This plan covers voluntary support for GUISkinDose: GitHub funding links, an optional in-app
donation/support link or button, and any Microsoft Store tip/donation mechanism. It is separate
from the Store MSIX packaging plan and from release signing.

## Goal and principles

- Make it easy for grateful users to support maintenance voluntarily, without changing the
  product's free, research/QA-focused, MIT-licensed nature.
- Keep donations **optional and non-blocking**: no feature gating, no paid tier, no ads, no
  "supporter-only" data or exports, no change to clinical behavior.
- Keep the app local-first and privacy-preserving: donation links open the user's browser only on
  an explicit click; no telemetry, tracking pixels, embedded analytics, or automatic network calls.
- Do not put support UI in clinical outputs (exports, reports, calculation payloads) or interrupt
  Upload/Calculate/Results workflows.
- Preserve all third-party notices and the upstream MIT attribution; the fork must not imply it is
  endorsed by upstream PySkinDose authors or that donations go to them.

## Non-goals

- Changing the MIT license, dual-licensing, or selling proprietary features.
- Ads, sponsorships embedded in results, or solicitation popups/onboarding nags.
- Using GitHub funding links for advertising, political, community, or charity fundraising (GitHub
  funding-link policy; see sources below).
- Bypassing Microsoft Store commerce policy or hiding payment/tax obligations.
- Setting up a Store paid app or subscription.

## License and policy review (2026-12-27)

**Conclusion: no license blocks donations, in-app support links, or Store MSIX distribution.**
Policy and accounting requirements apply to how tips are collected, not to permission to accept
them.

### Application and dependency licenses

- **Project code:** MIT (`LICENSE`), which explicitly permits use, modification, and distribution,
  including selling copies; voluntary donations are not restricted. Keep `LICENSE` and the
  upstream copyright/attribution in distributions and repository docs. No relicense is needed.
- **Python inventory:** `uv run --extra dev --extra gui --locked python scripts/check_licenses.py`
  passes (123 packages inventoried). `REVIEW` output is `pillow` (MIT-CMU, permissive) and
  `text-unidecode` (metadata includes GPL-2.0-or-later/UNKNOWN, but it is **dev/test-only**:
  `pytest-playwright` -> `python-slugify` -> `text-unidecode`; not shipped in the frozen app).
  Runtime/GUI dependencies are MIT/BSD/Apache/PSF/ISC/MPL; no strong copyleft runtime dependency.
  `docutils` is dual-listed BSD-3-Clause/GPL-2.0-or-later; use the BSD-3 option and keep the
  notices entry. `LICENSE_COMPLIANCE.md` is the policy source of truth.
- **Build tool:** PyInstaller is build-only (not a runtime dependency); its GPL-2.0 license carries
  the PyInstaller bootloader exception that permits distributing frozen applications under the
  application's own license. Keep an audit note of the pinned tool version; no source release or
  donation change is required.
- **Bundled browser and fonts:** Full bundles ungoogled-chromium/Chromium (BSD-3-Clause plus
  third-party notices) and the Material Symbols font (Apache-2.0). Their notice/license files must
  ship in Full packages (including MSIX); Light bundles neither. These are redistributable and do
  not restrict donations.
- **Phantom meshes:** shipped clinical STLs are MPFB/MakeHuman parametric outputs; MakeHuman/MPFB
  core assets are CC0 and the AGPL/GPL MakeHuman/MPFB source code is not shipped. The approved
  asset inventory's `phantom_data/` entries are MPFB-derived, and the plan policy forbids shipping
  NC meshes; no CC-BY-SA demo mesh is shipped. Keep the approved-asset hash process for any future
  mesh.
- **Example data:** bundled DICOM/tabular examples are synthetic or public upstream PySkinDose test
  fixtures with approved-inventory hashes; no license blocker.
- **WebView2 caveat (direct-download Full):** Store Light uses the installed Evergreen WebView2
  runtime and does not redistribute it. Bundling the Fixed Version WebView2 runtime for a future
  direct-download Full build still requires recording Microsoft's redistribution terms (Phase 4 of
  `PORTABLE_APP_PLAN.md`); it is not a donation or Store Light blocker.

Full details and commands remain in [../LICENSE_COMPLIANCE.md](../LICENSE_COMPLIANCE.md); this is
not legal advice.

### Microsoft Store policy (current policies version 7.20, effective 2026-10-22)

- **10.8.2 voluntary donations:** pure voluntary donations (no digital goods or services in return)
  must use the **Microsoft payment request API or a secure third-party purchase API**. If the user
  receives digital goods or services in return (for example, additional features or ad removal),
  the **Microsoft Store in-product purchase API** must be used instead. For third-party APIs:
  identify the commerce provider, authenticate the user and obtain confirmation at the transaction;
  remember/authenticate options; PCI DSS if card data is collected; after installation, users may
  be directed to a browser to complete registration/transactions; and **note the use of the secure
  third-party purchase API in Partner Center during submission**.
- **10.8.1/10.8.3:** non-game PC products may use a secure third-party purchase API or Store
  in-product purchase API for digital items/services; individual accounts cannot require financial
  information for primary functionality, so donations must never gate core use or setup.
- **Store "tip" products:** Store consumable add-ons exist, but whether a no-reward "tip jar"
  consumable satisfies 10.8.2's payment-request/third-party-API wording (versus the digital-goods
  Store-IAP rule) is an open question to confirm with Store review/Partner Center before building
  it. A Store tip product also needs Partner Center add-on setup, payout/tax profile, and a
  packaged-app Store API integration.
- **Store listing disclosures:** update privacy policy/listing if a Store build includes a donation
  link or third-party payment provider; keep the listing free and non-clinical.

### GitHub and funding-link policy

- GitHub supports `.github/FUNDING.yml` to show a Sponsor button; supported fields include
  `github`, `ko_fi`, `buy_me_a_coffee`, `patreon`, `liberapay`, `open_collective`, `thanks_dev`, and
  up to four `custom` URLs. Funding links are for direct financial support of the project/community,
  not advertising, political, community, or charity groups. Configure the file only after the
  maintainer chooses and activates the funding destination(s).
- GitHub Sponsors is an optional primary route; it requires setting up a sponsor profile and
  payout/tax details. A custom/Ko-fi/Buy-Me-a-Coffee URL can be added if the maintainer prefers; use
  one canonical HTTPS URL in the app and docs so there are no dead/placeholder links.

## Open questions

| # | Question | Status | How to settle |
|---|----------|--------|---------------|
| 1 | Which funding platform(s) should the maintainer activate and list? | **Open — maintainer decision** | Choose GitHub Sponsors and/or one external platform (Ko-fi, Buy Me a Coffee, etc.); complete identity/tax/payout setup; record the canonical HTTPS URL. Do not commit placeholder handles. |
| 2 | May the Store MSIX build show an external-browser donation/support link? | **Open — Store certification/Partner Center confirmation** | Under 10.8.2, a secure third-party purchase API may redirect to a browser after install and must be disclosed in Partner Center. Build the link as an explicit external browser open, disclose the provider in Partner Center, and confirm in a flight submission. Fallback: hide it in the Store build while keeping GitHub links. |
| 3 | Is a Store consumable add-on "tip jar" (no digital reward) allowed, and is it worth implementing? | **Open — Store policy/Partner Center + technical spike** | Ask Store review whether a pure tip must use payment request/third-party API instead of Store IAP. If allowed, prototype Store API calls in the MSIX build using Partner Center test add-ons; otherwise use option 2 or omit Store tips. Never attach features/rewards to a donation. |
| 4 | Where should the in-app support link live without adding clutter? | **Proposed: Help/About or Settings footer** | Keep it out of workflow tabs and exports; verify it fits the existing navigation/help UI; add a help/copy entry and GUI tests. Label clearly as optional support for maintenance. |
| 5 | What GitHub surfaces should carry funding links? | **Proposed: `.github/FUNDING.yml` + README/SUPPORT.md links** | Add Sponsor button via FUNDING.yml; add a short "Support the project" section/badge in README and SUPPORT.md; do not add it to issue/security templates. |
| 6 | What Partner Center payout/tax and Store listing updates are needed? | **Open — maintainer account action** | Complete the Store developer payout/tax profile before selling any add-on; add provider disclosure to submission notes; update privacy policy/listing if a link or tip product ships. Check individual-account capabilities/fees in Partner Center. |
| 7 | Should the Store build have a build-time flag to hide external support UI until approved? | **Proposed: yes** | Default the flag off for Store MSIX until question 2/3 is settled; direct/GitHub builds can enable GitHub links. Keep behavior value-free and testable. |

## Phases

### Phase 0 — Maintainer accounts and policy confirmation

- [ ] Choose the funding platform(s), create the account, complete payout/tax setup, and record the
  canonical HTTPS URL outside source (or in a documented config constant once chosen).
- [ ] Confirm Store path with Partner Center/Store review: external-browser link under 10.8.2
  (including provider disclosure) and whether a Store consumable tip is accepted for pure donations.
- [ ] Prepare/update the privacy policy URL wording: no analytics, donation happens only after an
  explicit external click, no study data shared, provider handles payment.
- [ ] Decide Store build flag default and release note wording ("optional support link; the app
  remains free and fully functional without donations").

### Phase 1 — GitHub funding links

- [ ] Add `.github/FUNDING.yml` with the chosen platform handle(s)/canonical URL(s).
- [ ] Add a short "Support the project" section/link in `README.md` and `SUPPORT.md` (optional
  badge if desired); keep the intended-use and fork attribution sections intact.
- [ ] Verify the Sponsor button and README/SUPPORT links render and resolve; no placeholder links.

### Phase 2 — Optional in-app support link

- [ ] Add one configurable canonical support URL constant and an explicit UI control in the chosen
  low-clutter location (Help/About or Settings footer), opening the system browser only on click;
  no embedded checkout, no automatic requests, no tracking parameters, no export/report changes.
- [ ] Gate/hide the control for the Store build if policy confirmation is still pending or says so;
  keep direct-download/PyPI/GitHub builds consistent and testable.
- [ ] Update GUI help source under `docs/source/gui_help/`, UI copy/registry files, and add unit/GUI
  tests verifying target URL/HTTPS, explicit click behavior, no network on render, and no change to
  calculation/export/E2E loopback-only checks.
- [ ] Document the feature in user help and release notes.

### Phase 3 — Store tips evaluation (only if approved)

- [ ] If external link is approved: include the opt-in support link in the Store MSIX build, update
  Partner Center third-party purchase API disclosure, and verify in flight certification.
- [ ] If Store consumable tip is approved and desired: create Partner Center consumable add-on(s),
  complete payout/tax setup, integrate the Windows Store purchase API behind the packaged-app check,
  and verify purchase/restore/error handling in a Store test flight. Keep no rewards/features tied
  to tips.
- [ ] If neither is accepted/viable: ship the Store build without in-app tips and keep GitHub
  funding links in the repository/listing's support link if policy allows.

### Phase 4 — Release documentation and closeout

- [ ] Update `RELEASES_AND_DISTRIBUTION.md`, `WINDOWS_STORE_MSIX_PLAN.md`, `README.md`, `SUPPORT.md`,
  and `CHANGELOG.md` for whatever actually ships; keep license/notice obligations intact.
- [ ] Run doc freshness, license audit, GUI/E2E tests, and privacy checks; record review outcomes.

## Acceptance criteria

1. Donations are optional, never unlock features or alter calculations/exports, and the app works
   fully offline without any support interaction.
2. GitHub funding links are configured with real, live maintainer destinations and documented
   without implying upstream PySkinDose endorsement.
3. In-app support UI (if shipped) is low-clutter, opens an HTTPS external page only on explicit
   user action, sends no study data, adds no telemetry, and is covered by tests/help updates.
4. Store build either passes certification with the disclosed donation/tip flow or has the support
   UI safely omitted; Store listing/privacy wording is accurate.
5. License/notice audit remains green with no new restricted dependency or asset.

## Progress log

- **2026-12-27** — Plan created. License review found no blockers: MIT project; runtime/GUI
  dependencies permissive/weak-copyleft with notices; `text-unidecode` GPL metadata is dev-only and
  not shipped; `docutils` dual-license BSD option; MPFB meshes CC0; bundled Chromium/font notices
  intact. Store policy 10.8.2 researched; GitHub FUNDING.yml options researched. No funding
  accounts, links, app UI, or Store add-ons configured.
