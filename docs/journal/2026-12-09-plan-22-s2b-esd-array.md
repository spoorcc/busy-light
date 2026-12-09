# 2026-12-09: plan 22 S2b, one ESD array for the USB-C signal lines

Continues `docs/journal/2026-12-09-plan-22-s2a-schematic.md`. Plan: `docs/plans/22-blocking-hardware-gate.md` S2b and section 5.1.
Decision record: `docs/decisions/ADR-0035-esd-array-usb-c-signal-lines.md` (Proposed; the owner accepts it at gate G2).

## Owner decisions of this session (asked as short choices; recorded by the assistant)
- **D69:** build S2b on the TI TPD4E05U06DQAR (JLCPCB C138714), as ADR-0035 recommends. The alternatives were RClamp0524P and a
  deviation for SQ-08.
- **D70:** the clamp criterion of plan S2b item 1 ("clamp voltage below the absolute maximum of the TUSB321 CC pins and the
  ESP32-C3 USB pins") is replaced by "no worse than the parts it replaces, plus the 100 ohm series resistors". Reason: no TVS
  can meet it (clamp 10 V or more against 6 V on the CC pins) and the ESP32-C3 datasheet states no pin limit. No ESD test is run.

## What was done
- Candidates and sources. JLCPCB stock was read from the public jlcsearch mirror and the LCSC and JLCPCB part pages. A request to
  an undocumented JLCPCB API endpoint was refused by the permission classifier and not repeated. Datasheets read: TI SLVSBO7O
  (TPD4E05U06; complete electrical table, pin table, land pattern drawings DQA0010A and B) and the Semtech RClamp0524P
  PRELIMINARY copy of 2011 (Farnell). The SRV05-4 class was **not** read (distributor text only).
- `hw/evidence/parts/tpd4e05u06.yaml` (10 pins and 6 claims, status `unverified`; the checker passes for this file). The
  datasheet copy is `busy-light-datasheets/tpd4e05u06-ti-slvsbo7o.pdf` (outside the repository, SHA-256 in the file). The
  second-agent verification that plan S2b item 1 asks for is **not done**.
- Footprint: stock KiCad `USON-10_2.5x1.0mm_P0.5mm` has 0.3 mm high pads and comes from another TI part (tpd4e02b04), so a
  generated `CUSTOM:USON-10_DQA` follows the TI drawing DQA0010A (pads 0.565 x 0.2, ground pads 3 and 8 0.565 x 0.4, outer
  edge 0.835 mm). The drawing DQA0010B joins pads 3 and 8; the pattern keeps them apart (both are GND). Which drawing the
  orderable part follows is **not stated in the text I could read**. The pad geometry is an example pattern, not a
  mandatory one; no stencil or board house check.
- Generator (`layout_full.py`): U6, TVS3 and TVS4 removed, **U16** added (box symbol `ESD_TPD4E05U06`, classed as protection by
  the name), nets `USB_DP` and `USB_DN` run from J1 to the array and the module (no RAW nets), CC1 and CC2 reach the array
  by labelled stubs on the connector side of R24 and R25, pins 6, 7, 9 and 10 carry no-connect marks. The new ref is U16
  because U12 and U13 were used by removed parts. The box is 25.4 mm high (the GND pin names met CC2 in a 20.3 mm box).
- Tests first, then the change: `test_custom_fp_uson10.py` (8 tests), `test_esd_array.py` (13 tests; the expected pins come from
  the datasheet table, not from the generator). `test_netlist_equivalence.py` now compares with the S0 graph after one stated
  change (old parts and their pins go, two RAW nets merge, array pins join D+, D-, CC1, CC2 and GND, four one-pin NC nets);
  the allow list is written in the test. Rewritten for the array: `test_layout_full.py` (CC protection class, VBUS members),
  `test_part_functions.py`, `test_sourcing.py` (U16 C138714), `test_pcb_full.py`, `test_pcb_rules.py`.
- SQ-08 now passes on the generated sheet (its `expectedFailure` is gone). SQ-09 fails ("ESD part is not in the policy list
  protection_refs") until the G2 policy commit adds U16; it is an `expectedFailure` until then.
- `board-generated.net` refreshed from the generator (133 to 131 parts).
- `hw/sim/scripts/dc_bias_caps.py`: the 35 pF assumption for the U6 VBUS pin and `u6_vbus_break_even()` are removed (the array has
  no VBUS pin); protection bound 0.380 nF becomes 0.345 nF; VBUS_IC at 0 V with protection 6.072 uF against 10 uF (unchanged to
  three digits). `power-budget-no-gate.md` is history and stays.
- Placement rules (`pcb_full._INPUT_PATH_RULES`, `pcb_rules._BLOCKS`): U16 replaces U6 (VBUS rule 4.0 mm, HW-018) and TVS3 and
  TVS4 (CC rules 6.0 mm, one part now has both). **Not shown that one USON can meet 4 mm to a VBUS pad and 6 mm to both CC pads;
  S3 and S4 runs show it.**
- Compliance matrix row RED Art. 3(1)(b) and `CHANGELOG.md` updated (evidence: datasheet only).

## Deviations from the plan text (same intent, smaller change)
1. **Stored-board tests keep their old parts until S5.** The stored board, `board.net` and the tests that read them still have
   U6, TVS3 and TVS4. So: `pcb_full._STORED_INPUT_PATH_RULES` and `pcb_layout_check.stored_all_rules()` hold the old six input-path
   rules for `test_stored_board.py::test_placement_rules_met` and `test_pcb_layout_check.py`; `test_pcb_board.py` expects 18 resolved
   rules on the stored netlist (21 from S5); the two "real netlist" tests of `test_pcb_full.py` read `board-generated.net`.
   `test_led_cells_kicad.py` (line 289), `test_pcb_finish.py`, `test_pcb_sourcing.py`, `test_board_counts.py` and
   `proximity_room.py` (reads U6 of the stored board) are **not** changed: they describe the stored board. **S5 to-do:** delete
   the stored rule table and these exceptions, change those files to U16, set 131 parts.
2. **`MUST_PLACE` in `scripts/fab_check.py` is not changed yet.** `test_must_place_parts_are_in_the_netlist` and
   `test_must_place_parts_are_on_the_stored_board` read the stored files. U16 joins `MUST_PLACE` in S5.
3. The plan says S2b refreshes `board.net`; as in S2a it stays the netlist of the stored files, `board-generated.net` is refreshed.
4. The policy diff (`protection_refs`, `diff_pairs`, `approved-hashes.json`) is the G2 commit; this step does not touch the policy.

## Owner decisions at G2 (2026-12-09)
| # | Question | Answer |
|---|----------|--------|
| D71 | ADR-0035 | **Accepted**, option A ("Ok pick a") after the assistant explained the ADR; accepted without an independent reader (RV-032 is the author's self-review) |
| D72 | Amendments and policy diff ("Yes" to the assistant's list of four) | **Approved**: (1) HW-017 acceptance criterion: "TVS1 is on the connector side; the ESD array has no VBUS pin"; (2) HW-021 fault list: two rows (array shorted to GND on one line; array open); (3) HW-003 CC protection row names the array TPD4E05U06DQAR; (4) policy diff: `protection_refs` TVS1, TVS2, U16 (TVS3, TVS4, U6 removed); `diff_pairs` `USB_DP` / `USB_DN` (the `Net-(J1-D+-PadA6)` and `Net-(J1-D--PadA7)` legs removed); `approved-hashes.json`; `test_hwq_policy_board.py` reads the generator netlist. Policy after the diff `76899bfac3548bf03d672822b346ad2a27da85b4499a0ed22d2bda3a0b0a09ce` |

The policy now describes the generator netlist. The stored board keeps U6, TVS3 and TVS4 until S5, so on the stored sheet SQ-09
names exactly those three parts (the gate is report-only in CI until S6; `test_hwq_policy_board.py` asserts the three names).

## Amendment texts (approved at G2 by D72; written into `docs/requirements/hw.md`)
- Accept or reject ADR-0035. It has had a self-review by its author (RV-032, 11 findings, 4 open) and **no independent reader**;
  the evidence file has had no second reader.
- Amendments proposed to Approved requirements, text for the owner to confirm:
  - HW-021 fault list, two new rows: "ESD array shorted to GND on one line: that line is held low (no attach or no USB; the
    safe side)" and "ESD array open: the lines are unprotected, no visible failure".
  - HW-003 CC protection row names the array (TPD4E05U06DQAR) in place of two PESD5V0S1BA parts.
  - **HW-017 (Approved), acceptance criterion: "TVS1 and U6 are on the connector side" of R22.** U6 is gone; amend to "TVS1" and
    state that the array has no VBUS pin (found by the design review of ADR-0035, `docs/reviews/RV-032-adr-0035-design-review.md`).
- Open numbers: leakage of the array on CC between 2.5 V and 5.5 V (datasheet bound 10 uA at 5.5 V only); the bench measurement
  is a condition of ADR-0035. 0.5 mm pitch USON assembly is not shown on this board.

## Evidence of this step
- Gate on the generated sheet: SQ-00 to SQ-08 and SQ-10, SQ-19 pass; SQ-09 fails (needs the G2 policy). SQ-06 passes and the
  render was read by eye at the array (the rule's boxes miss collisions of text with pin numbers: R26's Function text touched the
  pin number 3 of U16 until moved 2.5 mm left); this was **not** a pixel check.
- Hardware suite on a snapshot of this state (HEAD plus the working diff): 798 passed, 1 skipped (Freerouting jar), 1 xfailed (SQ-09,
  waits for the G2 policy), 314 subtests. `scripts` and `hw/sim`: 908 passed, 1 xfailed. `ruff check`, `ruff format --check`,
  `mypy scripts`, traceability (320 items) and docs style: clean. Not run: the CI workflows on GitHub (read after the push),
  `check_part_evidence.py` for the other part files (74 errors exist on `main` for datasheets that are not in the local folder;
  none for `tpd4e05u06.yaml`), any ERC run of `run_full.sh` (the strict ERC test inside the suite passed).

## CI on 111c042 failed in two jobs (found after the push; fixed in the next commit)
- `ci` / python-tools: `check_license_map.py` listed `hw/evidence/parts/tpd4e05u06.yaml` as a code file under the documentation licence.
  Fix: the file joins the `ALLOW` list like the other evidence files. I could not run `reuse` locally (not installed).
- `fab-release`: `fab.sh` runs `pcb_layout_check.py` on the **stored** board; its `main` used the new rule table, which names U16, so
  rules were "not measurable" (exit 2). My local runs missed it because no test ran the command-line path on the stored board.
  Fix: `pcb_layout_check.rules_for(board)` takes the array rules when the board has U16 and the stored rules otherwise (deleted at
  S5), with a test for both cases. The command on the stored board now reports 0 missed and 0 missing.
