# 32 -- LED data drive with a 2N7002 inverter instead of U11 (option B) (design doc)

- **Status:** Draft (2026-12-21). Not approved.
- **Date:** 2026-12-21  **Owner:** Ben Spoor
- **Area:** hw + sw (same revision as plans 31 and 33)
- **Requirements addressed:** HW-002 (**Draft**, so the owner approves the new text with this plan), SYS-001, SYS-011; SW-011 (the LED driver contract in `led_driver.h` cites SW-011 criterion 12), whose amendment is drafted in annex B.
- **EGM review record:** RV-042 (round 1, covers plans 31 to 33; `docs/reviews/RV-042-plans-31-33-goldfish.md`); readiness pass pending. Round 1 changed this plan: annex B.
- **Reserved IDs (one index, plan 31 section 8):** ADR-0042, RISK-068, software TC-114, hardware TC-337.
- **Source analysis:** `first-principles-fee-free-redesign-2026-12-21.md`, row B.

## 1. Problem definition

U11 (74AHCT1G125, Extended) lifts the 3.3 V data pin to a 5 V level for the 36 WS2812B-2020-V6 (USD 3.07 per order). An N-MOSFET with a pull-up to +5V does the same job with a Basic part. Out of scope: the LED supply and the series resistor value of the first LED (kept at about 330 ohm).

## 2. Constraints and assumptions

| # | Statement | Kind | Closing |
|---|---|---|---|
| B1 | The fitted LED WS2812B-2020-V6 has VIH = 0.55 x VDD (2.75 V at 5.0 V, 3.03 V at 5.5 V) and the processor guarantees VOH >= 2.64 V at 3.3 V (`hw/evidence/parts/ws2812b-2020-v6.yaml` line 123, `esp32-c3-mini-1.yaml` line 382). The 0.7 x VDD figure belongs to the other family file `ws2812b.yaml`, not to the fitted part (plan 28 section 4.3 says the same). | Evidence (one reader) | P1 second reader |
| B2 | A pull-up of 1 kohm to +5V, drain of a 2N7002 and 330 ohm series give a rise time far below the 1.25 us bit period. | Analysis | script `hw/sim/scripts/led_data_edges.py` (S1) |
| B3 | The 2N7002 turns on from a 3.3 V pin with margin at the worst case. **Not shown yet:** the repo evidence file `hw/evidence/parts/2n7002.yaml` is the generic Microchip DS20005797A (VGS(th) 1 to 2.5 V; RDS(on) only at 5 V and 10 V, none at 3.3 V). The part to buy, C8545, is probably from another maker with other limits (the file says so). With VOH >= 2.64 V and VGS(th) up to 2.5 V the worst-case overdrive is about 0.14 V. | **Open, high risk** | P1: read the maker's datasheet of C8545 (maker and MPN into `sourcing/avl/`); S1: worst-case VGS calculation; if the overdrive is too small, 2N7002K (lower threshold, Promotional) or a different part becomes the default (Q2) |
| B4 | At boot the gate has a 10 kohm pull-up to 3V3, so the transistor is on and the data line is **low** (idle, same as the pull-down of HW-002). | Design | simulation + bench |
| B5 | Output is inverted: firmware must invert the RMT output. | Design | unit test |

**Challenge.** (a) Saving USD 3.07 plus the buffer part cost for a stage that touches all 36 LEDs. A marginal waveform shows as flicker, which the owner sees only at the bench (TC missing today). (b) With +5V up before 3V3 (cable plug-in ramp) the gate floats for a few ms and the pull-up drives the line high; WS2812B read a long high as no data, not a latch of random colour, but this is **not verified** (question Q1). (c) The 74AHCT1G125 also isolates a powered-off processor; the inverter does not (leakage path: gate pull-up to 3V3 only; no back-feed into the processor since the gate is the only connection).

## 3. Alternatives considered

| Option | Verdict |
|---|---|
| 0 Keep U11 | Works, reviewed; USD 3.07 more |
| 1 Drive the LED directly at 3.3 V (spike 7.3 of HW-002) | **Premise corrected.** With VIH = 0.55 x VDD a typical 3.3 V passes, but the guaranteed VOH of 2.64 V is below 2.75 V at 5.0 V and below 3.03 V at 5.5 V: no worst-case margin. It is the cheapest option (no part); re-open only if the owner accepts a typical-value argument or a lower LED supply (Q3). |
| 2 2N7002 inverter (this plan) | Recommended; 2N7002K (C22379475, Promotional) is an alternative with ESD protected gate |
| 3 Two-transistor non-inverting stage | Two parts, no benefit over firmware inversion |

ADR needed: **ADR-0042** (alternatives above; short).

## 4. Technical plan

Net `LED_DATA` (GPIO7, today the processor side of U11, with the pull-down R11 which is removed) goes to the gate through a series resistor of 100 ohm (limits ringing; value confirmed by the edge script), gate pull-up 10 kohm to 3V3, drain `LED_BUF` with a 1 kohm pull-up to +5V and 330 ohm series to the first LED (R existing), source GND. Firmware, **one mechanism**: the waveform builder emits the inverted levels itself (the symbol table has the pin **low** for the LED's high time, the pin **high** when idle); the RMT `invert_out` flag is **not** used, so the signal cannot be inverted twice. Polarities: at GPIO7 the line idles high (MOSFET on) and a bit is a low pulse (T0H 220 to 380 ns, T1H 580 ns to 1 us); at the LED DIN the line idles low and a bit is a high pulse (the LED datasheet shape).

## 5. Detailed implementation plan

- **P1** Read the maker datasheet of the real C8545 and of C22379475 (2N7002K); enter in `hw/evidence`; read the ESP32-C3 reset state of GPIO7 (also MTDO) and check that Zephyr v4.5.0 (`sw/west.yml`) has no need for RMT inversion (section 4); write the dated sourcing snapshot (class, stock, maker, MPN).
- **S1** `hw/sim/scripts/led_data_edges.py` + `test_led_data_edges.py` (RC rise and fall at 800 kHz, worst case Rds(on), pull-up and C load; threshold 3.5 V and 1.5 V; margin report).
- **S2** Firmware. There is no RMT driver in the tree: `sw/app/src/led_driver.h` declares `led_driver_send(const struct led_rgb *frame, uint16_t n_led)` and only `led_driver_stub.c` exists. This plan therefore (a) adds to `led_driver.h` the contract "the output stage inverts: the driver emits the inverted waveform and holds the pin high when idle", (b) adds a pure waveform builder `led_driver_build_symbols()` in a new `sw/app/src/led_driver_levels.c` (and its declaration in `led_driver.h`) that turns frame bytes into (level, duration) symbols with the inversion above, with a host test in `sw/app/tests/led_out/` (TC-114: exact symbol table for 0x00, 0xFF, 0xA5; idle level; a non-inverted table must fail the test) and the choke-point script `scripts/check_led_choke_point.py` and the CMake file extended for the new file, and (c) leaves the RMT `invert_out` use to the plan of the real driver. No real driver is written here.
- **H1** `hw/kicad/gen/layout_full.py`: remove U11 and R11 and its decoupling (C of U11), add Q_LED (2N7002 SOT-23), R_GATE (100 ohm), R_GPU (10 k), R_PU (1 k); records in `sourcing/avl/` (C8545 Basic; the removal of U11 changes its record).
- **H2** Hand routing with plans 31 and 33.

## 6. Test and verification plan

| # | What | Tool | Pass | Run? |
|---|---|---|---|---|
| 1 | Edge analysis, both polarities, Rds(on) max, 85 degC | `led_data_edges.py` | VIH 2.75 V (3.03 V at the highest supply) and VIL from the V6 evidence file, each with a margin of at least [0.3] V (owner confirms the value); T0H 220 to 380 ns, T1H 580 ns to 1 us, T0L and T1L 580 ns to 1 us (V6 evidence, Data Transfer Time) met with the edges of the stage | no |
| 2 | Inverted symbol table, idle high at the pin (TC-114) | ztest | exact symbol table; negative case fails | no |
| 3 | Bench: scope at the first LED, 3 boards, 25 degC, full ring white and a gradient | scope | no corrupt frame in 60 s; pulse widths in the datasheet window. **Blocked until a real LED driver exists** (only the stub is in the tree); until then HW-002 is verified by rows 1, 2 and 5 only and is **not** marked verified | no |
| 4 | Power-up order, every combination of annex B table (+5V and 3V3 up and down, GPIO7 high-Z or driven) | scope | the DIN level of the table; after power-up an all-zero frame is sent within [X] ms and no LED shows a colour before it (X to be set from the LED reset time in `ws2812b-2020-v6.yaml`); blocked like row 3 | no |
| 5 | Netlist/BOM test | pytest in `hw/kicad/tests/test_layout_full.py` | U11, R11 and C60 gone, Q_LED and its resistors present, nets `LED_DATA` and `LED_BUF` as in annex B | no |

## 7. Risks and open questions

Waveform margin (signal margin (new RISK number at approval; decisive: bench row 3)); LED level uncertainty until P1 (B1); powered-down behaviour (c). Q1 accept the +5V-before-3V3 line-high window if bench row 4 shows no effect? Q2 2N7002 (Basic) or 2N7002K (Promotional, protected gate, same fee)? Q3 re-open direct drive (alternative 1)? Current: the pull-up draws 5 mA from +5V while the line is low (5 V / 1 kohm); it goes into the power budget at S1 (not yet in `power-budgets.json`).

## 8. Rollout / rollback and traceability

HW-002 verification method becomes "Analysis and Test"; criteria: the schematic shows the stage and its values; simulation row 1 replaces "spike 7.3". Mapping: row 1 to TC-202 (the analysis part, kept) and rows 3 and 4 to TC-337 (the bench part), row 2 to TC-114, row 5 to a netlist test named in the commit. New: ADR-0042, RISK-068, TC-114, TC-337; RV-042. Amended: HW-002 (new statement: "...through an N-channel MOSFET stage with a pull-up to the LED supply and a series resistor of about [330] ohm near the first LED, the processor output inverted, and a pull-up on the gate so the line is low at reset"). Rollback: option 0 as a revert of H1. CHANGELOG at S2 and at H2.

## Annex B -- round 1 findings and resolutions (2026-12-21)

| Finding (reviewer) | Resolution |
|---|---|
| 1 Gate drive margin; Rds(on) unknown at 3.3 V | Open and named high risk (B3). S1 computes VGS worst case (VOH minus the drop over R_GATE, 3V3 minimum, VGS(th) maximum at low temperature) and VOL = Rds(on) x 5 mA with the **5 V** Rds(on) of the maker datasheet, marked as not valid at 3.3 V. If the overdrive is under [0.5] V the default becomes the 2N7002K or the plan stops. |
| 2 Datasheet "not read" is wrong | Fixed: the generic file exists; the real gap is the maker of C8545 (B3, P1). |
| 3 Double inversion | Fixed: one mechanism (section 4). |
| 4 Rows 3 and 4 cannot run | Fixed: stated as blocked; HW-002 is not marked verified from rows 1, 2, 5. The real LED driver is delivered by SW-011 criterion 12 in a plan that does not yet exist; owner question Q4. |
| 5 Power-up states | Fixed as the table below; the effect of a long high on the LED is **not verified** and is bench row 4. |
| 6 Pulse widths with asymmetric edges | Fixed in S1: high-pulse change from the 1 kohm pull-up rise (5 V, assumed DIN capacitance of the LED and trace, marked as assumed if the datasheet has none) against T0H 220 to 380 ns and T1H 580 ns to 1 us; the firmware symbol table carries a timing shift derived from it. |
| 7 5 mA load | Fixed: combined power-budget step P3 of plan 31; if the budget is tight the pull-up is raised (2.2 to 4.7 kohm) against edge speed. |
| 8 Verification methods and TC mapping | Fixed in section 8. |
| 9 Margins: VIL and VOL, B1 moot | Fixed: B1 now only supports the statement that VIH is not the limit (DIN is pulled to 5 V); row 1 checks VIL 0.7 V absolute and VOL with a margin of [0.3] V proposed. |
| 10 HW-002 text and SW ID | Fixed below (proposed text; owner approves). |
| 11 ADR weight and numbers | The ADR (write-adr) scores: cost per order (fee and part), worst-case margin, firmware change, power-up behaviour, part count. Direct drive (alt 1) is scored with the guaranteed VOH (Q3). ADR number reserved. |
| 12 H1 omissions | Fixed: H1 also touches `C60` (U11 decoupling), `TP4` (stays on the LED side net `LED_BUF`, decision at H1 recorded in the commit), the caption at `layout_full.py` line 577, `hw/kicad/gen/part_functions.py` (R11, U11 entries), tests naming U11; net names are the stored ones: `LED_DATA` (GPIO7 side, today U11 pin 2, R11, TP4) and `LED_BUF` (LED side, today U11 pin 4 and R10 pin 1); no rename. The MOSFET gate is on `LED_DATA` (through R_GATE if kept), the drain is `LED_BUF`; TP4 stays on `LED_DATA` (GPIO7 side) and a second test point on `LED_BUF` is decided at H1. R10 (330 ohm) is the existing series resistor. |
| 13 Sourcing record and decision | Fixed: AVL record for the MOSFET (maker, MPN, order number, class, date) and change of the U11 record; removing U11 for a fee reason is an owner decision under HW-026 and HW-028, separate from approving this plan (Q5). |
| 14 Rail combinations | Table below. |
| 15 R_GATE and GPIO7 | R_GATE is for damping and ESD only (Ciss 50 pF, tau about 5 ns, so little damping); S1 decides keep or drop. GPIO7 is also MTDO (JTAG); P1 checks that the shipped configuration does not use it. |
| 16 Test naming and scripts | Fixed in S2 and row 5. |
| 17 Wording | Tidied (series resistor stays 330 ohm, in scope as a value of the existing R10 only). |

**Power-up table (to be confirmed at bench row 4; first entries are reasoning, not measurement).**

| +5V | 3V3 | GPIO7 | Gate | MOSFET | DIN |
|---|---|---|---|---|---|
| up | up | driven high (idle) | high | on | low (idle) |
| up | up | high-Z (reset, ROM boot) | 10 k to 3V3 high | on | low |
| up | down | none | low | off | **5 V high** (long high; effect on the LED not verified) |
| down | up | any | high | on | low through a dead rail (harmless) |
| partly collapsed (LED supply sag) | held up | any | high | on | pull-up follows the sag; the LED input limit is VDD + 0.7 V, so DIN cannot exceed it |

**Proposed text (owner approves).**
- HW-002 statement: "The LED data line shall pass from the processor through an N-channel MOSFET stage with a pull-up to the LED supply and a series resistor of about [330] ohm near the first LED; the processor output is inverted; a pull-up on the gate holds the data line low while the processor is in reset or not powered."
- HW-002 rationale: "The fitted LED has VIH 0.55 x VDD and the processor guarantees VOH 2.64 V at 3.3 V, which is below 2.75 V at 5.0 V; the stage gives a full 5 V level with a part that carries no feeder fee."
- HW-002 criteria: (1) the schematic shows the parts and values; (2) the simulation shows VIH, VIL (0.7 V absolute), T0H, T1H, T0L, T1L inside the LED windows at minimum supply and the highest temperature; (3) the bench record of TC-337 once a driver exists.
- SW-011 amendment: "The LED driver contract is: the output stage inverts; the driver emits low pulses and holds the pin high when idle (`led_driver.h`)."

**Open owner questions after round 1:** Q1 accept the long-high window with 3V3 down (power-up table)? Q2 part: 2N7002 (Basic) or 2N7002K, decided by the S1 margin. Q3 direct drive stays rejected on the guaranteed VOH? Q4 who delivers the real LED driver and when (rows 3 and 4 wait for it)? Q5 owner decision under HW-026 and HW-028 for the U11 removal.
