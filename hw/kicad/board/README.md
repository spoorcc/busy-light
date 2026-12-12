# board result: round 58.5 mm, one side; hand-routed (plan 22 S5, stored 2026-12-12; the plan 11 board of 2026-12-06 is in git history)

The routed and finished 4-layer board, round 58.5 mm, 36 LEDs (two arcs of 16 on a ring of 52 mm, four under the
centre button), the ESP32-C3 module at the edge with its antenna end on the circle, every assembled part on the top side, 131 parts. The
no-hardware-gate design of plan 13 (the 20 gate parts are gone) with the ESD array U16 (TPD4E05U06, ADR-0035) in place of U6, TVS3 and TVS4.
**Routed by the hand flow of plan 22 S5 (`../hand/`), not by an autorouter**: the Freerouting board of 2026-12-06 did not meet the strict
rules of the quality gate. Script output, never edited by hand. **Not reviewed or approved by the owner as a design**; not "DFx approved",
not "fully functional", **not an order candidate** (see Open). The result report is `docs/verification/reports/p1-board.md` (section "Update 2026-12-12").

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
- Schematic and netlist: `../gen/run_full.sh` (generator of plan 22 S2b and S3): 131 parts, 68 named nets, strict ERC 0 findings
  (`../tests/data/board.net` is the export of this schematic; the generator netlist `board-generated.net` has the same nets and parts).
- Placement: the generator's placement run followed by the hand-drawn LED ring cells (`../hand/inputs/ring.*.src`), then the parts behind the
  connector at the poses of `../hand/plan.json` (hand placement; 14 poses, among them R_ILIM1 beside U7 pin 5 and C55 within 4.0 mm of U9 pin 3).
- Routing: `sh ../hand/run_hand.sh <work dir>` with the code of commit `6bc4415` (stage 0 and the placement of run t54, stages B to the end of run
  t55; the work folder is not stored, `run_meta.json` holds the hashes of the input board, the plan and the routed board). The
  flow draws 45 degree paths with an exact clearance model, key nets first (USB pair, CC), the U9 strap net early, test points near
  their net, the GND patch of HW-025 under the B.Cu part of the USB pair, then repair, via pruning, kink removal, merged pad exits,
  tidying, loop removal, USB pair length matching, widening and zone fill. See `../hand/README.md`.
- Finishing: `../gen/run_finish.sh` in three passes (silkscreen designators for the key parts, fiducials FID1 to FID6, the identification text
  `busy-light ${HW_REV}` and the title blocks of plan 21). The designator texts keep off tracks and vias (since commit `6bc4415`); the first pass has
  no silk finding. Designators of the other parts are on the Fab layer. J1, U9, SW1, TVS2 and the test points TP1 to TP4, TP6, TP8 and TP9
  have a silkscreen text; **TP5, TP7 and TP10 to TP12 have no label** (no room that is clear of copper).
- Tools: KiCad 10.0.8 (pcbnew and kicad-cli on the host), KiKit 1.8.1 for the panel.
- Sourcing: `../gen/pcb_sourcing.py` against the schematic.

## Checks run on these files (2026-12-12, KiCad 10.0.8, host)
- Strict DRC `stitched-4l` (`scripts/ci_hw.sh`): only the tolerated classes `courtyards_overlap` 4 (U9 with four ring LEDs; DEV-004) and
  `items_not_allowed` 1 (U9 in the hook rule area; DEV-004). 0 unconnected items, 0 schematic-parity findings. The three finishing
  passes are stored as `drc_pass1.json` to `drc_pass3.json` (all three have 5 findings; the plan 11 board had 15 silk overlaps in pass 1).
  Strict ERC `full`: 0 findings (the schematic is the generator output of the S3 run, `ci_hw.sh`).
- Quality gate (`scripts/hwq/gate.py`, report-only in CI): 26 rules PASS, 0 fail (SQ-00 was not run on 2026-12-12 after D83 and D84: it needs the exported netlist, which CI makes), among them RQ-01 to RQ-07 (routing form: track grid, corner
  angles, detours at most 1.5, USB pair length match) and all SQ rows. DQ-05 and DQ-06 passed after the owner decisions D83 (the policy names the stored two-layer trial, which FAILED and is the reason for four layers) and D84 (three waiver ceilings of `stitched-4l` lowered to the observed counts: `courtyards_overlap` 4, `lib_footprint_issues` 0, `footprint_filters_mismatch` 0); the 4 courtyard overlaps stay tolerated under DEV-004.
- `../gen/pcb_fabcheck.py --no-via-in-pad`: PASS. 221 vias, 668 tracks (590 on F.Cu, 78 on B.Cu), 0 vias in an SMD pad; track 0.15 mm
  minimum; via 0.6 / 0.3 mm; annular ring 0.15 mm (the minimum, below the recommended ring; ADR-0020 is Superseded).
- `../gen/pcb_layout_check.py`: 21 of 21 placement rules measured and met; copper checks 2 of 2: `strip` (no +3V3 copper closer than 3.0 mm
  to the antenna strip; measured 3.8 mm) and `vias` (2 vias on the main In2 +5V fill reached from U7 pad 6, HW-018 (3)).
- `../gen/pcb_power_check.py` (analyst currents; the 50 mV target and the full-width rule are the assistant's, the ring bounds are screening
  bounds, not a thermal or EMC statement): +3V3 8.3 mV, +5V 8.6 mV, VBUS 10.9 mV, VBUS_IC 5.4 mV, all with a full-width path; input path J1 to U7
  copper 16.3 mV, with R22 at 10 mohm 33.5 mV of 100 mV (HW-017); ring cases `+5V:D1` and others at 1.72 A each, at most 18.2 mV. Report only (not a
  gate): the far +3V3 loads U2 39.5 mV (40.6 mm of trunk) and U10 32.3 mV (35.7 mm), at 0.5 A.
- HW-025 (GND reference under the USB pair, `../gen/gnd_coverage.py`): 0 points beyond the exempt ring of 0.35 mm around the pair vias and pads.
- `../gen/pcb_testpoints.py`: TP1 to TP12 on their nets, on B.Cu, round pads of 0.75 mm radius, excluded from BOM and CPL, at least 2.7 mm apart.
- Sides: every assembled part on the top; on the bottom TP1 to TP12, the DNP spares C4 and C32, FID4 to FID6. Bottom paste layer empty (not re-measured).
- Order package `scripts/fab.sh`: not run for the numbers above; the pinned container job of `.github/workflows/fab-release.yml` builds it.
- `../tests/test_stored_board.py` and the suites: see the report, section "Update 2026-12-12".

## Open (owner)
- Not an order candidate before the owner items: the stock and price of R_ILIM1 (Extended part, number
  C728583), the Yageo drift record for the 16.2k resistor, TC-210 and TC-219 on a bench, the regulatory items R1 and R2, the housing hook and post
  azimuths, the antenna range test (SYS-038), no JLCPCB DFM check and no price check on the order day. The owner has not approved this board as a design.
- Not run: an electrical check of the shortened ILIM trace (R_ILIM1 value unchanged), a DFM check of the Gerbers, signal integrity of the USB pair (full
  speed only, datasheet v2.5), thermal and EMC analysis.
- Thin spots: `items_not_allowed` is at its maximum of 1; the proximity limits of the input path and the module rules (8.0, 6.0, 4.0 mm) are the
  assistant's judgement values, not Approved numbers; the LED stand-in footprint is not compared with a vendor drawing; the Kelvin footprint
  R_1206_Kelvin is the assistant's choice; the five test point labels named above are missing; 221 vias have the minimum annular ring.
- The Freerouting board of 2026-12-06 (plan 11, 133 parts, 202 vias, 1528 tracks) and the boards before it are in git history
  (`git show 2a43997:hw/kicad/board/busy_light.kicad_pcb`; the 46 mm board of before 2026-11-29: `git show 0f999ea:hw/kicad/spike-gate/board-p1/...`) and the frozen
  analysis input `../tests/data/board-46mm.kicad_pcb` of the plan 09 button analysis (`../gen/button_zone.py`).
