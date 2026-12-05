#!/usr/bin/env bash
# Upload built portable zips (and sha256 sidecars) to an existing GitHub Release tag.
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "usage: ci_attach_github_release.sh <tag> <file> [file...]" >&2
  exit 2
fi

TAG="$1"
shift
token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
if [ -z "$token" ]; then
  echo "GH_TOKEN or GITHUB_TOKEN required" >&2
  exit 1
fi
export GH_TOKEN="$token"

if ! printf '%s' "$TAG" | grep -Eq '^v[0-9][0-9A-Za-z.+-]*$'; then
  echo "release tag must match ^v[0-9][0-9A-Za-z.+-]*$" >&2
  exit 1
fi

for f in "$@"; do
  if [ ! -f "$f" ]; then
    echo "missing file: $f" >&2
    exit 1
  fi
done

# Do not use --clobber: re-attach must be an explicit delete on the release first.
gh release upload "$TAG" "$@" --repo "${GITHUB_REPOSITORY:?}"