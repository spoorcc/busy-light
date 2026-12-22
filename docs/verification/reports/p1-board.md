# P1 board stored: round 58.5 mm, one side (plan 08 section S, step S6a)

- **Date:** 2026-11-29. **Author:** assistant. **Status:** Draft result for the owner (the stored board is not an order candidate).
- **Asked by:** plan 08 section S step S6a and section R step R5 (store and record), ADR-0027, HW-008, HW-009, HW-010, HW-016, HW-017. Owner go of 2026-11-29 (`docs/journal/2026-11-29-owner-decisions-plan-08-approved-s6a-go.md`).
- **What changed:** `hw/kicad/spike-gate/board-p1/` holds the r58 board (it held the 46 mm board); the default profile is r58; the readers of the stored board follow. The routing and finishing evidence is `p1-routing-r58.md`; this report holds the evidence of the stored files.
- **Not claimed:** the board is not an order candidate (owner items in section 5); no bench, housing fit, JLCPCB DFM, price or stock check; nothing here states that the product complies with a regulation.

## 1. What is stored
| Item | Value |
|---|---|
| Board | 58.5 mm circle, 3 Edge.Cuts arcs, no tab, no slot, notch at 90 degrees; 144 parts, 36 LEDs, 6 fiducials (FID1 to FID3 top, FID4 to FID6 bottom) |
| Origin | routing batch c4, run 3, placement seed 39 (`p1-routing-r58.md` section 2), finished again on 2026-11-29 with `BOARD_ID="busy-light P1 0f999ea"`; copper identical to the batch result (223 vias, 1746 tracks) |
| Files | `busy_light_spike.kicad_pcb`, `.kicad_sch`, `.kicad_pro`, `.kicad_dru`, `.placement.json` (stamp: `profile` r58, `r_pcb` 29.25, `n_led` 36, `tab_r` null), `run_meta.json`, `repass_meta.json`, `CUSTOM.pretty`, `fp-lib-table`, `sym-lib-table`, `busylight_gate.kicad_sym`, `drc_pass1.json` to `drc_pass3.json` (HW-009) |
| Identification | bottom silkscreen **`P1 0f999ea`**; the finisher drops "busy-light " when the full text finds no free place, so the text is shorter than the "busy-light P1 <commit>" of plan 08 R0. The commit is the one before the board commit. |
| Silkscreen designators | 66 placed, 78 of 144 parts without room; accepted by the owner on 2026-11-29 for the prototype |
| Frozen old board | the 46 mm board is in git history and, for the plan 09 button analysis, as `tests/data/board-p1-r46.kicad_pcb` (byte copy of `git show 0f999ea:.../board-p1/busy_light_spike.kicad_pcb`, sha256 `cc2457c7...7da6`) |

## 2. R4 acceptance on the stored files (re-run on the finished board of this step)
| Check | Result |
|---|---|
| (a) strict `stitched-4l` DRC | no FAIL line; `courtyards_overlap` 4 (U9 with D15 to D18, maximum 14) and `items_not_allowed` 1 (maximum 1); 0 unconnected items; identical in the three finishing passes |
| (b) strict ERC | 0 findings, 78 intent nets equal to 78 drawn nets (result of `p1-routing-r58.md`; the netlist generator did not change since, and the container test `LayoutDefaultIsR58` regenerates it and compares it with `tests/data/full-r58.net`) |
| (c) `pcb_fabcheck.py --no-via-in-pad` | PASS, 0 vias in an SMD pad, annular ring 0.15 mm minimum |
| (d) `pcb_layout_check.py` | exit 0, 22 of 22 rules measured and met |
| (e) `pcb_power_check.py` | no net failing; VBUS 11.0 mV, VBUS_IC 3.7 mV (0.6 mm path), input path 14.7 mV of 100 mV, +5V 19.0 mV, +3V3 23.4 mV; ring cases `+5V:D1` 24.5, `D16` 21.1, `D17` 33.8, `D32` 23.9, `D33` 30.8, `D34` 22.5, `D35` 21.5, `D36` 14.8 mV (screening bounds at 1.577 A each) |
| (f) `scripts/fab_p1.sh` (default profile) | exit 0, "all gates passed"; panel Edge.Cuts 58.50 x 72.46 mm; 134 assembled refs equal in BOM and CPL; bottom paste layer empty |
| `pcb_sourcing.py` | `{"changed": []}` |
| (g) to (i) `tests/test_board_p1.py` | read the stored files: see section 3 |

## 3. Suites after the store (test first: the red run is the first row)
| Run | Result |
|---|---|
| Container, stored r58 board, old readers, default profile still r46 (`-m "not r58"`) | **red: 13 failed**, 712 passed, 1 xfailed. The log names 11: `BoardP1` 4 (U9 courtyard pairs, power check under the wrong profile, and the two tests whose `expectedFailure` markers passed unexpectedly), `test_button_zone` 6 (`Outlines` 2, `Baseline`, `S3` 2, `Report`), `test_pcb_rules::test_the_stored_board_reads_as_r46`; the other 2 are not named in the pytest log (`-rsx` lists only skips and expected failures) |
| After the readers changed, the default flipped, default profile (`-m "not r46"`) | **679 passed**, 62 deselected, 0 skipped, 0 xfailed, 0 failed (3 min 54 s) |
| Same, `P1_PROFILE=r46 -m "not r58"` | **717 passed**, 24 deselected, 0 failed (3 min 16 s) |
| Host root `pytest` (`scripts`, `hw/kicad/src`, `mech/analysis`, `hw/sim/scripts`) | 346 passed (the baseline failure `test_fab_check::test_must_place_parts_are_on_board_p1` is closed by the stored board) |
| `ruff check .`, `ruff format --check`, `mypy scripts`, strict mypy on `led_cells.py` and `dc_bias_caps.py`, `reuse lint`, `check_license_map.py`, `check_traceability.py`, `check_docs_style.py` | pass |

A second red run, from the first green attempt, found three more defects of the readers, all fixed with the test changed first:
the stored board has 150 footprints, not 144 (the 6 fiducials; the test counted parts without `FID`); the ring cases of the power
check have `full_width_path` null by design (plan 08 S2 item 4) and the test demanded true; the finisher's identification text
is `P1 0f999ea`, not "busy-light P1 ..." (the test accepts both forms with a commit of 7 to 40 hex digits).

### What the readers of the old board did
| Reader | Change |
|---|---|
| `tests/test_board_p1.py` | class marker `r46` to `r58`; the three `expectedFailure` markers removed (rules met, 0.6 mm main path, identification and fiducials); the U9 courtyard test compares the DRC pairs with `led_cells.u9_courtyard_pairs` (D15 to D18); new `test_the_stored_board_is_the_r58_board`; ring cases without a full-width path |
| `tests/test_pcb_rules.py` | the stored board reads as r58 |
| `src/button_zone.py`, `tests/test_button_zone.py` | the plan 09 analysis keeps the 46 mm geometry: its input is the frozen copy `tests/data/board-p1-r46.kicad_pcb` until plan 09 revision 10 repoints it (a decision of this step, not of the owner: reversible, one path) |
| `scripts/tests/test_fab_check.py`, `test_readme_images.py`, `tests/test_pcb_sourcing.py`, `tests/test_pcb_power_check.py` | unchanged; they pass on the stored r58 board |
| default profile | `mech_outline` reads `P1_PROFILE` with the default r58; `scripts/fab_p1.sh` default r58; `hw/sim/scripts/test_dc_bias_caps.py` default values 19.99 uF and 80.0 uF (36 caps), the r46 values stay as explicit-profile tests; tests of the default (`ProfileSwitch`, `Guards`, `LayoutDefaultIsR58`) follow |
| CI | `ci.yml` and `fab-release.yml`: step 1 is the default profile `-m "not r46"`, step 2 `P1_PROFILE=r46 -m "not r58"` until S6b deleted the r46 code (since then one run; `p1-r46-removal.md`); `scripts/tests/test_ci_workflow.py` pins it |

## 4. Findings
1. **Identification text.** The stored board carries `P1 0f999ea`, not "busy-light P1 0f999ea": the finisher's third fallback (`pcb_finish.main`) drops the project name when the first two sizes find no free box among 67 bottom designator texts. The board identification (version and commit) is present; the plan text names the long form. Not changed: a finisher that places the identification before the bottom map would change the board and the checks would run again; the owner may ask for it.
2. **Plan 09 analysis input.** `button_zone.py` read the stored board; with the 58.5 mm board its pins (5.06 mm antenna baseline and others) would fail. It now reads a frozen copy of the old board (1.07 MB text). Plan 09 revision 10 redoes the S2 and S3 search for the new centre and removes the copy.
3. **Thin spots (unchanged from `p1-routing-r58.md`):** `items_not_allowed` at its maximum 1 (DEV-004); light-edge gate 0.0007 above its limit; end LEDs 2.40 to 2.95 mm from the antenna strip (range test SYS-038); input-path proximity limits are analyst values.

## 5. Not run, not claimed
- No GitHub CI result is read yet (recorded after the push of this commit).
- No bench test (TC-208, TC-210, TC-216, TC-217), no housing fit, no antenna range test, no ESD or EMC test, no JLCPCB DFM upload, no price or live stock check, no thermal run.
- Open owner items: HW-001 and HW-005 amendment texts (the stored board contradicts their old wording), SYS-001/028/032 texts, HW-010 amendment items (R26 and R27 fault rows are in the ADR-0025 amendment text and in the Draft TC-210 addition), LED current basis, hook and post azimuths (plan 05), antenna range test, ADR-0026, plan 09 gates O0 to O8. DEV-008 stays open. **Update, same day after this report:** the owner approved HW-001, HW-005, SYS-001, SYS-028 and SYS-032 and confirmed the HW-010 amendments (`docs/journal/2026-11-29-owner-decisions-requirement-texts.md`); open before an order: a goldfish review of the final gate text, TC-210 on a bench, the Yageo RT drift deviation record, the antenna range test, the LED current basis, hook and post azimuths, ADR-0026, plan 09 gates O0 to O8.
- The README images were re-rendered from the stored board in S6c (package manifest hash equal to the stored board, `786e726e...7231`); the r46 code and tests were deleted in S6b (`p1-r46-removal.md`).

## Revision 8 (plan 11 S6, 2026-12-06)

The stored board is replaced by revision 8: 133 parts (the 20 gate parts removed, R28, C55, C56, C59 and TP8 to TP12 added, four-pad Kelvin R22,
R_ILIM1 16.2 kohm, SW1 the Omron B3U-1000P at the centre, ADR-0028/ADR-0030). Placement seed 86, routing run 2 of batch e1; details, tool
versions and the deviation (OpenJDK 27 instead of 25) are in `hw/kicad/spike-gate/board-p1/README.md`. Batches c1 to c3 (old button SW1) and
d1 (B3U, no usable board) are not the stored board.

Observed on the stored files (host KiCad 10.0.8): strict ERC 0 findings; strict DRC 5 tolerated findings (4 `courtyards_overlap`,
1 `items_not_allowed`, DEV-004), 0 unconnected items; `pcb_fabcheck --no-via-in-pad` PASS (202 vias, 1528 tracks, 0 via in pad);
`pcb_layout_check` 21 of 21 rules and 2 of 2 copper checks; `pcb_power_check` passes its gates (+3V3 5.7 mV, +5V 7.9 mV, VBUS 6.1 mV,
VBUS_IC 6.6 mV; report only: +3V3:U2 53.3 mV over a 62 mm trunk, above the 50 mV target); `pcb_testpoints` PASS.
Tests: `test_board_p1.py` 8 passed, 1 failed on this host (`test_panel_tabs_keep_3_mm_from_every_capacitor` needs KiKit, not installed here,
and failed the same way before this change); `test_pcb_rules`, `test_pcb_layout_check`, `test_pcb_fabcheck`, `scripts/tests/test_hwq_pcb.py` pass.
Not run: the order package (CI container job), KiKit panel, JLCPCB DFM check, bench tests, a stock and price check of R_ILIM1 and SW1.

## Update 2026-12-16: the stored board has the design-review changes (HW-019)

The stored board is replaced (owner decision D88 in `docs/journal/2026-12-16-design-review-decisions.md`). The numbers and the open items
are in `hw/kicad/board/README.md`. In short: strict DRC with tolerated findings only, ERC 0, schematic parity 0, quality gate 33 pass and 2
fail (DQ-05 and DQ-06, owner items), waiver DEV-012 new, fab check and power check pass, 7 test points without a label. Not run: the order
package, the panel, images, any bench measurement. The owner has not approved the board as a design.

## Update 2026-12-12: the stored board is replaced by the hand-routed board (plan 22 S5)

The stored board of 2026-12-06 (Freerouting, 133 parts) is replaced by the output of the hand flow `hw/kicad/hand/run_hand.sh` and the finishing passes (`run_finish.sh`), at the owner's request of 2026-12-12. It has 131 parts (the ESD array U16, ADR-0035, replaces U6, TVS3 and TVS4), 221 vias and 668 tracks. Placement, routing and the checks are described in `hw/kicad/board/README.md`; the work folder of the run is not stored, `run_meta.json` holds the hashes of the input board, the plan and the routed board and the commit of the flow (6bc4415).

Observed on the stored files (host KiCad 10.0.8): strict ERC 0 findings; strict DRC 5 tolerated findings (4 `courtyards_overlap`, 1 `items_not_allowed`, DEV-004), 0 unconnected items, the same 5 in all three finishing passes; `pcb_fabcheck --no-via-in-pad` PASS; `pcb_layout_check` 21 of 21 rules and 2 of 2 copper checks (`vias` 2); `pcb_power_check` (analyst currents) +3V3 8.3 mV, +5V 8.6 mV, VBUS 10.9 mV, VBUS_IC 5.4 mV, each with a full-width path, input path 16.3 mV copper (33.5 mV with R22 at 10 mohm of 100 mV), report only +3V3:U2 39.5 mV and +3V3:U10 32.3 mV; `gnd_coverage` (HW-025) 0 points not over GND on 46 pair tracks; quality gate (`scripts/hwq/gate.py`): 25 of 27 rules pass, among them RQ-01 to RQ-07 and SQ-00 to SQ-10; **DQ-05 and DQ-06 fail** (waiver ceilings above the observed counts; no stored two-layer trial), both owner items, no waiver added, no threshold changed; `drc_strict.py` exit 0. `scripts/fab.sh` in the pinned KiCad container with KiKit 1.8.1: exit 0, all gates passed, 33 BOM lines, 116 placed parts, panel 58.50 x 72.46 mm, package marked NOT-FOR-ORDER (dirty tree, no release tag). Tests: the `hw/kicad/tests` suite in the KiCad container (pytest 9.2 with KiKit, kiutils and the other pins of the work folder): 1013 passed, 3 skipped (they need the Freerouting jar, not set); `scripts/tests` and `hw/sim/scripts` on the host: 843 passed, 16 skipped; `ruff`, `mypy scripts`, `check_traceability` (322 items, 0 errors) and `check_version_names` clean. The tests that pinned the old board (133 parts, 70 nets, U6) were changed to the new board's numbers (131 parts, 68 nets, U16).

Defects of the first hand board that the stored-board checks found, and their fixes: one +5V via at U7 pad 6 (HW-018 (3) needs 2); C55 4.2 mm from U9 pin 3 (limit 4.0); designators placed over tracks and vias (J1 and U9 had none; 7 of 12 test point labels missing, now 5 of 12).

Not run: the order package in CI (the GitHub job), JLCPCB DFM check, bench tests, an electrical check of the shorter ILIM trace, housing fit, antenna range, thermal. The owner has not approved this board as a design. The comparison with the board of 2026-12-06 above is by the numbers in this report only.


## Update 2026-12-18: ERC, DRC, fab check and power check on the stored board

Run on the stored files, unchanged, with `HW_CI_OUT` in the session scratchpad (`scripts/ci_hw.sh`, exit 0). Asked by the question whether the 2026-12-18 evidence claims affect the schematic or the board (no claim changed the board; see `docs/journal/`). Not claimed: that the design is correct, or that it is approved.

Observed (KiCad 10.0.8):
- ERC, strict (`kicad_strict.py erc ... full`): 0 findings. Plain `kicad-cli sch erc --severity-all`: 0 violations.
- DRC, strict, stitched-4l: 5 findings, all tolerated: 4 `courtyards_overlap` (limit 4, DQ-05), 1 `items_not_allowed` (U9, amendment A-1). 0 unconnected items.
- Fab check (`pcb_fabcheck`): PASS, 223 vias, 664 tracks, 20 pad holes, 0 via in SMD pad.
- Power check (four-layer): input path 15.9 mV copper (33.1 mV with R22 at 10 mohm, budget 100 mV); all nets within 50 mV (+3V3 4.8, +5V 8.3, VBUS 10.6, VBUS_IC 5.3 mV; analyst currents).
- Quality gate (plan 12): 0 rules fail, 35 pass, 0 not run. DQ-04 PASS.
- Regeneration check: NOT RUN (`hw/kicad/src/generate.py` is not in the repository).

Not run in this update: `gnd_coverage.py`, `pcb_layout_check.py`, `pcb_testpoints`, the KiKit panel, the JLCPCB DFM check, images of the copper layers (layout intent, RV-037).

Evidence questions and the board: `TPS2553` is on the schematic; `TPS25221` and `TPS3840DL40` are not (no references). The disputed pin types of `TPS2553` IN and ILIM did not produce an ERC finding. The board uses `TPS3808G01DBVR`; the `TPS3808E` EG01 value is not used on the board. Owner decisions still open: WS2812B 12 mA typical or not, ESP32 TX peak convention, TPS3808E EG01 value.

## Update 2026-12-22: R29 value field on the stored board

One field changed on `hw/kicad/board/lumnal.kicad_pcb`: the Value of R29, from 180k to 150k (HW-026, journal 2026-12-21 D4; ADR-0036 amendment). No copper, outline or placement change. Made with `hw/kicad/gen/pcb_sourcing.py` (now also copies Value) in the image that `ci.yml` pins (`kicad-cli` 10.0.8). Before the change the strict DRC and the canary failed on `footprint_symbol_mismatch`.

Observed after the change, same image: `scripts/ci_hw.sh` exit 0; ERC 0 findings; strict DRC 5 tolerated findings; power check 12 nets within 50 mV; netlist comparison no difference; `pcb_layout_check.py` exit 0; hardware tests 1061 passed, 3 skipped (Freerouting jar); regeneration check NOT RUN (no `generate.py`).

`gnd_coverage.py`: `usb_pair_over_gnd` True (0 of the points off ground, 32 pair tracks), which is criterion 1 of HW-025. Its exit code is 1 because of the back-layer fraction (0.000 against 0.80): on this four-layer board the ground zones are on In1.Cu and In2.Cu only. That fraction is from the two-layer trial, not from HW-025. The same output was observed on the board before the change.

Not run: Freerouting, KiKit panel, JLCPCB DFM check, images of the copper layers (no copper changed).

