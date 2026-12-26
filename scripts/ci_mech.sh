#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Mechanical checks. Same script locally and in CI.
# Runs every mech/freecad/*.py generator headless and then every mech/analysis/check_*.py.
# Needs: FreeCAD 1.x (`freecad` command). Missing input is reported as NOT RUN, never as a pass.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
shopt -s nullglob
# housing.py first: the accessories, the assembly check and the coupons read its STEP files
gen=(mech/freecad/housing.py)
for f in mech/freecad/*.py; do [[ $f == mech/freecad/housing.py ]] || gen+=("$f"); done
chk=(mech/analysis/check_*.py)
[[ -f ${gen[0]} ]] || { echo "mech: NOT RUN - no mech/freecad/housing.py"; exit 0; }
command -v freecad >/dev/null || { echo "ERROR: freecad not found" >&2; exit 2; }
export QT_QPA_PLATFORM=offscreen FREECAD_QT_QPA_PLATFORM=offscreen   # the FreeCAD AppImage reads only the second
for f in "${gen[@]}"; do
  echo "== generate $f"
  # freecad -c exits 0 even when the script raises: the wrapper exits 1 on any exception.
  echo "exec(open('scripts/mech_run_generator.py').read())" | MECH_GEN="$f" timeout 600 freecad -c
done
if ((${#chk[@]})); then
  for f in "${chk[@]}"; do echo "== check $f"; python3 -I "$f"; done
else
  echo "mech: interference/tolerance checks NOT RUN - no mech/analysis/check_*.py"
fi
