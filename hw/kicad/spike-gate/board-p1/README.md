# P1 board result: round 58.5 mm, one side (plan 08 section S, ADR-0027)

The routed and finished 4-layer P1 board, round 58.5 mm, 36 LEDs (two arcs of 16 on a ring of 52 mm, four under the centre button),
the ESP32-C3 module at the edge with its antenna end on the circle, every assembled part on the top side. Placement seed 39,
routing run 3 of batch c4 (2026-11-29). Freerouting 2.5.0 is not deterministic, so this is one run, not a recipe. Script
output, never edited by hand. Not reviewed or approved as a design; not "DFx approved", not "fully functional", **not an order
candidate** (see Open). The result report is `docs/verification/reports/p1-board.md`.

## Images
| Top (3D render) | Bottom (3D render) | Order panel (3D render) |
|---|---|---|
| <img src="../../../../docs/verification/reports/images/p1-pcb-top3d.png" alt="P1 board from the top: ring LEDs in two arcs, four LEDs around the centre switch, ESP32-C3 module at the left edge, USB-C receptacle at the right edge" width="260"> | <img src="../../../../docs/verification/reports/images/p1-pcb-bottom3d.png" alt="P1 board from the bottom, mirrored: test points TP1 to TP7, spares C4 and C32, three fiducials, identification text" width="260"> | <img src="../../../../docs/verification/reports/images/p1-panel-top3d.png" alt="P1 board in the KiKit panel with two rails and four mouse-bite tabs" width="240"> |

Copper layers: [`p1-pcb-layers.png`](../../../../docs/verification/reports/images/p1-pcb-layers.png); schematic:
[`p1-schematic-gate-power.png`](../../../../docs/verification/reports/images/p1-schematic-gate-power.png) and
[`p1-schematic-mcu-leds.png`](../../../../docs/verification/reports/images/p1-schematic-mcu-leds.png). Made on 2026-11-29 by
`render_p1_images.sh board-p1 <package>/panel.kicad_pcb docs/verification/reports/images`, with the panel of a
`scripts/fab_p1.sh` package of this board (input sha256 `786e726e...7231`). The renders have no component models for
most parts and are not a fit check. The schematic note in part 1 still calls the TPS3840DL40 a candidate while U5 is the TPS3808G01.

## How it was made
- Schematic and netlist: `run_full.sh` with `P1_PROFILE=r58` (generator after ADR-0027): 144 parts, 78 named nets, strict ERC
  0 findings, 78 intended nets equal to the 78 drawn nets, two builds identical (`tests/data/full-r58.net`).
- Placement and routing: `run_best.sh <netlist> <out> 4` with `P1_PROFILE=r58 P1=1 PLACE_RULE_PEN=3000 PLACE_GRID=1.0
  PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5 KEYFIRST=1 PRESTITCH=1 FR_THREADS=1 SPIKE_ALLOW_KNOWN_OPEN=0`, 4 layers,
  planes `inner`. Batch c4 of the four batches of `docs/verification/reports/p1-routing-r58.md`; run 3 chosen by `pcb_pick.py`
  (placement seed 39, HPWL 1167.3 mm, overlap 0.0 mm2, 0 unconnected items, 0 strict FAIL lines, 0 rule misses, 0 power FAIL).
  `run_meta.json` describes the router run and `repass_meta.json` the second router pass.
- Routing tools: KiCad 10.0.8, Freerouting 2.5.0 (Maven Central jar, sha256 `7f8c6247...a976`), OpenJDK 25.0.5.
- Finishing: `src/pcb_finish.py` in three passes with `BOARD_ID="busy-light P1 0f999ea"` (the commit before the board commit). 66
  reference designators on the silkscreen, 78 of the 144 parts without room (the owner accepted this on 2026-11-29); 6 fiducials
  (FID1 to FID3 top, FID4 to FID6 bottom); the bottom text reads **`P1 0f999ea`**: the finisher drops "busy-light " when the full
  text finds no free place. Routing did not change in the finishing.
- Sourcing: `src/pcb_sourcing.py` against the schematic: `"changed": []`.
  Update 2026-11-29 (plan 10, owner answers): the LED, R21 and SW1 sourcing values changed because the first parts could not be bought
  (`docs/verification/reports/sourcing-check-2026-11-29.md`). The schematic was regenerated with `layout_full.py` (78 property lines differ) and
  `pcb_sourcing.py` copied 78 field values to the footprints; no copper, placement or silkscreen changed. The images above were rendered before
  this change and still show the same copper. Review RV-021 lists the findings that need a board revision.

## Checks run on these files (2026-11-29, KiCad 10.0.8 image of `run_in_kicad.sh`)
- Strict DRC `stitched-4l` (`SPIKE_ALLOW_KNOWN_OPEN=0`): only the tolerated classes `courtyards_overlap` 4 (U9 with D15 to D18,
  maximum 14; DEV-004) and `items_not_allowed` 1 (U9 in the hook rule area, maximum 1; DEV-004). 0 unconnected items, 0 silkscreen
  findings, 0 library findings. The three finishing passes are stored as `drc_pass1.json` to `drc_pass3.json`.
- `src/pcb_fabcheck.py --no-via-in-pad`: PASS. 223 vias, 1746 tracks, 0 vias in an SMD pad; track 0.15 mm minimum; via 0.6 / 0.3
  mm; annular ring 0.15 mm minimum (the absolute minimum, below the recommended ring; ADR-0020 is Proposed).
- `src/pcb_layout_check.py`: 22 of 22 placement rules measured and met.
- `src/pcb_power_check.py` (analyst currents; the 50 mV target and the full-width rule are the assistant's, the ring bounds are
  screening bounds, not a thermal or EMC statement): +3V3 23.4 mV, +5V 19.0 mV, VBUS 11.0 mV and VBUS_IC 3.7 mV with the 0.6 mm
  main path, input path J1 to U7 14.7 mV of 100 mV (HW-017); ring cases `+5V:D1` to `+5V:D36` at 1.577 A each, at most 33.8 mV.
- Sides: every assembled part on the top; on the bottom TP1 to TP7, the DNP spares C4 and C32, FID4 to FID6. Bottom paste layer empty.
- Order package `scripts/fab_p1.sh` (profile r58, the default): exit 0, all gates passed; panel Edge.Cuts 58.50 x 72.46 mm
  (the 100 x 100 mm Economic limit is an unread assumption); `fab_check.py`: 134 assembled refs, BOM equals CPL, all on top, ILIM
  resistors 0.1 %, 0 refs without an LCSC number. The package is build output and is not committed.
- `tests/test_board_p1.py` and the suites: see the report, section 3.

## Open (owner)
- Not an order candidate before the owner items: a goldfish review of the final gate text (HW-010, ADR-0024, ADR-0025), TC-210 on a bench, the Yageo drift deviation record (the requirement texts HW-001, HW-005, SYS-001/028/032 and the HW-010 amendments were approved or confirmed on 2026-11-29), LED current basis,
  housing hook and post azimuths (plan 05 revision), antenna range test (SYS-038; the end LEDs are 2.40 to 2.95 mm from the antenna
  strip), ADR-0026, plan 09 gates O0 to O8. No bench test, no housing fit, no JLCPCB DFM check, no price or stock check on the order day.
- Thin spots: `items_not_allowed` is at its maximum of 1; the light-edge gate passes with no margin (0.0007); the proximity limits of
  the input path (6.0 and 8.0 mm) are earlier analyst values, not Approved numbers; the LED stand-in footprint is not compared with a
  vendor drawing (no LED part is chosen).
- The 46 mm board of before 2026-11-29 is in git history (`git show 0f999ea:hw/kicad/spike-gate/board-p1/...`) and as the frozen
  analysis input `tests/data/board-p1-r46.kicad_pcb` of the plan 09 button analysis (`src/button_zone.py`).
