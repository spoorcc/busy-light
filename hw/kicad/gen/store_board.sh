#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Store a finished board as the stored board hw/kicad/board (plan 08 step R5; RV-019 G3; plan 18 S2). Usage: store_board.sh <work dir of run_finish.sh> [target dir]
# Target: hw/kicad/board (env BOARD_DIR overrides). It keeps README.md and known-open-violations.json (files the finishing
# run does not make); every other file of the old board is replaced by the files of the work dir (the board, project, rules, schematic,
# placement json, libraries, run_meta.json, and repass_meta.json when it exists). The DRC reports of the finishing passes are copied as
# drc_pass1.json to drc_pass3.json into docs/verification/reports/hw-drc (env DRC_REPORT_DIR overrides; HW-009); drc3.json, the DRC of
# the finished board, is also copied as drc_stored.json, the report of the board as stored (plan 21). Exit 2 on a missing file.
set -e
W=$1
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../.." && pwd)
T=${2:-${BOARD_DIR:-$ROOT/hw/kicad/board}}
R=${DRC_REPORT_DIR:-$ROOT/docs/verification/reports/hw-drc}
[ -n "$W" ] || { sed -n 3,7p "$0"; exit 2; }
for f in busy_light.kicad_pcb busy_light.kicad_pro busy_light.kicad_dru busy_light.kicad_sch \
         busy_light.placement.json run_meta.json fp-lib-table sym-lib-table busy_light.kicad_sym drc1.json drc2.json drc3.json; do
  [ -f "$W/$f" ] || { echo "store_board: no $f in $W"; exit 2; }
done
[ -d "$W/CUSTOM.pretty" ] || { echo "store_board: no CUSTOM.pretty in $W"; exit 2; }
mkdir -p "$T"
for f in "$T"/*; do
  [ -e "$f" ] || continue
  case "$(basename "$f")" in README.md|known-open-violations.json) ;; *) rm -rf "$f" ;; esac
done
for f in busy_light.kicad_pcb busy_light.kicad_pro busy_light.kicad_dru busy_light.kicad_sch \
         busy_light.placement.json run_meta.json fp-lib-table sym-lib-table busy_light.kicad_sym; do cp "$W/$f" "$T/"; done
[ -f "$W/busy_light.kicad_prl" ] && cp "$W/busy_light.kicad_prl" "$T/"   # git-ignored KiCad side file; optional
[ -f "$W/repass_meta.json" ] && cp "$W/repass_meta.json" "$T/"
cp -r "$W/CUSTOM.pretty" "$T/"
mkdir -p "$R"
for i in 1 2 3; do cp "$W/drc$i.json" "$R/drc_pass$i.json"; done
cp "$W/drc3.json" "$R/drc_stored.json"
echo "store_board: stored $W in $T (DRC reports in $R)"
