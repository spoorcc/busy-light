#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Render the board-in-housing view and the disc FEM picture for the README.
# Usage: mech/render_board_images.sh <out dir>
# Needs: freecad (with the gmsh and ccx it ships), kicad-cli 10, and a Python with
# mech/requirements-render.txt (set PYTHON, default python3). Run scripts/ci_mech.sh and
# mech/render_readme_images.sh first (they write build/mech and build/mech-render/mesh.json).
# Images are tool output; nothing is edited by hand. The board file is only read.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
OUT=${1:?usage: render_board_images.sh <out dir>}
PY=${PYTHON:-python3}
BOARD=hw/kicad/board/busy_light.kicad_pcb
MESH=${MECH_RENDER_DIR:-build/mech-render}/mesh.json
[ -f "$MESH" ] || { echo "ERROR: $MESH missing (run mech/render_readme_images.sh)" >&2; exit 2; }
mkdir -p build/pcb3d "$OUT"
# board origin at SW1 (the board centre, ADR-0026): read its position from the board file
ORIGIN=$(grep -A4 '(footprint "Button_Switch_SMD:SW_SPST_B3U-1000P"' "$BOARD" | grep -m1 -o '(at [-0-9.]* [-0-9.]*' | awk '{print $2"x"$3"mm"}')
# a copy with the library stand-ins for the models KiCad lacks (hw/kicad/gen/render_models.py; needs pcbnew)
python3 -B hw/kicad/gen/render_models.py "$BOARD" build/pcb3d/models.kicad_pcb
kicad-cli pcb export glb -f --user-origin "$ORIGIN" --include-tracks --include-pads --include-zones \
  --include-silkscreen --include-soldermask --subst-models -o build/pcb3d/board.glb build/pcb3d/models.kicad_pcb > /dev/null
"$PY" -I mech/analysis/render_board_housing.py "$MESH" build/pcb3d/board.glb "$BOARD" \
  "$OUT/housing-board-exploded.png"
export QT_QPA_PLATFORM=offscreen FREECAD_QT_QPA_PLATFORM=offscreen   # the FreeCAD AppImage reads only the second
echo "exec(open('scripts/mech_run_generator.py').read())" | MECH_GEN=mech/analysis/fem_disc.py freecad -c
"$PY" -I mech/analysis/render_fem.py build/mech/fem "$OUT/disc-fem-stress.png"
