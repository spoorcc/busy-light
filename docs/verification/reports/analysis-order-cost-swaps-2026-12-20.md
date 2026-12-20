# Analysis: R29 and the two TVS parts as candidates for fee-free JLCPCB parts, 2026-12-20

- **Date:** 2026-12-20. **Author:** assistant. **Status:** Draft analysis for the owner. Nothing Approved, nothing measured. No board, part record or requirement is changed by this report.
- **Asked by:** owner request of 2026-12-20, "Analyse what you can" (after the fee policy of `sourcing/snapshots/jlcpcb-fees-2026-12-20.md` and the open items of `docs/journal/2026-12-20-extended-part-swaps.md`).
- **Scripts and tests:** `hw/sim/scripts/hold_ok_divider.py` with `test_hold_ok_divider.py` (7 tests), `hw/sim/scripts/tvs_compare.py` with `test_tvs_compare.py` (6 tests). Run with `python3 -I`.
- **Value of each swap:** one Extended part type less is USD 3.07 of feeder loading in Economic PCBA.

## 1. R29 (HOLD_OK divider): 180 k, 150 k or 200 k

Circuit: HOLD_OK = open-drain RESET of U5, pulled up by R6 (100 k) to VDD_U1, divided by R29, to GPIO6 (ADR-0036).

Limits used (module datasheet v2.3, Table 6-3 in `hw/evidence/parts/esp32-c3-mini-1.yaml`): high input level VIH = 0.75 x VDD33; input voltage at most VDD33 + 0.3 V (the datasheet gives no separate absolute maximum for a GPIO pin; claim `abs_max_gpio_voltage` is `source-missing`).

Assumptions that are **not** in the evidence register and are marked as such in the script: GPIO input leakage +-1 uA; VDD33 3.3 V +-3 % (accuracy of the TLV75733P not in the register); U1 100 uA, U5 supply 10 uA; the zener DZ1 as the BZX84-C5V1 rows (4.8 to 5.4 V, 60 ohm at 5 mA; the datasheets of the two BZT52C5V1S makers are not read). Used from the register: TPS3808G01 RESET leakage 300 nA. Resistors 1 %, R_SU1 470 ohm 1 %. VBUS_IC sag floor 4.5 V (`analysis-supply-pin-surge.md`).

| R29 | Ratio | GPIO6 at VDD_U1 5.4 V (nominal) | Low margin at VBUS_IC 4.5 V, worst corners | Low margin at 4.75 V | VBUS_IC from which it reads high | High margin, zener model at 5.5 V | High margin, VDD_U1 held at 5.4 V | GPIO6 at the 14 V TVS clamp |
|---|---|---|---|---|---|---|---|---|
| 150 k (C25755, Promotional) | 0.600 | 3.24 V | +15 mV | +163 mV | 4.48 V | +389 mV | +235 mV | 3.66 V |
| **180 k (stored, Extended)** | 0.643 | 3.47 V | +201 mV | +360 mV | 4.18 V | +170 mV | **+5 mV** | 3.93 V |
| 200 k (C25764, Basic) | 0.667 | 3.60 V | +304 mV | +470 mV | 4.04 V | +48 mV | **-123 mV** | 4.07 V |

Worst corners: VIH 2.549 V (VDD33 +3 %), limit 3.501 V (VDD33 -3 % plus 0.3 V). "Zener model" is the line through the 5 mA point of `hw/kicad/sim/vdd_u1_clamp.py`; "held at 5.4 V" is the bound of the ADR-0036 text and is the safer reading, because the zener datasheet is not read.

Reading:
- **200 k is out:** above the limit with the zener at 5.4 V (3.60 V nominal, 3.62 V with resistor tolerance, against 3.50 V).
- **The stored 180 k is thin on the high side**, not only the proposed parts: +5 mV with the zener held at 5.4 V. ADR-0036 already said the worst-case analysis was "not done yet". This is that first result.
- **150 k moves the margin from the high side to the low side.** High side +235 mV. Low side +15 mV only in the stack of every worst case (VDD33 +3 %, 1 uA GPIO leakage, resistors at their corners, VBUS_IC exactly at the 4.5 V sag floor). With a 4.75 V source the margin is +163 mV; without the assumed leakage and VDD33 spread it is about +190 mV at 4.5 V (nominal resistors).
- **The failure modes differ.** A low-side failure reads "not valid" while VBUS_IC sits at the sag floor (the safe side; SW-009 sheds). A high-side failure puts a GPIO above VDD33 + 0.3 V; the current is a few uA through R6 into the pin clamp (ADR-0036: about 15 uA with R29 open), but the datasheet does not cover it.
- During the hot-plug clamp (14 V on VBUS_IC, a few microseconds) GPIO6 sees 3.66 V with 150 k and 3.93 V with 180 k; both are above the limit, 150 k by less.

Result for the owner: **R29 = 150 k (C25755) is acceptable on this analysis and is the better balance than the stored 180 k**, if the owner accepts that HOLD_OK can read low at VBUS_IC of about 4.5 V or less in the worst corner. It saves USD 3.07 (Promotional; the class is read from the search flag, see the fee snapshot). Open: the zener datasheet, the GPIO leakage and the TLV75733P accuracy; a bench read of GPIO6 (TC-219 rows) is the real closure. Changes if approved: `sourcing/avl/180k--r-0402-1005metric.yaml` and the value in `layout_full.py` (key `180k` to `150k`), the schematic and board fields, `hw/kicad/tests/test_layout_full.py:260`, the netlists, and an ADR-0036 note.

## 2. TVS1 (PESD5V0S1BA, C19224, USD 3.07)

Datasheets read from LCSC copies on 2026-12-20 (maker "R+O", Zhuhai Hongjiacheng; text extracted with `pdftotext`; not in the evidence register, not verified by a second reader). Model: the repo's S1 surge (`surge_supply_pin.py`: 15 V peak, 8/20 us, 0.1 ohm source) applied to the datasheet clamp points. S1 is the case that sizes the supply-pin networks of `analysis-supply-pin-surge.md`.

| Part | VRWM | VBR | Clamp (max) | Rated Ipp, Ppp | Cj | Footprint, polarity | S1 current, clamp, % of Ipp |
|---|---|---|---|---|---|---|---|
| PESD5V0S1BA (stored, Nexperia) | 5 V | 5.5 to 9.5 V | 10 V at 1 A, 14 V at 12 A | 12 A, 130 W | 35 pF | SOD-323, bidirectional | 11.6 A, 13.8 V, **96 %** (160 W against 130 W) |
| **H5VHD3BC** (C20615804, Promotional) | 5 V | 6 to 9 V | 14 V at 20 A, 16 V at 25 A | 25 A, 400 W | 100 pF | SOD-323, bidirectional | 10.0 A, 14.0 V, 40 % |
| H5VSD3B (C20615806, Promotional) | 5 V | 6.2 to 9 V | 10.5 V at 1 A, 20 V at 25 A | 25 A, 500 W | 1.5 pF | SOD-323, bidirectional | 9.9 A, 14.0 V, 39 % |
| H5VLD3B (C20615805, Promotional) | 5 V | 6 to 9 V | 8 V at 1 A, 12 V at 8 A | 8 A, 95 W | 15 pF | SOD-323, bidirectional | 11.3 A, 13.9 V, **141 %** |

Reading:
- **The stored TVS1 already sits at 96 % of its rated current in the S1 model.** The model is the repo's assumption, not a measurement (ADR-0021: measure first, TC-217).
- **H5VHD3BC keeps the clamp at the S1 point (14 V, as the stored part) and gives 2 x the current rating and 3 x the power rating.** The pin-network analysis (15 V peak assumed) stays valid. Its clamp at low current (1 A) is not in the datasheet, so for small surges (S2 ring, 10 V) the clamp is only bounded by VBR 9 V maximum; the pin networks have large margin there (0.4 to 1.9 V at the pins).
- **H5VLD3B is out:** 141 % of its rating in S1. **H5VSD3B** has the same S1 numbers as H5VHD3BC, with 1.5 pF; it clamps higher at 25 A (20 V), and its 1 A clamp (10.5 V) is above the stored part (10 V).
- 100 pF on VBUS_IC adds nothing that matters (bulk capacitance on the node is microfarads; leakage 0.2 uA against 0.1 uA).
- The 6 V and 7 V parts behind TVS1 stay unprotected exactly as with the stored part (ADR-0021, RISK-046): no TVS of this class keeps 14 V below 6 V.

Result for the owner: **TVS1 = H5VHD3BC is no worse than the stored part at the S1 point and has more rating margin**; it saves USD 3.07. Unverified: the low-current clamp, the real surge (TC-217), the maker's datasheet quality (distributor copy). Not checked: the supplier declarations (RoHS, REACH) and the surge test of the part.

## 3. TVS2 (PESD3V3L1BA, C51450, USD 3.07), button pin

The button input (R12 1 k, TVS2 at the pin, ADR-0027 centre button) is not exposed to VBUS. The S1 numbers below are rating comparisons only, not a requirement of this pin.

| Part | VRWM | VBR | Clamp (max) | Rated Ipp, Ppp | Cj | Polarity | Leakage at VRWM |
|---|---|---|---|---|---|---|---|
| PESD3V3L1BA (stored) | 3.3 V | 5.8 to 6.9 V | 8 V at 1 A, 26 V at 18 A | 18 A, 500 W | 101 pF typ | bidirectional | 2 uA max |
| **H3V3SD3B** (C20615802, Promotional) | 3.3 V | 5 to 8 V | 9.5 V at 1 A, 19 V at 20 A | 20 A, 380 W | 1.5 pF | bidirectional | 0.5 uA max |
| H3V3HD3B (C20617915, Promotional) | 3.3 V | 5 to 8 V | 10 V at 1 A, 17 V at 25 A | 25 A, 375 W | 100 pF | bidirectional | 0.5 uA max |
| H3V3HD3U (C20615801, Promotional) | 3.3 V | 5 to 7 V | 8 V at 1 A, 14 V at 20 A | 20 A, 300 W | 200 pF | **unidirectional** | 0.5 uA max |

Reading: the candidates clamp better at high current (14 to 19 V against 26 V) and worse by 1.5 to 2 V at 1 A (except the unidirectional H3V3HD3U, 8 V). The GPIO5 pin has no absolute maximum in the evidence (RV-021 S4), so a 1.5 V higher clamp at 1 A cannot be judged; a unidirectional part adds a polarity (orientation) risk for the JLCPCB CPL rotation (RV-021 M5). Result: **no recommendation to change TVS2**; H3V3SD3B is the only plausible choice if the owner wants the USD 3.07, and it needs the owner's acceptance of the higher 1 A clamp at the button pin.

## 4. What this gives

| Swap | Saves | Analysis result | Needs |
|---|---|---|---|
| R29 180 k to 150 k (C25755) | USD 3.07 | acceptable; better balanced than 180 k; low side thin only in the full stack of worst cases | owner approval, ADR-0036 note, bench read of GPIO6 |
| TVS1 to H5VHD3BC (C20615804) | USD 3.07 | no worse clamp at the S1 point, more rating margin | owner approval, TC-217 stays |
| TVS2 to H3V3SD3B (C20615802) | USD 3.07 | not recommended without a GPIO5 limit | owner decision |

All three: USD 9.21 less of 58.33 feeder loading; with R29 and TVS1 only USD 6.14.

## 5. Not run

Bench or scope data; the zener datasheet; GPIO input leakage and TLV75733P accuracy from their datasheets; a second reader on the new datasheet figures; supplier declarations for the new parts; ngspice (not installed here; the surge model here is the load-line form of the repo's S1 case, not a transient simulation); the IEC 61000-4-2 behaviour of any TVS option; the order package build.
