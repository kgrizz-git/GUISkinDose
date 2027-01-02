#!/usr/bin/env python3
"""Run HoundDog's local dataflow scan as a value-safe, local-only advisory.

HoundDog traces named sensitive values through source code into sinks (logs,
files, storage, third-party SDKs, AI). It complements the deterministic
``check_sensitive_content.py`` gate (which cannot follow a value through code)
and the text/DICOM scanners (which cannot see dataflow).

Policy (``dev-docs/references/LOCAL_PII_MODELS.md``): **local-only**. This runner
invokes only the standalone binary in explicit local mode, with private JSON
output and no API key, cloud platform, managed scan, report upload, or AI analysis.
Manual use is optional, but conditional privacy admission passes
``--require-installed`` and fails if the scanner is absent. Findings are never
optional to triage: a completed scan exits 1 when risky dataflows exist. A
missing binary is reported distinctly as ``NOT RUN`` so it can never be
mistaken for a clean scan.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scan-root",
        type=Path,
        default=repo_root(),
        help="Directory to scan; defaults to the repository root.",
    )
    parser.add_argument(
        "--require-installed",
        action="store_true",
        help="Fail when HoundDog is missing or does not complete; used by privacy receipts.",
    )
    return parser.parse_args(argv)


def _not_run(reason: str, *, require_installed: bool) -> int:
    """Report an incomplete scan while preserving required/advisory exit behavior."""
    print(f"ADVISORY: HoundDog NOT RUN ({reason}).")
    return 2 if require_installed else 0


_REVIEWED_HOUNDDOG_VERSION = "5.5.0"


def hounddog_child_env() -> dict[str, str]:
    """Child environment for any HoundDog subprocess: no API key, no self-update."""
    environment = os.environ.copy()
    environment.pop("HOUNDDOG_API_KEY", None)
    # Defence-in-depth: docs say --local and manually downloaded binaries never self-update,
    # but pin reviewed 5.5.0 even if that changes or the CLI was installed via the install script.
    environment["HOUNDDOG_DISABLE_AUTOUPDATE"] = "1"
    return environment


def _is_version_triplet(token: str) -> bool:
    """Return True for a bare ``X.Y.Z`` token with ASCII digits only."""
    parts = token.split(".")
    return len(parts) == 3 and all(part.isascii() and part.isdigit() for part in parts)


def _parse_hounddog_version_output(stdout: str, stderr: str) -> str | None:
    """Return the sole complete semantic version triplet, or None when ambiguous."""
    combined = f"{stdout}\n{stderr}"
    matches = [token.strip("()[]{},;:") for token in combined.split() if _is_version_triplet(token.strip("()[]{},;:"))]
    if not matches:
        return None
    unique = set(matches)
    if len(unique) != 1:
        return None
    return matches[0]


def _version_pin_reason(installed_label: str) -> str:
    return (
        f"required HoundDog {_REVIEWED_HOUNDDOG_VERSION} but found {installed_label}; "
        f"install exactly {_REVIEWED_HOUNDDOG_VERSION}: download the standalone binary from the "
        f"official GitHub release tag {_REVIEWED_HOUNDDOG_VERSION}, verify against the release "
        "SHA256SUMS, keep HOUNDDOG_API_KEY unset "
        "(see dev-docs/references/LOCAL_PII_MODELS.md)"
    )


def _probe_installed_version(binary: str) -> str | None:
    """Run ``hounddog --version`` and parse a single exact version, or None if unparseable."""
    completed = subprocess.run(
        [binary, "--version"],
        check=False,
        capture_output=True,
        text=True,
        env=hounddog_child_env(),
    )
    if completed.returncode != 0 or not (completed.stdout or completed.stderr):
        return None
    return _parse_hounddog_version_output(completed.stdout, completed.stderr)


def _scan_report(binary: str, scan_root: Path) -> tuple[int, object]:
    """Run the local binary and return its exit status with parsed private report."""
    # Explicitly disable cloud settings, uploads, and crash reporting. JSON stays
    # in a private ephemeral directory because it can contain code context.
    environment = hounddog_child_env()
    with tempfile.TemporaryDirectory(prefix="guiskindose-hounddog-") as temp_dir:
        report_path = Path(temp_dir) / "report.json"
        command = [
            binary,
            "--local",
            "--no-error-reports",
            "scan",
            ".",
            "--no-git",  # evaluate all source, not only newly introduced PR findings
            "--fail-severity-threshold",
            "info",  # the scanner itself must fail on any risky severity
            "--no-color",
            "--no-tips",
            "--output-format",
            "json",
            "--output-path",
            str(report_path),
        ]
        completed = subprocess.run(command, cwd=scan_root, check=False, capture_output=True, text=True, env=environment)
        if completed.returncode != 0:
            return completed.returncode, None
        payload = json.loads(report_path.read_text(encoding="utf-8"))
    return completed.returncode, payload


def _explicitly_non_risky(entry: object) -> bool:
    """Require literal, explicit non-risk and certainty; never trust absent flags."""
    return (
        isinstance(entry, dict)
        and entry.get("is_risky") is False
        and entry.get("is_uncertain") is False
        and entry.get("is_ignored") is False
    )


# Reviewed against HoundDog 5.5.0 (format 1). This is deliberately one
# exact auth flow, not an allowance for scanner-classified "safe" sinks.
# The checker constructs requests to https://api.github.com and refuses redirects.
# Pin its complete source as well as the flow identity so a change requires review.
_REVIEWED_AUTH_PATH = "scripts/check_action_pins.py"
_REVIEWED_CHECKER_SHA256 = "e7673bfac654901d87ece042787a7b368385cb1916d5221b2f8a4c7ae2bd4ce5"
_REVIEWED_AUTH_FLOW = "v1:93f7b200ac9634be0bf19d542531e2fa8b9311ae090b21665901ba70629e3cb8"
_REVIEWED_AUTH_ELEMENTS = frozenset(
    {
        "v1:357340ba1ef119e2b0f543fd6dc03b491eb1f9c4bbd9bae5b3b3f48d2befc8ad",
        "v1:5230b394d155f0c20bc047c00f841d5a14a9ed007564a7d96b80e903b8bb9e23",
    }
)


def _reviewed_segment(entry: dict[str, object], line: int) -> bool:
    segment = entry.get("code_segment")
    if not isinstance(segment, dict):
        return False
    path = segment.get("rel_file_path")
    return (
        isinstance(path, str)
        and path.replace("\\", "/") == _REVIEWED_AUTH_PATH
        and segment.get("line_start") == line
        and segment.get("line_end") == line
    )


def _reviewed_github_auth(flow: object, scan_root: Path) -> bool:
    """Permit only the exact, unchanged, reviewed GitHub authentication flow."""
    if not isinstance(flow, dict) or not _explicitly_non_risky(flow):
        return False
    if (
        flow.get("fingerprint") != _REVIEWED_AUTH_FLOW
        or flow.get("scope") != "main"
        or flow.get("data_sink_id") != "http"
        or flow.get("data_sink_ids") != ["http"]
        or flow.get("severity") != "info"
        or flow.get("scanner_severity") != "info"
        or not _reviewed_segment(flow, 229)
    ):
        return False
    elements = flow.get("data_elements")
    if not isinstance(elements, list) or len(elements) != len(_REVIEWED_AUTH_ELEMENTS):
        return False
    remaining = set(_REVIEWED_AUTH_ELEMENTS)
    for element in elements:
        if (
            not isinstance(element, dict)
            or not _explicitly_non_risky(element)
            or element.get("data_element_id") != "auth-token"
            or not _reviewed_segment(element, 97)
        ):
            return False
        fingerprint = element.get("fingerprint")
        if not isinstance(fingerprint, str) or fingerprint not in remaining:
            return False
        remaining.remove(fingerprint)
    if remaining:
        return False
    try:
        # Normalize only checkout line endings so the pin also works on Windows.
        source = (scan_root / _REVIEWED_AUTH_PATH).read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        return False
    return hashlib.sha256(source).hexdigest() == _REVIEWED_CHECKER_SHA256


def _report_outcome(returncode: int, payload: object, *, scan_root: Path, require_installed: bool) -> int:
    """Render a value-safe scanner outcome from its exit status and JSON shape."""
    if returncode == 3:
        # --fail-severity-threshold info reports a risky flow; the scanner's
        # signal is binding even if it could not write a usable JSON report.
        print("ADVISORY: HoundDog reported a risky dataflow; triage is required.")
        return 1
    if returncode != 0:
        return _not_run(f"exit_code={returncode}", require_installed=require_installed)
    if not isinstance(payload, dict):
        return _not_run("invalid_result", require_installed=require_installed)
    if type(payload.get("format_version")) is not int or payload["format_version"] != 1:
        return _not_run("unsupported_report_format", require_installed=require_installed)
    dataflows = payload.get("dataflows")
    if not isinstance(dataflows, list):
        return _not_run("invalid_result", require_installed=require_installed)
    # All other flows require triage, even if the scanner labels them informational.
    reviewed = sum(_reviewed_github_auth(flow, scan_root) for flow in dataflows)
    remaining = len(dataflows) - reviewed
    if reviewed > 1:  # duplicated reviewed entries are also unexpected
        remaining += reviewed
    if remaining:
        print(f"ADVISORY: HoundDog found {remaining} unreviewed or risky dataflow(s); triage is required.")
        return 1
    print(f"ADVISORY: HoundDog clean (0 unreviewed or risky dataflows; {reviewed} reviewed informational).")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run HoundDog and map completed, incomplete, and finding outcomes to exit codes."""
    args = parse_args(argv)
    binary = shutil.which("hounddog")
    if binary is None:
        print(
            "ADVISORY: HoundDog not found on PATH; skipping local dataflow scan. "
            "Install the standalone binary to enable it "
            "(see dev-docs/references/LOCAL_PII_MODELS.md)."
        )
        return 2 if args.require_installed else 0

    scan_root = args.scan_root.resolve()
    if not scan_root.is_dir():
        return _not_run("scan_root_unavailable", require_installed=args.require_installed)

    try:
        installed = _probe_installed_version(binary)
    except OSError as exc:
        return _not_run(type(exc).__name__, require_installed=args.require_installed)
    if installed is None:
        return _not_run(
            _version_pin_reason("unparseable version output"),
            require_installed=args.require_installed,
        )
    if installed != _REVIEWED_HOUNDDOG_VERSION:
        return _not_run(_version_pin_reason(installed), require_installed=args.require_installed)

    print("ADVISORY: HoundDog local dataflow scan started.", flush=True)
    try:
        returncode, payload = _scan_report(binary, scan_root)
    except (OSError, json.JSONDecodeError) as exc:
        return _not_run(type(exc).__name__, require_installed=args.require_installed)
    return _report_outcome(returncode, payload, scan_root=scan_root, require_installed=args.require_installed)


if __name__ == "__main__":
    sys.exit(main())
