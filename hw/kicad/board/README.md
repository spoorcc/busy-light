# board result: round 58.5 mm, one side; hand-routed (design-review revision, stored 2026-12-16; earlier boards are in git history)

The routed and finished 4-layer board, round 58.5 mm, 36 LEDs (two arcs of 16 on a ring of 52 mm, four under the
centre button), the ESP32-C3 module at the edge with its antenna end on the circle, every assembled part on the top side, 133 parts. The
no-hardware-gate design of plan 13 (the 20 gate parts are gone) with the ESD array U16 (TPD4E05U06, ADR-0035) in place of U6, TVS3 and TVS4.
**Routed by the hand flow of plan 22 S5 (`../hand/`), not by an autorouter**: the Freerouting board of 2026-12-06 did not meet the strict
rules of the quality gate. Script output, never edited by hand. **Not reviewed or approved by the owner as a design**; not "DFx approved",
not "fully functional", **not an order candidate** (see Open). The result report is `docs/verification/reports/p1-board.md` (section "Update 2026-12-16").

## Images
| Top (3D render) | Bottom (3D render) | Order panel (3D render) |
|---|---|---|
| <img src="../../../docs/verification/reports/images/board-pcb-top3d.png" alt="board from the top: ring LEDs in two arcs, four LEDs around the centre switch, ESP32-C3 module at the left edge, USB-C receptacle at the right edge" width="260"> | <img src="../../../docs/verification/reports/images/board-pcb-bottom3d.png" alt="board from the bottom, mirrored: test points TP1 to TP7, spares C4 and C32, three fiducials, identification text" width="260"> | <img src="../../../docs/verification/reports/images/board-panel-top3d.png" alt="board in the KiKit panel with two rails and four mouse-bite tabs" width="240"> |

Copper layers: [`board-pcb-layers.png`](../../../docs/verification/reports/images/board-pcb-layers.png); schematic in four images:
[`1`](../../../docs/verification/reports/images/board-schematic-1-input.png),
[`2`](../../../docs/verification/reports/images/board-schematic-2-power.png),
[`3`](../../../docs/verification/reports/images/board-schematic-3-module.png) and
[`4`](../../../docs/verification/reports/images/board-schematic-4-leds.png). **These images show the board of 2026-12-08, not the board stored now**; they were not rendered again (`render_board_readme_images.sh` needs KiKit; the panel is from an order package of commit `61383ad`, marked not for order, whose stamped board text is `busy-light 61383ad`). The bottom text reads `busy-light unreleased`: the board stores `busy-light ${HW_REV}` and the project sets `HW_REV` to `unreleased`; `scripts/fab.sh` writes the revision into the ordered copy (plan 21, HW-024, ADR-0034).

## How it was made
- Schematic and netlist: `../gen/run_full.sh` with the design-review changes (HW-019; ADR-0036, Proposed): 133 parts, 69 named nets, strict
  ERC 0 findings (`../tests/data/board.net` and `board-generated.net` hold this netlist).
- Placement: the input board `../hand/inputs/ring.*.src`, brought up to the netlist by `../hand/sync_netlist.py`, then the parts at the poses
  of `../hand/plan.json`. Test point TP8 has a fixed position (`TP_PINS` in `../hand/route_all.py`).
- Routing: `sh ../hand/run_hand.sh <work dir>` with `NET=<netlist>`, code of commit `2d68672` (the work folder is not stored;
  `run_meta.json` holds the hashes of the input board, the plan, the netlist and the routed board). The flow draws the USB pair first, then
  the fixed tracks of `../hand/fixed_tracks.py` (links that the search does not find), then the other nets. See `../hand/README.md`.
- Finishing: `../gen/run_finish.sh` in three passes (the identification text `busy-light ${HW_REV}` first, then silkscreen designators for the
  key parts, fiducials FID1 to FID6 and the title blocks of plan 21). Designators of the other parts are on the Fab layer. J1, U9, SW1, TVS2 and
  the test points TP3 and TP5 to TP10 have a silkscreen text; **TP1, TP2, TP4 and TP11 to TP14 have no label** (no room that is clear of copper).
- Tools: KiCad 10.0.8 (pcbnew and kicad-cli on the host), KiKit 1.8.1 for the panel.
- Sourcing: `../gen/pcb_sourcing.py` against the schematic.

## Checks run on these files (2026-12-16, KiCad 10.0.8, host)
- Strict DRC `stitched-4l` (`scripts/ci_hw.sh`): only the tolerated classes `courtyards_overlap` 4 (U9 with four ring LEDs; DEV-004) and
  `items_not_allowed` 1 (U9 in the hook rule area; DEV-004). 0 unconnected items, 0 schematic-parity findings. Strict ERC `full`: 0 findings.
  The three finishing passes are stored as `drc_pass1.json` to `drc_pass3.json`.
- Quality gate (`scripts/hwq/gate.py`, report-only in CI): 33 rules PASS and 2 FAIL. The routing rows RQ-01 to RQ-14 and the SQ rows pass, with the
  waivers DEV-011 (SQ-07) and DEV-012 (RQ-13, CC2 at receptacle pad B5). **DQ-05 FAILS** (the waiver ceilings of
  `known-open-violations.json` are above the observed findings) and **DQ-06 FAILS** (no stored two-layer trial). Both are owner items.
- `../gen/pcb_fabcheck.py --no-via-in-pad`: PASS. 223 vias, 664 tracks (574 on F.Cu, 90 on B.Cu), 0 vias in an SMD pad; all 223 vias have the
  minimum annular ring (below the recommended ring).
- `../gen/pcb_layout_check.py`: 20 of 20 placement rules measured and met, both copper checks pass (the rule for the capacitor of U10 is gone with U10).
- `../gen/pcb_power_check.py` (analyst currents and screening bounds, not a thermal or EMC statement): +3V3 4.8 mV, +5V 8.3 mV, VBUS 10.6 mV,
  VBUS_IC 5.3 mV; input path J1 to U7 copper 15.9 mV, with R22 at 10 mohm 33.1 mV of 100 mV (HW-017); ring cases at most 16.2 mV. Report only:
  the far +3V3 load U2 40.5 mV (46.9 mm of trunk). The report list still names U10, which is not on the board (the script is a controlled file).
- HW-025 (GND reference under the USB pair, `../gen/gnd_coverage.py`): 0 points of the pair not over GND.
- `../gen/pcb_testpoints.py`: **7 findings**, all a missing label (TP1, TP2, TP4, TP11 to TP14); the board before had 5.
- Sides: every assembled part on the top; on the bottom TP1 to TP14 and FID4 to FID6.
- Tests: `../tests` and `scripts/tests` pass, except the panel-tab test, which needs KiKit (not installed on this host). Order package
  `scripts/fab.sh` and the KiKit panel: not run on this board.

## Open (owner)
- Not an order candidate before the owner items: **DQ-05 and DQ-06 of the quality gate** (see above), the stock and price of R_ILIM1 (Extended part, number
  C728583), the Yageo drift record for the 16.2k resistor, TC-210 and TC-219 on a bench, the regulatory items R1 and R2, the housing hook and post
  azimuths, the antenna range test (SYS-038), no JLCPCB DFM check and no price check on the order day. The owner has not approved this board as a design.
- Not run: an electrical check of the shortened ILIM trace (R_ILIM1 value unchanged), a DFM check of the Gerbers, signal integrity of the USB pair (full
  speed only, datasheet v2.5), thermal and EMC analysis.
- Not looked at for this board: the pictures of the 3D views, the courtyard of C60 next to R11 as the placement script reports it (the DRC has
  no finding), and the render of the schematic sheet.
- Thin spots: `items_not_allowed` is at its maximum of 1; the proximity limits of the input path and the module rules (8.0, 6.0, 4.0 mm) are the
  assistant's judgement values, not Approved numbers; the LED stand-in footprint is not compared with a vendor drawing; the Kelvin footprint
  R_1206_Kelvin is the assistant's choice; the seven test point labels named above are missing.
- The Freerouting board of 2026-12-06 (plan 11, 133 parts, 202 vias, 1528 tracks) and the boards before it are in git history
  (`git show 2a43997:hw/kicad/board/busy_light.kicad_pcb`; the 46 mm board of before 2026-11-29: `git show 0f999ea:hw/kicad/spike-gate/board-p1/...`) and the frozen
  analysis input `../tests/data/board-46mm.kicad_pcb` of the plan 09 button analysis (`../gen/button_zone.py`).
