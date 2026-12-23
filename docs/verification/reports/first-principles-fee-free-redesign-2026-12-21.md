# First-principles review: can each function be built with Basic or Promotional parts only? 2026-12-21

- **Status:** Draft analysis for the owner. **Nothing is changed** on the board, in a requirement or in an ADR. Every row that changes behaviour, an Approved requirement or copper needs an owner decision (CLAUDE.md rules 1 to 3, 15).
- **Asked by:** owner request of 2026-12-21: "for each functional part see if you can solve it with different schematic to achieve same high level goal but using only non extended parts".
- **Class source:** JLCPCB parts search API, queried 2026-12-21 (Basic = `componentLibraryType` base; Promotional = `preferredComponentFlag`). Fee: USD 3.07 per Extended part type (`sourcing/snapshots/jlcpcb-fees-2026-12-20.md`). Stock figures are from the same search.
- **Scripts:** `hw/sim/scripts/cc_adc_threshold.py` with `test_cc_adc_threshold.py` (5 tests; option A as revised) and `cc_comparator_threshold.py` with its test (4 tests; the rejected comparator version, kept as the record). Datasheets of SRV05-4, 2N7002K and AMS1117 were **not** read: their figures come from the shop listing and are marked. The ESP32-C3 ADC figures were read on 2026-12-21 (section 3).
- **Revision 2026-12-21 (owner question "could the processor do more, so leave out the comparator?"):** option A now uses the ADC of the processor; the LM393 is gone.

Today after the swaps of 2026-12-21 (D1 to D6): 16 Extended lines = USD 49.12. TVS1, TVS2 and R29 are Promotional Extended and carry no feeder fee. (An earlier version of this report counted 17, which still included TVS2; that was before D6.) Remaining Extended lines: R_ILIM1, R22, C1, U11, U2, R21, R26, SW1, U9, U8, U16, U7, U5, U1, J1, LED.

## 1. Result in one table (option A revised to the ADC)

| # | Function (goal) | Today | First-principles replacement | Extended lines gone | Copper | Needs |
|---|---|---|---|---|---|---|
| A | Read the advertised current of the source and know the reading is valid (HW-021) | U1 TUSB321, U2, R21, U5, R26, C1 + R6, R27, R29, C33, C34, DZ1, R_SU1 | Rd 5.1 k on CC1 and CC2, each line to an ADC pin of the processor (GPIO0, GPIO1) through 2.2 k and 100 nF; threshold and hold-off in firmware; **no active part** | **6** (USD 18.42) | yes | owner: amend HW-021, new ADR (supersedes ADR-0025, ADR-0036 in part), TC-219 rewrite; bench check of the ADC |
| B | Drive 36 WS2812B-2020-V6 from a 3.3 V pin (HW-002) | U11 74AHCT1G125 | N-MOSFET inverter (2N7002, Basic) with 5 V pull-up, RMT output inverted | **1** | yes | owner: HW-002, SW change; V6 level check |
| C | ESD protection of D+, D-, CC1, CC2 (ADR-0035) | U16 TPD4E05U06 (USON-10) | SRV05-4 (SOT-23-6, Promotional, 4 lines) | **1** | yes | owner: ADR-0035 amendment, IEC 61000-4-2 evidence |
| D | ESD at the button pin | TVS2 PESD3V3L1BA | the part type of TVS1 (H5VHD3BC, already on the board) | **0** | no | owner: clamp analysis (section 5); both TVS parts are Promotional, so no fee change |
| E | VBUS link and Kelvin pads (HW-017) | R22 RLM12 5 mohm | Basic 1206 0 ohm in the same split-land footprint | **1** | **no** | owner: the bench current reading is lost; rating check |
| F | 3.3 V rail (ADR-0019) | U8 TLV75733P | AMS1117-3.3 (Basic, SOT-223) | 1 | yes | **not recommended** (section 6) |
| G | Fixed limit 1.45 to 1.72 A (HW-020) | U7 TPS2553 + R_ILIM1 0.1 % | none found | 0 | | keep |
| H | Module, USB-C receptacle, button, LED | U9, J1, SW1, LED | none found in Basic or Promotional | 0 | | keep |

If A to E are all accepted: Extended lines 16 become 7 (R_ILIM1, U7, U8, U9, J1, SW1, LED) = USD 21.49 (USD 27.63 less). With A to E but without any copper change (only E, since D saves no line): 15 lines. A to C need the hand-routing flow (`hw/kicad/hand/`) and a new board revision.

## 2. Why the old design looks the way it does

The TUSB321 does three things: Rd on both CC lines, a level detector for the Rp level, and attach/VBUS detection. A sink needs only the first two, and they are analog. U5, C1, R26, R27, R6, R29, DZ1 and R_SU1 exist because the TUSB321 is a powered IC that reads "1.5 A or more" when unpowered (RISK-042, RISK-044) and needs time after power-up (HW-021: hold-off 200 to 600 ms). A comparator **supplied by 3V3** has the same supply as the processor that reads it: it cannot be valid while the processor is running and invalid otherwise, and the CC level is driven by the source, not by our supply. The debounce of the attach (tCCDebounce, 100 to 200 ms of USB Type-C) is then a firmware timer. The hold-off hardware has no job left.

## 3. A: CC sink read by the processor (the large saving)

**Circuit.** R_Rd1, R_Rd2 = 5.1 k (C25905, Basic) from CC1 and CC2 to GND. Each CC line also goes through 2.2 k (Basic; the 5 V fault current into the pin clamp is then about 0.6 mA) to one ADC1 pin, with 100 nF (C14663, already on the board) to GND at the pin: CC1 to GPIO0 (ADC1_CH0, today CC_OK_1A5 with R23), CC2 to GPIO1 (ADC1_CH1, free). GPIO4 (ADC1_CH4) stays free for HW-011. The firmware takes many samples, averages them, compares with one threshold of 0.655 V and keeps the attach debounce (tCCDebounce, 100 to 200 ms of USB Type-C) as a timer. Both CC lines are read, so the live line (orientation) is known too.

**Why it works without a hold-off chip.** The CC level is driven by the source (Rp to its VBUS), not by our supply. The ADC is valid whenever the processor runs, so "valid" has no meaning apart from the processor itself. The causes of RISK-042, 044 and 049 (a powered IC that reads "1.5 A or more" when unpowered or too early) go with the IC.

**ADC figures** (ESP32-C3 Series Datasheet **v1.5**, LCSC copy `datasheet.lcsc.com/datasheet/pdf/a3fec06e5509ae9c39e1e993ca10d5ab.pdf`, sha256 `0515a1b867e69abab2e43f5d2137a3e2cdb0b94471728b59a4cf661191a6f34b`, Tables 4-5 and 4-6, read 2026-12-21; the v1.9 copy (C2858491, sha256 `85ca330ab81d69674f941ee22d8e0ac785cd293b4d5f9698109f441661d8bb30`) shows the same figures):
- **Revision check 2026-12-21:** the Espressif current version is **v2.5** (2026-11-11; `documentation.espressif.com/esp32-c3_datasheet_en.pdf`, sha256 `fede706c39ce663c861136724ffe32dff3f1407fa7f2dac18bbd0d21f0634205`, 78 pages, Tables 5-5 and 5-6, page 57). It shows the **same figures** as v1.5 and v1.9. The register's v2.4 file was not available; the revision history of v2.5 lists the ADC table as added in v1.3 and its section last improved in v1.5 (2023-08-11); no later ADC entry, and v1.5 and v2.5 show identical figures. The table prints "Min 10, Max 10" (checked on the rendered page), which is read as plus and minus 10 mV.
- ADC1 (5 channels, GPIO0 to GPIO4) is **factory-calibrated**; ADC2 is not.
- Total error after calibration: **10 mV** at ATTEN0 (0 to 750 mV), ATTEN1 (0 to 1050 mV) and ATTEN2 (0 to 1300 mV); **35 mV** at ATTEN3 (0 to 2500 mV). The datasheet prints the same number in the Min and Max columns, read as plus and minus.
- DNL 7 LSB and INL 12 LSB (12 LSB = 3 mV at ATTEN1); 100 kSPS maximum. The datasheet says to average several samples for a better DNL.
- Conditions of those figures: external 100 nF capacitor, DC input, **25 degC, Wi-Fi off**.

**Budget** (`cc_adc_threshold.py`): ATTEN1 (a CC level above 1.05 V reads full scale, which is still "1.5 A or more", so a 3 A source does not matter), 2.2 k in series.

| Item | Value |
|---|---|
| Free band of HW-021 criterion 1 | 0.61 to 0.70 V |
| Firmware threshold | 0.655 V (the middle) |
| ADC total error, ATTEN1 | 10 mV |
| Leakage into 2.2 k (1 uA **assumed**, not in the register) | 2.2 mV |
| Total | 12.2 mV |
| **Margin to each edge** | **+32.8 mV** |
| For comparison, ATTEN3 (35 mV error) | +7.8 mV: use ATTEN1 |
| The rejected LM393 version (3V3 reference +-3 % assumed) | +6.3 mV and +2.0 mV |

The ADC reference is internal, so the 3V3 tolerance that sank the comparator does not enter. The module range (-40 to 105 degC for the -H4X) is no longer a problem, which the LM393 listing (0 to 70 degC) was.

**What this does not cover (open before an owner decision):**
1. The datasheet figures are for 25 degC and Wi-Fi off. Drift over -40 to 105 degC and the noise with Wi-Fi on are not given. The remaining 33 mV is the allowance for them; averaging helps with noise, not with drift. Bench check: read 0.55 V and 0.75 V at the pin on several modules, at 25 and 70 degC, with Wi-Fi sending.
2. The evidence register points to v2.4 of the chip datasheet (`esp32-c3-datasheet.pdf`, sha256 `833fc000...`); that file is not in this checkout. v2.5 was read instead (see above) and is the version to enter as the new evidence document. The ADC figures are not yet entered as evidence claims (they need a second reader).
3. Plan 27 D1 says "ADC on CC is not recommended (band edges, calibration, ADR-0009)". The calibration reason is answered (factory, 10 mV) and so is the band-edge reason (32.8 mV left). ADR-0009 was not re-read. The owner decides.
4. Firmware: ADC driver with calibration, average, threshold and debounce are a new SW requirement (SW-009 changes). Per rule 6 no code without a test: none written.
5. The 5 V fault on a CC line (3.6 V pin limit with 2.2 k) is arithmetic only: Table 5-1 of the chip datasheet v2.5 gives an absolute maximum for input power pins (0.3 to 3.6 V) and none for GPIO pins, as in the module datasheet (`abs_max_gpio_voltage` stays source-missing).

**What goes:** Extended lines U1, U2, R21, U5, R26, C1. Also, without fee: R6, R27, R29, C33, C34, DZ1, R_SU1, R1. Added: two 2.2 k and two 100 nF at the pins. HOLD_OK (GPIO6) becomes free. HW-021 criteria (2) to (4) (PORT open, hold-off, fault injection) concern the parts that go and need a rewrite.

## 4. B: LED data stage without the 74AHCT1G125

Goal (HW-002): a valid logic high at the first LED input at the minimum supply and the highest temperature. Option: Q (2N7002, Basic C8545, or 2N7002K Promotional C22379475 with a lower threshold of 1.3 V in the listing), source to GND, drain to the LED line through 330 ohm, 1 k pull-up to +5V, gate 10 k to 3V3 (so the LED line is low while the processor does not drive). The stage inverts: the RMT output of the ESP32-C3 has an invert setting, but firmware and the SW requirement must change. The edge time is set by the 1 k and the input capacitance (tens of ns against the 400 ns of the 800 kHz code); the V6 timing and input level (0.55 x VDD from the datasheet reading earlier) were not re-read. 5 mA flows through the pull-up while the line is low. Saves 1 Extended line and the decoupling of U11.

## 5. C, D, E: the three small ones

- **C, U16 to SRV05-4** (C7420376, Promotional, 489,425 in stock; listing: 1 pF, 5 V, 80 W, 4 A 8/20 us, four lines, IEC 61000-4-2 in the text). Pin 5 goes to VBUS_IC or stays open (datasheet not read). Weaker surge rating than a big array; the lines are small signals. Footprint SOT-23-6 replaces USON-10: copper, and the keep-out and the USB-pair routing near J1 are affected. A second pass would compare IEC 61000-4-2 clamp data with TPD4E05U06.
- **D, TVS2 to H5VHD3BC (the part of TVS1).** The pin is protected by R12 1 k in series; both the stored PESD3V3L1BA (8 V at 1 A) and H5VHD3BC (14 V at 20 A, VBR 6 to 9 V) clamp above the 3.6 V limit of a GPIO, so the TVS shunts the energy and the 1 k limits the pin current. At a 14 V clamp that current is about 10 mA for microseconds. This needs a short analysis and the owner (ADR-0027 centre button); not done. Capacitance 100 pF on a button: no problem. No new part type: the fee for this type is already counted once for TVS1 (Promotional: 0).
- **E, R22 to a Basic 1206 0 ohm (C17888).** The footprint `CUSTOM:R_1206_Kelvin` is a 1206 land with split current and sense pads (HW-017 amendment of 2026-12-05): any 1206 two-terminal part soldered across fits, so there is **no copper change**. The original text of HW-017 asked for a 0 ohm link (rated for at least 3 A); the 5 mohm part was added to measure VBUS current at bench bring-up. With a 0 ohm part the sense pads still show the drop but it is not defined (a 0 ohm jumper is up to tens of mohm), so the current reading is an estimate. The listing gives no rated current: the 3 A of HW-017 is **not checked**; the fault current is 1.72 A at most (HW-020). The 100 mV drop budget is kept. The Kelvin part can still be fitted by hand to bench boards.

## 6. F, G, H: what stays and why

- **U8, AMS1117-3.3** (C6186, Basic): fits the 1 A and the dropout (listing 1.1 V at 800 mA), but it has 5 mA quiescent current (25 mW from 5 V all the time), an output-capacitor ESR requirement that ceramic capacitors can break, a SOT-223 footprint much larger than the SOT-23-5, and it loses the reasons of ADR-0019. XC6206 (C5446, Basic) is 200 mA: too small for the radio. **Not recommended**; USD 3.07.
- **U7 and R_ILIM1:** no Basic or Promotional load switch with soft-start, reverse block and a set limit. R_ILIM1 sets 1478 to 1687 mA inside [1450, 1720] with 28.4 and 33.2 mA of margin using a 0.1 % thin-film part. A thick-film 1 % part (100 ppm/K over 145 K adds about 1.5 %) uses up that margin and the Basic E24 values (15 k) shift the limit by 8 %. Keep.
- **J1, SW1, U9, LED:** no Basic or Promotional hit for a 16-pin edge USB-C receptacle, the Omron B3U-1000P, the ESP32-C3-MINI-1-H4X or the WS2812B-2020. The tactile switch TS-1187A-B-A-B (C318884, Basic, 5.1 x 5.1 x 1.5 mm) is a different mechanical part: the coupon gate of plan 09 decides the button first. The LED is one fee for 36 parts.

## 7. Recommendation

1. **Do D and E first** (no copper; fee 2 x 3.07 = USD 6.14; both need only a short analysis and the owner's yes).
2. **Decide the coupon gate before any copper change.** B and C are small hand-flow edits; A is a redesign of the supply-valid and CC functions with a requirement change.
3. **Option A, with the ADC, is the best of the large changes** (margin +32.8 mV against +2 mV for the comparator, no active part, no temperature-range problem). It needs the open items of section 3 (v2.4 re-check, bench at temperature with Wi-Fi on, owner decision on plan 27 D1) before any change. If the bench shows a drift above 30 mV, keep U1 and the hold-off chain (6 lines, USD 18.42).

## 8. Not done and not checked

No datasheet of an SRV05-4, 2N7002K, AMS1117 or C17888 was read; no simulation (ngspice is not installed); no change of the schematic, board, records or requirements; no Approved text amended; supplier RoHS declarations; the thermal and surge effects of any option; the order package.

## 9. Other cost levers, and would two layers be possible now (owner question 2026-12-21)

**Two layers.** Not decided by this report; it needs a new trial (plan 22 S4 pipeline, the criteria of `docs/verification/plan-22-two-layer-criteria.md`) and an ADR. Facts from `two-layer-trial.md` (2026-12-09, 12 runs, board before the design-review changes):
- All five criteria failed. The blocking items were the **LED ring supply +5V** (six LED pads had no path; the four-layer board feeds the ring through the In2 plane), the **USB pair over GND** (420 points not over GND), 3 GND islands, 10 unconnected items, and U8 to U9 placement (8.21 mm against 8.0 mm). The report says this does not prove two layers impossible.
- Options A to C remove parts around J1 and U9 (U1, U2, U5, U16, U11 and about 15 small parts), which frees area and removes crossing nets on the connector side. They do **not** touch the ring: 36 LEDs, 36 bypass capacitors and the +5V and data distribution stay. So the main blocker may be unchanged. I cannot predict the result without a run.
- Other effects of two layers: no reference plane under the radio, the antenna strip and the USB pair (HW-005, HW-018, HW-025), thermal path of the LED ring (HW-013), EMC margin. These are risks to the CE evidence, not only to routing.
- The price difference between two and four layers was **not read** (JLCPCB PCB price page, not in the fee snapshot). Until it is read, the saving is unknown; the order of magnitude is a few USD per board, to be checked.

**Other levers (not done, to be decided):**
1. **Quantity.** Setup USD 8.18, stencil 1.53 and hand-soldering labour 3.58 are per order, and the Extended fee is per part type per order. The Economic limit is 50 boards. Per-board cost falls with quantity; the fixed items (about USD 13 plus the remaining Extended fees) are shared.
2. **Hand soldering.** USD 3.58 per order plus USD 0.0164 per joint apply only if a part is soldered by hand. Which parts need it (J1, SW1, test points) is not read from the order page; if none, the labour fee is not charged.
3. **Leadless parts.** U1 (X2QFN-12) and U16 (USON-10) are the leadless parts; the order-page X-ray fee is not read. Options A and C remove both.
4. **Surface finish.** ENIG against lead-free HASL: the surcharge is not read. The reason for ENIG (fine-pitch leadless parts, flat pads) may go with U1 and U16; the module and 0402 parts work with HASL. Owner and fab-check decision.
5. **LED count and LED part.** The 36 LEDs are the largest part cost (about USD 25 of parts per board in total, shop price not itemised here). A smaller ring is a product decision (SYS-001, HW-001), not an optimisation.
6. **Bypass capacitors.** One 100 nF per LED (C8 to C23, C35 to C54): each costs about a tenth of a cent and two joints (USD 0.0032); removing half saves a few cents. Not worth the risk to the LED supply.
7. **PCB price, shipping, tax and duties** are still unread and may now be larger than the remaining part fees.

