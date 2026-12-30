# License compliance

GUISkinDose is distributed under the **MIT License** (see [`LICENSE`](../LICENSE)). This document describes how we track and review licenses for third-party Python dependencies.

## Scope

License checks use the same locked **dev + GUI** dependency set as CI static analysis:

```bash
uv run --extra dev --extra gui --locked python scripts/check_licenses.py
```

That includes core runtime dependencies, GUI extras (`gui`, `gui-native`), dev/CI tooling
(`dev`: `basedpyright`, `pip-audit`, etc.), and the docs + notebook toolchains (`docs`, `notebooks`).
Syncing from the lockfile makes the inventory reproducible regardless of which extras a given
developer installed — the previous `pip install -e ".[dev,gui]"` surface drifted whenever a venv
also carried the docs/notebook packages.

## Policy

| Category | Examples | CI behavior |
|----------|----------|-------------|
| **Allowed** | MIT, BSD-2/3-Clause, Apache-2.0, ISC, PSF-2.0, MPL-2.0, Unlicense, Zlib | Pass |
| **Forbidden** | GPL-2.0, GPL-3.0, AGPL-3.0 (strong copyleft) | **Fail** |
| **Unknown** | Missing or unparseable `License` metadata | Warn locally; fail with `--strict` |
| **Review** | Non-allowlisted but non-GPL licenses (e.g. LGPL) | Printed for maintainer review |

**Rationale:** MIT-licensed application code should not pull in strong copyleft dependencies without explicit legal review. Permissive and weak-copyleft licenses (MPL-2.0) are acceptable for typical Python library use.

## Source-of-truth files

| File | Role |
|------|------|
| [`pyproject.toml`](../pyproject.toml) | Declared direct dependencies |
| [`dev-docs/THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | Generated inventory (package, version, license) |
| [`scripts/check_licenses.py`](../scripts/check_licenses.py) | Audit script |
| This document | Policy and workflow |

## Redistributed mesh assets (not Python deps)

Some **demo / non-clinical** STL phantoms (when retained locally) live under gitignored
`tmp/phantom_data_demo_stash/` and are **not** shipped under `src/guiskindose/phantom_data/`.
Clinical meshes that *are* shipped may include third-party CC-licensed assets documented in
[`references/fun_phantom_provenance.md`](references/fun_phantom_provenance.md). Demo meshes are
**not** Python packages and must **not** be folded into `THIRD_PARTY_NOTICES.md` (that file is
generated from `uv.lock` / installed packages via `check_licenses.py`).

| Requirement | Where |
|-------------|--------|
| Attribution + license for BY / BY-SA meshes | `NOTICE_{id}.txt` beside shipped STLs or stash-sidecar files |
| Retrieval dates, locked transforms, repair notes | [`references/fun_phantom_provenance.md`](references/fun_phantom_provenance.md) |
| Do not ship **NC** (NonCommercial) meshes | Plan policy — public MIT redistribution conflicts with NC |

The application source remains **MIT**. ShareAlike (BY-SA), when used, applies to **that mesh
derivative** only, not to the application code. Do **not** run
`python scripts/check_licenses.py --write-notices` solely because a mesh shipped.

## Redistributed font assets (not Python deps)

The GUI bundles the **Material Symbols Outlined** icon font (static instance,
opsz 24 / wght 300) under `src/guiskindose/gui/static/fonts/` so page loads
make no third-party requests. It is **Apache 2.0** (Google): attribution in
`NOTICE_material-symbols.txt` plus a full license copy in
`LICENSE-APACHE-2.0.txt` beside the font (§4(a)); both ship in the wheel via
`MANIFEST.in`. Like meshes, fonts are not Python packages and must **not** be
folded into `THIRD_PARTY_NOTICES.md`; the `.woff2` binary carries a
hash-pinned entry in `approved_asset_inventory.json` (the `.css`/`.txt`
sidecars are valid UTF-8 and are scanned as text).

## Bundled Chromium in the portable Full build (not a Python dep)

The Full portable zip ships ungoogled-chromium in `GUISkinDose/chromium/` so PNG export works
offline. Chromium and ungoogled-chromium are BSD-3-Clause, and Chromium bundles many third-party
libraries under their own licences. Three notice files must ship beside the browser:
`LICENSE.chromium.txt` and `LICENSE.ungoogled-chromium-windows.txt` (committed under
`packaging/portable/chromium/`), and `CREDITS.html`, generated at build time from that exact
binary's `chrome://credits` by `packaging/portable/dump_chromium_credits.py`. The browser is never
committed, and it is not folded into `THIRD_PARTY_NOTICES.md`. See
[`references/PORTABLE_CHROMIUM_ARTIFACT.md`](references/PORTABLE_CHROMIUM_ARTIFACT.md).

## Monetization, donations, and Store distribution (reviewed 2026-12-27)

- **Application code is MIT**, which permits free or paid distribution and voluntary donations;
  keep `LICENSE`, upstream copyright, and the fork-is-not-official wording. No relicense is needed.
- **No license blocker identified for voluntary support.** The locked dev + GUI audit passes
  (123 packages), but its scope is `dev`+`gui`, not the full `gui-native`+`portable` frozen payload;
  a pre-release artifact audit is still required for the actual Store MSIX/frozen build.
  `REVIEW` output is `pillow` (MIT-CMU, permissive) and `text-unidecode` (metadata lists
  GPL-2.0-or-later/UNKNOWN; upstream offers Artistic/GPL terms), which is dev/test-only via
  `pytest-playwright -> python-slugify -> text-unidecode`; not shipped in the frozen app.
  `docutils` metadata lists BSD-3-Clause and GPL-2.0-or-later, but upstream assigns terms per file
  (COPYING); do not claim a single-license election for the whole package. The repo treats it as a
  docs-extra dependency, while NiceGUI lists it as a dependency — verify whether it reaches the
  frozen artifact and ship upstream COPYING/notices if it does. Runtime/GUI tags include
  MIT/BSD/Apache/PSF/ISC/MPL/0BSD/Zlib/CC0-1.0/AFL-2.1 with no strong copyleft dependency; metadata
  `UNKNOWN` fragments (for example kaleido/logistro) need artifact-level review.
- **Native/frozen payload (open audit action):** `gui-native` adds pywebview (BSD-3) and platform
  runtime pieces (pythonnet/clr-loader on Windows, PyObjC packages on macOS); run an artifact-level
  audit before Store/portable release. MPL-2.0 components in executable payloads (for example
  `certifi`, `bidict`) require source availability under MPL §3.2; include source links or a
  written offer with their license text.
- **Build tool:** PyInstaller is build-only; its GPL-2.0 license carries the bootloader exception
  permitting frozen applications under their own license.
- **Assets:** Bundled Chromium/ungoogled-chromium (BSD-3 plus third-party notices/`CREDITS.html`)
  notices are needed in Full packages only (including any future Full MSIX). Material Symbols (Apache-2.0) ships in
  the wheel and every edition (Light, Full, MSIX), so its notice/license sidecars must ship in
  Light and Full packages alike. Shipped clinical STLs are MPFB/MakeHuman outputs (core assets
  CC0; AGPL/GPL MakeHuman/MPFB source is not shipped); no NC/CC-BY-SA/fun-demo mesh is currently
  shipped (historical CC-BY demo provenance stays documented in
  `references/fun_phantom_provenance.md`; reintroductions need NOTICE sidecars). Example DICOMs are
  synthetic/public upstream fixtures.
- **Caveat:** a future direct-download Full build that bundles the Fixed Version WebView2 runtime
  still needs its redistribution terms recorded (PORTABLE_APP_PLAN Phase 4); Store Light uses the
  installed Evergreen runtime instead. Policy/tax questions for tips are tracked in
  [plans/DONATIONS_AND_TIPS_PLAN.md](plans/DONATIONS_AND_TIPS_PLAN.md).

## Commands

```bash
# Audit licenses in the locked CI-equivalent environment
uv run --extra dev --extra gui --locked python scripts/check_licenses.py

# Regenerate the tracked notices file after dependency changes
uv run --extra dev --extra gui --locked python scripts/check_licenses.py --write-notices

# Fail if THIRD_PARTY_NOTICES.md is stale (optional local/CI check)
uv run --extra dev --extra gui --locked python scripts/check_licenses.py --check-notices

# Treat unknown/review licenses as failures (stricter gate)
uv run --extra dev --extra gui --locked python scripts/check_licenses.py --strict
```

## When to update

Run `--write-notices` and commit `dev-docs/THIRD_PARTY_NOTICES.md` whenever you:

- Add, remove, or bump a dependency in `pyproject.toml`
- Change optional extras (`[gui]`, `[dev]`)
- Refresh lockfiles (`uv.lock`) after a dependency update

## Limitations

- License metadata on PyPI is not always accurate; classifiers and `License` fields are heuristically normalized.
- Transitive dependencies are included only after install (not from `pyproject.toml` alone).
- This is **not legal advice**; escalate ambiguous cases (LGPL, custom licenses, bundled native libs) before release.

## Related harness checks

| Check | What it covers |
|-------|----------------|
| `pip-audit` | Known CVEs in dependencies |
| `gitleaks` | Secrets in source/history |
| `bandit` | Python code patterns (SAST; medium+ severity in CI) |
| `check_licenses.py` | License classification and notices inventory |
