# 41 -- ESP32-C6 and orientation sensor in one board change (design doc)

- **Status:** Draft
- **Date:** 2027-01-01  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** hw and sw
- **Requirements addressed:** HW-004, HW-006, HW-007, HW-011, HW-025, HW-026, SW-005, SW-009, SW-011, SW-037, SYS-020, SYS-023, SYS-047 (Draft)
- **Requirement texts to approve with this plan:** [annex](41-annex-requirement-drafts.md)
- **EGM review record:** RV-056
- **Decision records:** ADR-0053 (Accepted), ADR-0040 (Accepted, on the branch of pull request 30)
- **Owner decisions:** D137 to D143
- **Replaces:** steps 4 to 7 of plan 30 (orientation sensor). Its steps 0 to 2 are done and their results are used here

## 1. Problem definition
The board gets the ESP32-C6-MINI-1 in the place of the ESP32-C3-MINI-1 (ADR-0053). The orientation sensor of HW-011 also changes the schematic and the copper near the module. The owner wants both in one change (D139), so the board is routed again once.

**Result of this plan:** a stored board and a firmware for it that passed all checks without hardware, and a test procedure for the first boards.

**Out of scope:**
- The order itself. It needs its own approval, with price and stock of that day.
- The LED driver for the ring. The firmware has only a stand-in and a driver for one LED of the development kit. **Without this driver the first board shows no light.** It needs its own plan, ready before the first boards arrive.
- The firmware that reads the sensor (SYS-047). The board carries the sensor; the software follows.
- eFuses, secure boot, 8 MB of flash, 802.15.4 and Bluetooth.

## 2. Constraints, facts and assumptions
- C1: no eFuse is written (owner rule). No C6 kit is bought (D137), so nothing in this plan runs on a C6 chip.
- C2: CAD changes only through scripts. The owner sees the placement before the board is stored (D141).
- C3: the C3 build and its tests stay until a C6 board passed the procedure of section 6.4 (ADR-0053).
- F1: the 53 pads of both modules have the same number, place and size (KiCad library against our footprint).
- F2: the ESP32-C6-MINI-1 has no GPIO10 and no GPIO11. Pads 4, 7, 21 and 32 to 35 have no connection (datasheet v1.5, table 3-1).
- F3: start-up pins of the C6 are GPIO4, 5, 8, 9 and 15. GPIO2 is not one of them (datasheet, chapter 4).
- F4: peak current at 3.3 V: 382 mA with 802.11b at 20.5 dBm, 316 mA with 802.11g 54 Mbit/s at 19.0 dBm, 295 mA with 802.11n MCS7 at 18.0 dBm (table 6-4). Processor: at most 38 mA (table 6-7).
- F5: 802.11g at 6 Mbit/s sends with 19.5 dBm (table 7-2), and table 6-4 has no current for it. **So 802.11b off alone is not proof of 316 mA.**
- F6: `esp_wifi_config_11b_rate()` works only between init and start of the radio. `esp_wifi_set_max_tx_power()` works while the radio runs. Value 72 is 18 dBm.
- F7: pull request 30 conflicts with main in 8 files. Main now uses R30, R31, R32, C61, TP15 and TP16 for other parts.
- F8: at the old sensor place, pad 2 of the sensor could not reach +3V3 (journal of 2026-12-22 on the branch).
- A1: at 18 dBm no mode takes more than 316 mA. To be measured on the first board.
- A2: the KiCad footprint of the C6 module agrees with the drawing in the datasheet. Step 0 checks this.

## 3. Alternatives considered
1. **One change (chosen, D139).** The board is routed once. Con: the order waits for both, and a fault is harder to place.
2. **C6 first, sensor later.** Smaller steps. Con: two routings, and the second one disturbs a checked board.
3. **C6 with the sensor parts not fitted.** The place is there, and the parts can be left out at the order. This stays possible with alternative 1, and is the fallback when the sensor has no stock.
4. **Do nothing.** The C3 has 2 % of its static RAM free.

For the power rule:
- **a. 802.11b off and 18 dBm at 500 mA (chosen, D138).**
- **b. Only 18 dBm.** It works at once, without a restart of Wi-Fi, and keeps the slowest speed for a long distance. The datasheet gives no current for 802.11b at 18 dBm. If the first board shows at most 316 mA, the assistant proposes b, because it is simpler.

## 4. Technical plan

### 4.1 Pins
| Signal | C3: GPIO (pad) | C6: GPIO (pad) | Note |
|---|---|---|---|
| +3V3, EN | (3), (8) | (3), (8) | same |
| CC_IO_N | 0 (12) | 0 (12) | same |
| I2C_SCL | 1 (13) | 1 (13) | same as in plan 30 |
| ORI_INT1 | 3 (6) | 3 (6) | now through a resistor |
| I2C_SDA | 4 (18) | 6 (15) | pad 18 is USB now, and GPIO4 is a start-up pin |
| FAULT_IO | 10 (16) | 7 (16) | same pad |
| USB_DN, USB_DP | 18 (26), 19 (27) | 12 (17), 13 (18) | fixed by the chip |
| BUTTON | 5 (19) | 14 (19) | same pad |
| LED_DATA | 7 (21) | 18 (24) | pad 21 has no connection |
| HOLD_IO | 6 (20) | 19 (25) | pad 20 is GPIO15, a start-up pin |
| Pull-up R17, BOOT | 8 (22), 9 (23) | 8 (22), 9 (23) | same |
| UART_RXD, UART_TXD | 20 (30), 21 (31) | 17 (30), 16 (31) | same pads |
| Pull-up R16 | 2 (5) | none | R16 goes: GPIO2 is not a start-up pin |

Not connected on the C6: GPIO2, 4, 5, 15, 20, 21, 22 and 23. The firmware makes them inputs with the internal pull-down.

### 4.2 Sensor
As plan 30, sections 4.1 to 4.5, with these changes:
- New references, because of F7: pull-ups **R33** (SDA) and **R34** (SCL) of 4.7 kohm, decoupling **C62** (100 nF, VDD), **C63** (10 uF, VDD) and **C64** (100 nF, VDD_IO), test points **TP17** (SDA), **TP18** (SCL) and **TP19** (ORI_INT1). U17 stays.
- **R35 of 1 kohm** in series between INT1 (net ORI_INT1) and GPIO3 (net ORI_IO) (D142). Largest current into an unpowered side: 3.3 V / 1 kohm = 3.3 mA.
- The centre of U17 can move (D141). Its direction stays: X axis from the ring centre to the LED at chain position 1, Z normal to the board, top side (D111).

### 4.3 Power rule
The LED budget is the total limit minus (radio peak + processor) x 1.2. All values are calculated.

| Source | Total limit | Radio | Without the LEDs | LED budget |
|---|---|---|---|---|
| 500 mA, unknown or not valid | 500 mA | LOW: 802.11b off, at most 18 dBm | 424.8 mA | **75 200 uA** (D140) |
| 500 mA, LOW not yet reached | 500 mA | FULL | 504.0 mA | **0** |
| 1.5 A or more, HIGH_LOCKED | 850 mA | FULL | 504.0 mA | 346 000 uA |
| HIGH (locked until TC-213) | 1350 mA | FULL | 504.0 mA | 846 000 uA |

- The radio follows the **source reading** of SW-005, not the cap. During an update the cap is DEFAULT, but a source of 1.5 A still permits FULL.
- **Start:** the Wi-Fi thread waits for the first stable reading, at most 1 s. Without one it starts in LOW.
- **Source falls:** the cap goes to DEFAULT with budget 0 within 100 ms (SW-009). The Wi-Fi thread sets 18 dBm at once, stops the radio, switches 802.11b off and starts again. When the radio is stopped or in LOW, the budget becomes 75 200 uA.
- **Source rises:** the LEDs get the higher budget at once. The radio stays in LOW until its next start for another reason.
- **Failure:** when a call to limit the radio fails, the firmware stops the radio. When this fails also, the device restarts.
- **Limit of the protection:** the LEDs take up to 43 mA even when they are dark (assumed). Until the radio is in LOW, the load can be 547 mA for a short time. The time is measured on the first board.

### 4.4 Software structure
- `sw/app/src/wifi/radio_power.c/.h` (new), without Zephyr calls: the decision. `wifi_radio_esp.c` does the calls.
- `power_cap.c` gets one more input: "the radio is in LOW or off". The output is the budget of section 4.3.
- The board files of the trial (branch `spike/esp32c6-build`, commit 1f9a2e44) are the base. They get the pins of 4.1.
- C3 and C6 share all other code. The C3 image keeps its budgets: it is for the development kit only.

### 4.5 Board
- Module footprint `CUSTOM:ESP32-C6-MINI-1`, made by script from the KiCad library as now for the C3. DEV-004 (overlap with four LEDs, hook area) stays as it is; its count must not rise.
- The USB pair goes to pads 17 and 18, on the side of the module that looks at the board centre. The button SW1 is in the direct line, so the pair goes around it. HW-025 and the vendor rule of 90 ohm stay.
- Pads 26 and 27 are free after this, which gives room for HOLD_IO.
- The sensor stays out of the antenna area (HW-005) and away from LED_DATA and the USB pair.

### 4.6 Non-functional
- **Testability:** UART, BOOT, EN, I2C and the interrupt have test points. Each can be reached on the assembled board.
- **Repair:** the download mode starts with BOOT low and EN pulsed, over USB or UART.
- **Security:** no change of the update or the login. No eFuse.
- **Regulation:** another radio module needs its own certificates in the technical file. The regulatory check is step 8.
- **Heat:** the average current matters, not the peak. `regulator_heat.py` runs again with the values of the C6.

## 5. Detailed implementation plan

| Step | Work | Files | Gate before the step |
|---|---|---|---|
| 0 | Facts: claims for the C6 module with page and quote, read by a second reader; the state of each used pin at reset; the footprint against the drawing. Sourcing snapshot and records for the module (N4, H4), the sensor, its alternate, 4.7 kohm and 1 kohm | `hw/evidence/parts/esp32-c6-mini-1.yaml`, `sourcing/avl/`, `sourcing/snapshots/` | plan approved |
| 1 | Merge main into the branch of pull request 30, with the references of 4.2. The stored board does not change yet | the 8 files of F7 | 0 |
| 2 | Requirements of the annex into `docs/requirements/`, budget table and its script | `docs/verification/power-budgets.json`, `hw/sim/scripts/power_budget.py` | plan approved |
| 3 | C6 in the software: board files, the three C3 parts, budgets for each chip, size and QEMU checks in CI | `sw/app/boards/`, `sw/app/Kconfig.lumnal`, `sw/app/src/{power_cap_hw,restart_hw,stack_guard}.c`, `scripts/sim_target.sh`, `scripts/check_wifi_image.py`, `scripts/check_power_budgets.py` | 2 |
| 4 | `flash_board.sh` for both chips. C6: ROM functions 0x40000804 and 0x4000080c, registers 0x600b09cc and 0x600b09d4. The chip comes from the build, and the script refuses when the board has another chip | `scripts/flash_board.sh`, `scripts/tests/test_flash_board.py` | 3 |
| 5 | Power rule of 4.3 | `sw/app/src/wifi/`, `sw/app/src/power_cap*`, `sw/app/tests/radio_power/` (new) | 2 |
| 6 | Schematic: module, pins of 4.1, sensor of 4.2, R35. Analyses again: bus, back-drive, regulator heat, supply margin | `hw/kicad/gen/layout_full.py`, `part_functions.py`, `custom_fp.py`, `hw/sim/scripts/` | 0, 1, 2 |
| 7 | Placement: search the sensor place together with a test of the escapes of all its pads. **Pictures to the owner.** Then routing, finishing and all gates. Store the board after the word of the owner | `hw/kicad/hand/`, `hw/kicad/gen/pcb_usb_pair.py`, `hw/kicad/board/` | 6 |
| 8 | Documents: READMEs, diagrams, blocks, site pages, technical file, regulatory check, journal, procedure of 6.4 | `docs/`, `hw/kicad/board/README.md` | 7 |

Steps 3 to 5 and step 6 do not depend on each other. Each step is one pull request, except 1, 6 and 7: these are together in pull request 30, because the sourcing check needs the stored schematic.

**Interfaces of step 5:**
```c
enum radio_mode { RADIO_MODE_LOW, RADIO_MODE_FULL };
enum radio_action { RADIO_KEEP, RADIO_START_LOW, RADIO_START_FULL, RADIO_RESTART_LOW };
struct radio_power { enum radio_mode mode; bool running; bool pending_low; };
/* source_high: stable and valid reading of 1.5 A or more; start: the radio starts for another reason */
enum radio_action radio_power_step(struct radio_power *r, bool source_high, bool start);
bool radio_power_is_low(const struct radio_power *r); /* LOW is active, or the radio is off */
void power_cap_set_radio_low(struct power_cap *pc, bool low);
```

## 6. Test and verification plan

### 6.1 Software, on the PC
| Test | Pass |
|---|---|
| U1 `radio_power`: each source, start, fall, rise, unknown, fall during a restart | The actions of 4.3. Line and branch coverage 100 % |
| U2 `power_cap`: budget for each source and radio state | The table of 4.3. Never above 0 at 500 mA while the radio is in FULL |
| U3 Calls of the radio fail, each one alone | The radio stops, or the device restarts |
| U4 Pins: each used and unused GPIO of 4.1 from the devicetree of the C6 | Same as the netlist of step 6. One script compares both |
| U5 `flash_board.sh` with false images for both chips | Each eFuse write function and register is found. Another chip is refused |
| U6 Mutants for the new files | All killed |
| U7 Simulation with a source that falls and rises while a person uses the page | The page comes back. No LED frame above the budget |

### 6.2 Image of the C6, in CI
Build with and without Wi-Fi; static RAM at most 410 000 bytes; signed file at most 1 376 256 bytes; no eFuse write; start in QEMU for 20 s with the stack guard. QEMU has no Wi-Fi and no random numbers for this chip, and the report says so.

### 6.3 Board, without hardware
| Check | Pass |
|---|---|
| H1 Netlist tests: pins of 4.1, sensor nets, straps, R16 gone, no other net changed | All pass |
| H2 ERC, strict DRC, quality gate | No new finding. DEV-004 count not higher |
| H3 HW-025 and equal length of the USB pair | 0 points without ground |
| H4 Power check and ampacity at the new peak | Limits of HW-018 |
| H5 Supply margin: (382 + 38 + 5) mA x 1.5 = 638 mA | Below the 1000 mA of the regulator |
| H6 Regulator heat with the values of the C6 | Junction at most 110 degC in the cases "push" and "poll" |
| H7 Antenna area with the sensor | No conflict |
| H8 Each part has a record; stock and price read on a live page | Sensor at most EUR 1.00 at 10 pieces (D143) |

### 6.4 First boards (procedure now, run after an order)
1. Visual check, resistance of +5V and +3V3 to ground, then a supply with a limit of 200 mA.
2. ROM text on the UART, chip and revision read, **no eFuse command**.
3. Flash over USB. Repeat with the UART.
4. Pins: each input and output of 4.1.
5. Peak current at 5 V in LOW and in FULL, with each speed. Time from the fall of the source to LOW.
6. Wi-Fi procedure of plan 39, TLS, setup network, lowest free heap.
7. Updates B1 to B5 of plan 40.
8. Sensor: address 0x18, direction in 12 positions (TC-211).

**Stop rule:** when step 1, 2 or 3 fails on two boards, no more boards get power before the cause is known.

## 7. Risks and open questions
| Risk | Answer |
|---|---|
| The first C6 is on our own board (RISK-076) | Small lot, repair over two paths, the C3 kit for the shared code, procedure 6.4 |
| The USB pair finds no good way around the button | Step 7 starts with the pair. If it fails, the owner gets pictures and options before other work |
| The sensor again finds no place | The search includes the escapes. Fallback: alternative 3, without the parts |
| LOW takes more current than 316 mA (A1) | Measured in 6.4. Fallback: a lower transmit limit, or the old budget |
| LOW gives too little range | Measured at the place of the owner. Fallback: alternative b |
| No stock of the module in the 4 MB versions | Two versions in the records (N4 and H4). Checked again on the day of an order |
| A changed pin in the schematic but not in the firmware | Test U4 compares both |

**Open for the owner:** approval of this plan and of the annex; the size of the first lot, at the order.

## 8. Rollout, rollback and traceability
- **Rollback of the board:** the stored board of the C3 stays in git and gets a tag before step 7. It is restored from git, not generated again.
- **Rollback of the software:** each step is one pull request. The C3 image does not change its behaviour.
- **IDs:** ADR-0053, ADR-0040, HW-011, SW-009, SW-011, SW-045 (new), TC-407 (new), TC-211, RISK-004, RISK-076.
