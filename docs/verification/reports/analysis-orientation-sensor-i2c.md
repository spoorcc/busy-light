# Analysis: orientation sensor I2C bus and INT1 line (plan 30 step 2, HW-011)

- **Date:** 2026-12-18. **Author:** assistant. **Status:** Draft analysis. **Not released** (HW-012): the claims behind these numbers are not all verified. Nothing measured.
- **Script and tests:** `hw/sim/scripts/orientation_sensor_i2c.py`, `hw/sim/scripts/test_orientation_sensor_i2c.py` (15 tests pass; ruff and mypy clean).
- **Netlist read:** `hw/kicad/tests/data/board-generated.net` (step 1, commit b03ffac).
- **Plan rows:** P1 rise time, P2 back-drive and power-off, P3 bus current (plan 30 section 5.5). Placement (step 4) waits for this result.

## Question
Does the sensor's I2C bus (SDA on GPIO4, SCL on GPIO1, with 4.7 kohm pull-ups R30 and R31) and its interrupt line (ORI_INT1 on GPIO3, push-pull from the sensor, no series resistor) meet the rise time, the bus current budget (HW-011: at most 0.2 mA average) and the back-drive limits on the 3.3 V rail?

## Results (script output)

| Item | Value | Result | Note |
|---|---|---|---|
| P1 rise time at 50 pF board budget | 199 ns | pass | limit 300 ns (fast mode), margin 101 ns |
| P1 largest bus capacitance for 4.7 kohm | 75.3 pF | info | the pull-up sets this |
| P1 10 kohm example (not used) | 424 ns at 50 pF | fails | the datasheet example value is not an option (plan 4.4) |
| P2 nodes on SDA, SCL, INT1 | only the planned pins | pass | no other pin reaches the three nets |
| P2 pins tied to +3V3 | U9.3, U17.9, U17.10, U17.2, R30.2, R31.2 | pass | all on the one rail |
| P2 drivers on +3V3 | U8.5 (regulator output) | info | the only rail source |
| P2 back-drive into an unpowered rail, I2C line | 0.57 mA per line (bound) | info | needs the MCU powered while +3V3 is at 0 V |
| P2 back-drive, ORI_INT1 | 10 mA (bound) | info | no series resistor; see finding 2 |
| P3 transaction time | 210 us | info | one 6-byte read at 400 kHz (assumption) |
| P3 poll ceiling for 0.2 mA (bound) | 678 Hz | info | G3 sets the poll rate; it must stay below this |
| P3 average at 100 Hz poll (bound) | 29.5 uA | pass | budget 0.2 mA |
| P3 continuous, one line low (F4) | 0.70 mA | info | fault condition, not averaged |
| P3 fault current against the 3V3 limit | 0.70 mA of about 70 mA (1.0 %) | info | the 70 mA is a bracket, not a requirement |

Status: not released. Every number above depends on at least one claim that is not verified (see below).

## Model and assumptions
- **P1.** tr = 0.8473 x R x C for the 30 % to 70 % rise. The 300 ns limit is the fast-mode limit of the I2C specification. **Neither the formula nor the limit is in `hw/evidence/`.** Both are marked ASSUMPTION in the code.
- **P2.** The back-drive check is a netlist check plus two bounds. The bounds use a clamp forward drop of 0.6 V (ASSUMPTION, not in the evidence). The I2C-line bound is (3.3 V - 0.6 V) / 4.7 kohm = 0.57 mA. The ORI_INT1 bound is the GPIO3 drive strength, 10 mA. That value appears only in a note of claim `ESP32-C3-MINI-1.drive_usb_pins` (its quote covers GPIO18 and GPIO19 only), so it is not yet a verified claim.
- **P3.** The average uses the worst case: both lines low on every clock of the transaction (100 % low fraction). The transaction is 9 bytes (address write, register, address read, six data bytes), 9 clocks each, plus 3 clocks for START, repeated START and STOP: 84 clocks, 210 us at 400 kHz. The read length is an assumption until G3 writes the driver. The real low fraction is lower, so the bound is conservative.

## Findings

1. **Netlist and bus (P1, P2 netlist, P3): no failure in the step 1 netlist.** The rise time has 101 ns of margin at the board budget. The rise time limit is the binding constraint on the pull-up value: 4.7 kohm works, 10 kohm does not.
2. **INT1 has no series resistor (new risk, owner decision).** If the processor is powered while +3V3 is at 0 V, a driven GPIO3 can push up to about 10 mA through the INT1 clamp into the unpowered rail. The I2C lines are protected to 0.57 mA each by R30 and R31, but INT1 has no such resistor. With the shared +3V3 rail, this state is not a normal operating state of the design. It is reachable only by a partly powered rail (for example a slow fall of +3V3, a fault, or a probe on TP17 while the board is off). **Options for the owner:** (a) accept the case with a dated note and the bench rule of finding 3; (b) add a series resistor on ORI_INT1 (for example 1 kohm; the value is not analysed here and the change needs its own check). The assistant recommends (b) and a simulation of the power-down transient (ngspice, not run) before the choice. This is a design change to the netlist, so it waits for the owner.
3. **Bench rule for TP15 to TP17.** Do not drive TP15, TP16 or TP17 with a source while the board is unpowered. The I2C and INT1 nets then have a path into the unpowered +3V3 net. This rule goes into the TC-211 procedure (plan 6, row T), which is still TBD.
4. **Fault current (F4).** One line held low draws 0.70 mA from +3V3. This is a fault condition, and it is 1 % of the regulator's average current bracket. It does not decide the design, but the firmware fault case (plan 6, row F, G3) must cover it.
5. **Poll rate.** The bus current budget is met by a wide margin at 100 Hz (29.5 uA). It sets a hard ceiling only at about 678 Hz, so G3 can choose the poll rate freely below that.

## Claims this analysis uses and their status (HW-012)
- LIS2DW12 I2C fast mode, pin and strap facts, pull-up example, decoupling note: in `hw/evidence/parts/lis2dw12.yaml`, status verified by a second reader (ai) on 2026-12-18.
- TLV75733P output on +3V3: the regulator's claims in `hw/evidence/parts/tlv75733p.yaml` (pin claims verified; the output voltage of 3.3 V is the part number suffix, not yet a claim).
- ESP32-C3-MINI-1 GPIO3 drive strength: note only, not a quoted claim (finding 2).
- Not in the evidence at all: the I2C rise-time formula and the 300 ns fast-mode limit, the clamp forward drop, the transaction length. These are marked ASSUMPTION.

**Result status:** P2 and P3 numbers and P1's 199 ns are "not released" until the I2C limit and the GPIO3 drive are recorded as verified claims (HW-012). The netlist checks (P2 nodes and supply pins) are tests and do not depend on the claims.

## Not run
- No ngspice simulation of the power-down transient or of the clamp currents. The P2 bounds are desk calculations.
- No bench measurement of rise time or current (TC-211 is a prototype test).
- The evidence check `scripts/check_part_evidence.py` was not run for this report; the claims above are cited from the evidence files as they are.
- The firmware read length (the P3 transaction) is an assumption until G3.

## Decision needed (owner)
- ORI_INT1 series resistor, option (a) or (b) in finding 2.
- The fast-mode limit and the GPIO3 drive strength to be recorded as claims (the assistant can extract them, a second reader must verify them).

## Next
Step 3 (firmware gate, G3) and step 4 (placement, G2) do not start on this result alone. Placement waits for the owner's answer to finding 2, because it changes the nets near U9 if a resistor is added.
