# Donations, support links, and Store tips plan — GUISkinDose

_Status: In progress — GitHub Sponsors approved and Phase 1 repository funding links configured (2027-01-01); no in-app support link or Store tip products yet._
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

**Conclusion: no license blocker identified for voluntary support, in-app support links, or Store
MSIX distribution.** Policy and accounting requirements apply to how tips are collected, not to
permission to accept them. The metadata audit below covers `dev+gui`; the native/frozen artifact
audit remains a pre-release action for the actual Store/portable payload.

### Application and dependency licenses

- **Project code:** MIT (`LICENSE`), which explicitly permits use, modification, and distribution,
  including selling copies; voluntary donations are not restricted. Keep `LICENSE` and the
  upstream copyright/attribution in distributions and repository docs. No relicense is needed.
- **Python metadata inventory (scoped):** `uv run --extra dev --extra gui --locked python
  scripts/check_licenses.py` passes (123 packages inventoried), but that command covers the
  `dev`+`gui` resolution, **not** the full `gui-native`+`portable` frozen payload. `REVIEW` output
  is `pillow` (MIT-CMU, permissive) and `text-unidecode` (metadata lists GPL-2.0-or-later/UNKNOWN;
  upstream offers Artistic/GPL terms). `text-unidecode` is **dev/test-only**:
  `pytest-playwright` -> `python-slugify` -> `text-unidecode`; not shipped in the frozen app.
  Runtime/GUI tags include MIT/BSD/Apache/PSF/ISC/MPL/0BSD/Zlib/CC0-1.0/AFL-2.1; no strong
  copyleft runtime dependency. Metadata `UNKNOWN` fragments on packages such as `kaleido`/
  `logistro` need artifact-level review rather than being treated as unknown licenses.
- **Docutils:** metadata lists BSD-3-Clause and GPL-2.0-or-later, but upstream assigns terms per
  file (see Docutils `COPYING`); do not claim a single-license election for the whole package.
  The repository treats Docutils as a docs-extra dependency (`pyproject.toml`), while NiceGUI lists
  it as a dependency; determine whether it actually lands in the frozen artifact and, if so, ship
  its upstream `COPYING`/notices. `LICENSE_COMPLIANCE.md` is the policy source of truth.
- **Native/frozen payload obligations (to audit before Store/portable release):** `gui-native`
  adds pywebview (BSD-3) and platform runtime pieces (pythonnet/clr-loader on Windows, PyObjC
  packages on macOS); expand/run the audit against actual frozen contents, not just `dev+gui`.
  MPL-2.0 components in the executable payload (for example `certifi`, `bidict`) require source
  availability under MPL §3.2 when distributed in executable form; include source links or a
  written offer in the notices/distribution alongside their license text.
- **Build tool:** PyInstaller is build-only (not a runtime dependency); its GPL-2.0 license carries
  the PyInstaller bootloader exception that permits distributing frozen applications under the
  application's own license. Keep an audit note of the pinned tool version; no source release or
  donation change is required.
- **Bundled browser and fonts:** Full bundles ungoogled-chromium/Chromium (BSD-3-Clause plus
  third-party notices/`CREDITS.html`; Full only, including any future Full MSIX). The Material Symbols icon font (Apache-2.0)
  is bundled in the wheel and **every** edition including Light, Full, and MSIX, so its notice and
  license sidecars must ship in Light and Full packages alike. These are redistributable and do not
  restrict donations.
- **Phantom meshes:** shipped clinical STLs are MPFB/MakeHuman parametric outputs; MakeHuman/MPFB
  core assets are CC0 and the AGPL/GPL MakeHuman/MPFB source code is not shipped. The approved
  asset inventory's `phantom_data/` entries are MPFB-derived, and the plan policy forbids shipping
  NC meshes; no NC/CC-BY-SA/fun-demo mesh is currently shipped (historical CC-BY provenance stays
  documented in `references/fun_phantom_provenance.md`; if a demo mesh is ever reintroduced, keep
  its NOTICE sidecars). Keep the approved-asset hash process for any future mesh.
- **Example data:** bundled DICOM/tabular examples are synthetic or public upstream PySkinDose test
  fixtures with approved-inventory hashes; no license blocker.
- **WebView2 caveat (direct-download Full):** Store Light uses the installed Evergreen WebView2
  runtime and does not redistribute it. Bundling the Fixed Version WebView2 runtime for a future
  direct-download Full build still requires recording Microsoft's redistribution terms (Phase 4 of
  `PORTABLE_APP_PLAN.md`); it is not a donation or Store Light blocker.

Full details and commands remain in [LICENSE_COMPLIANCE.md](../LICENSE_COMPLIANCE.md); this is
not legal advice.

### Microsoft Store policy (current policies version 7.20, effective 2026-10-22)

Primary source: [Microsoft Store Policies v7.20](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies)
(§10.8 Financial Transactions; re-verify at submission time).

- **10.8.2 voluntary donations:** pure voluntary donations (no digital goods or services in return)
  must use the **Microsoft payment request API or a secure third-party purchase API**. If the user
  receives digital goods or services in return (for example, additional features or ad removal),
  the **Microsoft Store in-product purchase API** must be used instead. For third-party APIs:
  identify the commerce provider, authenticate the user and obtain confirmation at the transaction;
  if the product offers persistent authentication, users must be able to require authentication on
  every transaction or turn off in-product transactions; PCI DSS applies when the third-party
  processor collects card data; after installation, users may be directed to a browser to complete
  registration/transactions; and **note the use of the secure third-party purchase API in Partner
  Center during submission**. A hosted donation URL (for example GitHub Sponsors) still needs
  confirmation that its payment flow qualifies; do not assume the link alone satisfies the rule.
- **10.8.1/10.8.3:** non-game PC products may use a secure third-party purchase API or Store
  in-product purchase API for digital items/services; individual accounts cannot require financial
  information for primary functionality, so donations must never gate core use or setup.
- **Store "tip" products:** Store consumable add-ons exist, but whether a no-reward "tip jar"
  consumable satisfies 10.8.2's payment-request/third-party-API wording (versus the digital-goods
  Store-IAP rule) is an open question to confirm with Store review/Partner Center before building
  it. Treat it as an exception requiring explicit confirmation, not the default plan. A Store tip
  product also needs Partner Center add-on setup, payout/tax profile, and a packaged-app Store API
  integration.
- **Store listing disclosures:** update [PRIVACY.md](../../PRIVACY.md) and the Store listing if a
  Store build includes a donation link or third-party payment provider (name the external provider
  and that payment details go to it); enter the public privacy policy URL on the Partner Center
  submission Properties page → Privacy policy (the Support info page has separate privacy-policy
  and support-contact fields). Keep the listing free and non-clinical. See
  [WINDOWS_STORE_MSIX_PLAN.md](WINDOWS_STORE_MSIX_PLAN.md) for exact Partner Center placement and
  source links.

### GitHub and funding-link policy

- GitHub supports `.github/FUNDING.yml` to show a Sponsor button; supported fields include
  `github`, `ko_fi`, `buy_me_a_coffee`, `patreon`, `liberapay`, `open_collective`, `thanks_dev`, and
  up to four `custom` URLs. Funding links are for direct financial support of the project/community,
  not advertising, political, community, or charity groups. Configure the file only after the
  maintainer chooses and activates the funding destination(s). GitHub also supports inheriting a
  [default funding file](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file)
  from the account's public `.github` repository; use the existing default unless a project
  needs a different funding destination.
- GitHub Sponsors is an optional primary route; it requires setting up a sponsor profile and
  payout/tax details. A custom/Ko-fi/Buy-Me-a-Coffee URL can be added if the maintainer prefers; use
  one canonical HTTPS URL in the app and docs so there are no dead/placeholder links.
- GitHub funding links can ship independently while Store questions remain open.

## Open questions

| # | Question | Status | How to settle |
|---|----------|--------|---------------|
| 1 | Which funding platform(s) should the maintainer activate and list? | **Settled — GitHub Sponsors** | GitHub Sponsors account approved; canonical URL `https://github.com/sponsors/kgrizz-git`. No external platform or placeholder handle is listed. |
| 2 | May the Store MSIX build show an external-browser donation/support link? | **Open — Store certification/Partner Center confirmation** | Under 10.8.2, a secure third-party purchase API may redirect to a browser after install and must be disclosed in Partner Center. Build the link as an explicit external browser open, disclose the provider in Partner Center, and confirm in a flight submission. Fallback: hide it in the Store build while keeping GitHub links. |
| 3 | Is a Store consumable add-on "tip jar" (no digital reward) allowed, and is it worth implementing? | **Open — Store policy/Partner Center + technical spike** | Ask Store review whether a pure tip must use payment request/third-party API instead of Store IAP. If allowed, prototype Store API calls in the MSIX build using Partner Center test add-ons; otherwise use option 2 or omit Store tips. Never attach features/rewards to a donation. |
| 4 | Where should the in-app support link live without adding clutter? | **Proposed: Help/About or Settings footer** | Keep it out of workflow tabs and exports; verify it fits the existing navigation/help UI; add a help/copy entry and GUI tests. Label clearly as optional support for maintenance. |
| 5 | What GitHub surfaces should carry funding links? | **Done — inherited funding + README/SUPPORT.md links** | Use the existing account-level `FUNDING.yml` (`github: kgrizz-git`) and a short "Support the project"/optional-support section in README and SUPPORT.md; no badge or issue/security-template links. Maintainer confirmed the repository Sponsorships setting and Sponsor button on 2027-01-01. |
| 6 | What Partner Center payout/tax and Store listing updates are needed? | **Open — maintainer account action** | Complete the Store developer payout/tax profile before selling any add-on; add provider disclosure to submission notes; update privacy policy/listing if a link or tip product ships. Check individual-account capabilities/fees in Partner Center. |
| 7 | Should the Store build have a build-time flag to hide external support UI until approved? | **Proposed: yes** | Default the flag off for Store MSIX until question 2/3 is settled; direct/GitHub builds can enable GitHub links. Keep behavior value-free and testable. |

## Phases

### Phase 0 — Maintainer accounts and policy confirmation

- [x] Choose the funding platform(s), create the account, complete payout/tax setup, and record the
  canonical HTTPS URL outside source (or in a documented config constant once chosen). GitHub
  Sponsors approved; canonical URL `https://github.com/sponsors/kgrizz-git` (confirm payout/tax
  details in the GitHub dashboard).
- [ ] Extend the license audit to the `gui-native` + `portable`/frozen payload and record native
  obligations (pywebview, pythonnet/clr-loader, PyObjC where applicable), MPL §3.2 source
  availability (for example `certifi`, `bidict`), and whether Docutils/text-unidecode reach the
  frozen artifact. Confirm Material Symbols notices ship in Light/MSIX too.
- [ ] Confirm Store path with Partner Center/Store review: external-browser link under 10.8.2
  (provider identification/auth/confirmation, persistent-auth opt-out, PCI DSS where card data is
  collected, post-install browser redirect, Partner Center disclosure) and whether a reward-free
  Store consumable tip is accepted as an explicit exception.
- [ ] Update [PRIVACY.md](../../PRIVACY.md) (currently local-only/no telemetry; GitHub Sponsors
  repository link disclosed 2027-01-01) if a future in-app feature adds a provider name or changes
  handling; enter its public URL in Partner Center → submission → **Properties page → Privacy
  policy** (see the separate Support info page for privacy-policy/support-contact fields).
  Donation happens only after an explicit external click, no study data is shared, and the
  provider handles payment.
- [ ] Decide Store build flag default and release note wording ("optional support link; the app
  remains free and fully functional without donations").

### Phase 1 — GitHub funding links

- [x] Confirm the repository's Sponsorships setting is enabled — maintainer confirmed 2027-01-01.
- [x] Use the existing account-level [FUNDING.yml](https://github.com/kgrizz-git/.github/blob/main/FUNDING.yml)
  — `github: kgrizz-git`. No redundant repository-specific funding file is needed.
- [x] Verify the Sponsor button on the default branch — maintainer confirmed 2027-01-01.
- [x] Add a short "Support the project" section/link in `README.md` and `SUPPORT.md` (optional
  badge if desired); keep the intended-use and fork attribution sections intact.
- [ ] Confirm the new README/SUPPORT links render on the default branch after merge;
  the canonical GitHub Sponsors URL returns HTTP 200 and no placeholder links are included.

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
  Partner Center third-party purchase API disclosure, verify the provider flow's identification/
  auth/confirmation, persistent-auth toggle, PCI DSS posture, and post-install browser redirect,
  and verify in flight certification.
- [ ] If the reward-free Store consumable tip is explicitly approved and desired: create Partner
  Center consumable add-on(s), complete payout/tax setup, integrate the Windows Store purchase API
  behind the packaged-app check, and verify purchase/restore/error handling in a Store test flight.
  Keep no rewards/features tied to tips.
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
4. Store build either passes certification with the disclosed donation/tip flow (including all
   applicable 10.8.2 third-party conditions) or has the support UI safely omitted; Store
   listing/privacy wording is accurate.
5. License/notice audit remains green with no new restricted dependency or asset, including
   artifact-level native/MPL verification and Material Symbols notices in Light/Full/MSIX
   packages.

## Sources

- [Microsoft Store Policies v7.20](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies)
  (§10.8 Financial Transactions; §10.2.1; §10.5.1)
- [Enter app properties for MSIX app](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/enter-app-properties)
  and [Support info for MSIX app](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/support-info)
  (Properties page Privacy policy field; Support info page has separate privacy-policy/support-contact fields)
- [Fix submission and certification failures](https://learn.microsoft.com/en-us/windows/apps/publish/fix-submission-failures)
  (Win32/Desktop Bridge packaged apps always need a privacy policy URL on Properties)
- [Displaying a sponsor button in your repository / About FUNDING files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository)
- [About GitHub Sponsors for open source contributors](https://docs.github.com/en/sponsors/receiving-sponsorships-through-github-sponsors/about-github-sponsors-for-open-source-contributors)
- [PyInstaller license](https://pyinstaller.org/en/stable/license.html)
- [MPL 2.0 §3.2 Distribution of Executable Form](https://www.mozilla.org/en-US/MPL/2.0/#distribution-of-executable-form)
- [Docutils copying terms](https://docutils.sourceforge.io/COPYING.html)
- [text-unidecode license](https://github.com/kmike/text-unidecode/blob/master/LICENSE)

## Progress log

- **2027-01-01** — GitHub Sponsors approved. Reuse the existing account-level funding
  configuration (`github: kgrizz-git`); the maintainer confirmed the repository Sponsorships
  setting and Sponsor button. Added optional-support sections in README and SUPPORT (private
  intake guidance remains under "Where to ask") and updated [PRIVACY.md](../../PRIVACY.md)
  donation/provider disclosure (last updated 2027-01-01). No app UI, Store tip product,
  external platform, or placeholder link added. Verify the new README/SUPPORT links render on
  the default branch after merge.
- **2026-12-28** — Added public [PRIVACY.md](../../PRIVACY.md) and recorded the Partner Center
  privacy-policy placement (Properties page → Privacy policy; Support info page separate) in both
  Store and donation plans; still no funding accounts, `.github/FUNDING.yml`, app UI, or Store
  add-ons configured.
- **2026-12-27** — Plan created. License review found no blockers: MIT project; runtime/GUI
  dependencies permissive/weak-copyleft with notices; `text-unidecode` GPL/Artistic metadata is
  dev-only and not shipped; Docutils terms are per-file (artifact presence to verify); MPFB meshes
  CC0; Material Symbols notices must ship in Light and Full, Chromium notices/credits Full only.
  Metadata audit covered `dev+gui`; native/frozen artifact obligations (pywebview/pythonnet/PyObjC,
  MPL source availability, Docutils presence) are an open Phase 0 action. Store policy 10.8.2 and
  GitHub FUNDING.yml options researched. No funding accounts, links, app UI, or Store add-ons
  configured.
