#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Render the pictures of the accessories for docs/site/how-to/mount-lumnal.md.
# Usage: mech/render_accessory_images.sh [<out dir>]   (default docs/site/_art/mount)
# Needs: freecad, and a Python with mech/requirements-render.txt (set PYTHON, default python3).
# Run scripts/ci_mech.sh first (it writes build/mech). Images are tool output, not edited by hand.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
OUT=${1:-docs/site/_art/mount}
export QT_QPA_PLATFORM=offscreen FREECAD_QT_QPA_PLATFORM=offscreen   # the FreeCAD AppImage reads only the second
echo "exec(open('scripts/mech_run_generator.py').read())" | MECH_GEN=mech/analysis/render_dump_accessories.py freecad -c
"${PYTHON:-python3}" -I mech/analysis/render_accessories.py "${MECH_RENDER_DIR:-build/mech-render}/accessories.json" "$OUT"
