#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Renders the screens of the setup web page design prototype (plan 29) to PNG, 390 x 844 CSS px.
# Source: docs/site/_prototype/setup/ (text). Output: docs/site/_prototype/setup/screens/ (committed pictures; regenerate after changing the prototype).
# These pictures show a design prototype, not the device firmware. Needs Firefox (headless).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROTO="$ROOT/docs/site/_prototype/setup/index.html"
OUT="$ROOT/docs/site/_prototype/setup/screens"
FIREFOX="${FIREFOX:-firefox}"
# Without Firefox, a headless Chromium draws the pictures (set CHROMIUM=..., for example /opt/pw-browsers/chromium).
CHROMIUM="${CHROMIUM:-}"

if ! command -v "$FIREFOX" >/dev/null 2>&1 && [[ -z "$CHROMIUM" ]]; then
  echo "build_setup_screens: Firefox not found (set FIREFOX=... or CHROMIUM=...)" >&2
  exit 1
fi

mkdir -p "$OUT"
PROFILE="$(mktemp -d)"
trap 'rm -rf "$PROFILE"' EXIT

# screen id -> picture name
SCREENS=(
  "choose-network 01-choose-network"
  "wifi-password 02-wifi-password"
  "web-password 03-web-password"
  "connecting 04-connecting"
  "could-not-connect 05-could-not-connect"
  "ready 06-ready"
)

for entry in "${SCREENS[@]}"; do
  read -r screen name <<<"$entry"
  if command -v "$FIREFOX" >/dev/null 2>&1; then
    "$FIREFOX" --headless --profile "$PROFILE" --window-size=390,844 \
      --screenshot "$OUT/$name.png" "file://$PROTO#$screen" >/dev/null 2>&1
  else
    "$CHROMIUM" --headless --no-sandbox --disable-gpu --hide-scrollbars --window-size=390,844 \
      --user-data-dir="$PROFILE" --screenshot="$OUT/$name.png" "file://$PROTO#$screen" >/dev/null 2>&1
  fi
  if [[ ! -s "$OUT/$name.png" ]]; then
    echo "build_setup_screens: no picture for $screen" >&2
    exit 1
  fi
  echo "wrote $OUT/$name.png"
done
