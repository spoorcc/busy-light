# Worst-case tolerance analysis (2026-12-22)

- **Status:** analysis, not a measurement. It changes no design file and no document status.
- **Trace:** HW-002, HW-003, HW-004, HW-007 (Draft), HW-020, HW-021; RISK-056. Answers the request of review finding RV-027 C6 (the finding stays Open).
- **Method:** `hw/sim/scripts/worst_case.py` reads the resistor values from the stored board and the datasheet limits from `hw/evidence/parts/`. It takes every quantity at the corner that is worst for the check. Test: `test_worst_case.py`; a new FAIL or OPEN row fails the test.

## 1. Result

5 rows FAIL, 2 are OPEN, the other 21 PASS. The FAIL rows come from four causes (section 2).

| Check | Trace | Quantity | Worst low | Worst high | Limit low | Limit high | Unit | Result | Note |
|---|---|---|---|---|---|---|---|---|---|
| ilim | HW-020 | U7 current limit | 1.47 | 1.7 | 1.45 | 1.72 | A | **PASS** |  |
| rail-3v3 | HW-004 | 3V3 at the module | 3.23 | 3.35 | 3 | 3.6 | V | **PASS** | load regulation is a typical value |
| ldo-headroom | HW-004 | Regulator input at 4.5 V and the current limit | 4.23 | 4.23 | 3.82 | - | V | **PASS** |  |
| u11-supply-4v75 | HW-002 | +5V at 4.75 V at the board (cable drop not counted), 1.35 A (buffer minimum) | 4.53 | 4.53 | 4.5 | - | V | **PASS** |  |
| u11-supply-4v5 | HW-002 | +5V at 4.5 V at the board (cable drop not counted), 1.35 A (buffer minimum) | 4.28 | 4.28 | 4.5 | - | V | **FAIL** |  |
| led-supply-high | RISK-056 | +5V at no load, source at its maximum | 5.5 | 5.5 | - | 5.3 | V | **FAIL** | accepted for the prototype, RISK-056 |
| led-supply-low | RISK-056 | +5V at 4.5 V at the board (cable drop not counted) (LED minimum) | 4.28 | 4.28 | 3.3 | - | V | **OPEN** | the LED document gives 3.3 V as rating and 4.5 V in its electrical table |
| vddu1-4v75 | HW-021 | VDD_U1 at 4.75 V | 4.68 | 4.68 | 4.5 | - | V | **OPEN** | zener current below 5 mA is not in its datasheet; 0.37 mA is allowed |
| vddu1-4v5 | HW-021 | VDD_U1 at 4.5 V | 4.43 | 4.43 | 4.5 | - | V | **FAIL** | RV-027 C6 |
| vddu1-high | HW-021 | VDD_U1 at 5.5 V, zener at its maximum | 5.15 | 5.15 | - | 5.5 | V | **PASS** |  |
| vbus-det | HW-021 | R21 (VBUS_DET resistor) | 871 | 903 | 855 | 920 | kohm | **PASS** | 100 ppm/K assumed |
| cc1-rd | HW-003 | Rd seen by the source (R24 plus the controller) | 4.7 | 5.7 | 4.59 | 5.61 | kohm | **FAIL** | ADR-0024; limit not read from the specification |
| cc2-rd | HW-003 | Rd seen by the source (R25 plus the controller) | 4.7 | 5.7 | 4.59 | 5.61 | kohm | **FAIL** | ADR-0024; limit not read from the specification |
| cc-default | HW-021 | Controller input with 0.55 V held on CC | 0.54 | 0.54 | - | 0.61 | V | **PASS** |  |
| cc-1a5 | HW-021 | Controller input with 0.75 V held on CC | 0.734 | 0.734 | 0.7 | - | V | **PASS** |  |
| release | HW-021 | U5 release voltage on VBUS_IC (highest) | 4.4 | 4.4 | - | 4.5 | V | **PASS** |  |
| falling | HW-021 | U5 falling threshold on VBUS_IC | 3.91 | 4.27 | - | 4.5 | V | **PASS** |  |
| hold-off | HW-021 | Hold-off delay with C1 68 nF | 223 | 571 | 200 | 600 | ms | **PASS** | assumes the spread at 180 nF also holds at 68 nF |
| holdok-high-level | HW-021 | GPIO6 above its high threshold at 4.5 V | 0.0444 | 0.0444 | 0 | - | V | **PASS** | needs the zener to draw almost nothing, see vddu1-4v75 |
| holdok-input-max | HW-021 | GPIO6 below VDD33 + 0.3 V, zener at its maximum | 0.285 | 0.285 | 0 | - | V | **PASS** |  |
| led-data-high | HW-002 | Processor high level into the LED buffer | 2.58 | 2.58 | 2 | - | V | **PASS** |  |
| led-data-low | HW-002 | Processor low level into the LED buffer | 0.335 | 0.335 | - | 0.8 | V | **PASS** |  |
| led-din | HW-002 | Buffer high level into the first LED (both at 4.5 V) | 3.8 | 3.8 | 2.48 | - | V | **PASS** |  |
| out1-low | HW-021 | CC_OUT1_N low level into U2 | 0.4 | 0.4 | - | 0.8 | V | **PASS** |  |
| out1-high | HW-021 | CC_OUT1_N high level into U2 (pull-up to VBUS_IC) | 4.5 | 5.5 | 2 | 5.5 | V | **PASS** |  |
| fault-high | HW-020 | FAULT_N high level | 3.12 | 3.12 | 2.51 | - | V | **PASS** |  |
| fault-low | HW-020 | FAULT_N low level | 0.18 | 0.18 | - | 0.813 | V | **PASS** |  |
| button-low | HW-007 | Button pressed level, internal pull-up assumed at least 10 kohm | 0.307 | 0.307 | - | 0.813 | V | **PASS** | pull-up typical 45 kohm, no minimum given |

## 2. Rows that do not pass

| Cause | What happens | Options | Recommendation (owner decides) |
|---|---|---|---|
| **CC resistance** (`cc1-rd`, `cc2-rd`). Known since ADR-0024 | Only with the controller Rd at its maximum: 5.70 kohm against 5.61 kohm. Typical is 5.2 kohm | (a) R24 and R25 to 0 ohm: inside the range, but the 100 ohm that limits the ESD current into the controller goes (ADR-0024 3A). (b) Keep and record a deviation. (c) Plan 31 (Draft) removes these parts | (b). First read the USB Type-C text to confirm the limit |
| **Controller supply** (`vddu1-4v5`, `vddu1-4v75`). RV-027 C6 | At 4.5 V on VBUS_IC the TUSB321 gets 4.43 V, its minimum is 4.5 V. It needs VBUS_IC of 4.57 V or more. At 4.75 V it has 4.68 V, if the zener DZ1 draws less than 0.37 mA; its datasheet does not say | (a) Smaller R_SU1: does not close the gap at 4.5 V and raises the zener current in a surge. (b) Accept and measure | (b): step 4 of the bring-up procedure already records VDD_U1 from 4.5 V down. Add the zener current |
| **Buffer supply** (`u11-supply-4v5`, `led-supply-low`). First recorded here | With 4.5 V at the board (cable drop not counted) and 1.35 A the +5V rail has 4.28 V. The level buffer U11 is specified from 4.5 V; the LED document contradicts itself | (a) Lower-resistance switch or link: cannot win 0.22 V (the switch drops 0.18 V). (b) Accept: only with a sagging source | (b): test the LEDs at 4.5 V on the prototype |
| **LED rating** (`led-supply-high`). RISK-056 | A source at 5.5 V exceeds the 5.3 V LED rating | Clamp or other LED | Already accepted for the prototype |

## 3. Small margins that pass

| Row | Margin |
|---|---|
| `ilim` | 20 mA to the lower and 23 mA to the upper bound of HW-020 |
| `holdok-high-level` | 44 mV. It was 15 mV with an assumed 3.3 V of +-3 %; the regulator datasheet gives +-1.5 % |
| `release` | 0.10 V below the 4.5 V floor |
| `hold-off` | 23 ms above 200 ms, 29 ms below 600 ms |
| `vbus-det` | 16 kohm and 17 kohm |

## 4. Tolerances covered elsewhere

| Subject | Evidence |
|---|---|
| Capacitance under DC bias (HW-014, HW-015) | `analysis-dc-bias-caps.md`, `analysis-5v-bulk-capacitance.md` |
| Surge and clamp voltages | `surge_supply_pin.py`, `tvs_compare.py`, `vdd_u1_clamp.py` |
| ESD current | `analysis-esd-usb-2026-12-22.md` |
| Temperatures | `analysis-thermal-housing-2026-12-22.md` |
| Copper drop and ampacity | `hw/kicad/gen/pcb_power_check.py` |
| Housing fits | `mech/analysis/check_tolerance.py`, run 2026-12-22: PASS with assumed FDM tolerances. Worst case: board to wall 1.38 mm, USB window slack 1.40 mm (1.20 needed), lid spigot clearance 0.05 mm, LED to diffuser 8.0 +-0.86 mm |

**Antenna end** (RV-027 D3): on the stored board the farthest point of the module outline lies 29.254 mm from the board centre, the edge at 29.300 mm. An outline tolerance above 0.046 mm can let the corner stick out. The tolerance of the board maker was not read. The wall gap (1.38 mm worst case) keeps room for it.

## 5. Limits of this analysis

- Read 2026-12-22, not in the evidence register: TPS2553 limit equations, TLV757P accuracy and dropout (both newer PDF files than the register holds), the BZT52C5V1S datasheet of the fitted maker (`hongjiacheng`, LCSC C19077440).
- Not read from a source: the USB Type-C Rd range (a web search did not find the specification text), the TCR of R21, a minimum for the module pull-up, the source voltage limits of USB.
- No maximum exists for the TUSB321 supply current (100 uA typical is used).
- The voltages of 4.5 V and 4.75 V are at the board. The cable drop is not counted.
- The hold-off spread at 68 nF is carried over from the datasheet value at 180 nF.
- Not covered: LED data timing, radio tuning, button travel tolerances (see the button analysis), measured FDM tolerances. Nothing was measured.
