# Privacy and sensitive-asset admission policy

This public repository must not contain PHI, PII that was not deliberately approved for publication, or local
absolute filesystem paths. The checks below are an admission control for future changes; they are not a legal or
clinical claim that data is de-identified.

## Blocking gate

Run the gate locally with:

```bash
python scripts/check_sensitive_content.py
```

CI-safe diagnostics use non-reversible path tokens so a sensitive filename is not copied into public logs. On an
approved local developer machine, add `--verbose-paths` when the exact repository path is needed for remediation.

It runs in pre-commit and CI. The checker scans every tracked, UTF-8-readable file (including notebooks, SVG/XML,
CSV/TSV/JSON, and XML content inside XLSX workbooks) for conservative direct-identifier, internal DICOM/PACS
endpoint, private-network-address, and absolute-path patterns. It also rejects common diagnostic artifacts
(`.log`, rotated `.log.N`, `.trace`, `.err`, `.out`, `.pkl`, `.pickle`, and `.cache`) even if their current text is
clean. It reports only a path, line/member location, and rule id; it never prints the matched value.

Every tracked image, DICOM file, PDF, PostScript/EPS file, supported archive/container, opaque binary file, or
notebook with an embedded rendered image/PDF output must have an
exact SHA-256 entry in
[`approved_asset_inventory.json`](approved_asset_inventory.json). The linked, reviewer-friendly
[`approved_asset_inventory.md`](approved_asset_inventory.md) is generated from that JSON and is checked in
pre-commit and CI; edit the JSON, then run `python scripts/render_asset_inventory.py --write`. This includes files
without a `.dcm` extension so an extensionless DICOM cannot bypass review. Extensionless files (including dotfiles)
are scanned as text and do not need an inventory entry only when their complete contents are valid, NUL-free UTF-8.
A new asset, a changed hash, or a
removed/stale inventory entry fails the gate.

TeX and other UTF-8-readable source files are scanned as ordinary text. PDFs are also parsed locally with `pypdf`:
page text, document metadata, and readable embedded attachments are checked with the same value-safe rules. A PDF
that cannot be parsed or decrypted fails closed. PostScript/EPS content is decoded conservatively and scanned for
text strings. PDF and PostScript/EPS review remains mandatory even when these scans are clean, because page images,
vector outlines, encoded content, or image-only attachments can still contain burned-in information.

Local OCR is a useful second layer for rendered images, image-only PDFs, Office/iWork previews, and DICOM pixels.
Evaluate it only on synthetic fixtures first: a conventional engine such as Tesseract and a local ML OCR engine are
both reasonable candidates. Keep inputs, model caches, intermediate images, and value-suppressed findings on an
approved local machine. OCR is advisory until its misses/false positives and report safety are documented; it must
not upload source material, emit matched text in CI logs, or replace the hash-pinned human review.

Supported containers are treated as reviewable assets: ZIP, TAR (including gzip/bzip2/xz variants), standalone GZIP,
and ZIP-based Office/iWork formats (`.docx`, `.pptx`, `.xlsx`, `.odt`, `.ods`, `.numbers`, `.pages`). The gate scans
bounded UTF-8 text/XML/TeX/RTF members, PDF/PostScript members, and raises a value-free warning when it recognizes a
DICOM member or nested archive. It fails closed if a supported container cannot be read or exceeds its bounded scan
limit. Each approved container also needs the inventory checklist for all embedded files, embedded images, and
embedded DICOM. This is why a clean spreadsheet scan is not sufficient to clear a workbook with images. Member names
are never printed by the gate, since a filename can itself contain sensitive information.

Notebook source text is still scanned normally. A notebook that embeds an image/PDF output is additionally treated as
a reviewable visual asset, because regex scanning cannot establish whether a base64-rendered output contains burned-in
information. Such a notebook also needs a `notebook_review` checklist with both `embedded_images_reviewed` and
`burned_in_text_reviewed` set to `true`, recorded only after a reviewer inspects the rendered outputs for PII/PHI (an
`approved` status alone is not sufficient). The whole notebook hash is pinned, so changing its output requires a new
review.

An extensionless file with the standard `DICM` marker is classified as DICOM rather than text, so it also requires
the DICOM-specific inventory checklist. An extensionless file that is not valid UTF-8 is classified as an opaque
binary and requires manual review; use the repository's DICOM preparation procedure to identify DICOM files without
the standard preamble before admission.

The baseline review was completed on 2026-07-16 using reviewer initials `KG`; strict mode is now the hook and CI
default. Run the same admission boundary locally with:

```bash
python scripts/check_sensitive_content.py --require-approved-assets
```

Do not mark an entry approved merely because an automated scan is clean. The reviewer must record their initials or
a stable public reviewer handle and the date, confirm the asset's purpose/provenance, and review the rendered content
of images or other opaque files. A full legal name is unnecessary in this public inventory. A changed hash is a new
review.

## DICOM review

For each DICOM entry, a reviewer must set all three `dicom_review` flags to `true` only after checking:

1. direct-identifier attributes and all nested sequences;
2. private tags and vendor-specific content; and
3. pixel/graphic content for burned-in identifiers.

The gate warns when recognizable direct-identifier fields or private-tag values are present, without displaying
their values. A field being present does not itself establish whether a fixture is synthetic, pseudonymous, or
restricted; that is why human review is mandatory. Use a documented DICOM confidentiality/de-identification
procedure when preparing any fixture. Do not use the inventory as a substitute for that procedure.

## Intentional public text

The small, line-specific allowlist in
[`sensitive_content_allowlist.json`](sensitive_content_allowlist.json) is only for deliberate public material, such
as package-author contact information or a test fixture. Entries must have a reason and must not copy the sensitive
value. Prefer removing or replacing data over adding an allowlist entry.

## Commit messages and diagnostics

The `sensitive-commit-message` local `commit-msg` hook applies the same value-free text rules to the message before a
commit is created. Commit messages do not use the file-path allowlist: remove sensitive wording instead of trying to
exempt it. The only exception is Git identity trailers (`Signed-off-by`, `Co-authored-by`, and similar) whose address
is a known GitHub automation or vendor agent noreply identity (Dependabot's GitHub support address, GitHub's
`noreply.github.com` address, any `users.noreply.github.com` noreply, and the allowlist in
[`git_identity_trailers.py`](../scripts/git_identity_trailers.py) for common AI coding agents such as Anthropic,
Cursor, OpenAI Codex, Qwen Coder, and Kilo Cloud Gastown agent addresses). Those trailers are ignored for
`EMAIL_ADDRESS` in both the local
commit-msg hook and the CI `check_ci_metadata.py` commit scans so Dependabot and GitHub noreply co-authors do not
fail privacy gates. Institutional or personal addresses in the same trailers still fail. On a pull request, CI scans
the PR's own commit messages (`--commit-range base..head`), so a cloud agent's personal-address trailer fails the PR
rather than the later push to `main`; cloud agents do not run the local commit-msg hook. One gap remains: CI does not rerun
when only a PR's title or body is edited, and the merge commit carries the title, so an address added to the title
after the last push still fails only on `main`. This hook cannot change
existing public history; use the [privacy incident response and history-audit runbook](PRIVACY_INCIDENT_RESPONSE.md)
for that work.
Run `bash scripts/setup-dev.sh` or `scripts\setup-dev.bat` after updating the checkout; those setup scripts install
the `pre-commit`, `pre-push`, and `commit-msg` hook types.

Diagnostic files are ignored by default and rejected by the blocking gate if tracked. GUI and CLI diagnostic logging use the console by default. A source-checkout run writes no log file unless startup code passes `log_file` to `configure_logging()`. The frozen portable app (`packaging/portable/entry.py`) is the exception. It has no console, so it writes `guiskindose-native.log` in a per-user folder under the OS temp directory (`guiskindose/` on Windows, `guiskindose-<uid>/` on POSIX), from `guiskindose.debug.default_native_log_path()`. That folder is created or tightened to `0o700`. A symlink, a non-directory, or (on POSIX) a folder owned by another user is refused, and the app then writes no file. The file is purged at each launch, rotates at 1 MiB with 3 backups, and is `0o600` on POSIX. Setting `GUISKINDOSE_NO_FILE_LOG` to any non-empty value turns it off. Its lines come from the same value-free call sites as the console, so they carry no filenames, absolute paths, or identifiers. Captured `print()` output is logged at INFO, with any `token=` query value replaced by `<redacted>` so the browser-mode launch URL never reaches the file. Captured stderr, which can hold raw tracebacks, is logged at DEBUG, so it reaches the file only when a debug category is on. GUI load errors deliberately record only an operation label and exception type and show a generic UI message, rather than raw tracebacks, paths, or exception messages. Do not attach console captures or log files to issues or commits without reviewing them separately for PHI.

Runtime logging follows a what-we-log model, not a blanket redaction filter: console and file sinks share the same logger tree, formatters, and call sites, and privacy is enforced by call-site discipline plus handler levels. GUI/CLI boundaries use `safe_error_event()` / `safe_user_error()` (operation code + exception class only, value-free tracebacks at DEBUG with package-relative paths); uncaught CLI exceptions go through `install_value_safe_excepthook()`; GUI load failures follow the same pattern (`gui/exam_loaders.py`). Routine INFO/WARNING lines avoid identifiers and source paths — uploads and RDSR reads log at most the file suffix (plus byte count for uploads) at DEBUG, never filenames; prefer `safe_warning()` for coded metrics. Opt-in `dprint` DEBUG categories write to stderr and are developer toggles, not clinical-safe output. The file sink defaults to INFO (DEBUG only with an explicit category) and rotates (~1 MiB × 4, session purge) with POSIX `0o600`. Today only the frozen portable app attaches it, and `GUISKINDOSE_NO_FILE_LOG` is its only off switch. Wiring it into source-checkout `--native` runs and adding a settings or CLI toggle are still open (see the native file-logging item in `dev-docs/TO_DO.md`).

## Protected paths and conditional scanner receipts

[`privacy_admission_policy.json`](privacy_admission_policy.json) defines privacy-critical ignore entries,
never-track paths, PHI-like filename heuristics, and the file/diff criteria that require secondary scanners. Run:

```bash
python scripts/privacy_admission.py route --mode staged
python scripts/privacy_admission.py run --mode staged
```

The first command explains which scanners the staged change requires without printing filenames. The second scans
an index snapshot, not arbitrary working-tree files, and writes only a content-bound, value-free receipt beneath
`.git/privacy-scan-receipts/`. Receipts contain scanner/config/tool digests, input Git object IDs, counts, status,
and expiry; they contain neither paths nor matched values and become invalid when inputs or scanner configuration
change. Commit and pre-push hooks fail when a required receipt is absent, stale, expired, or not clean. Standard Git
has no portable pre-`git add` hook, so the commit hook is the first enforceable admission boundary.

`python scripts/privacy_admission.py check` (wired into the pre-commit, pre-push, and CI `privacy-gates` stages)
additionally blocks committing any file whose **name or path** looks like it embeds PHI — either a structural
identifier pattern (`MRN_…`, an SSN-format run, `patient_name`/`patient_id`, `dob…`, an accession number, etc.) or a
whole-token match against the curated `phi_filename.name_tokens` common-name list. Matching is case-insensitive over
the full POSIX path — directory components included, so a patient name embedded in a folder (`patients/SMITH_JOHN/…`)
also blocks; name tokens match only as complete tokens (so `watermark.py` is fine but `john_smith.csv` is
blocked). The accession abbreviation `acc` uses a 5-digit floor so year-tags like `acc-2024` are not flagged, while
the unambiguous full word `accession` keeps a 1-digit floor. Errors report a non-reversible `path_token=` rather than
the sensitive name. A genuine false positive (e.g. a surname-bearing org directory) is resolved by renaming the file
or adding an fnmatch glob to `phi_filename.allowlist_patterns`.

The same policy prevents tracking local logs, scanner reports/state, coverage output, build output, and known local
data directories. It also fails if required privacy ignore lines are deleted. Never weaken the protected list merely
to stage a file; prepare the asset through the documented review and inventory process instead.

## Test write containment

`tests/conftest.py` snapshots the checkout at session start and fails the run when a tracked file's
digest changes or a new file appears (a small allowlist covers regenerable artifacts: `.DS_Store`,
`.coverage*`, `corrections.db*`). **The snapshot does not consult `.gitignore` on purpose** —
`.gitignore` stops a file being committed, not written, and a test that writes clinical values into a
gitignored scratch path is still a privacy problem. Note the guard detects *any* change during the
session, so a scratch script or shell redirect writing into the checkout while pytest runs will trip
it too.

The hash token is a **stable cross-reference, not a confidentiality control**: it is an unsalted
SHA-256 over a short repo-relative path, so anyone with a candidate path can confirm it by hashing.
That is trivial for ordinary repository paths (a clone lists them) and only meaningful protection for a
path an observer cannot guess — which is the sensitive case. The CI-safe signal is therefore the
deliberately coarse shape fields, not the token.

Its message must stay safe for public CI logs, so by default it prints a hash token plus value-safe
shape only: tracked-modified vs new, the top-level directory (named only when it is part of the
published layout, otherwise `<unlisted-top-level>`), path depth, and file suffix. Set
`GUISKINDOSE_TEST_CONTAINMENT_HINT` for more, **locally only**:

| Value | Discloses | Use |
|---|---|---|
| unset / anything unrecognized | token + shape | default; the only level for shared logs |
| `masked` | first and last character of each name (segments of 1–2 characters withheld entirely), allowlisted suffix verbatim | local triage when shape is not enough |
| `full` | exact repo-relative path | local debugging only |

Both escalated levels are **refused when `CI` or `GITHUB_ACTIONS` is truthy**, so setting the variable
in a workflow cannot widen disclosure in a world-readable log. The footer states when a request was
refused for that reason, so a developer whose shell or devcontainer exports `CI=1` is told why the
variable appears to do nothing instead of having to discover it.

The suffix is echoed only when it is in an explicit **extension allowlist**, not when it merely looks
like one. `Path.suffix` is just "text after the last dot", so `x.Lastname_Firstname_19700101` has a
*suffix* holding the whole identifier, and a pattern such as `\.[A-Za-z0-9]{1,8}` still admits `.J` —
a first initial dressed as an extension. Anything unrecognized reports `<unlisted-suffix>`, and at the
`masked` level the entire filename is masked as one unit. Control characters are stripped from every
level so a crafted filename cannot forge log lines or emit ANSI escapes; the same pass removes
zero-width and bidi characters (U+200B–U+200F, U+202A–U+202E, U+2066–U+2069, U+FEFF), which would
otherwise let a name reverse how the rest of the line renders — including at the `masked` level, where a
segment's first character survives — plus U+2028/U+2029, which `str.splitlines()` treats as real line
breaks even though they are neither `\n` nor control characters. Spacing characters (U+00A0,
U+2000–U+200A, U+3000) and weak directional marks (U+061C, U+180E) deliberately survive: none can forge
a line or reverse rendering, and masked output is length-bounded regardless.

**Residual disclosure at the default level**, accepted deliberately: path depth, the conventional
top-level directory, the allowlisted suffix, and the number of changed paths (up to the cap). Each is
coarse, but together they narrow a guessing search — which matters because the token is a confirmation
oracle rather than a secret. Treat the default as protection against *accidental* disclosure, not
against a *targeted* attempt to confirm a specific filename.

`masked` leaks the first and last character of every path segment, which for a name derived from
clinical data is a weak quasi-identifier — never set either value in CI or paste their output into an
issue.

## Additional scanners

### Cloud vs local scanner scope

Third-party **cloud** analyzers must not pull asset/fixture/binary surfaces into review or
upload. **Local** privacy admission scanners keep full source (and admission of tracked
content) so containment stays effective.

| Tool | Kind | Sensitive-surface policy |
|---|---|---|
| SonarCloud (`sonar.exclusions` / `.sonarcloud.properties`) | Cloud upload | Enabled only for protected `main`: `SONAR_PROTECTED_MAIN_ENABLED=true` and the `SONAR_TOKEN` repository secret are required. Tokenized analysis runs on `main` pushes only, never a PR head. Exclude `example_data` / `phantom_data` / `table_data`, `tests/fixtures`, `dev-docs`, DICOM (including `.dicom`)/images/documents/tabular/DB dumps, `tmp` / `PlotOutputs` / `htmlcov` / `coverage.xml`. Keep GUI **in** coverage. |
| CodeRabbit (`.coderabbit.yaml` `path_filters`) | Cloud PR review | No CI bot-comment trigger (the former request job is removed). Auto-review is off; maintainers request review through a supported action after the exact head passes privacy admission. Quoted `!` globs exclude sensitive file classes; filters remain defense in depth rather than an admission-control boundary. |
| OWASP Semgrep (Actions + pre-push) | Local CLI | **Include-list** roots only: `src scripts .github/workflows docs/source/conf.py`; CI also excludes example/phantom/table data and fixtures. Semgrep Cloud App remains disabled. |
| Privacy Semgrep (`run_semgrep_privacy.py`) | Local CLI | Scans `src` / `scripts` / `tests` **code** paths; do not strip for “privacy.” |
| `check_sensitive_content` / admission | Local gates | **Never** exclude for convenience — containment layer. |

Future SaaS SAST (e.g. DeepSource) must not be enabled for PR heads merely because its
configuration has exclusions: a same-repository PR controls that configuration and the
workflow. Use protected-branch-only analysis (as for SonarCloud) or a separately designed
trusted service. Before enabling it, configure `exclude_patterns` for every pattern in
`scripts/check_cloud_scanner_exclusions.py`, extend that check to validate the new config,
and obtain an explicit external-data authorization. Do **not** use `pull_request_target`
with a candidate checkout to try to make the PR policy trusted.

Direct external privacy tools and runtimes are inventoried in
[`privacy_tool_inventory.json`](privacy_tool_inventory.json), with a generated review view in
[`privacy_tool_inventory.md`](privacy_tool_inventory.md). The inventory records reviewed versions, execution
location, purpose, and output boundary. Every conditional scanner must reference its tools; hooks and CI reject an
unknown tool or stale generated view. Candidate status does not authorize automated execution.

[`phi-scan`](https://pypi.org/project/phi-scan/) runs weekly, on every `main` push, and on pull requests that
change its reviewed baseline, scanner config, workflow, or hash-locked tool/resolver files
(`tools/phi-scan/**`, `scripts/phi_scan_tool.py`, `scripts/run_phi_scan.py`). It does **not** run for every
CSV/TSV pull request: the pre-commit and pre-push privacy hooks run it locally for staged or outgoing CSV/TSV
changes, and CI's `privacy-gates` job only checks policy and routing. It is
hash-locked in the standalone `tools/phi-scan` uv project (38 hash-pinned packages, excluding the virtual
tool-project root) and launched through `scripts/run_phi_scan.py` (and the
resolver in `scripts/phi_scan_tool.py` for the privacy hook), so a local run with uv uses the same sha256-pinned
dependency tree as CI; `.envrc` provisions that environment and `scripts/setup-dev.sh` documents the sync command.
The bare `uvx --from phi-scan==<pin>` route is a **warned** local fallback for a checkout without uv or the lock;
CI refuses every non-locked route rather than using an unverified environment.
The scan is quiet and has no report upload or AI review enabled. Version 0.7.0 is calibrated to high-severity findings in
CSV/TSV files; broader source-code sinks are enforced by the project Semgrep rules. Its 90-day baseline contains only
finding hashes and metadata. The current 14 entries were reviewed by `KG` on 2026-07-17 as synthetic fixture headers,
synthetic numeric rows, or numeric correction-table combinations—not ignored findings. One more entry, for the fictional calibration dates in the shipped example
`example_data/kerma_meter/calibration_factors_example.csv`, was reviewed by `KG` on 2026-10-06. A further entry, for the synthetic Radimetrics fixture
`tests/fixtures/tabular_inputs/radimetrics_events_a_only.csv` (invented values, placeholder `Date Performed` 1901-01-01),
was reviewed by `KG` on 2026-10-07. Two more entries, for the packaged example copies of the synthetic Radimetrics fixtures under
`src/guiskindose/example_data/tabular/`, were reviewed by `KG` on 2026-10-07. One more entry, for the column-name header of the shipped
`src/guiskindose/example_data/equipment_profiles/equipment_profile_loadable_example.csv` (fictional values only), was reviewed by `KG` on 2026-10-30. New or expired findings fail
the secondary workflow and must be triaged. phi-scan supplements, rather than replaces, the deterministic gate: it
does not authorise a binary asset or prove a DICOM is safe.

[Presidio](https://github.com/data-privacy-stack/presidio) is available as a local, advisory text scan. It does not
require a Presidio cloud service or an API key. Set it up on a developer-controlled machine with the standalone `tools/privacy-scan` project. The commit hook redirects the environment itself. The `env` prefix keeps direnv's `UV_PYTHON` and `UV_PROJECT_ENVIRONMENT` from leaking in:

```bash
env -u UV_PYTHON -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$PWD/tools/privacy-scan/.venv" uv sync --project tools/privacy-scan --locked
env -u UV_PYTHON -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$PWD/tools/privacy-scan/.venv" uv run --project tools/privacy-scan --no-sync python scripts/run_presidio_advisory.py
```

The runner scans tracked, readable text files only (including when individual paths are supplied), skips
binary/DICOM/image content and text files larger than 64 KiB, never uploads source material or writes a report,
suppresses matched values in its output, and hashes paths by default. The weekly/PR workflow fails on structured
identifier findings or scan errors. Noisy spaCy `PERSON` detection is disabled in automation; use
`--include-person --verbose-paths` only for targeted, local free-text review and triage every result. It considers common
direct identifier types, rather than URLs, organizations, dates, or locations, and displays at most 100 summaries
by default. Do not point it at clinical data unless the machine and its local storage are approved for that data.
The scheduled job keeps model downloads and results local to its ephemeral runner, makes no external AI calls, and
uploads no findings. Presidio cannot establish complete PHI removal by itself.

[`references/LOCAL_PII_MODELS.md`](references/LOCAL_PII_MODELS.md) records the evaluated local-model options,
including NVIDIA GLiNER-PII, Fastino GLiNER2, and the boundaries for an optional LM Studio heuristic. Follow its
synthetic-fixture evaluation protocol before adding another detector or making any advisory scan scheduled.

The same reference records HoundDog as a candidate **code-dataflow** scanner. It is useful for detecting whether
code could send patient-like fields to logs, files, APIs, or third-party integrations; it is not a committed-content
or DICOM-pixel scanner. The local wrapper writes raw machine output only to a private ephemeral directory, prints a
value-safe count, and distinguishes `NOT RUN` from clean. A completed scan with risky flows exits 1; findings must be
triaged. **Until a maintainer explicitly changes this policy, HoundDog is local-only:** use only its
standalone binary, with no cloud features, GitHub App, managed scan, PR integration, report upload, or optional AI
analysis.

[`dicom-phi-scan`](https://github.com/elijahrockers/dicom-phi-scan) is required locally when a staged or outgoing
change adds or changes DICOM files. `privacy_admission.py` runs it against a private snapshot and reduces the raw
report to a clean/finding/error status and counts before deleting it. A clean result is advisory evidence only: the
exact-hash inventory and manual review of standard attributes, nested sequences, private tags, and pixels remain
mandatory. A scanner finding can satisfy receipt enforcement only when that exact file hash already has an approved
DICOM checklist in the staged inventory; this is explicit human triage, not a scanner allowlist.

Image OCR plus Presidio analysis is required locally for changed supported images, image-bearing office documents,
PDFs, and notebooks. The wrapper extracts only a bounded number of renderable images into a private temporary
directory, uses Poppler to rasterize bounded PDF pages, runs local Tesseract OCR, analyzes the captured text locally,
and emits only entity counts and path
tokens. Automated `PERSON` detection is enabled here at a deliberately higher threshold because OCR-bearing assets
are a narrow, high-risk set; ordinary repository-wide Presidio automation continues to exclude noisy name-only
detections. OCR cannot prove that an asset is safe and does not replace rendered human review.
OCR findings can satisfy receipt enforcement only through the staged inventory's exact-hash human approval.

ExifTool is inventoried as a candidate metadata second opinion, not an active hook. It can read metadata from many
image, PDF, Office, and DICOM formats, but normal output includes values and filenames and it does not inspect pixels.
Do not run it directly in shared logs. Promotion requires a synthetic-fixture evaluation and a wrapper that emits only
tag classes/counts and path tokens from private temporary output.

## Historical exposure audit

The blocking gate protects newly proposed revisions; it cannot remove information from a commit already public.
The completed 2026-07-20 audit used an isolated private checkout and value-suppressed rules, validated the detector
against synthetic known-positive history, and covered reachable Git history, tags, releases, Actions artifacts/logs,
PR discussions, package indexes, and project-controlled mirrors. Maintainer-triaged findings were approved upstream
fixtures, intentional attribution, or scanner false positives; no unresolved PHI/PII exposure remained. Raw evidence
and the value-free completion receipt are owner-only and outside the repository.

Revalidate the relevant delta before a release or after enabling a new public surface, following the
[privacy incident response and history-audit runbook](PRIVACY_INCIDENT_RESPONSE.md). Git history rewriting reduces
future discoverability but cannot guarantee deletion from existing clones, forks, caches, or third-party archives.

## Response to a finding

1. Stop sharing the affected revision or artifact and remove it from the working tree.
2. Treat a possible real identifier as sensitive even if the scanner's confidence is low.
3. Notify repository maintainers and follow the [privacy incident response and history-audit runbook](PRIVACY_INCIDENT_RESPONSE.md).
4. Rotate any secrets separately; Gitleaks and GitHub secret scanning cover credentials, not PHI.
