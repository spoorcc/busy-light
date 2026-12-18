# 30 -- Orientation sensor on the board (HW-011, schematic and PCB)

- **Status:** Approved by the owner 2026-12-18 (G1). Gates G2 to G5 and G7 stay open; the readiness pass of RV-039 was NO-GO on those gates, so no step after step 0 starts until its gate closes.
- **Date:** 2026-12-18  **Owner:** Ben Spoor (decisions); assistant (draft)
- **Area:** hw (with a firmware requirement gate, section 5.3)
- **Requirements addressed:** HW-011 (Approved, values in brackets open), SYS-047 (Draft; traced through HW-011)
- **Constraints:** HW-001, HW-003, HW-004, HW-005, HW-008, HW-012, HW-013, HW-026, HW-028, SW-009 (firmware GPIO use)
- **Decisions:** ADR-0040 (LIS2DW12 with an interrupt line, Accepted 2026-12-18); ADR-0018 (GPIO1 and GPIO4 reserved, out of date, see 2.4); ADR-0009 (GPIO4 is JTAG MTMS); ADR-0037 (sourcing records)
- **Owner decisions so far (2026-12-18, chat; to be recorded in `docs/journal/2026-12-18-hw-011-approval.md`):** (1) the HW-011 cost bracket is to be raised, figure not yet given; (2) the interrupt uses GPIO3; (3) schematic and PCB in one plan with one review.
- **EGM review record:** `docs/reviews/RV-039-plan-30-goldfish.md`. Comprehension pass matched; three antagonistic passes done (53 findings, all answered in section 10); readiness pass **NO-GO** (the plan stays Draft until G1 and the owner answers in section 7).

## 1. Problem definition

HW-011 asks for a 3-axis accelerometer that the processor reads over I2C, with an interrupt to a processor input. SYS-047 needs
the direction of gravity. The schematic has no sensor. GPIO1 and GPIO4 are no-connect in `hw/kicad/gen/layout_full.py` (lines 805
and 806); GPIO3 is no-connect in the schematic (line 789), but the firmware configures it as an input with a pull-down
(`sw/app/src/power_cap_zephyr.h` line 17 and `power_cap_zephyr.c` line 114). This plan adds the sensor, its pulls, its decoupling,
test points and placement, and the firmware changes that the new pins need.

**Out of scope:** the sensor driver's internal design (it needs its own SW requirement, gate G3); the HW-011 cost text (owner amendment,
gate G4); the BMA400 alternative; the mechanical housing outside the ring-axis definition.

## 2. Constraints and assumptions

- **2.1 Datasheet pin facts.** The LIS2DW12 pin table (DS11811 Rev 9, page 20), the strapping (CS, SA0, RES, NC), the I2C address
  (page 28), the 10 kohm pull-up example (page 4 figure) and the 100 nF and 10 uF decoupling note (page 4) were read from the
  datasheet text this session. **They are not yet in `hw/evidence/parts/lis2dw12.yaml`**, and the journal of 2026-12-18 says the
  pin table is not extracted. They are therefore *to be extracted with page and quote* in step 0, and they are not yet verified.
  The datasheet PDF is outside the repository (`/home/ben/Programming/busy-light-datasheets/`), so the evidence check runs only where that folder exists.
- **2.2 Current.** The datasheet gives about 1 uA average at 12.5 Hz ODR (low-power mode 1, 1.8 V; claim `LIS2DW12.iddlp.odr12_5`,
  unverified). The HW-011 budget is 0.2 mA. The pull-up current while a line is low is additional and is analysed in 5.5.
- **2.3 Bus capacitance.** The rise-time check needs a bus capacitance Cb. A **board budget of Cb at most 50 pF** is set now (sensor pin,
  traces, test points, connector pads), and the analysis is run up to the true limit (75 pF for 4.7 kohm, section 4.4). The prototype
  (TC-211) confirms the figure; it does not set it.
- **2.4 GPIO3 and firmware.** GPIO3 is not free. The firmware sets it as an input with a pull-down (power-cap code, see section 1).
  Using GPIO3 for `ORI_INT1` changes that code and the SW requirement that covers it (gate G3). **Owner decision 2026-12-18: GPIO3 is accepted for `ORI_INT1` (D108).** SW-009 amendment 15 (unused pins) still has to be amended before the `sw/` change (G3). ADR-0018 says all usable GPIOs are
  used; that statement is out of date and is not edited here. GPIO3 is on ADC1, is not a strapping pin on the ESP32-C3-MINI-1 (the
  board's own `layout_full.py` comment and ADR-0009 E10 say the strapping pins are GPIO2, GPIO8 and GPIO9), and is not a USB pin. The
  module evidence file (`hw/evidence/parts/esp32-c3-mini-1.yaml`) is to be checked for this claim in step 0; it is not verified here.
- **2.5 Debug.** GPIO4 is the JTAG MTMS pin (ADR-0009 E10). Using it for I2C SDA removes JTAG on that pin. The USB-Serial-JTAG on GPIO18 and GPIO19
  remains the debug route. This is an accepted consequence, recorded in section 3.
- **2.6 Regulator.** The 3V3 net is supplied by TLV75733P (HW-010/HW-013 amendment 2). That choice is recorded with datasheet
  evidence (HW-012) before the schematic changes. It is a blocking input (gate G5), not an assumption.
- **2.7 Hand-routed board.** The stored board is hand-routed (plan 22 S5, stored 2026-12-12). A fresh run of the hand flow does not reproduce it
  (`hw/kicad/hand/README.md`: 359 tracks against 405). Any change to placement or routing changes the whole board's copper for
  the hand-route regions and must be treated as a new board state, not a local edit.
- **2.8 Baseline.** The baseline of this plan is commit `8194b3c` on `docs-led-data-bits`. `layout_full.py` also holds the FAULT_N,
  R8 and GPIO6 gate changes (lines 744 to 750, ADR-0018 option E). The baseline is named because the two changes touch one file.

## 3. Alternatives considered

1. **Interrupt on GPIO3 (chosen).** The only unused pin of the ADR-0009 candidates. Costs the firmware change in gate G3.
2. **Move another function to free a pin.** Moves a working function and reopens its routing. Not chosen by the owner.
3. **Polled sensor, no interrupt (ADR-0040 option C).** Saves one pin and one net. Rejected by the owner. It stays the fallback if GPIO3 is needed later.
4. **Do nothing.** SYS-047 is not met. Not a choice the owner made.

I2C pins: GPIO4 (SDA) and GPIO1 (SCL), reserved by ADR-0018. Their costs are the JTAG MTMS loss (2.5) and the ADR-0018 update.

## 4. Technical plan

### 4.1 Interfaces
| Net | U9 pin | U17 pin | Notes |
|---|---|---|---|
| `I2C_SDA` | GPIO4 | SDA/SDI/SDO (pin 4) | open drain; pull-up R30 |
| `I2C_SCL` | GPIO1 | SCL/SPC (pin 1) | open drain; pull-up R31 |
| `ORI_INT1` | GPIO3 | INT1 (pin 12) | sensor push-pull output; INT1 chosen because it is the DRDY/FIFO/event pin on the default configuration (datasheet Table 1 and the INT1 section) |
| (none) | (none) | INT2 (pin 11) | no-connect flag; the INT2 clock-input mode is not used |

### 4.2 Fixed strapping (I2C mode, address 0x18)
- CS (pin 2) to VDD_IO: selects I2C. Explicit, so the result does not depend on the internal pull-up (about 49 kohm).
- SA0 (pin 3) to GND: address 0x18. The internal pull-up would give 0x19 if left open.
- RES (pin 7) to GND. NC (pin 5) to GND (the datasheet allows GND, VDD or VDD_IO; GND avoids a floating pin).
- GND pins 6 and 8; exposed or ground pad to the GND net, as the package requires (the package's exposed-pad status is to be confirmed in step 0; the wording is removed if none exists).

### 4.3 Power and decoupling
- VDD (pin 9) and VDD_IO (pin 10) on `+3V3`.
- C61: 100 nF X5R at pin 9. C62: 10 uF X5R at pin 9 (the datasheet names 10 uF aluminium; ceramic is used, record `sourcing/avl/10u-10v-x5r.yaml`). C63: 100 nF at pin 10.
- No via between the capacitor and pin 9 or 10 (layout rule).
- **Back-drive check (new):** with VDD off, the INT1 push-pull and the I2C lines must not back-drive GPIO3, GPIO1 or GPIO4 through the ESD clamp. Analysis in 5.5, row P2.

### 4.4 I2C pull-ups and rise time
- R30 (SDA) and R31 (SCL): **4.7 kohm** to `+3V3` (VDD_IO), 0402.
- Fast-mode rise time: tr = 0.8473 x R x Cb, limit 300 ns. **4.7 kohm passes up to Cb = 75 pF. 10 kohm passes only up to Cb = 35 pF.** At the board budget of 50 pF: 4.7 kohm gives about 199 ns; 10 kohm gives about 424 ns, which fails. The 10 kohm datasheet example is therefore **not** an option for this board; the owner option "accept 10 kohm" is removed.
- The processor's internal pull-ups are not used.

### 4.5 Test points
- TP15 `I2C_SDA`, TP16 `I2C_SCL`, TP17 `ORI_INT1`, on the top side next to TP13 and TP14.
- Labels: each test point gets a silkscreen label (the stored board's rule: a label at most 2.0 mm from its own pad, 0.5 mm nearer its own pad than any other). The finishing pass and `pcb_testpoints.py` are updated and tested.

### 4.6 Placement, side and routing
- **Side: top.** The stored board assembles every part on the top side. A bottom placement needs an owner decision and a fee check (gate G6). Proposal: top.
- **Position and axes (gate G2, approved by the owner 2026-12-18, D111):** the sensor X axis is parallel to the direction from the ring centre to the LED at chain position 1 ("up"); Z is normal to the board; the side is top (G6 proposal). Original text follows.
- **Position and axes (gate G2, original proposal):** U17 is placed away from the antenna keep-out (HW-005). The axis definition is a mechanical decision (HW-001, HW-011, SYS-047). Proposal, for the owner to confirm: X axis parallel to the board's reference edge at the ring marker, Z normal to the board. The angle formula, the axis mapping and the handling near flat (SYS-047 uses a fixed position within [30] degrees of horizontal) are defined in `mech/analysis/` before placement.
- **Tolerance stack (new):** the board's rotation against the ring and the pad tolerance are added to a tolerance analysis in `mech/analysis/`, linked to the [5] degree value of HW-011.
- **Routing:** the three signals and the decoupling are routed by the hand flow (`pcb-route-and-gate`). `I2C_SDA` and `I2C_SCL` are kept short and away from `LED_DATA` (GPIO7) and from the USB pair.
- **Placement record and hand plan:** `hw/kicad/hand/plan.json` and `hw/kicad/board/lumnal.placement.json` are regenerated by script, not hand-edited. Whether `hand_place.py` moves any existing part is stated in the step 4 report.
- **Regression check (new):** the set of tracks and vias of every net outside the sensor nets, and the placement of every existing part not in the plan's list, are identical before and after (script and test in `hw/kicad/tests/`).

### 4.7 Sourcing, evidence and the sourcing record
- A **dated snapshot** `sourcing/snapshots/sourcing-check-<date>-lis2dw12.md` is written first (price by quantity, stock per shop, lifecycle, source URL). The stock conflict (0 to 6,850, ADR-0040) is recorded in it. The figures in the journal came from search results and are not a snapshot.
- The AVL record `sourcing/avl/lis2dw12tr.yaml` (ADR-0037) is written from that snapshot in the **same change** as the U17 symbol (rule 15), in step 1 (section 5.2).
  **CI status (2026-12-18):** the two records are kept in `sourcing/avl/`. The generated sheet needs them (SQ-19: every BOM part has an MPN; the generated netlist carries the MPNs). `scripts/check_sourcing.py` (SC-03) reads the stored schematic, which step 1 does not regenerate, so SC-03 reports them as unused until the stored board carries the parts. Open owner decision: (a) a dated, owner-approved rule for records of parts planned for the next stored board, or (b) store the regenerated schematic, which breaks the schematic-parity check against the stored PCB until step 5.
- The part is **Extended** at JLCPCB; the assembly fee is in the snapshot.
- **Second source (gate G7):** HW-011 requires a named second source with the same footprint in the BOM. None is named. The AVL record is written with the first source; the BOM line is not released until the second source is named or the owner records a dated HW-028 waiver.
- **Evidence claims (step 0):** the claims for 2.1 are added to `hw/evidence/parts/lis2dw12.yaml` with page and quote. The claims for the module's GPIO3 (2.4) are checked in `hw/evidence/parts/esp32-c3-mini-1.yaml`.

## 5. Detailed implementation plan

### 5.1 Files
- `hw/evidence/parts/lis2dw12.yaml`: pin, strap, pull-up, decoupling and address claims with page and quote (step 0). Header comment updated: HW-011 is Approved (it still says Draft).
- `hw/evidence/parts/esp32-c3-mini-1.yaml`: GPIO3 claim (step 0), if needed.
- `hw/kicad/gen/layout_full.py`: remove the no-connect flags on GPIO1, GPIO4 and GPIO3; add the stubs of 4.1; add U17, R30, R31, C61, C62, C63, TP15, TP16, TP17 and the straps of 4.2; flag INT2 as no-connect. Refs free as of 2026-12-18: R30, R31, C61 to C63, TP15 to TP17, U17.
- `hw/kicad/gen/part_functions.py`, `lib_tables.py`: symbol and footprint of U17 (LGA-12, 2x2) by script, if the library has none.
- `hw/kicad/gen/pcb_testpoints.py` and the finishing pass: labels for TP15 to TP17.
- `hw/kicad/tests/`: netlist tests (5.4), the footprint test `test_custom_fp_lga12.py` (pad-to-pin read from `lis2dw12.yaml`, not from this plan), the regression test of 4.6, and the `test_netlist_equivalence.py` run against the baseline `8194b3c`.
- `hw/kicad/board/`: regenerated `lumnal.kicad_sch`, `lumnal.kicad_pcb`, `lumnal.placement.json`, `run_meta.json`. `known-open-violations.json` unchanged unless a waiver is needed; any new waiver is a separate, owner-approved change.
- `hw/sim/analysis-orientation-sensor-i2c.md` and `hw/sim/scripts/orientation_sensor_i2c.py` with a test (5.5).
- `sourcing/snapshots/` (4.7) and `sourcing/avl/lis2dw12tr.yaml`.
- `docs/verification/test-cases-hw-mech.md`: TC-211 **procedure written** (it is `TBD` today; see 6).
- `docs/journal/2026-12-18-hw-011-approval.md`: the three owner decisions of section 0 recorded with the date (finding 22).
- `CHANGELOG.md`: `[Unreleased]` entry (release-relevant hardware change).
- `sw/app/src/power_cap_zephyr.*` and its tests: GPIO3 change, only after SW requirement gate G3.

### 5.2 Order of work and gates
Each step lists its gate. A step does not start while a gate it depends on is open.

0. **Facts.** Extract the pin, strap, pull-up, decoupling and address claims (2.1) with page and quote into `lis2dw12.yaml`; check the GPIO3 claim (2.4). Second reader (HW-012) on these claims. *Gate for step 1.*
1. **Schematic and part record in one change.** Netlist changes in `layout_full.py` (tests first, they fail on the baseline), the U17 symbol, the sourcing snapshot and the AVL record (4.7). Every U17 symbol has an AVL record in the same change (test). ERC clean. *Gates: step 0 done; G5 (regulator) recorded; G4 bracket does not block the schematic.*
2. **Analysis.** Rise time (4.4), bus current (5.5) and the back-drive check. The result is written before placement. *Gate: step 1 netlist fixed.*
3. **Firmware gate.** SW requirement for the sensor driver and for GPIO3 (G3): poll rate ceiling, interrupt mode, address read-back, timeout and failure states (section 6, row F). The GPIO3 change in the power-cap code and its test. *Gate G3 must be Approved before any `sw/` change.*
4. **Placement.** Sensor and decoupling placed by script with the ring and antenna constraints (4.6). *Gates: G2 (position and axes) closed; step 2 done.* The step report says which existing parts move.
5. **Routing.** Hand flow for the new nets (`pcb-route-and-gate`). The regression check of 4.6 runs after the step.
6. **Finishing and checks.** Strict DRC and ERC gate, quality gate (DEV-004 and the waivers DEV-011, DEV-012 counted before and after), power check (`pcb_power_check.py`), fab check, keep-out check (row H in 6).
7. **Documentation and regulation.** `readme-refresh`; `regulatory-check` run at this step **and recorded now as the plan's regulatory note** (6, row R); traceability check. *Gate for a release: TC-211 run (not a gate for the change itself).*

### 5.3 Blocking gates
| Gate | Blocks | Who decides | Status |
|---|---|---|---|
| G1 Plan approval (EGM readiness GO) | everything after drafting | owner | open |
| G2 Sensor position and axis definition | step 4 | owner (mechanical intent) | open (O1) |
| G3 SW requirement: sensor driver and GPIO3 | any `sw/` change; TC-211 | owner (approves SW text) | open, not written |
| G4 Cost bracket figure of HW-011 | the order, not the schematic | owner | open (O4); no quote exists |
| G5 Regulator TLV75733P with evidence (HW-013, HW-012) | step 1 | owner, after evidence | open |
| G6 Top-side placement (fee and assembly) | step 4 | owner | proposal: top |
| G7 Second source named, or HW-028 waiver | the BOM release, not the AVL record | owner | open (O3) |
| HW-012 second reader of the pin facts | the netlist release (step 1 release) | a second reader | open |

### 5.4 Netlist and layout tests (step 1)
- `test_orientation_sensor_nets`: the nets of 4.1 have exactly the pins of 4.1 and no others. The expected pins are read from `lis2dw12.yaml` (not typed from this plan).
- `test_orientation_sensor_straps`: CS to VDD_IO; SA0, RES and NC to GND; INT2 flagged no-connect.
- `test_gpio_reservations_released`: GPIO1, GPIO3 and GPIO4 are used; no other U9 pin changes (against the baseline `8194b3c`).
- `test_decoupling_pins`: C61 and C62 on VDD, C63 on VDD_IO, all to GND.
- `test_sensor_has_avl_record`: every U17 symbol has a record in `sourcing/avl/`.
- `test_netlist_equivalence` against the baseline: no change in nets outside the list of 4.1.

### 5.5 Analysis (step 2)
- **P1 rise time:** tr = 0.8473 x R x Cb, R = 4.7 kohm, Cb from 2.3 (50 pF) and the limit 75 pF. Pass: tr below 300 ns at 50 pF; the margin to 75 pF is reported.
- **P2 back-drive and power-off:** the state of GPIO1, GPIO3 and GPIO4 with VDD off and 3V3 off; the clamp current through the ESD diodes of U9 and U17. The result is a number or a documented "no path".
- **P3 bus current:** the average pull-up current over one poll, for the poll rate ceiling set in G3, against the 0.2 mA budget. **Also the continuous current with one line held low:** 3.3 V / 4.7 kohm = 0.70 mA, which is not averaged over a poll (finding F4); it is stated as a fault condition, and the power budget (HW-004) is checked with it.
- All claims used are `verified` (HW-012). Until then the results are marked "not released".
- **Result (2026-12-18):** `docs/verification/reports/analysis-orientation-sensor-i2c.md`, script `hw/sim/scripts/orientation_sensor_i2c.py` (15 tests). P1 199 ns at 50 pF; P3 poll ceiling about 678 Hz for 0.2 mA (bound); P2 netlist check passes, but ORI_INT1 has no series resistor (bound 10 mA with a partly powered rail). **Owner decision needed:** resistor on ORI_INT1 or accept the case (finding 2 of the report). Not released.

### 5.6 Owner amendment (not part of the schematic change)
- HW-011's cost bracket (EUR [0.5] at 10 units) is not met by the search-result prices of ADR-0040 (about USD 0.6 to 0.9). No 10-unit quote exists. **The owner names the figure, or a dated quote snapshot is taken first (4.7).** The assistant drafts the text; the owner approves it (rule 1). Until it is approved, HW-011's cost clause is unmet and the part is not ordered (gate G4).

## 6. Test and verification plan

| Row | Item | Level | Tooling | Pass criterion |
|---|---|---|---|---|
| N | Netlist tests 5.4 | Unit | pytest on the generated netlist | all pass |
| E | Evidence | Board | `scripts/check_part_evidence.py` | exits 0 where the datasheet folder exists; otherwise the run is reported as not run |
| F | Firmware failure modes (gate G3) | Test | to be defined in G3 | fault-injection cases: SDA held low (the 0.70 mA case); SCL held low; sensor absent (address NACK); wrong address; stale data; INT1 stuck; an I2C timeout returns to a safe state |
| D | ERC | Board | `kicad-cli` through the checker | no new errors or warnings |
| S | Strict DRC and quality gate | Board | `pcb_finish`, `pcb_quality`, `pcb_layout_check` | no new violations; DEV-004 courtyard count and DEV-011, DEV-012 counted before and after; no silent new waiver |
| W | Power check | Board | `pcb_power_check.py` | 3V3 within HW-004 with the added current, including P3's fault row |
| R | Regulatory note | Docs | `regulatory-check` | the evidence gap (EMC pre-compliance of new lines, RED/EMCD evidence) recorded in the compliance matrix, with the reason it is not produced here |
| H | HW-005 keep-out | Board | `pcb_layout_check` strip check with the sensor placed | no conflict; the result recorded in `run_meta.json` |
| A | Analysis | Analysis | `hw/sim/scripts/orientation_sensor_i2c.py` | P1, P2, P3 pass criteria of 5.5 |
| T | TC-211 (prototype) | Test | bench; logic analyser on TP15 to TP17; jig | **procedure written before layout release (currently TBD)**; angle error within the bracketed [5] degrees after the owner closes the bracket; current within [0.2] mA; address 0x18 read back; INT1 edge on motion and none before configuration |
| L | Traceability | Docs | `scripts/check_traceability.py` | passes |

Not run and not planned in this change: SPICE of the sensor's internal circuit (not in the datasheet); EMC pre-compliance measurement.

## 7. Risks and open questions

**Risks**
- R1: the rise-time margin depends on the real Cb (2.3). Mitigation: the board budget, the analysis to 75 pF, and TC-211.
- R2: the hand-routed board is not reproducible; a change moves copper of the whole board (2.7). Mitigation: the regression check (4.6), the step report, and git-based rollback (8).
- R3: the 0.2 mA budget depends on the poll rate, which is set in G3.
- R4: the angle error of [5] degrees is a working figure; the offset and noise are not derived. TC-211 decides after the owner closes the bracket.
- R5: the part is Extended at JLCPCB and the cost bracket is not met (5.6).
- R6: the pin facts are unverified until step 0 (2.1).
- R7: GPIO4 loses JTAG MTMS (2.5); GPIO3 changes firmware (2.4).
- R8: SYS-047 is Draft; this plan traces through HW-011 (Approved) and does not close SYS-047. Its flat-case and hysteresis criteria are for the owner to place in TC-211 or TC-047.

**Open questions for the owner (gates in 5.3)**
- O1 (G2): approved 2026-12-18 (D111), see 4.6.
- O2: pull-up value is 4.7 kohm (4.4); the 10 kohm option is removed by calculation. Owner to confirm 4.7 kohm.
- O3 (G7): **decided by the owner 2026-12-18: the alternate is an ST part.** The alternate is the **LIS2DTW12** (pin table identical to the LIS2DW12 on all 12 pins; LGA-12L 2.0 x 2.0 x 0.7 mm; 1.62 to 3.6 V, from the ST datasheet, DocID not yet recorded). LIS2DH12 is a second same-vendor option (pin 5 RES and pin 7 GND, both tied to GND; package size not yet checked). BMA400 is excluded (9 of 12 pad functions differ). **Open for the owner:** HW-011 asks for a second source. An ST alternate is the same vendor, so the wording needs either a dated HW-028 waiver or an amendment of HW-011. The alternate needs its own AVL record (rule 15) and its own driver path (WHO_AM_I, gate G3).
- O4 (G4): the cost bracket figure, or the order to dated quotes.
- O5 (G6): top-side placement (proposal: top).
- O6 (G3): the SW requirement text for the driver and GPIO3.

## 8. Rollout, rollback and traceability

- **IDs:** plan 30; HW-011 (verified by TC-211); ADR-0040; a new AVL record `sourcing/avl/lis2dw12tr.yaml`; evidence claims for `LIS2DW12` and `ESP32-C3-MINI-1` GPIO3; new tests in `hw/kicad/tests/` and `hw/sim/`; TC-211 procedure.
- **Rollback:** the change is one commit series. Rollback is by git: the stored board files (`hw/kicad/board/`, `hw/kicad/hand/`) and the placement record are restored from the commit before the change (`8194b3c` or the later baseline tag), and their hashes are compared with `run_meta.json`. Rollback is **not** by regenerating from reverted scripts, because the hand-routed board does not regenerate (2.7).
- **Not changed:** the HW-011 text (5.6 is an owner amendment), the firmware (except through G3), the mechanical housing, the BMA400 option.

## 9. Gate for the next step

This plan is a draft. The next steps are the goldfish readiness pass (GO or NO-GO), the owner's answers to O1 to O6, and the owner's approval (G1). No schematic, board or firmware file changes before G1, and no step 0 claim is marked verified before a second reader checks it.

## 10. Review findings and resolutions (goldfish pass 1)

The comprehension pass matched the intended design. Three antagonistic passes were run (failure modes and safety; testability and NFRs; integration and manufacturability; 53 findings in total). The resolutions below are the ones made in this draft. A finding is rejected only where the reason is written.

| Finding (source) | Resolution |
|---|---|
| 10 kohm "accept" option fails at 50 pF (failure 1, testability 5, integration 5) | Removed (4.4); 4.7 kohm stated with both limits (75 and 35 pF). Verified by calculation. |
| Schematic before the AVL record, rule 15 (failure 2, testability 3, integration 8) | Steps 1 and 2 merged into one change (5.2), test added (5.4). Verified by reading CLAUDE.md rule 15. |
| Bracket figure undefined; "owner-approved quote" does not exist (failure 3, testability 7, integration 4) | Phrase removed; the owner names the figure or a dated snapshot is taken first (5.6, 4.7). Verified: no quote in `sourcing/`. |
| No failure-mode requirement or fault test (failure 4, integration 2, testability 8) | Failure rows F in section 6; SW requirement is gate G3. Accepted. |
| Held-low SDA current not averaged (failure 4) | Added to P3 (5.5) and row W. Accepted. |
| INT1 configuration undefined (failure 5, testability 19) | Interrupt mode goes into the SW requirement (G3). Accepted. |
| Regulator not chosen (failure 6) | Gate G5, not an assumption (2.6). Accepted. |
| Netlist baseline and equivalence (failure 7) | Baseline `8194b3c` (2.8); `test_netlist_equivalence` run (5.4). Verified: the test file exists. |
| Single source (failure 8) | Gate G7 on the BOM release. Accepted. |
| Angle depends on mounting and placement open (failure 9) | G2 before placement; tolerance stack (4.6). Accepted. |
| Operating temperature and EMC evidence (failure 10) | Row R (regulatory note); the temperature claim is added in step 0 for the part. Accepted; the EMC measurement stays out of scope and is recorded as not run. |
| Bus capacitance circular (failure 11, integration 6, testability 6) | Board budget 50 pF and analysis to 75 pF (2.3). Accepted. |
| Bracketed TC-211 values and the fixed 0.2 mA (failure 12) | TC-211 procedure written before layout release (section 6, row T); the owner closes the brackets. Accepted. |
| Owner decisions only in chat (failure 13, testability 22) | Recorded in the journal (5.1). Accepted. |
| Rollback by regeneration (failure 14, integration 3, testability 14) | Rollback is by git, with hashes (8). Accepted. Verified: the hand README records the 359 against 405 difference. |
| Firmware already uses GPIO3 (integration 1) | Verified in `power_cap_zephyr.h` line 17 and `.c` line 114. Gate G3 added; GPIO3 is no longer described as free. |
| No firmware requirement (integration 2, testability 8) | Gate G3 (5.3). Accepted. |
| Stored board placement and DRC waivers (integration 3, 11, 12) | Rows S and the regression check (4.6); labels for TP15 to TP17 (4.5). Accepted. |
| Top or bottom side undefined (integration 10) | Top proposed, gate G6. Accepted. |
| GPIO4 JTAG (integration 13, testability 20) | Accepted as a cost (2.5). Not rejected. |
| Back-drive and power-off (integration 14) | P2 added (4.3, 5.5). Accepted. |
| Regulatory check only at step 7 (integration 16, testability 21) | Row R recorded now. Accepted. |
| Keep-out row missing (testability 17) | Row H added. Accepted. |
| GPIO3 strapping claim rests on a comment (failure: not checked; testability 18) | Stated as unverified (2.4); step 0 check added. Accepted. |
| Pin table not in the evidence file (failure 4, testability 1, testability 12, integration 4) | Step 0 extraction (2.1, 5.2). Verified: the yaml has no pin claims and the journal says the table is not extracted. |
| Footprint test missing (testability 11) | `test_custom_fp_lga12.py` (5.1, 5.4). Exposed-pad status to be checked in step 0 (4.2). Accepted. |
| Snapshot does not exist (integration 7, testability 4) | Dated snapshot first (4.7). Verified: no LIS2DW12 row in `sourcing/snapshots/`. |
| SYS-047 Draft and traceability (testability 15) | Traced through HW-011 (R8); flat case to TC-211 or TC-047 is for the owner. Accepted. |
| Angle algorithm undefined (testability 16) | Defined in `mech/analysis/` before placement (4.6). Accepted. |
| Regression of unrelated nets (testability 13) | Test added (4.6). Accepted. |
| Hidden firmware dependency and poll rate (testability 8, 9) | G3, and the poll rate ceiling set there (P3). Accepted. |
| Hand-route reproducibility (integration 3) | 2.7 and 8. Verified. |
| Datasheet pin table not verifiable here (testability 1, integration note) | Accepted: 2.1 says the facts are unverified until step 0. |
