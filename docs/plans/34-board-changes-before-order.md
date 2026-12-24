# 34 -- Board changes before the first order (design doc)

- **Status:** Draft, revision 2 (after RV-046). No file of the board changes before the owner approves this plan.
- **Date:** 2026-12-24  **Owner:** Ben Spoor
- **Area:** hw
- **Requirements addressed:** HW-008, HW-015, HW-017, HW-018, HW-020, HW-021, SW-005, SW-009; RISK-046, RISK-056
- **Source:** `docs/verification/reports/board-check-14-questions.md` (points 1 to 12), RV-045, ADR-0043 (Proposed)
- **EGM review record:** RV-046

## 1. Problem definition
The board passes the project checks, but the check with 14 questions found 12 points. Six of them block an order. This plan corrects them in one board revision, so that the 30-minute route and all gates run once.

Out of scope: a change of the LED type, a DC-DC converter, removal of the monitor U5 (section 3), and the order itself.

## 2. Constraints and assumptions
- The board stays 58.5 mm round, 4 layers, all parts on the top (HW-008).
- Changes go through the scripts in `hw/kicad/gen/` and `hw/kicad/hand/`. Nobody edits a KiCad file by hand.
- **Assumption:** the new parts fit near U7 and U1. The removed parts (U2, C56, R29, DZ1) free more area than the new parts need. Not checked with a placement.
- **Assumption:** JLCPCB keeps its price for a 0.2 mm hole in a 0.6 mm via. The page read on 2026-12-24 gives no extra cost. The quote decides.

## 3. Alternatives considered
| Topic | Chosen | Not chosen |
|-------|--------|------------|
| USB input (points 1, 4, 5) | ADR-0043, option A | A damping pair: it stays above 7 V in the worst case. Measure first: the U1 fault occurs at a normal voltage |
| Monitor U5 (USD 1.85 and 4 parts) | Keep | Let the processor measure the supply. This saves money, but it changes a safety signal just before the first board. Decide after the bench test |
| Orientation marks (point 2) | Marks drawn by the finishing script | The marks of the KiCad library: the owner removed those (D49), and they broke the clearance rules |
| Connector J1 (point 6) | JLCPCB fits it, as the owner decided on 2026-11-29 | Solder by hand |
| Do nothing | - | The first board can read the USB current incorrectly, and a person cannot see a reversed part |

## 4. Technical plan

### 4.1 Changes in the schematic
| # | Point | Change |
|---|-------|--------|
| S1 | 1, 4, 5 | U7 becomes TPS25200DRVR (WSON-6 with a pad). Its enable pin gets 300 kohm to `VBUS_IC`. R_ILIM1 becomes 61.9 kohm 0.1 %. R_SU1 goes from +5V to `VDD_U1`, not from `VBUS_IC`. U5 measures `VDD_U1` with R26 and R27. R6 pulls `HOLD_OK` up to +3V3. Remove DZ1 and R29 |
| S2 | 4 | Add 100 nF, 16 V or more, at U7 pin IN |
| S3 | 3, 7 | Remove U2 and C56. R1 pulls `CC_OUT1_N` up to +3V3. R23 (10 kohm) connects it to GPIO0. R28 pulls up to +3V3 at the GPIO0 side of R23. Low means "1.5 A or more" |
| S4 | 8 | Add 1 kohm in series at GPIO6 (`HOLD_OK`) and at GPIO10 (`FAULT_N`). Put the test pad of `FAULT_N` on the chip side |
| S5 | 12 | Add a ground test pad beside TP5 (EN) and TP6 (BOOT) |

**Why U5 measures `VDD_U1`.** HW-021 asks for a level that is high only while the supply of U1 is valid. That supply now comes after the switch. So a current limit or an overvoltage stop also makes `HOLD_OK` low and starts the hold-off again. The threshold stays 4.09 V (0.405 V x 1010/100).

**Why R6 can go to +3V3.** Today R6 and R29 divide `VDD_U1`, so that `HOLD_OK` cannot be high while U5 has no supply (ADR-0036). In the new circuit the same +5V feeds the 3.3 V regulator and U5. So +3V3 is not up while +5V is off. The present divider would give 3.57 V at 5.55 V, too near the 3.6 V limit of the processor. A broken R_SU1 or supply pin of U5 can still give a high level: the owner must accept this fault, or R6 and a new R29 go back to `VDD_U1` (RISK-044).

**Why R28 stays.** Low now means "1.5 A or more". An open R1 or R23 must not let GPIO0 float. With a pull-up on each side of R23, each single open resistor gives a high level: "default". At a low level GPIO0 has about 0.3 V.

### 4.2 Changes in the layout
| # | Point | Change | Value |
|---|-------|--------|-------|
| L1 | 2 | A mark at pin 1 of each IC, the module and each LED, and at each cathode | Dot of 0.4 mm or line of 0.15 mm, at least 0.15 mm from an open pad, visible with the part fitted |
| L2 | 9 | Copper area and vias at the ground pad of U8, and at the pad below U7 | At least 4 vias within 2 mm for each |
| L3 | 10 | Via 0.6 mm with a hole of 0.2 mm | Ring 0.20 mm |
| L4 | 12 (EMC) | Ground vias in a row at the board edge | At most 10 mm between them, where the LEDs and the antenna area permit |
| L5 | 12 (EMC) | A ground via near each signal via | Within 2 mm; a list of the exceptions |
| L6 | 13 | Default net class | Track 0.20 mm; 0.15 mm stays as the neck at a fine pad |
| L7 | 11 | Panel tabs | At least 5 mm |

A smaller via hole carries less current. `ampacity.py` and the power check run again with 0.2 mm. The +5V path at U7 gets more vias if the margin is below 20 %.

### 4.3 Order package
J1 comes into the placement file and the BOM, without `--ignore`. The through-hole option of JLCPCB must be on in the order. Its price was not read: the quote needs the account of the owner. The order note says "tented vias, not filled".

### 4.4 Firmware
- `cc-ok-1a5-gpios` becomes `GPIO_ACTIVE_LOW` in the overlays of the ESP32-C3 board and of `native_sim`.
- **`power_cap_zephyr.c` must change too.** `install_edge()` uses `GPIO_INT_EDGE_FALLING`, which is a physical edge. "Leaves 1.5 A" is now a rising edge. The pin needs `GPIO_INT_EDGE_TO_INACTIVE`. Without this, the fast reaction of SW-006 does not work.
- SW-009 says "GPIO0 without any pull". This stays: the pull-ups are on the board.
- First write the failing test in `sw/app/tests/power_cap_zephyr`: a physical rise on GPIO0 lowers the cap.
- `power_cap.c` uses logical levels and does not change. Check the comments, `lumnal,pins.yaml` and the simulation panel.
- An old board with the new firmware reads the inverse. No board exists, so there is no conflict.

### 4.5 New automatic checks
Draft rules in `docs/standards/hw-quality-rules.md`. Each has a test with a good and a bad board. The owner decides when a rule blocks.

| Rule | Test | Finds |
|------|------|-------|
| RQ-15 | Each part in the policy list of polarised parts has a mark near the correct pad | Point 2 |
| RQ-16 | Via ring at least 0.18 mm | Point 10 |
| RQ-17 | A ground pad within 10 mm of the test pads EN and BOOT | Point 12 |
| SQ-21 | A processor pin on an open-drain output has a series resistor of at least 330 ohm | Point 8 |
| SQ-22 | A part in the list "removed by the owner" is not in the netlist | Point 3 |
| PC-1 (power check) | The supply of each IC stays between its minimum and its maximum at 4.75, 5.0 and 5.5 V input and the full load. At 4.5 V it reports the value without a verdict (open point M4) | Point 1 |
| SQ-23 | The enable pin of U7 connects to `VBUS_IC` only through at least 270 kohm | RV-046 |
| Panel | `panel_tabs.py` refuses a tab below 5 mm | Point 11 |

## 5. Detailed implementation plan
Each step ends with its tests and one commit.
1. **Calculations.** Level of `HOLD_OK`, limit window with leakage, heat of U7 (`u7_thermal.py` with 66.5 degC/W, 99 mohm, the clamp case and the 135 degC stop), hold-off with the later start of +5V, hold-off, capacitance on `VBUS_IC` (HW-015) and on +5V (HW-014), via current. Files in `hw/sim/scripts/`. Stop and return to the owner if a value is outside its requirement.
2. **Records.** `hw/evidence/parts/tps25200.yaml` (quotes with page numbers), `sourcing/avl/` records for the new parts, removal of the records without a use. Resolve the lifecycle note of the TUSB321 (HW-028).
3. **Rules first.** Write the checks of 4.5 and show that the present board fails them.
4. **Schematic.** `hw/kicad/gen/layout_full.py`, `lib_tables.py`, `part_functions.py`, `sourcing.py`; the footprint of the TPS25200 from the KiCad library, or `custom_fp.py` if the paste area needs a change. A test compares each pin of U7 with the evidence file. ERC. These tests describe the old circuit: `test_layout_full.py`, `test_netlist_equivalence.py`, `test_vdd_u1_clamp.py`, `test_ilim_steps.py` and the golden fixtures. Replace each safety check with an equal check for the new circuit; do not delete one.
5. **Placement and route.** First give the pad numbers of U7 one source (a table by function), because these files name "U7 pad 6" as +5V: `pcb_layout_check.py`, `pcb_power_check.py`, `pcb_rules.py`, `pcb_spare_caps.py`, `route_all.py`, `widen.py`, `fixed_tracks.py`. Then `hand/plan.json`, `gen/pcb_rules.py` (`TRACK`, `ANNULAR`, `FLOOR`), `hand/route_all.py`, `hand/run_hand.sh`. Then `gen/pcb_finish.py` for the marks.
6. **Panel and package.** `scripts/fab.sh`, `scripts/panel_tabs.py`, `scripts/panel.json`, `hw/kicad/gen/pcb_fabcheck.py`.
7. **Firmware and simulation.** The files of 4.4, with the failing test first.
8. **Mechanics.** `TOL_PCB_D` 0.15 to 0.20 mm in `mech/analysis/housing_params.py`. The tolerance check already passes with this value.
9. **Documents.** Bring-up procedure for this board, board report, READMEs, changelog. Then a new independent review of the board.
10. **Store.** Only on the word of the owner, after the pictures of the board.

### Requirement changes to approve
| ID | Change |
|----|--------|
| HW-014 | "TPS2553 output" becomes "output of the load switch". The upper bound uses the FAULT delay of the new part (at least 5 ms); 100 uF does not change. C26 and C33 count behind 470 ohm |
| HW-015 | The capacitors behind the load switch are not part of the sum. Remove the names `VDD_U1`, `VDD_U14`, `VDD_U15` |
| HW-016, HW-018 | "U7 pin 6", "U7 pad 6" become "the output pads of U7". Remove U2 |
| HW-017 | "TPS2553 input" becomes "input of the load switch" |
| HW-020 statement | Bracket [1.39] to [1.76] A, not [1.45] to [1.72] A. "The switch shall block reverse current from +5V to VBUS_IC while it is off." New: "The switch shall withstand 20 V at its input, no other pin of it shall see more than 7 V, and it shall limit +5V to at most 5.55 V in steady state" |
| HW-020 (1), (3), (4) | The numbers of the new resistor and part. Reverse leakage at most [5] uA with the enable pin low. No blocking delay |
| HW-021 statement | The supply of the CC chip is `VDD_U1`, behind the load switch. The current level is active low: low is "1.5 A or more" |
| HW-021 (3), (4) | The hold-off counts from `VDD_U1` passing [4.09] V. Fault table: chip without supply reads "default"; R1, R23 or R28 open reads "default"; +5V between 2 and 4 V with a good `VBUS_IC` makes `HOLD_OK` low |
| SW-005, SW-009 | "CC_OK_1A5 high" becomes "CC_OK_1A5 active (low at the pin)" |
| RISK-042, 044, 046, 049 | New circuit; a new line for the broken R_SU1 |
| D49 | The silkscreen also shows orientation marks, not only the key names |

## 6. Test and verification plan
| Item | Method | Pass |
|------|--------|------|
| Input at a plug-in, and a loose plug | `board_supply_options.py`; bench TC-217 with a new step for a loose plug and a probe on +5V | At U7: input below 20 V, all other pins below 7 V. Below 6 V at U1 and U8 |
| Supply of U1 | PC-1; bench at 4.5, 4.75 and 5.0 V | At least 4.5 V at 4.75 V input and full load (calculated: 4.57 V) |
| Limit window | Analysis; bench TC-219 | Inside the bracket of HW-020 |
| `HOLD_OK` level | Analysis over tolerance, also during the rise and fall of +5V | Above 0.75 x 3.3 V when valid; low while +5V is below the minimum supply of U5 for a valid output |
| Board | Strict ERC and DRC, quality gate, HW-025, power check, `ci_hw.sh`, `fab.sh` | No new finding |
| Marks | RQ-15 and a picture that a person examines | All polarised parts |
| Level of GPIO0 | Unit test with the overlay, sim test | Low gives the higher cap |

Not possible here: the JLCPCB check and preview, a thermal or EMC measurement, and every bench test.

## 7. Risks and open questions
- A wrong pinout of the new U7 makes the board useless. Two independent readers check it (step 4).
- The thermal pad of the TPS25200 needs vias in or near the pad. Open vias take solder away. Put them beside the pad, or let the shop fill them (extra cost).
- A new route can bring new findings. The old board stays in Git.
- At a very weak source the input can be below 4.5 V + the drop of U7. U1 is then below its minimum in the old and in the new design. This is the open point M4 of ADR-0016.

**Questions for the owner**
1. Approve ADR-0043 (the TPS25200) and the requirement changes above?
2. The LEDs have a limit of 5.3 V. With this plan the highest voltage is 5.55 V at a source of 5.5 V. Accept this for the first board, as before?
3. JLCPCB fits J1: is this still correct when the quote shows an extra cost?

## 8. Rollout / rollback and traceability
One board revision. Rollback: the stored board of the commit before step 4. Changed: the IDs of the table in section 5, SW-006, ADR-0021, ADR-0025, ADR-0036, TC-217, TC-219, ADR-0043, RISK-046, RISK-056, the rules of section 4.5, and the change log.
