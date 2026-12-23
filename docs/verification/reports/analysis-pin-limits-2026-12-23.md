# Pin and part limits of the whole board (2026-12-23)

- **Status:** analysis of steady voltages, not a measurement. It changes no design file and no document status.
- **Trace:** HW-003, HW-013, HW-020 (approved); RISK-046, RISK-056. HW-012 (Draft) covers the evidence register.
- **Method:** `hw/sim/scripts/pin_limits.py` takes every net's highest steady voltage and grades each fitted pin and passive
  against a limit from the evidence register or the part record. Test: `test_pin_limits.py` fails when a new net or part has
  no value, or when the set of failures changes.
- **Source of the idea:** PCBUnit, "Unit Tests for Circuit Boards" (arXiv 2612.27211, 17 pages), read in full on 2026-12-23
  (PDF text, not committed). What is taken: the datasheet quote as test oracle, a grading step that the designer
  does not perform, a visible gap where a part has no limit, and bench items where analysis cannot settle a case. Not
  implemented: error bands from reruns and tolerance corners (paper section 4.2), agent-written simulations, the risk map
  (section 4.3). The bench planner with safety phases (section 4.4) is drafted in `hw/sim/scripts/bench_plan.py` from
  `hw/sim/bench_steps.yaml`; it is not committed and not checked by a test yet.

## 1. Result

141 checks on 113 parts: 99 pass, 37 fail, 4 fail only after a fault, 1 needs a bench measurement. All capacitors stay at
or below 35 % of their rated voltage.

| Finding | Detail | What to do (owner decision) |
|---|---|---|
| LED supply above the rating (36 checks) | 5.5 V USB maximum against 5.3 V for the WS2812B-2020. Known: RISK-056 and the worst-case report | As in RISK-056 |
| **TUSB321 output above VDD + 0.3 V** (new) | R1 and R28 pull OUT1 to VBUS_IC (5.5 V); the chip is fed behind R_SU1 and the zener DZ1 (4.8 to 5.4 V). With a low zener the pin can be 0.4 V above the rating. The pull-ups limit the current to about 8 uA | Accept with this reason, or move both pull-ups to VDD_U1 in the next revision. Check HW-021 first |
| Resistors over 62.5 mW after a short (4) | R_SU1 65 mW and R10 93 mW if their far end is shorted. R24 and R25 need two faults | No change proposed |
| Switch input during plug-in (bench) | The TVS allows 14 V; the TPS2553 allows 7 V | TC-217, before the first 1.5 A source (RISK-046) |

## 2. Gaps: fitted parts without a graded limit

- **TVS1, TVS2 and DZ1 have no claims in the evidence register.** They were swapped in December and the register did not
  follow. Add their datasheet claims (HW-012).
- TVS1 has a 5 V stand-off under a 5.5 V maximum (its breakdown is at least 6 V, journal 2026-12-21 D5). TVS2 has a 3.3 V
  stand-off on a line that idles at up to 3.35 V. Both are leakage questions, not overstress.
- SW1 has no claimed limit.

## 3. Items for the bench

- TC-217: the plug-in ring on VBUS_IC (switch input, controller supply).
- Power order: HOLD_OK can reach 3 V before 3V3 is up, above GPIO6's VDD + 0.3 V; R6 limits the current to 33 uA.
- Programming adapters on the UART pads must use 3.3 V levels.

## 4. Not covered

- Steady state only: no transients except the item above, no current limits of pins except the connector and the shunt, no
  temperature derating (see the thermal reports).
- The highest voltage per net is set by hand in the script, with rules for the dividers. A wrong entry gives a wrong result.
- Ratings of chip resistors and capacitors come from part records and part numbers, not from datasheets in the register.

## 5. All checks

| Part | Pin | Net | Highest | Limit | Unit | Source | Verdict | Note |
|---|---|---|---|---|---|---|---|---|
| U1 | 1 | CC1_IC | 5.5 | 6 | V | tusb321.abs_max_cc | PASS |  |
| U1 | 2 | CC2_IC | 5.5 | 6 | V | tusb321.abs_max_cc | PASS |  |
| U1 | 5 | Net-(U1-VBUS_DET) | 0.537 | 4 | V | tusb321.abs_max_vbus_det | PASS |  |
| U1 | 12 | VDD_U1 | 5.4 | 6 | V | tusb321.abs_max_vdd | PASS |  |
| U2 | 5 | +3V3 | 3.35 | 6.5 | V | sn74lvc1g04.abs_max_vcc | PASS |  |
| U2 | 2 | CC_OUT1_N | 5.5 | 6.5 | V | sn74lvc1g04.abs_max_vi | PASS |  |
| U2 | 4 | CC_OK_1A5 | 3.35 | 6.5 | V | sn74lvc1g04.abs_max_vo_hiz | PASS |  |
| U5 | 6 | VDD_U1 | 5.4 | 7 | V | tps3808g01.abs_max_vdd | PASS |  |
| U5 | 1 | HOLD_OK | 3.27 | 7 | V | tps3808g01.abs_max_reset_sense | PASS |  |
| U5 | 5 | SUP_SENSE | 0.554 | 7 | V | tps3808g01.abs_max_reset_sense | PASS |  |
| U7 | 1 3 | VBUS_IC | 5.5 | 7 | V | tps2553.abs_max_v_pins | PASS |  |
| U7 | 4 | FAULT_N | 3.35 | 7 | V | tps2553.abs_max_v_pins | PASS |  |
| U7 | 5 | ILIM | 5.5 | 7 | V | tps2553.abs_max_v_pins | PASS |  |
| U7 | 6 | +5V | 5.5 | 7 | V | tps2553.abs_max_v_pins | PASS |  |
| U8 | 1 3 | +5V | 5.5 | 6 | V | tlv75733p.abs_max_vin | PASS |  |
| U9 | 3 | +3V3 | 3.35 | 3.6 | V | esp32-c3-mini-1.abs_max_vdd33 | PASS |  |
| U11 | 5 | +5V | 5.5 | 7 | V | sn74ahct1g125.abs_max_vcc | PASS |  |
| U11 | 2 | LED_DATA | 3.35 | 7 | V | sn74ahct1g125.abs_max_vi | PASS |  |
| U16 | 1 10 | USB_DP | 3.6 | 5.5 | V | tpd4e05u06.vrwm | PASS |  |
| U16 | 2 9 | USB_DN | 3.6 | 5.5 | V | tpd4e05u06.vrwm | PASS |  |
| U16 | 4 7 | CC1 | 5.5 | 5.5 | V | tpd4e05u06.vrwm | PASS |  |
| U16 | 5 6 | CC2 | 5.5 | 5.5 | V | tpd4e05u06.vrwm | PASS |  |
| J1 | A4 A9 B4 B9 | VBUS | 5.5 | 48 | V | usb-c-receptacle.voltage_rating | PASS |  |
| D1 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D2 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D3 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D4 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D5 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D6 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D7 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D8 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D9 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D10 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D11 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D12 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D13 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D14 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D15 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D16 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D17 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D18 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D19 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D20 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D21 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D22 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D23 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D24 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D25 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D26 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D27 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D28 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D29 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D30 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D31 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D32 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D33 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D34 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D35 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| D36 | 4 | +5V | 5.5 | 5.3 | V | ws2812b-2020-v6.abs_max_vdd | FAIL |  |
| U1 | 7 | CC_OUT1_N | 5.5 | 5.1 | V | tusb321.abs_max_out (VDD + 0.3) | FAIL | zener at its minimum; R1 and R28 limit the current to about 8 uA |
| U9 | 5 | Net-(U9-GPIO2_(strap)) | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 8 | CHIP_EN | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 12 | Net-(U9-GPIO0) | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 16 | FAULT_N | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 19 | BUTTON | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 20 | HOLD_OK | 3.27 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 21 | LED_DATA | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 22 | Net-(U9-GPIO8_(strap)) | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 23 | Net-(U9-GPIO9_(boot)) | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 30 | UART_RXD | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| U9 | 31 | UART_TXD | 3.35 | 3.55 | V | esp32-c3-mini-1 VIH max (VDD + 0.3) | PASS |  |
| C1 | 1 2 | SUP_CT | 5.4 | 50 | V | GRM3195C1H683JA05D rated voltage | PASS |  |
| C10 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C11 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C12 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C13 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C14 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C15 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C16 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C17 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C18 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C19 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C2 | 1 2 | VBUS_IC | 5.5 | 16 | V | CL10A475KO8NNNC rated voltage | PASS |  |
| C20 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C21 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C22 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C23 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C26 | 1 2 | VDD_U1 | 5.4 | 16 | V | CL05B104KO5NNNC rated voltage | PASS |  |
| C3 | 1 2 | +5V | 5.5 | 25 | V | CL21A106KAYNNNE rated voltage | PASS |  |
| C33 | 1 2 | VDD_U1 | 5.4 | 16 | V | CL05B104KO5NNNC rated voltage | PASS |  |
| C34 | 1 2 | SUP_SENSE | 0.554 | 50 | V | 0402B102K500NT rated voltage | PASS |  |
| C35 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C36 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C37 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C38 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C39 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C40 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C41 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C42 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C43 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C44 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C45 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C46 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C47 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C48 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C49 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C5 | 1 2 | +5V | 5.5 | 16 | V | CL10A225KO8NNNC rated voltage | PASS |  |
| C50 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C51 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C52 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C53 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C54 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C55 | 1 2 | +3V3 | 3.35 | 16 | V | CL05B104KO5NNNC rated voltage | PASS |  |
| C56 | 1 2 | +3V3 | 3.35 | 16 | V | CL05B104KO5NNNC rated voltage | PASS |  |
| C6 | 1 2 | +3V3 | 3.35 | 10 | V | CL10A106KP8NNNC rated voltage | PASS |  |
| C60 | 1 2 | +5V | 5.5 | 16 | V | CL05B104KO5NNNC rated voltage | PASS |  |
| C7 | 1 2 | CHIP_EN | 3.35 | 25 | V | CL05A105KA5NQNC rated voltage | PASS |  |
| C8 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| C9 | 1 2 | +5V | 5.5 | 50 | V | CC0603KRX7R9BB104 rated voltage | PASS |  |
| R1 | 1 2 | VBUS_IC | 0.306 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R10 | 1 2 | LED_BUF | 92.6 | 62.5 | mW | 0402 rating, the smallest used | FAULT | over 62.5 mW only when the far end is shorted to ground |
| R11 | 1 2 | LED_DATA | 1.13 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R12 | 1 2 | BUTTON | 11.3 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R16 | 1 2 | +3V3 | 1.13 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R17 | 1 2 | +3V3 | 1.13 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R21 | 1 2 | VBUS_IC | 0.0344 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R23 | 1 2 | Net-(U9-GPIO0) | 1.13 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R24 | 1 2 | CC1 | 306 | 62.5 | mW | 0402 rating, the smallest used | FAULT | needs two faults: CC shorted to VBUS and the far end to ground (the source limits the CC current) |
| R25 | 1 2 | CC2 | 306 | 62.5 | mW | 0402 rating, the smallest used | FAULT | needs two faults: CC shorted to VBUS and the far end to ground (the source limits the CC current) |
| R26 | 1 2 | VBUS_IC | 0.0336 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R27 | 1 2 | SUP_SENSE | 0.00311 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R28 | 1 2 | VBUS_IC | 0.306 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R29 | 1 2 | HOLD_OK | 0.0718 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R6 | 1 2 | VDD_U1 | 0.295 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R8 | 1 2 | +3V3 | 0.113 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R9 | 1 2 | +3V3 | 1.13 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R_ILIM1 | 1 2 | ILIM | 1.87 | 62.5 | mW | 0402 rating, the smallest used | PASS |  |
| R_SU1 | 1 2 | VBUS_IC | 65 | 62.5 | mW | 0402 rating, the smallest used | FAULT | over 62.5 mW only when the far end is shorted to ground |
| R22 | 1 2 | VBUS_IC | 15.2 | 1e+03 | mW | RLM12FTCMR005 1 W | PASS |  |
| J1 | A4 A9 B4 B9 | VBUS | 1.72 | 5 | A | usb-c-receptacle.vbus_current_rating | PASS |  |
| U7 | 1 3 | VBUS_IC | 14 | 7 | V | tps2553.abs_max_v_pins | BENCH | plug-in ring, TC-217 (RISK-046) |
