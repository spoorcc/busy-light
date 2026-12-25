#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Hand-routing flow (plan 22 S5, owner request of 2026-12-11): hand placement of the parts behind the connector, a reserved no-via
# corridor for the B.Cu hop of the USB pair, fine-pitch escapes, the USB pair of the generator, the GND patch under its B.Cu part,
# all nets (key nets first), test points, island repair, via pruning, kink remover, merged pad exits, widening, final patch step (return vias), zone fill.
# Usage: NET=<kicad.net> run_hand.sh <work dir>      Environment: PY (default python3, with pcbnew), BOX (corridor x0,y0,x1,y1 in mm),
#   FROM=B (start at stage B with the s0.kicad_pcb of an earlier run in the work dir; the placement and the escapes are kept),
#   FROM=C (start at stage C with the sB.kicad_pcb of an earlier run: test points and everything after)
#   FROM=S (start at the kink remover with the sP.kicad_pcb and the sR.* files of an earlier run)
# Input: hw/kicad/hand/inputs/ring.kicad_pcb.src and ring.placement.json (the board with the LED ring cells drawn, see README.md); output: <work dir>/sF.kicad_pcb
D=$1; H=$(cd "$(dirname "$0")" && pwd); G=$H/../gen; PY=${PY:-python3}
[ -n "$D" ] || { echo "usage: run_hand.sh <work dir>"; exit 2; }
mkdir -p "$D"; cd "$D" || exit 2
if [ "${FROM:-0}" = 0 ]; then
$PY $H/rule_files.py in > rules.log 2>&1 || { echo "run_hand: rule_files.py failed (rules.log)"; exit 1; }
\cp -f $H/inputs/ring.placement.json in.placement.json
\cp -f $H/inputs/ring.kicad_pcb.src ring_src.kicad_pcb          # the .src names keep the repository checks (DRC loop, project tests) off the input files
[ -f "$NET" ] || { echo "run_hand: set NET to the netlist of the schematic (gen/run_full.sh writes kicad.net, with full.kicad_sch beside it)"; exit 2; }
$PY $G/pcb_sourcing.py ring_src.kicad_pcb "$(dirname "$NET")/full.kicad_sch" > fields.log 2>&1          # the input is a snapshot; part numbers follow the schematic
$PY $H/sync_netlist.py ring_src.kicad_pcb synced.kicad_pcb "$NET" > sync.log 2>&1
$PY $H/hand_place.py synced.kicad_pcb in.kicad_pcb $H/plan.json > place.log 2>&1
$PY $H/usb_gnd_patch.py in.kicad_pcb res.kicad_pcb --reserve ${BOX:-57.2,36.8,62.4,41.9} > res.log 2>&1
$PY $H/pair_coupled.py res.kicad_pcb pair.kicad_pcb > pair.log 2>&1        # the pair first: the pad escapes go around it
$PY $H/fixed_tracks.py pair.kicad_pcb fixed.kicad_pcb > fixed.log 2>&1
STAGE=0 $PY $H/route_all.py fixed.kicad_pcb s00.kicad_pcb s00.json > s00.log 2>&1
$PY $H/usb_gnd_patch.py s00.kicad_pcb s0.kicad_pcb patch.json > patch.log 2>&1
for e in kicad_pro kicad_dru placement.json; do \cp -f in.$e s0.$e; done
fi
[ "${FROM:-0}" = C ] || [ "${FROM:-0}" = S ] || STAGE=B $PY $H/route_all.py s0.kicad_pcb sB.kicad_pcb sB.json > sB.log 2>&1
if [ "${FROM:-0}" != S ]; then
STAGE=C $PY $H/route_all.py sB.kicad_pcb sC.kicad_pcb sC.json > sC.log 2>&1
$PY $H/repair.py sC.kicad_pcb sD.kicad_pcb --dangling > sD.log 2>&1
$PY $H/repair.py sD.kicad_pcb sR.kicad_pcb repair.json > sR.log 2>&1
$PY $H/keep_direct.py sD.kicad_pcb sR.kicad_pcb k.kicad_pcb > keep_sR.log 2>&1 && \mv -f k.kicad_pcb sR.kicad_pcb
for e in kicad_pro kicad_dru placement.json; do \cp -f in.$e sR.$e; \cp -f in.$e sD.$e; done
$PY $H/prune.py sR.kicad_pcb sP.kicad_pcb > sP.log 2>&1
fi
$PY $H/simplify.py sP.kicad_pcb sS.kicad_pcb sS.json > sS.log 2>&1
$PY $H/keep_direct.py sP.kicad_pcb sS.kicad_pcb k.kicad_pcb > keep_sS.log 2>&1 && \mv -f k.kicad_pcb sS.kicad_pcb
# second repair pass on the simplified board: what did not fit between the kinks of the first pass often fits now
$PY $H/repair.py sS.kicad_pcb sS1.kicad_pcb --dangling > sD2.log 2>&1
$PY $H/repair.py sS1.kicad_pcb sS2.kicad_pcb repair2.json > sR2.log 2>&1
$PY $H/merge_exits.py sS2.kicad_pcb sM.kicad_pcb merge.json > merge.log 2>&1            # two exits side by side from one pad become one exit with a branch
$PY $H/keep_direct.py sS2.kicad_pcb sM.kicad_pcb k.kicad_pcb > keep_sM.log 2>&1 && \mv -f k.kicad_pcb sM.kicad_pcb
$PY $H/tidy.py sM.kicad_pcb sT.kicad_pcb tidy.json > tidy.log 2>&1            # overlapping and collinear pieces, near-parallel pieces of one net become clean runs
$PY $H/keep_direct.py sM.kicad_pcb sT.kicad_pcb k.kicad_pcb > keep_sT.log 2>&1 && \mv -f k.kicad_pcb sT.kicad_pcb
$PY $H/drop_loops.py sT.kicad_pcb sL.kicad_pcb loops.json > loops.log 2>&1            # two paths between the same two nodes of a net: the longer goes
$PY $H/tidy.py sL.kicad_pcb sL2.kicad_pcb tidy2.json > tidy2.log 2>&1            # the removal of a loop can leave collinear pieces
$PY $H/keep_direct.py sL.kicad_pcb sL2.kicad_pcb k.kicad_pcb > keep_sL2.log 2>&1 && \mv -f k.kicad_pcb sL2.kicad_pcb
$PY $H/tidy.py sL2.kicad_pcb sL3.kicad_pcb tidy3.json > tidy3.log 2>&1 && \mv -f sL3.kicad_pcb sL2.kicad_pcb            # the guard can bring back a piece that lies on another
$PY $H/pair_match.py sL2.kicad_pcb sMa.kicad_pcb match.json > match.log 2>&1            # equal length of the two legs of the USB pair (bumps in the shorter one)
$PY $H/widen.py sMa.kicad_pcb sW.kicad_pcb widen.json > widen.log 2>&1            # full width where the repair joined with a narrow piece and it fits
$PY $H/usb_gnd_patch.py sW.kicad_pcb sG.kicad_pcb final.json --final > final.log 2>&1
$PY $H/edge_ground.py sG.kicad_pcb sF.kicad_pcb edge.json > edge.log 2>&1            # ground frame and via row at the board edge (plan 34 L4, L5)
$PY $H/fill_zones.py sF.kicad_pcb sF.kicad_pcb > /dev/null 2>&1
# the project and rule files again: a SaveBoard in the flow writes default ones (no revision variable, softer checks)
$PY $H/rule_files.py sF >> rules.log 2>&1 || exit 1
echo DONE > done
