# Privacy Policy

_Last updated: 2027-01-01_

This Privacy Policy explains how GUISkinDose handles information. GUISkinDose is an
independently maintained fork of [PySkinDose](https://github.com/rvbCMTS/PySkinDose), distributed as
the `guiskindose` Python package and as optional portable desktop builds (including a future
Microsoft Store MSIX package if published).

## Summary

- **Your study data stays on your computer.** GUISkinDose runs locally and does not upload RDSR
  DICOM files, tabular exports, calculation inputs, dose maps, or exported reports to the
  maintainer or any analytics service.
- **No telemetry, accounts, or ads.** The app has no user accounts, analytics, crash reporting,
  tracking, or advertising.
- **Local network only, but loopback is not a local-user boundary.** The GUI uses a loopback-only
  (`127.0.0.1`) local server and does not expose the interface to your network. It has no user
  accounts or roles: browser mode additionally requires a per-launch access token/console URL,
  while native window mode has no launch token, so any local user who reaches the loopback port
  gets the same full access. Use per-operator machines (or browser mode) on shared workstations.
- **No patient data in public channels.** Never post real patient data, PHI/PII, raw clinical
  RDSRs, identified screenshots, or credentials in Issues, Discussions, or other public channels.

## Information the app processes on your device

GUISkinDose reads files you choose, such as DICOM RDSR files, tabular event tables, correction or
equipment-profile files, and phantom packs. It also creates local settings, preferences, run state,
logs, temporary files, and exports you request. This processing and storage normally stays on your
computer, unless your operating system's temporary directory or an export destination you choose
is on a network- or cloud-mounted location; you are responsible for choosing approved temporary
and export locations. The maintainer does not receive or have access to these files or their
contents.

At the default (INFO) level, logging omits file names, absolute paths, and identifiers;
diagnostic DEBUG logging can include limited file metadata such as a filename suffix. Frozen
portable builds keep a size-capped local log file in a per-user temporary folder; startup deletes
prior log files (failures are suppressed) and rotation caps the active log. Setting
`GUISKINDOSE_NO_FILE_LOG=1` prevents new file logging but does not delete existing log files.
Exported reports or files may contain the study information you loaded; you control whether and
where to share them.

## Network connections

The core dose calculation and normal UI use do not send study data over the network. Network
requests happen only when you explicitly use a feature that requires them, for example:

- downloading an optional phantom pack from the project's pinned GitHub Releases URL (local zip
  files you install are handled entirely on your device);
- opening a documentation, feedback, support, or optional donation/support link in your browser;
- installing or updating the software through your package manager or an app store.

When you open a third-party link, your browser connects directly to that third party under its own
privacy policy. GUISkinDose does not embed payment processing or send your study data to donation
providers.

## Microsoft Store and app-store distribution

If you install GUISkinDose from the Microsoft Store, Microsoft handles the Store listing,
installation, updates, payments (if any), ratings, and diagnostics under the
[Microsoft Privacy Statement](https://privacy.microsoft.com/privacystatement). The app itself
still processes your files locally and does not send them to the maintainer or to Microsoft
through GUISkinDose. Store package data is kept in the per-user package location Windows provides.

## Donations and optional support

The repository's Sponsor button (using the maintainer's account-level funding configuration)
and its README and SUPPORT pages link to
[GitHub Sponsors](https://github.com/sponsors/kgrizz-git). The app itself does not currently include
an in-app support or donation control. Any donations or tips are optional and never unlock
features or change calculation results. Opening the GitHub Sponsors page, from the repository or a
future in-app link, happens only after you click it. GitHub may collect your IP address and account
or profile information under its [privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
If you choose to sponsor, GitHub and its payment providers handle billing. The maintainer may
receive sponsorship records from GitHub, such as your sponsor account, sponsorship amount or tier,
and transaction history. Neither the app nor the maintainer receives your card number or other
payment-method credentials through GitHub Sponsors. GUISkinDose does not send study data or
payment information to the sponsorship service.

## Third-party components and links

Portable Full builds bundle a Chromium browser for offline PNG rendering; all builds bundle
open-source fonts and software under their own licenses. These components do not send your study
data to the maintainer. Documentation and support links may lead to GitHub or other third-party
sites whose privacy practices are governed by their own policies.

## Intended use and patient information

GUISkinDose is intended for research, education, development, and institutional quality-assurance
workflows and is not FDA-cleared as a medical device. It is not a HIPAA covered entity or business
associate, and it does not provide legal or compliance advice. You are responsible for protecting
any patient information on your systems and following your institution's policies. Do not post
patient data, PHI/PII, or credentials in public bug reports, discussions, or pull requests.

## Children's privacy

GUISkinDose is not directed to children, and the maintainer does not knowingly collect personal
information from children.

## Changes to this policy

This policy may be updated as the software changes. The latest version will live in the repository
at [PRIVACY.md](https://github.com/kgrizz-git/GUISkinDose/blob/main/PRIVACY.md) with an updated
"Last updated" date.

## Contact and private reports

- Ordinary questions and bug reports: [GitHub Issues](https://github.com/kgrizz-git/GUISkinDose/issues)
  or [GitHub Discussions](https://github.com/kgrizz-git/GUISkinDose/discussions) (no patient data).
- Security vulnerabilities, suspected privacy incidents, or private Code of Conduct reports:
  [GitHub private vulnerability reporting](https://github.com/kgrizz-git/GUISkinDose/security/advisories/new)
  — see [SECURITY.md](SECURITY.md).
- Support channels and intended use: [SUPPORT.md](SUPPORT.md).
