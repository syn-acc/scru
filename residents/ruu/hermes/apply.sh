#!/usr/bin/env bash
# Rebuild Ruu's Hermes runtime: upstream at the pinned commit, plus the patch and new files.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:-runtime}"
git clone https://github.com/NousResearch/hermes-agent.git "$dest"
git -C "$dest" checkout "$(cat "$here/UPSTREAM_COMMIT")"
for patch in "$here"/patches/*.patch; do
    git -C "$dest" apply "$patch"
done
cp -r "$here/overlay/." "$dest/"
install -m 0644 "$here/../routines/resident_home.py" "$dest/gateway/resident_home.py"
