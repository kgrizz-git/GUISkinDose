"""Confine maintainer-script path arguments to the checkout or the CI temp directory.

Sonar S8707 treats a ``Path`` built from a command-line argument as untrusted.
Every file argument is resolved, required to stay under an allowed root with
``is_relative_to``, and then rebuilt from that root before it reaches an
open/read/write, so a faulty argument cannot escape the intended tree.

The rebuild matters for taint analysis as well as for behaviour: the returned
path is derived from the root plus the validated relative parts, not from the
original argument text.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# One sentence, no path and no argument text, so a refusal can be pasted into any log.
REFUSED_PATH_MESSAGE = "That path is not allowed; use a path inside the repository or the CI temp directory."


def allowed_path_roots() -> tuple[Path, ...]:
    """Return the repository root and, on a CI runner, the job temp directory.

    The repository root covers ``tmp/`` and the release workflow's ``out/``
    directories, because the workflow runs from the checkout.
    """
    roots = [REPO_ROOT.resolve()]
    runner_temp = os.environ.get("RUNNER_TEMP", "").strip()
    if runner_temp:
        candidate = Path(runner_temp).resolve()
        if candidate.is_dir():
            roots.append(candidate)
    return tuple(roots)


def confined_path(raw: str | os.PathLike[str], *, roots: Iterable[Path] | None = None) -> Path:
    """Return *raw* confined under an allowed root, or exit with a fixed sentence.

    *roots* overrides :func:`allowed_path_roots` (tests use it instead of writing
    into the checkout). A symlink that resolves outside every root is refused,
    because the check runs on the resolved path.
    """
    candidate_roots = [Path(root).resolve() for root in (roots if roots is not None else allowed_path_roots())]
    # Keep the argument exactly as supplied: a filename may legally contain
    # leading or trailing spaces. Only a whitespace-only argument is refused.
    text = str(raw)
    if not text.strip() or not candidate_roots:
        raise SystemExit(REFUSED_PATH_MESSAGE)
    try:
        resolved = Path(text).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        raise SystemExit(REFUSED_PATH_MESSAGE) from None
    for root in candidate_roots:
        if resolved == root or resolved.is_relative_to(root):
            relative = resolved.relative_to(root)
            return root.joinpath(*relative.parts) if relative.parts else root
    raise SystemExit(REFUSED_PATH_MESSAGE)
