# 34 -- Board changes before the first order (design doc)

- **Status:** Approved, revision 3 (after two reviews, RV-046). The owner (Ben Spoor) approved it on 2026-12-24, with ADR-0043 and the four questions of section 7 (`docs/journal/2026-12-24-board-plan-approval.md`). The board is stored since 2026-12-25 (step 10, decision D103).
- **Date:** 2026-12-24  **Owner:** Ben Spoor
- **Area:** hw
- **Requirements addressed:** HW-008, HW-015, HW-017, HW-018, HW-020, HW-021, SW-005, SW-009; RISK-046, RISK-056
- **Source:** `docs/verification/reports/board-check-14-questions.md` (points 1 to 12), RV-045, ADR-0043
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
| S1 | 1, 4, 5 | New load switch, new supply of U1 and U5, no zener |
| S2 | 3, 7 | No inverter; the current level is active low |
| S3 | 8 | Series resistors at the open-drain signals |
| S4 | 2 of the report, 12 | Test pads for `VDD_U1` and ground |

All nets that change:

| Part | Value | Pin 1 | Pin 2 | Now |
|------|-------|-------|-------|-----|
| U7 | TPS25200DRVR, WSON-6 | OUT: +5V | ILIM | TPS2553. Pin 3 `FAULT_N`, 4 `U7_EN`, 5 and pad GND, 6 `VBUS_IC` |
| R30 (new) | 300 kohm 1 % 0402 | `VBUS_IC` | `U7_EN` | Direct connection |
| C61 (new) | 100 nF 50 V 0402 | `VBUS_IC` | GND | Nothing; at pin 6 of U7 |
| R_ILIM1 | 61.9 kohm 0.1 % 0603 | ILIM | GND | 16.2 kohm |
| R_SU1 | 220 ohm 1 % 0402 | +5V | `VDD_U1` | 470 ohm from `VBUS_IC` |
| C26 | 100 nF | `VDD_U1` | GND | No change; only this capacitor stays on the net |
| R26, R27 | 910 kohm, 100 kohm | `VDD_U1` to `SUP_SENSE` | `SUP_SENSE` to GND | From `VBUS_IC` |
| U5 pin 6, C33 | - | +3V3 | - | `VDD_U1` |
| R6 | 100 kohm | +3V3 | `HOLD_OK` | `VDD_U1` |
| R1 | 100 kohm | +3V3 | `CC_OUT1_N` | `VBUS_IC` |
| R23 | 10 kohm | `CC_OUT1_N` | `CC_IO_N` (GPIO0) | From `CC_OK_1A5` |
| R28 | 100 kohm | +3V3 | `CC_IO_N` | `VBUS_IC` to `CC_OUT1_N` |
| R31 (new) | 1 kohm 0402 | `HOLD_OK` | `HOLD_IO` (GPIO6) | Direct |
| R32 (new) | 1 kohm 0402 | `FAULT_N` | `FAULT_IO` (GPIO10) | Direct |
| TP9 | - | `CC_OUT1_N` | - | `CC_OK_1A5` |
| TP15 (new) | - | `VDD_U1` | - | - |
| TP16 (new) | - | GND, between TP5 and TP6 | - | - |
| U2, C56, DZ1, R29 | Removed | | | |

TP7 stays on `FAULT_N`, at the side of U7.

**Why U5 measures `VDD_U1`.** HW-021 asks for a level that is high only while the supply of U1 is valid. That supply now comes after the switch. So a current limit or an overvoltage stop also makes `HOLD_OK` low and starts the hold-off again. The threshold stays 4.09 V (0.405 V x 1010/100).

**Why U5 goes to +3V3.** U5 permits 1.7 to 6.5 V. If R_SU1 opens, U5 still has its supply, measures no `VDD_U1`, and makes `HOLD_OK` low. The level is also correct for the processor without a divider. An open supply pin of U5 can still give a high level (RISK-044, as today).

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
1. **Calculations.** The current of U1 in the attached state (read the datasheet), and the largest current that still gives 4.5 V; level of `HOLD_OK`, limit window with leakage, heat of U7 (`u7_thermal.py` with 66.5 degC/W, 99 mohm, the clamp case and the 135 degC stop), hold-off with the later start of +5V, hold-off, capacitance on `VBUS_IC` (HW-015) and on +5V (HW-014), via current. Files in `hw/sim/scripts/`. Stop and return to the owner if a value is outside its requirement.
2. **Records.** `hw/evidence/parts/tps25200.yaml` (quotes with page numbers), `sourcing/avl/` records for the new parts, removal of the records without a use. Resolve the lifecycle note of the TUSB321 (HW-028).
3. **Rules first.** Write the checks of 4.5 and show that the present board fails them.
4. **Schematic.** `hw/kicad/gen/layout_full.py`, `lib_tables.py`, `part_functions.py`, `sourcing.py`; the footprint of the TPS25200 from the KiCad library, or `custom_fp.py` if the paste area needs a change. A test compares each pin of U7 with the evidence file. ERC. These tests describe the old circuit: `test_layout_full.py`, `test_netlist_equivalence.py`, `test_vdd_u1_clamp.py`, `test_ilim_steps.py` and the golden fixtures. Replace each safety check with an equal check for the new circuit; do not delete one.
5. **Placement and route.** First give the pad numbers of U7 one source (a table by function), because these files name "U7 pad 6" as +5V: `pcb_layout_check.py`, `pcb_power_check.py`, `pcb_rules.py`, `pcb_spare_caps.py`, `route_all.py`, `widen.py`, `fixed_tracks.py`. These files name parts that go or change: `pcb_full.py` (distances of U7; C56 to U2), `pcb_finish.py`, `pcb_fix.py`, `hw/kicad/sim/ilim_steps.py`, `vdd_u1_clamp.py`, `hw/sim/scripts/bulk_cap_bounds.py`, `power_budget.py`, `dc_bias_caps.py`. Exit check: `git grep` finds no `TPS2553`, U2, DZ1, R29 or C56 outside history and archives. Then `hand/plan.json`, `gen/pcb_rules.py` (`TRACK`, `ANNULAR`, `FLOOR`), `hand/route_all.py`, `hand/run_hand.sh`. Then `gen/pcb_finish.py` for the marks.
6. **Panel and package.** `scripts/fab_check.py` (`ILIM_VALUES`; `MUST_PLACE` without U2, with R28, R_SU1 and R30), `scripts/hwq/policy/lumnal.json` (the source pin of +5V; **the owner approves the new hash**, HW-019), `scripts/fab.sh`, `scripts/panel_tabs.py`, `scripts/panel.json`, `hw/kicad/gen/pcb_fabcheck.py`.
7. **Firmware and simulation.** The files of 4.4, with the failing test first.
8. **Mechanics.** `TOL_PCB_D` 0.15 to 0.20 mm in `mech/analysis/housing_params.py`. The tolerance check already passes with this value.
9. **Documents.** Bring-up procedure for this board, board report, READMEs, changelog. Then a new independent review of the board.
10. **Store.** Only on the word of the owner, after the pictures of the board.

### Requirement changes (approved 2026-12-24)
| ID | Change |
|----|--------|
| HW-014 | "TPS2553 output" becomes "output of the load switch". The upper bound uses the FAULT delay of the new part (at least 5 ms); 100 uF does not change. C26 and C33 count behind 470 ohm |
| HW-015 | The capacitors behind the load switch are not part of the sum. Remove the names `VDD_U1`, `VDD_U14`, `VDD_U15` |
| HW-016, HW-018 | "U7 pin 6", "U7 pad 6" become "the output pads of U7". Remove U2 |
| HW-017 | "TPS2553 input" and "U7 pin 1" become "input of the load switch" |
| HW-020 statement | Bracket [1.39] to [1.76] A, not [1.45] to [1.72] A. "The switch shall block reverse current from +5V to VBUS_IC while it is off." New: "The switch shall withstand 20 V at its input, no other pin of it shall see more than 7 V at a plug-in from zero, and it shall limit +5V to at most 5.55 V in steady state". A loose plug is measured in TC-217, without a limit in the text |
| HW-020 (1), (3), (4) | The numbers of the new resistor and part. Reverse leakage at most [5] uA with the enable pin low. No blocking delay |
| HW-021 statement | The supply of the CC chip is `VDD_U1`, behind the load switch. The current level is active low: low is "1.5 A or more" |
| HW-021 (3), (4) | The hold-off counts from `VDD_U1` passing [4.09] V. Fault table, see below; +5V between 2 and 4 V with a good `VBUS_IC` makes `HOLD_OK` low |
| SW-005, SW-009 | "CC_OK_1A5 high" becomes "CC_OK_1A5 active (low at the pin)" |
| RISK-042, 044, 046, 049 | New circuit |
| TC-217, TC-219 | A loose plug; probes on +5V and `VDD_U1`; rows 1, 5, 10, 11 and 14 for the new circuit and the fault table |
| D49 | The silkscreen also shows orientation marks, not only the key names |

### Fault table for HW-021 (4) and HW-020
"Default" is the safe side: the low cap.

| Part | Open | Shorted |
|------|------|---------|
| R1 | Default | Default |
| R23 | Default | Works |
| R28 | Works, by R1 | Default |
| R6 | `HOLD_OK` floats when valid: **not defined** | **Always valid, not detected** |
| R26 | Default | **A dip of the supply is not detected** |
| R27 | **A dip is not detected** | Default |
| R_SU1 | Default; the CC level is not defined, but `HOLD_OK` is low | Works, without the filter |
| R30 | Not defined: the switch can be on or off | Works; a plug-in can break the 7 V limit |
| R_ILIM1 | The datasheet gives no data; the board probably does not start | **No data; the limit can be too high** |

The bold faults exist in the present circuit too, except that R6 and R29 change place. The owner accepts them for the first board (2026-12-24).

## 6. Test and verification plan
| Item | Method | Pass |
|------|--------|------|
| Input at a plug-in, and a loose plug | `board_supply_options.py`; bench TC-217 with a new step for a loose plug and a probe on +5V | Plug-in from zero: input of U7 below 20 V, its other pins below 7 V, U1 and U8 below 6 V. Loose plug: the analysis is recorded only (7.2 V on +5V without the clamp and the limit); the bench decides |
| Supply of U1 | PC-1; bench at 4.5, 4.75 and 5.0 V | At least 4.5 V at 4.75 V input and full load at J1 (calculated: 4.58 V, with the 15 mV path of the power check and 100 uA for U1) |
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

**Questions for the owner** (all answered with yes on 2026-12-24, `docs/journal/2026-12-24-board-plan-approval.md`)
1. Approve ADR-0043 (the TPS25200) and the requirement changes above?
2. The LEDs have a limit of 5.3 V. With this plan the highest voltage is 5.55 V at a source of 5.5 V. Accept this for the first board, as before?
3. Accept the faults in bold in the fault table (section 5) for the first board?
4. JLCPCB fits J1: is this still correct when the quote shows an extra cost?

## 8. Rollout / rollback and traceability
One board revision. Rollback: the stored board of the commit before step 4. Changed: the IDs of the table in section 5, SW-006, ADR-0021, ADR-0025, ADR-0036, TC-217, TC-219, ADR-0043, RISK-046, RISK-056, the rules of section 4.5, and the change log.
