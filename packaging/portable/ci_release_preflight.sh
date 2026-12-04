#!/usr/bin/env bash
# Shared release-build gates for portable workflows (Windows/Linux/macOS pattern).
# Requires: GITHUB_SHA, GITHUB_REPOSITORY, GITHUB_TOKEN or GH_TOKEN, bash, git, gh.
set -euo pipefail

token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
if [ -z "$token" ]; then
  echo "GH_TOKEN or GITHUB_TOKEN required" >&2
  exit 1
fi
export GH_TOKEN="$token"

TARGET="$(git rev-parse "${GITHUB_SHA}^{commit}")"
git fetch origin main
git merge-base --is-ancestor "$TARGET" origin/main

SUCCESSFUL_RUNS="$(
  gh run list --repo "$GITHUB_REPOSITORY" --workflow ci.yml --commit "$TARGET" \
    --status completed --json conclusion \
    --jq 'map(select(.conclusion == "success")) | length'
)"
if [ "$SUCCESSFUL_RUNS" -lt 1 ]; then
  echo "no successful ci.yml run on $TARGET" >&2
  exit 1
fi

if [ "${GITHUB_EVENT_NAME:-}" = "workflow_dispatch" ]; then
  ref="${GITHUB_REF:-}"
  if [[ "$ref" != refs/heads/main && ! "$ref" =~ ^refs/tags/v[0-9][0-9A-Za-z.+-]*$ ]]; then
    echo "dispatch only from main or a v* tag" >&2
    exit 1
  fi
  attach="${ATTACH_TO_TAG:-}"
  if [ -n "$attach" ]; then
    if ! printf '%s' "$attach" | grep -Eq '^v[0-9][0-9A-Za-z.+-]*$'; then
      echo "attach_to_tag must match ^v[0-9][0-9A-Za-z.+-]*$" >&2
      exit 1
    fi
    TAG_COMMIT="$(git rev-parse "${attach}^{commit}")"
    CHECKOUT="$(git rev-parse "${GITHUB_SHA}^{commit}")"
    if [ "$TAG_COMMIT" != "$CHECKOUT" ]; then
      echo "attach tag commit does not match checkout" >&2
      exit 1
    fi
  fi
fi