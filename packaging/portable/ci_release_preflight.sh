#!/usr/bin/env bash
# Shared release-build gates for portable workflows (Windows/Linux/macOS pattern).
# Requires: checked-out repo at the intended release commit, GITHUB_REPOSITORY,
# GITHUB_EVENT_NAME, GITHUB_TOKEN or GH_TOKEN, bash, git, gh.
set -euo pipefail

token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
if [ -z "$token" ]; then
  echo "GH_TOKEN or GITHUB_TOKEN required" >&2
  exit 1
fi
export GH_TOKEN="$token"

TARGET="$(git rev-parse 'HEAD^{commit}')"
git fetch origin main
git merge-base --is-ancestor "$TARGET" origin/main

# Require the newest ci.yml run for this commit to be a completed success (includes
# privacy-gates, codeql, and owasp-semgrep jobs in that workflow). Accepting any
# earlier success would let a later failed or queued run ship portable assets.
LATEST="$(gh run list --repo "$GITHUB_REPOSITORY" --workflow ci.yml --commit "$TARGET" \
  --limit 1 --json status,conclusion --jq '.[0] | "\(.status):\(.conclusion)"')"
if [ "$LATEST" != "completed:success" ]; then
  echo "latest ci.yml run for $TARGET is not a completed success (${LATEST:-none})" >&2
  exit 1
fi

if [ "${GITHUB_EVENT_NAME:-}" = "workflow_dispatch" ]; then
  attach="${ATTACH_TO_TAG:-}"
  if [ -z "$attach" ]; then
    echo "workflow_dispatch requires ATTACH_TO_TAG (release tag)" >&2
    exit 1
  fi
  if ! printf '%s' "$attach" | grep -Eq '^v[0-9][0-9A-Za-z.+-]*$'; then
    echo "tag must match ^v[0-9][0-9A-Za-z.+-]*$" >&2
    exit 1
  fi
  TAG_COMMIT="$(git rev-parse "${attach}^{commit}")"
  CHECKOUT="$(git rev-parse 'HEAD^{commit}')"
  if [ "$TAG_COMMIT" != "$CHECKOUT" ]; then
    echo "tag checkout does not match the dispatch tag commit" >&2
    exit 1
  fi
fi