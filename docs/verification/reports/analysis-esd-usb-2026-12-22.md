# ESD contact discharge on the USB signal lines (HW-003)

Desk simulation of 2026-12-22 with ngspice. **Not a test and not a compliance result.** Script: `hw/sim/scripts/esd_usb.py` (tests `test_esd_usb.py`).

## Question

U16 (TPD4E05U06) protects D+, D-, CC1 and CC2 (ADR-0035). How much of a discharge at the connector still reaches the module pin and the CC detection IC?

## Inputs

- Gun: IEC 61000-4-2 contact waveform (two Heidler terms; checked against 15 A peak, 8 A at 30 ns, 4 A at 60 ns at 4 kV). The table values come from secondary sources; the standard was not read. The test levels 4 kV and 8 kV are assumed.
- Array: TI data sheet (SHA-256 of the copy read equals the one in `hw/evidence/parts/tpd4e05u06.yaml`): TLP 10 V at 1 A, 14 V at 5 A, dynamic resistance 0.8 ohm, IEC rating +-12 kV contact. The array itself is within its rating.
- Module pin: the ESP32-C3 data sheet v2.5 gives HBM +-2000 V and CDM +-1000 V. **Its clamp curve is not published**; three cases are assumed.
- Trace 40 mm (stored board: about 47 mm of D+ track), 0.35 nH/mm, 0.1 pF/mm. The copper gives 17 nH from the array to the module\n  and the results stay the same: see `analysis-layout-parasitics-2026-12-22.md`.

## D+ and D- (script output)

| Contact kV | Chip clamp (assumed) | Series R | Peak into pin | At 30 ns | Charge |
|---|---|---|---|---|---|
| 4 | 5 V + 1 ohm | 0 ohm | 6.15 A | 6.12 A | 398 nC |
| 4 | 5 V + 1 ohm | 22 ohm | 0.72 A | 0.48 A | 38 nC |
| 4 | 5 V + 1 ohm | 33 ohm | 0.55 A | 0.33 A | 26 nC |
| 4 | 7 V + 2 ohm | 0 ohm | 3.53 A | 3.45 A | 234 nC |
| 4 | 7 V + 2 ohm | 22 ohm | 0.62 A | 0.38 A | 28 nC |
| 4 | 7 V + 2 ohm | 33 ohm | 0.48 A | 0.26 A | 20 nC |
| 4 | 7 V + 5 ohm | 0 ohm | 1.74 A | 1.66 A | 118 nC |
| 4 | 7 V + 5 ohm | 22 ohm | 0.58 A | 0.34 A | 25 nC |
| 4 | 7 V + 5 ohm | 33 ohm | 0.46 A | 0.24 A | 18 nC |
| 8 | 5 V + 1 ohm | 0 ohm | 10.08 A | 10.05 A | 677 nC |
| 8 | 5 V + 1 ohm | 22 ohm | 1.25 A | 0.75 A | 56 nC |
| 8 | 5 V + 1 ohm | 33 ohm | 0.96 A | 0.51 A | 39 nC |
| 8 | 7 V + 2 ohm | 0 ohm | 6.01 A | 5.86 A | 395 nC |
| 8 | 7 V + 2 ohm | 22 ohm | 1.14 A | 0.64 A | 46 nC |
| 8 | 7 V + 2 ohm | 33 ohm | 0.88 A | 0.44 A | 32 nC |
| 8 | 7 V + 5 ohm | 0 ohm | 2.97 A | 2.80 A | 195 nC |
| 8 | 7 V + 5 ohm | 22 ohm | 1.05 A | 0.57 A | 41 nC |
| 8 | 7 V + 5 ohm | 33 ohm | 0.83 A | 0.41 A | 30 nC |

## CC1 and CC2

Same model with the 100 ohm of R24 and R25, at 4 kV and 8 kV: 0.23 to 0.45 A peak into the CC detection IC, 0.09 to 0.17 A at 30 ns (same three clamp cases, assumed for the TUSB321).

## VBUS

A discharge of 8 kV from 150 pF carries 1.2 uC. C2 (4.7 uF, on VBUS_IC) alone would rise by 0.3 V, about 0.6 V with its capacitance halved by DC bias (assumption). The charge is not a concern; TVS1 takes the first nanoseconds (not simulated).

## Reading

- **D+ and D- have no series resistor.** In the three assumed cases the module pin takes 1.7 to 6.2 A at 4 kV and 3.0 to 10 A at 8 kV. For scale only: a 2 kV HBM pulse peaks at 1.3 A (another waveform, so this is not a pass or fail limit).
- **22 ohm in series lowers this to 0.6 to 0.7 A at 4 kV and 1.05 to 1.25 A at 8 kV** at the peak, and to between a tenth and a fifth at 30 ns. The 30 ns values do not depend on the assumed trace inductance (0 to 20 nH tried); with no inductance the first peak without a resistor is higher (6.2 A instead of 3.5 A in the middle case).
- **The Espressif reference circuit has these parts.** ESP32-C3-MINI-1 data sheet v2.3, figure 9-1: R4 and R6 (0 ohm) in series on IO19 and IO18, and C5 and C6 (value open) to ground on USB D+ and D-. The stored board has neither.
- CC1 and CC2 are well limited by R24 and R25.

## Proposed change (owner decision, not made)

Add one 0402 resistor footprint in D+ and one in D- near the module, fitted with 0 ohm as in the reference circuit, and optionally two capacitor footprints, not fitted. A value such as 22 ohm is then a BOM change after a test, without a new layout. With 0 ohm fitted the simulation shows **no** ESD gain. A forum report says newer Espressif guidelines ask for 22 or 33 ohm; the guideline page was not read (the host is not allowed in this session). The change needs the hand-routing flow, a part record and a new or amended ADR.

## Limits

Positive polarity, one line, no cable, no board coupling, no field coupling into the module or antenna, lumped trace. The pin clamp is assumed, so the currents are comparisons between circuits, not predictions. Not run: any ESD test, TVS1 transient, TVS2 (button line).
