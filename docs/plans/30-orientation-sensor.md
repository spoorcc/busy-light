# 30 -- Orientation sensor on the board (HW-011, schematic and PCB)

- **Status:** Draft
- **Date:** 2026-12-18  **Owner:** Ben Spoor (decisions); assistant (draft)
- **Area:** hw
- **Requirements addressed:** HW-011 (Approved, values in brackets open), SYS-047; constraints HW-001, HW-004, HW-005, HW-008, HW-012, HW-026, HW-028
- **Decisions:** ADR-0040 (LIS2DW12 with an interrupt line, Accepted 2026-12-18); ADR-0018 (GPIO1 and GPIO4 reserved); ADR-0037 (sourcing records)
- **Owner decisions taken before this draft (2026-12-18, chat):** (1) raise the HW-011 cost bracket to the quoted price instead of EUR 0.5; (2) the interrupt uses GPIO3; (3) schematic and PCB in one plan with one review.
- **EGM review record:** not yet run (see section 9)

## 1. Problem definition

HW-011 asks for a 3-axis accelerometer that the processor reads over I2C, with an interrupt to a processor input.
SYS-047 needs the direction of gravity. The schematic still marks GPIO1 and GPIO4 as no-connect (`hw/kicad/gen/layout_full.py`,
lines 805 and 806) and has no sensor. This plan changes the schematic and the stored board to add the sensor, its pulls and
its decoupling, and the sensor's placement and routing.

**Out of scope:** the firmware driver and devicetree (a `sw/` change needs its own software requirement first, rule 1); the
cost bracket text in HW-011 (a separate owner amendment, section 5.6); the BMA400 alternative; the mechanical housing.

## 2. Constraints and assumptions

- **C1 (datasheet, read, not verified, `hw/evidence/parts/lis2dw12.yaml`):** supply 1.62 to 3.6 V; I2C works only with CS tied high
  (CS pin, Table 14: 1 = I2C enabled). The I2C address is 0x18 when SA0 is low and 0x19 when SA0 is high (page 28).
- **C2 (datasheet, read this session, pin table page 20):** pins 6 and 8 GND, 7 RES to GND, 5 NC (may be tied to VDD, VDD_IO or GND),
  9 VDD, 10 VDD_IO, 11 INT2 and 12 INT1 push-pull, default forced low. SDA, SCL and SA0 are open drain or have internal pull-ups
  (Table 2: about 49 kohm at 1.8 V on SA0 and CS).
- **C3 (datasheet, page 4 figure, not verified):** pull-ups on SCL and SDA of 10 kohm to VDD_IO; decoupling 100 nF and 10 uF
  as near as possible to pin 9.
- **C4 (datasheet, page 7, not verified):** average current about 1 uA at 12.5 Hz ODR (low-power mode 1, 1.8 V). The budget
  of HW-011 is 0.2 mA; the pull-ups' current while a line is low is additional and is analysed in section 5.5.
- **C5 (assumption):** the board's 3V3 net (TLV75733P, HW-013) supplies the sensor. The sensor adds no load to any other net.
- **C6 (assumption):** the bus capacitance of the short board-level I2C run is at most 50 pF (sensor pin, traces, test points).
  Measured on the prototype (TC-211), not derived.
- **C7 (assumption):** the processor has free I/O on GPIO3, which is a no-connect today; GPIO3 has no strapping function on
  the ESP32-C3-MINI-1 (strapping pins are GPIO2, GPIO8 and GPIO9, see the `layout_full.py` comment).
- **C8:** the stored board is hand-routed (plan 22 S5, stored 2026-12-12; `hw/kicad/board/README.md`). Any change to placement or
  routing follows the hand flow (`hw/kicad/hand/`, skill `pcb-route-and-gate`), not an automatic re-route.

## 3. Alternatives considered

1. **Interrupt on GPIO3 (chosen).** The only free pin. No other function moves.
2. **Free another pin (for example move a LED or button pin).** Would move a working function and reopen its routing. Rejected:
   the owner did not choose it.
3. **Polled sensor, no interrupt line (ADR-0040 option C).** Saves one pin and one routing net. Rejected by the owner, who asked
   for the interrupt. It stays a fallback if GPIO3 is needed later.
4. **Do nothing.** SYS-047 is then not met (no gravity direction). Not a choice the owner made.

I2C pins: GPIO4 and GPIO1 (reserved by ADR-0018; no alternative was asked for, and the reservation is the decision of record).

## 4. Technical plan

### 4.1 Interfaces
| Net | ESP32-C3 pin (U9) | LIS2DW12 pin | Notes |
|---|---|---|---|
| `I2C_SDA` | GPIO4 | SDA/SDI/SDO (pin 4) | open drain, pull-up R30 |
| `I2C_SCL` | GPIO1 | SCL/SPC (pin 1) | open drain, pull-up R31 |
| `ORI_INT1` | GPIO3 | INT1 (pin 12) | push-pull output of the sensor; input on the MCU |
| (none) | (none) | INT2 (pin 11) | no-connect flag (not used) |

Net names follow the existing style (`HOLD_OK`, `FAULT_N`). The processor side is an open choice of signal names; the names
above are the proposal.

### 4.2 Fixed strapping (the sensor is always in I2C mode, address 0x18)
- CS (pin 2) to VDD_IO. The internal pull-up (about 49 kohm) would also hold it high; the explicit tie removes the dependence on the
  internal part and on the mode after reset.
- SA0 (pin 3) to GND. Address 0x18. The internal pull-up would give 0x19 if the pin were left open, so the strap is explicit.
- RES (pin 7) to GND. NC (pin 5) to GND (datasheet allows GND, VDD or VDD_IO; GND chosen so that the pin is never floating).
- GND pins 6 and 8 and the exposed pin use the existing GND net.

### 4.3 Power and decoupling
- VDD (pin 9) and VDD_IO (pin 10) on `+3V3`.
- C61: 100 nF X5R at pin 9. C62: 10 uF X5R at pin 9 (the datasheet says 10 uF aluminium; the project uses ceramic, and the
  part record `sourcing/avl/10u-10v-x5r.yaml` exists). C63: 100 nF at pin 10.
- All three placed as close as possible to the pins; no vias between the capacitor and pin 9 or pin 10 (layout rule).

### 4.4 I2C pull-ups
- R30 (SDA) and R31 (SCL): **4.7 kohm** to `+3V3` (VDD_IO), 0402, proposed value. The datasheet example uses 10 kohm, but the fast
  mode rise-time limit (300 ns) is tested in section 5.5 with the bus capacitance of C6. If 4.7 kohm fails the margin, the value
  is recalculated, not guessed.
- The processor's internal pull-ups are not used (they are too weak for 400 kHz; they are off by default in the schematic).

### 4.5 Test points (testability, HW-011 acceptance)
- TP15 `I2C_SDA`, TP16 `I2C_SCL`, TP17 `ORI_INT1`, on the same side as the existing test points (`TP13`, `TP14`), so a
  logic analyser can read the bus during TC-211.

### 4.6 Placement and routing
- The sensor (U17, LGA-12 2x2 mm) is placed away from the antenna strip (HW-005 keep-out). Its position and the orientation of its X
  and Y axes relative to the ring are a mechanical decision (HW-001, HW-011). **Proposal, for the owner to confirm:** X axis parallel to
  the board's reference edge at the ring marker, Z axis normal to the board, sensor on the side of the board nearest the mounting
  face. The ring geometry (`hw/kicad/gen/pcb_ring.py`) is read before placement.
- Routing: the three signals and the 3V3 decoupling are routed by hand (hand flow). The I2C pair is kept short and away from the
  LED data line (`LED_DATA`, GPIO7) and from the USB pair.
- Placement and routing change the stored hand plan (`hw/kicad/hand/plan.json`) and the placement record
  (`hw/kicad/board/lumnal.placement.json`). Both are regenerated, not hand-edited (rule 12 for CAD: scripts only).

### 4.7 Sourcing and evidence
- New part record `sourcing/avl/lis2dw12tr.yaml` (ADR-0037): LIS2DW12TR, STMicroelectronics, LCSC C189624 at the snapshot of
  2026-12-18, lifecycle `active` only if the shop snapshot says so on the day of the change (the record is written from the snapshot).
- The part is **Extended** on JLCPCB; the extra assembly fee is recorded in the sourcing note. A second source with the same
  footprint is named (HW-011 acceptance criterion); this plan does not choose it (section 7, open question O3).
- Pin claims for U17 are added to `hw/evidence/parts/lis2dw12.yaml` for C1 to C4 (pins, pull-up value, decoupling, current). Status
  `verified` needs a second reader (HW-012) before any analysis supports a released design.

## 5. Detailed implementation plan

### 5.1 Files to create or change
- `hw/kicad/gen/layout_full.py`: remove the no-connect flags on GPIO1 and GPIO4 (lines 805 and 806); add the stubs for `I2C_SDA`,
  `I2C_SCL`, `ORI_INT1`; add U17, R30, R31, C61, C62, C63, TP15, TP16, TP17 and the straps (section 4.2); flag INT2 as no-connect.
- `hw/kicad/gen/part_functions.py`, `lib_tables.py`: symbol and footprint entries for U17 (LIS2DW12, LGA-12) if the library has none.
  The symbol is written by script (rule 12); no GUI edit.
- `hw/kicad/gen/pcb_*.py` (placement, routing preparation, finishing) and `hw/kicad/hand/*` as the hand flow requires.
- `hw/kicad/tests/`: new tests for the netlist: each new net has the pins of section 4.1; CS, SA0, RES and NC tied as in 4.2; GPIO3,
  GPIO1 and GPIO4 are no longer no-connect; decoupling on pins 9 and 10.
- `hw/kicad/board/`: regenerated `lumnal.kicad_sch`, `lumnal.kicad_pcb`, `lumnal.placement.json`, `run_meta.json`,
  `known-open-violations.json` (only if a new DRC waiver is needed; none is planned).
- `hw/sim/`: `analysis-orientation-sensor-i2c.md` with the rise-time and bus-current calculation (section 5.5) and its script
  `hw/sim/scripts/orientation_sensor_i2c.py` with a test.
- `hw/evidence/parts/lis2dw12.yaml`: pin and decoupling claims (section 4.7).
- `sourcing/avl/lis2dw12tr.yaml`: new part record.
- `docs/requirements/hw.md`: no change to HW-011 text by this plan; the bracket amendment is drafted separately (5.6).
- `docs/verification/`: TC-211 procedure text is updated to name TP15 to TP17.
- `CHANGELOG.md`: entry under `[Unreleased]` (hardware change, user-visible: none; release-relevant: yes).

### 5.2 Order of work
1. Schematic: netlist change in `layout_full.py`, tests first (they fail on the current netlist), then the generator change, then
   `scripts/build` of the schematic through the existing shell drivers. ERC clean.
2. Sourcing record and evidence claims (in the same change as the schematic symbol, rule 15).
3. Analysis: I2C rise time and bus-current calculation; pull-up value is confirmed or changed here.
4. Placement: sensor and decoupling placed by script with the ring and antenna constraints; placement record stored.
5. Routing: the hand flow for the new nets (pcb-route-and-gate skill); the stored board is regenerated, not hand-edited.
6. Finishing and checks: strict DRC and ERC gate, quality gate, power check (`pcb_power_check.py`), fab check.
7. Documentation: `readme-refresh` for the board README images and counts; the regulatory check (skill `regulatory-check`);
   the traceability check (`scripts/check_traceability.py`).

### 5.3 Blocking rules
- Steps 1 to 6 are blocked until the owner approves this plan after the EGM review (section 9).
- Step 2 is blocked until the datasheet claims are verified by a second reader for the pin facts used in the netlist (HW-012).
  The schematic may be drawn before that, but it is not released.

### 5.4 Netlist tests (step 1)
- `test_orientation_sensor_nets`: each of `I2C_SDA`, `I2C_SCL`, `ORI_INT1` has exactly the pins of 4.1 and no others.
- `test_orientation_sensor_straps`: U17 CS to VDD_IO, SA0 to GND, RES to GND, NC to GND, INT2 no-connect flag.
- `test_gpio_reservations_released`: GPIO1, GPIO4 used, GPIO3 used, no other no-connect change on U9.
- `test_decoupling_pins`: C61 and C62 on VDD, C63 on VDD_IO, all to GND.

### 5.5 Analysis (step 3)
- Rise time: tr = 0.8473 x R x Cb with R = 4.7 kohm (and 10 kohm for comparison) and Cb = 50 pF (C6); limit 300 ns (fast mode).
  Desk estimate; to be confirmed by TC-211.
- Bus current: average pull-up current over one 12.5 Hz poll (duration of the transaction at 400 kHz, bytes assumed by the
  driver) against the 0.2 mA budget of HW-011. The full budget (sensor plus pull-ups) is shown against HW-004.
- Both calculations use claim values with status `verified` only (HW-012).

### 5.6 Owner amendment (not part of the schematic change)
- The HW-011 cost bracket (EUR 0.5 at 10 units) is replaced by the 10-unit price of the owner-approved quote. The assistant drafts
  the text; the owner approves it (rule 1). The schematic change does not wait for it, but the part is not ordered until the
  bracket is settled (ADR-0040 consequences).

## 6. Test and verification plan

| Item | Level | Tooling | Pass criterion |
|---|---|---|---|
| Netlist tests 5.4 | Unit | pytest on the generated netlist | all pass |
| ERC | Board | KiCad `kicad-cli` through the existing checker | no new errors or warnings |
| Strict DRC and quality gate | Board | `pcb_finish`, `pcb_quality`, `pcb_layout_check` | no new violations; waivers unchanged |
| Power check | Board | `pcb_power_check.py` | 3V3 budget still within HW-004 with the added current |
| I2C rise time | Analysis | `hw/sim/scripts/orientation_sensor_i2c.py` | tr below 300 ns at Cb of 50 pF (desk, TC-211 measures) |
| Bus current | Analysis | same script | sensor plus pulls average at most 0.2 mA at the poll rate used |
| Evidence check | Board | `scripts/check_part_evidence.py` | exits 0 with the datasheet folder present |
| TC-211 (prototype) | Test | bench, logic analyser on TP15 to TP17, jig with 12 positions | angle error within [5] deg, current within [0.2] mA, address 0x18 read back, INT1 edge on motion |
| Traceability | Docs | `scripts/check_traceability.py` | passes |

Not run and not planned in this change: SPICE of the sensor's internal circuit (not in the datasheet), EMC pre-compliance of the
new traces (regulatory plan, RED/EMCD evidence is not produced here).

## 7. Risks and open questions

**Risks**
- R1: 4.7 kohm vs 10 kohm: the rise-time result depends on the real bus capacitance. Mitigation: TP15 and TP16 let TC-211 measure it.
- R2: the stored board is hand-routed; a sensor change touches the hand plan and may move other parts. Mitigation: the hand flow
  with the DRC gate after every step; the diff of the placement record is reviewed.
- R3: the 0.2 mA budget includes pull-up current while the bus is low; a firmware poll rate that is too high breaks it. Mitigation:
  the firmware sets the rate (SW requirement to be written).
- R4: the angle error of [5] deg is a working figure; the sensor's offset and noise are not derived. TC-211 decides.
- R5: the part is Extended at JLCPCB and the cost bracket is not met (section 5.6). Mitigation: owner amendment.
- R6: the datasheet facts are extracted and unverified by a second reader (HW-012).

**Open questions for the owner**
- O1: Confirm the sensor placement and axis proposal (section 4.6). Mechanical intent is needed before placement.
- O2: Confirm the pull-up value 4.7 kohm (section 4.4) or accept 10 kohm from the datasheet example.
- O3: Name the second source with the same footprint (HW-011 acceptance). Not chosen here.
- O4: The cost bracket amendment (section 5.6): text to be drafted; the owner decides the figure.

**Review requested:** the goldfish review (section 9) asks in particular whether the pin table, the strapping, the rise-time desk
calculation and the hand-route impact are complete and correct.

## 8. Rollout / rollback and traceability

- **IDs:** plan 30; HW-011 (verified by TC-211); ADR-0040; new part record `sourcing/avl/lis2dw12tr.yaml`; evidence claims for
  `LIS2DW12`; new tests in `hw/kicad/tests/`; new analysis `hw/sim/analysis-orientation-sensor-i2c.md`; TC-211 procedure update.
- **Rollback:** the change is one commit series on the board branch. Reverting it restores the no-connect flags on GPIO1, GPIO3 and
  GPIO4 and removes the sensor, its pulls, decoupling and test points. The stored board is regenerated from the reverted scripts.
- **Not changed:** HW-011 text (section 5.6 is a separate amendment), the firmware, the mechanical housing, the BMA400 option.

## 9. Gate for the next step

This plan is a draft. The next steps are the goldfish review (`egm-review`: comprehension, antagonistic, readiness), the owner's
resolution of O1 to O4, and then the owner's approval of this plan. No schematic or board file changes before the approval.
