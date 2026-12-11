#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Hand-routing flow (plan 22 S5, owner request of 2026-12-11): hand placement of the parts behind the connector, a reserved no-via
# corridor for the B.Cu hop of the USB pair, fine-pitch escapes, the USB pair of the generator, the GND patch under its B.Cu part,
# all nets (key nets first), test points, via pruning, kink remover, final patch step (return vias), zone fill.
# Usage: run_hand.sh <work dir>      Environment: PY (default python3, with pcbnew), BOX (corridor x0,y0,x1,y1 in mm)
# Input: hw/kicad/hand/inputs/ring.* (the board with the LED ring cells drawn, see README.md); output: <work dir>/sF.kicad_pcb
D=$1; H=$(cd "$(dirname "$0")" && pwd); G=$H/../gen; PY=${PY:-python3}
[ -n "$D" ] || { echo "usage: run_hand.sh <work dir>"; exit 2; }
mkdir -p "$D"; cd "$D" || exit 2
for e in kicad_pro kicad_dru placement.json; do \cp -f $H/inputs/ring.$e in.$e; done
$PY $H/hand_place.py $H/inputs/ring.kicad_pcb in.kicad_pcb $H/plan.json > place.log 2>&1
$PY $H/usb_gnd_patch.py in.kicad_pcb res.kicad_pcb --reserve ${BOX:-57.2,38.9,62.4,41.9} > res.log 2>&1
STAGE=0 $PY $H/route_all.py res.kicad_pcb s00.kicad_pcb s00.json > s00.log 2>&1
$PY $G/pcb_usb_pair.py s00.kicad_pcb pair.kicad_pcb > pair.log 2>&1
$PY $H/usb_gnd_patch.py pair.kicad_pcb s0.kicad_pcb patch.json > patch.log 2>&1
for e in kicad_pro kicad_dru placement.json; do \cp -f in.$e s0.$e; done
STAGE=B $PY $H/route_all.py s0.kicad_pcb sB.kicad_pcb sB.json > sB.log 2>&1
STAGE=C $PY $H/route_all.py sB.kicad_pcb sC.kicad_pcb sC.json > sC.log 2>&1
$PY $H/prune.py sC.kicad_pcb sP.kicad_pcb > sP.log 2>&1
$PY $H/simplify.py sP.kicad_pcb sS.kicad_pcb sS.json --pair > sS.log 2>&1
$PY $H/usb_gnd_patch.py sS.kicad_pcb sF.kicad_pcb final.json --final > final.log 2>&1
$PY $H/fill_zones.py sF.kicad_pcb sF.kicad_pcb > /dev/null 2>&1
for e in kicad_pro kicad_dru; do \cp -f in.$e sF.$e; done
echo DONE > done
