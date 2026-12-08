# board result: plan 11, round 58.5 mm, one side (plan 11 S6, ADR-0028; stored 2026-12-06)

The routed and finished 4-layer board, plan 11, round 58.5 mm, 36 LEDs (two arcs of 16 on a ring of 52 mm, four under the
centre button), the ESP32-C3 module at the edge with its antenna end on the circle, every assembled part on the top side. The
no-hardware-gate design of plan 13: the 20 gate parts are gone. Placement seed 86 (the best of 16 seeds of one run, 160000 iterations
each), routing run 2 of batch e1 (2026-12-06; the same netlist with the button SW1 changed to the Omron B3U-1000P). Freerouting 2.5.0 is not deterministic, so this is one run, not a recipe. Script
output, never edited by hand. Not reviewed or approved as a design; not "DFx approved", not "fully functional", **not an order
candidate** (see Open). The result report is `docs/verification/reports/p1-board.md` (section "Revision 8").

## Images
| Top (3D render) | Bottom (3D render) | Order panel (3D render) |
|---|---|---|
| <img src="../../../docs/verification/reports/images/board-pcb-top3d.png" alt="board from the top: ring LEDs in two arcs, four LEDs around the centre switch, ESP32-C3 module at the left edge, USB-C receptacle at the right edge" width="260"> | <img src="../../../docs/verification/reports/images/board-pcb-bottom3d.png" alt="board from the bottom, mirrored: test points TP1 to TP7, spares C4 and C32, three fiducials, identification text" width="260"> | <img src="../../../docs/verification/reports/images/board-panel-top3d.png" alt="board in the KiKit panel with two rails and four mouse-bite tabs" width="240"> |

Copper layers: [`board-pcb-layers.png`](../../../docs/verification/reports/images/board-pcb-layers.png); schematic in four images:
[`1`](../../../docs/verification/reports/images/board-schematic-1-input.png),
[`2`](../../../docs/verification/reports/images/board-schematic-2-power.png),
[`3`](../../../docs/verification/reports/images/board-schematic-3-module.png) and
[`4`](../../../docs/verification/reports/images/board-schematic-4-leds.png). **These images were re-rendered from this board on 2026-12-08** (`render_board_readme_images.sh`; the panel is from an order package of commit `61383ad`, marked not for order, whose stamped board text is `busy-light 61383ad`). The bottom text reads `busy-light unreleased`: the board stores `busy-light ${HW_REV}` and the project sets `HW_REV` to `unreleased`; `scripts/fab.sh` writes the revision into the ordered copy (plan 21, HW-024, ADR-0034).

## How it was made
- Schematic and netlist: `../gen/run_full.sh` (generator after plan 11 S2; then run with the default board profile, which plan 20 removed: the generator has one board): 133 parts, 70 named nets, strict
  ERC 0 findings, 70 intended nets equal to the 70 drawn nets, two builds identical (`../tests/data/board.net`).
- Placement and routing: `../gen/run_best.sh <netlist dir> <out> 4` in the KiCad container with `P1_PROFILE=r58r8 P1=1 PLACE_RULE_PEN=3000
  PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5 KEYFIRST=1 PRESTITCH=1 FR_THREADS=1 SPIKE_ALLOW_KNOWN_OPEN=0
  SEED_OFFSET=64`, 4 layers, planes `inner` (the run as made; since plan 20 the tools read neither `P1_PROFILE` nor `P1`, and a set
  `P1_PROFILE` stops them). Chosen by `pcb_pick.py`: run 2 (placement seed 86, HPWL 786.0 mm, overlap 0.0 mm2,
  0 unconnected items, 0 strict FAIL lines, 0 hard findings, 0 copper-check failures, 0 rule misses, 0 power FAIL); the other three runs
  of e1 had 1 to 3 unconnected items or failed a check. Batch d1 (seed offset 0, same netlist) gave no usable board: best 1 unconnected
  item (VBUS at U6 pad 5) that `pcb_fix.py auto` could not route (runs 1, 2 and 3 tried; run 4 not). Earlier batches c1 to c3 used the
  netlist with the old button SW1 (TL3342) and are not the stored board.
- Clean-up after the router: `../gen/pcb_fix.py auto` (rules as in the repo: tail removal under 0.5 mm, `centre_ends`) ran once on the picked
  run: 13 segments removed, 4 pairs routed with 26 new segments and vias, 0 failed, result `fix1`.
- Routing tools: KiCad 10.0.8, Freerouting 2.5.0 (the GitHub release jar, sha256 `f6f51bb0...3c7`), **OpenJDK 27.0.1 (a deviation from
  the plan's Java 25: the host folder of Java 25 was empty; `run_meta.json` records the version)**.
- Finishing: `../gen/pcb_finish.py` in three passes; its commit-based identification text was replaced in place by plan 21 S2
  (`scripts/hw_set_identity.py`: `busy-light ${HW_REV}` and the title blocks; no copper change). 78 reference
  designators on the silkscreen, 55 of the 133 parts without room; 6 fiducials (FID1 to FID3 top, FID4 to FID6 bottom). Routing did not change
  in the finishing. 
- Sourcing: `../gen/pcb_sourcing.py` against the schematic found nothing to change on this run (the netlist already carries R_ILIM1's LCSC number C728583 and SW1's C231329). R_ILIM1 is Yageo RT0603BRD0716K2L, an Extended part at JLCPCB; its stock was not shown on
  the shop pages that were read (`../gen/sourcing.py` says so).

## Checks run on these files (2026-12-06, KiCad 10.0.8; the container image of `../gen/run_in_kicad.sh` for the build, the host KiCad 10.0.8 for the checks)
- Strict ERC `full` (`SPIKE_ALLOW_KNOWN_OPEN=0`): 0 findings. Strict DRC `stitched-4l`: only the tolerated classes `courtyards_overlap` 4
  (U9 with four ring LEDs, maximum 14; DEV-004) and `items_not_allowed` 1 (U9 in the hook rule area, maximum 1; DEV-004). 0 unconnected
  items, 0 schematic-parity findings. The three finishing passes are stored as `drc_pass1.json` to `drc_pass3.json`.
- `../gen/pcb_fabcheck.py --no-via-in-pad`: PASS. 202 vias, 1528 tracks, 0 vias in an SMD pad; track 0.15 mm minimum; via 0.6 / 0.3 mm;
  annular ring 0.15 mm minimum (the absolute minimum, below the recommended ring; ADR-0020 is Proposed).
- `../gen/pcb_layout_check.py`: 21 of 21 placement rules measured and met; copper checks 2 of 2: `strip` (no +3V3 copper closer than 3.0 mm
  to the antenna strip; measured 3.8 mm) and `vias` (2 vias on the main In2 +5V fill reached from U7 pad 6).
- `../gen/pcb_power_check.py` (analyst currents; the 50 mV target and the full-width rule are the assistant's, the ring bounds are screening
  bounds, not a thermal or EMC statement): +3V3 5.7 mV (U8 pin 5 to the module), +5V 7.9 mV, VBUS 6.1 mV, VBUS_IC 6.6 mV; input path J1 to U7 copper 12.7 mV,
  with R22 at 10 mohm 29.9 mV of 100 mV (HW-017); ring cases `+5V:D1` and others at 1.72 A each, at most 25.7 mV. Report only (not a
  gate): the far +3V3 loads U2 **53.3 mV** (62.2 mm of trunk; above the 50 mV screening target, not a gate) and U10 19.4 mV (24.1 mm of
  trunk), at 0.5 A.
- `../gen/pcb_testpoints.py`: TP1 to TP12 on their nets, on B.Cu, pads at least 1.0 mm, excluded from BOM and CPL, labelled on B.SilkS,
  at least 2.5 mm apart.
- Sides: every assembled part on the top; on the bottom TP1 to TP12, the DNP spares C4 and C32, FID4 to FID6. Bottom paste layer empty
  (not re-measured: the order package is built by the CI job).
- Order package `scripts/fab.sh`: **not run on this host** (no KiKit); the pinned container job of
  `.github/workflows/fab-release.yml` builds it. `fab_check.py` expects one ILIM resistor of 16.2k and no gate refs.
- `../tests/test_stored_board.py` and the suites: see the report, section "Revision 8".

## Open (owner)
- Not an order candidate before the owner items: the stock and price of R_ILIM1 (Extended part, number C728583, stock not shown on the
  pages read; RV-024 OB-8), a goldfish review of the changed gate text (plan 13 readiness passes 8 and 9 are NO-GO, no fifth pass), TC-210 and
  TC-219 on a bench, the Yageo drift record for the 16.2k resistor, the regulatory items R1 and R2 (EN 62368-1 and USB Type-C text not read),
  the housing hook and post azimuths, the antenna range test (SYS-038), ADR-0026, plan 09 gates O0 to O8. G-K1 (the Kelvin coupon) was
  skipped by the owner on 2026-12-05 (risk accepted in writing). No bench test, no housing fit, no JLCPCB DFM check, no price check on the order day.
- Thin spots: `items_not_allowed` is at its maximum of 1; the proximity limits of the input path and the module rules (8.0, 6.0, 4.0 mm)
  are the assistant's judgement values, not Approved numbers; `+3V3:U2` has a 62 mm trunk (53.3 mV at 0.5 A, report only, above the 50 mV target); the LED stand-in
  footprint is not compared with a vendor drawing; the Kelvin footprint R_1206_Kelvin and the symbol `R_SHUNT_KELVIN` are the assistant's
  choice (the library parity run is not done). The HWQ quality gate (report only, plan 12) lists findings on this board as it did on the
  previous one (DQ-06: no stored two-layer trial for the board).
- The previous board (revision 5.8, 144 parts) is in git history (`git show 275bef2~1:hw/kicad/spike-gate/board-p1/...`), as are the
  46 mm board of before 2026-11-29 (`git show 0f999ea:hw/kicad/spike-gate/board-p1/...`) and the frozen analysis input
  `../tests/data/board-46mm.kicad_pcb` of the plan 09 button analysis (`../gen/button_zone.py`).
