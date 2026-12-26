# board result: round 58.5 mm, one side; hand-routed (input circuit with the TPS25200, stored 2026-12-25; earlier boards are in git history)

The routed and finished 4-layer board, round 58.5 mm, 36 LEDs (two arcs of 16 on a ring of 52 mm, four under the
centre button), the ESP32-C3 module at the edge with its antenna end on the circle, every assembled part on the top side, 135 parts. The
input circuit is that of plan 34 (ADR-0043): U7 is a TPS25200, and the CC chip U1 gets its supply behind U7. The ESD array is U16 (TPD4E05U06, ADR-0035).
**Routed by the hand flow of plan 22 S5 (`../hand/`), not by an autorouter**: the Freerouting board of 2026-12-06 did not meet the strict
rules of the quality gate. Script output, never edited by hand. **Not reviewed or approved by the owner as a design**; not "DFx approved",
not "fully functional", **not an order candidate** (see Open). The result report is `docs/verification/reports/p1-board.md` (section "Update 2026-12-25").

## Images
| Top (3D render) | Bottom (3D render) | Order panel (3D render) |
|---|---|---|
| <img src="../../../docs/verification/reports/images/board-pcb-top3d.png" alt="board from the top: ring LEDs in two arcs, four LEDs around the centre switch, ESP32-C3 module at the left edge, USB-C receptacle at the right edge" width="260"> | <img src="../../../docs/verification/reports/images/board-pcb-bottom3d.png" alt="board from the bottom, mirrored: test points TP1 to TP16 with their labels, three fiducials, identification text" width="260"> | <img src="../../../docs/verification/reports/images/board-panel-top3d.png" alt="board in the KiKit panel with two rails and four mouse-bite tabs" width="240"> |

Copper layers: [`board-pcb-layers.png`](../../../docs/verification/reports/images/board-pcb-layers.png); schematic in four images:
[`1`](../../../docs/verification/reports/images/board-schematic-1-input.png),
[`2`](../../../docs/verification/reports/images/board-schematic-2-power.png),
[`3`](../../../docs/verification/reports/images/board-schematic-3-module.png) and
[`4`](../../../docs/verification/reports/images/board-schematic-4-leds.png). **These images were rendered from this board on 2026-12-25** (`render_board_readme_images.sh`; the panel is from a local `scripts/fab.sh` package of this board, marked not for order; parts without a KiCad model are drawn by `hw/kicad/gen/render_models.py`). The bottom text reads `lumnal unreleased`: the board stores `lumnal ${HW_REV}` and the project sets `HW_REV` to `unreleased`; `scripts/fab.sh` writes the revision into the ordered copy (plan 21, HW-024, ADR-0034).

## How it was made
- Schematic and netlist: `../gen/run_full.sh` with the input circuit of plan 34 (HW-020, HW-021; ADR-0043): 135 parts, 71 named nets, strict
  ERC 0 findings (`../tests/data/board.net` holds this netlist).
- Placement: the input board `../hand/inputs/ring.*.src`, brought up to the netlist by `../hand/sync_netlist.py`, then the parts at the poses
  of `../hand/plan.json`. Test points TP8 and TP15 have a fixed position (`TP_PINS` in `../hand/route_all.py`).
- Routing: `sh ../hand/run_hand.sh <work dir>` with `NET=<netlist>`, code of commit `4eb570a` (the work folder is not stored;
  `run_meta.json` holds the hashes of the input board, the plan, the netlist and the routed board). The flow draws the USB pair first, then
  the fixed tracks of `../hand/fixed_tracks.py` (links that the search does not find), then the other nets. `edge_ground.py`
  adds the ground frame with vias at the edge; the frame stays open at the antenna (plan 34 L5). See `../hand/README.md`.
- Finishing: `../gen/run_finish.sh` in three passes (the identification text `lumnal ${HW_REV}` first, then silkscreen designators for the
  key parts, fiducials FID1 to FID6 and the title blocks of plan 21). Designators of the other parts are on the Fab layer. J1, U9, SW1, TVS2, the first and last
  LED of each ring arc (D1, D16, D17, D32), the four middle LEDs (D33 to D36), the parts that are probed (U1, U5, U7, U8, U11, U16, TVS1, R22, R_ILIM1) and all 16 test
  points have a silkscreen text. A name may cross covered tracks and tented vias, not exposed pads (D96). A test point label is at most
  2.0 mm from its own pad and at least 0.5 mm nearer to it than to any other; a part name is at most 2.0 mm from its part when it is not
  beside it (the assistant's judgement values).
- Orientation: `../gen/orientation_marks.py` puts one dot beside pad 1 or the cathode of each polarised part (draft rule RQ-15).
- Tools: KiCad 10.0.9 (pcbnew and kicad-cli on the host), KiKit 1.8.1 for the panel.
- Sourcing: `../gen/pcb_sourcing.py` against the schematic.

## Checks run on these files (2026-12-25, KiCad 10.0.9, host)
- Strict DRC `stitched-4l` (`scripts/ci_hw.sh`): only the tolerated classes `courtyards_overlap` 4 (U9 with four ring LEDs; DEV-004) and
  `items_not_allowed` 1 (U9 in the hook rule area; DEV-004). 0 unconnected items, 0 schematic-parity findings. Strict ERC `full`: 0 findings.
  The three finishing passes are stored as `drc_pass1.json` to `drc_pass3.json`.
- Quality gate (`scripts/hwq/gate.py`, report-only in CI): 35 rules PASS, none fails, with the waiver DEV-012 (RQ-13, CC2 at receptacle pad
  B5). The two-layer evidence of DQ-06 is the trial of 2026-12-09, which **ran on an earlier placement**. The six draft rules of plan 34
  (`scripts/hwq/draft_rules.py`) pass also.
- `../gen/pcb_fabcheck.py --no-via-in-pad`: PASS. 254 vias, 656 tracks (575 on F.Cu, 81 on B.Cu), 0 vias in an SMD pad. The smallest via ring is
  0.20 mm and the narrowest track is 0.20 mm.
- `../gen/pcb_layout_check.py`: 22 of 22 placement rules measured and met, both copper checks pass.
- `../gen/pcb_power_check.py` (analyst currents and screening bounds, not a thermal or EMC statement): +3V3 4.8 mV, +5V 8.3 mV, VBUS 10.9 mV,
  VBUS_IC 6.5 mV; input path J1 to U7 copper 17.4 mV at 1.76 A, with R22 at 10 mohm 35.0 mV of 100 mV (HW-017); ring cases at most 17.5 mV.
  Report only: the far +3V3 load U5 38.4 mV (43.2 mm of trunk).
- HW-025 (GND reference under the USB pair, `../gen/gnd_coverage.py`): 0 points of the pair not over GND.
- `../gen/pcb_testpoints.py`: PASS.
- Sides: every assembled part on the top; on the bottom TP1 to TP16 and FID4 to FID6.
- Order package: `scripts/fab.sh` ran on the host in a trial copy: all gates passed, NOT-FOR-ORDER, 33 BOM lines, 117 placed parts (J1 is one of
  them), panel 58.50 x 72.46 mm. The Gerbers were not opened.

## Open (owner)
- Not an order candidate before the owner items: the stock and price of R_ILIM1 (extended part, number
  C326740) on the order day, TC-210 and TC-219 on a bench, the regulatory items R1 and R2, the housing hook and post
  azimuths, the antenna range test (SYS-038), no JLCPCB DFM check and no price check on the order day. The owner has not approved this board as a design.
- Not run: a DFM check of the Gerbers, signal integrity of the USB pair (full
  speed only, datasheet v2.5), thermal and EMC analysis.
- Not looked at for this board: the Gerbers, and the courtyard of C60 next to R11 as the placement script reports it (the DRC has
  no finding).
- Thin spots: `items_not_allowed` is at its maximum of 1; the proximity limits of the input path and the module rules (8.0, 6.0, 4.0 mm) are the
  assistant's judgement values, not Approved numbers; the LED stand-in footprint is not compared with a vendor drawing; the Kelvin footprint
  R_1206_Kelvin is the assistant's choice.
- The design-review board of 2026-12-16 (133 parts, 223 vias, 664 tracks) is in git history (`git show 30127cd:hw/kicad/board/lumnal.kicad_pcb`).
- The Freerouting board of 2026-12-06 (plan 11, 133 parts, 202 vias, 1528 tracks) and the boards before it are in git history
  (`git show 2a43997:hw/kicad/board/busy_light.kicad_pcb`; the 46 mm board of before 2026-11-29: `git show 0f999ea:hw/kicad/spike-gate/board-p1/...`) and the frozen
  analysis input `../tests/data/board-46mm.kicad_pcb` of the plan 09 button analysis (`../gen/button_zone.py`).
