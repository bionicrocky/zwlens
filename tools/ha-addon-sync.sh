#!/bin/sh
# Assemble the Home Assistant local add-on from this repo into $1 (default ./build/ha-addon/seewave).
# Copy that folder to /addons/seewave on Home Assistant, then reload the add-on store.
set -e
repo=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-$repo/build/ha-addon/seewave}
rm -rf "$out"; mkdir -p "$out/app"
cp "$repo"/addon/seewave/* "$out/"
cp -r "$repo/seewave" "$out/app/"
find "$out/app" -name __pycache__ -type d -prune -exec rm -rf {} +
echo "add-on assembled in $out"
