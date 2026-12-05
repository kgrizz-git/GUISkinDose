#!/usr/bin/env bash
# Read-only check: draft Light portable zips are on the published release and match sidecars.
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "usage: ci_verify_release_assets.sh <vX.Y.Z tag>" >&2
  exit 2
fi

TAG="$1"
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

mkdir -p out
rm -f out/GUISkinDose-light-windows-x64.zip out/GUISkinDose-light-windows-x64.zip.sha256
rm -f out/GUISkinDose-light-linux-x64.zip out/GUISkinDose-light-linux-x64.zip.sha256

patterns=(
  GUISkinDose-light-windows-x64.zip
  GUISkinDose-light-windows-x64.zip.sha256
  GUISkinDose-light-linux-x64.zip
  GUISkinDose-light-linux-x64.zip.sha256
)
for pattern in "${patterns[@]}"; do
  gh release download "$TAG" --pattern "$pattern" --dir out --repo "${GITHUB_REPOSITORY:?}"
done

( cd out && sha256sum -c GUISkinDose-light-windows-x64.zip.sha256 && sha256sum -c GUISkinDose-light-linux-x64.zip.sha256 )