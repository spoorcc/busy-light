#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build the patched CircuitJS1 simulator into build/site/sim (plan 28, ADR-0038). CircuitJS1 is GPL-2.0-or-later:
# the licence, the patch, this script and the exact source are published beside the program.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMIT=602b43ac2c3b17ca7afcd6a2649ead84bec6054f
SOURCE=https://github.com/pfalstad/circuitjs1.git
WORK="$ROOT/build/circuitjs"
SIM="$ROOT/build/site/sim"

if [[ ! -f "$WORK/.built-$COMMIT-$(sha256sum "$ROOT/scripts/circuitjs.patch" | cut -c1-16)" ]]; then
  rm -rf "$WORK"
  git init -q "$WORK"
  git -C "$WORK" fetch -q --depth 1 "$SOURCE" "$COMMIT"
  git -C "$WORK" checkout -q FETCH_HEAD
  [[ "$(git -C "$WORK" rev-parse HEAD)" == "$COMMIT" ]]
  git -C "$WORK" archive --format=tar.gz -o "$WORK/circuitjs-source.tar.gz" HEAD
  git -C "$WORK" apply "$ROOT/scripts/circuitjs.patch"
  (cd "$WORK/ts" && npm ci --ignore-scripts --no-audit --no-fund && npm run build)
  touch "$WORK/.built-$COMMIT-$(sha256sum "$ROOT/scripts/circuitjs.patch" | cut -c1-16)"
fi

rm -rf "$SIM"
mkdir -p "$SIM"
cp -r "$WORK/ts/dist/." "$SIM/"
cp "$WORK/ts/style.css" "$SIM/style.css"
rm "$SIM/jsinterface.html"   # a demonstration page of the upstream program, not used
cp "$WORK/COPYING.txt" "$SIM/COPYING.txt"
cp "$WORK/circuitjs-source.tar.gz" "$ROOT/scripts/circuitjs.patch" "$SIM/"
cp "$ROOT/scripts/build_circuitjs.sh" "$SIM/build_circuitjs.sh.txt"
