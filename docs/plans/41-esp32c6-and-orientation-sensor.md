# 41 -- ESP32-C6 and orientation sensor in one board change (design doc)

- **Status:** Approved by the owner on 2027-01-01 (D145, revision 5)
- **Date:** 2027-01-01  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** hw and sw
- **Requirements addressed:** HW-005, HW-006, HW-011, HW-025, HW-026, SW-005, SW-007, SW-009, SW-011, SW-024, SW-036, SW-037, SW-040, SYS-020, SYS-023. It also respects the drafts HW-004, HW-007 and SYS-047; nothing is built on them alone
- **Requirement texts to approve with this plan:** [annex](41-annex-requirement-drafts.md)
- **EGM review record:** RV-056
- **Decision records:** ADR-0053 (Accepted), the decision for the sensor part (Accepted, on the branch of pull request 30; its number ADR-0040 is used on main for the flow engine, so it becomes ADR-0055 in step 6)
- **Owner decisions:** D137 to D146. D109 and D111 in this plan are those of `docs/journal/2026-12-18-hw-011-approval.md` on the branch; main has other decisions with these numbers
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
- C3: the C3 build and its tests stay until a C6 board passed the procedure of section 6.5 (ADR-0053).
- F1: the land pattern drawings of both modules have the same dimensions (C6 datasheet v1.5, figure 11-1, page 44; C3 datasheet v2.3, figure 11-1, page 38). The earlier check of the trial report compared our footprint with the KiCad footprint that it is made from, so it was no evidence.
- F2: the ESP32-C6-MINI-1 has no GPIO10 and no GPIO11. Pads 4, 7, 21 and 32 to 35 have no connection (datasheet v1.5, table 3-1).
- F3: start-up pins of the C6 are GPIO4, 5, 8, 9 and 15. GPIO2 is not one of them (datasheet, chapter 4).
- F4: peak current at 3.3 V: 382 mA with 802.11b at 20.5 dBm, 316 mA with 802.11g 54 Mbit/s at 19.0 dBm, 295 mA with 802.11n MCS7 at 18.0 dBm (table 6-4). Processor: at most 38 mA (table 6-7).
- F5: 802.11g at 6 Mbit/s sends with 19.5 dBm (table 7-2), and table 6-4 has no current for it. **So 802.11b off alone is not proof of 316 mA.**
- F6: `esp_wifi_config_11b_rate()` is for the time between init and start, and for one interface. `esp_wifi_set_max_tx_power()` works only after the start. Value 72 is 18 dBm.
- F9: the Wi-Fi driver of Zephyr starts the library before `main`, without an interface, so nothing is sent then. Each scan, join and access point calls start again (`esp_wifi_drv.c`, lines 1606, 1850, 1980, 2020, 2522).
- F10: the first scan can come from the main thread, when the device makes its identity (`app_start.c`).
- F11: during an update and in its trial, the firmware holds the cap at DEFAULT. `power_cap_step()` then does not look at the source.
- F7: pull request 30 (commit 8572eb81) conflicts with main in 12 files. Main now uses R30, R31, R32, C61, TP15 and TP16 for other parts.
- F8: at the old sensor place, pad 2 of the sensor could not reach +3V3 (journal of 2026-12-22 on the branch).
- A1: at 18 dBm no mode takes more than 316 mA. To be measured on the first board.
- A2: the calls of F6 keep their effect over a new start, scan, join and access point. **Step 1 tests this on the C3 kit**, because the library has the same calls there.
- A3: a charger stays the same while Lumnal is installed. It rarely gets weaker in use (owner, D144).

## 3. Alternatives considered
1. **One change (chosen, D139).** The board is routed once. Con: the order waits for both, and a fault is harder to place.
2. **C6 first, sensor later.** Smaller steps. Con: two routings, and the second one disturbs a checked board.
3. **C6 with the sensor parts not fitted.** The place is there, and the parts can be left out at the order. This stays possible with alternative 1, and is the fallback when the sensor has no stock.
4. **Do nothing.** The C3 has 2 % of its static RAM free.

For the power rule:
- **a. Limited at 500 mA, full from 1.5 A, chosen one time at the start (chosen, D138 and D144).** A weaker charger gives one restart.
- **b. Limited on each charger.** The simplest rule, without a restart and without the short overload of 4.3. Con: less range on a strong charger. The owner did not choose it.
- **c. Change the mode while Wi-Fi runs (draft 1).** Rejected after the review: it breaks the setup network, a scan or an update, and it needs a state for each of them.
- **d. Only 18 dBm, with the 802.11b rates.** The datasheet gives no current for this. If the first board shows at most 316 mA, the assistant proposes it in place of the limited mode.

## 4. Technical plan

### 4.1 Pins
| Signal | C3: GPIO (pad) | C6: GPIO (pad) | Note |
|---|---|---|---|
| +3V3, EN | (3), (8) | (3), (8) | same |
| CC_IO_N | 0 (12) | 0 (12) | same |
| I2C_SCL | 1 (13) | 1 (13) | same as in plan 30 |
| ORI_INT1 | 3 (6) | 3 (6) | now through a resistor |
| I2C_SDA | 4 (18) | 6 (15) | pad 18 is USB now, and GPIO4 is a start-up pin |
| FAULT_IO | 10 (16) | 7 (16) | same pad; an input only, never an output |
| USB_DN, USB_DP | 18 (26), 19 (27) | 12 (17), 13 (18) | fixed by the chip |
| BUTTON | 5 (19) | 14 (19) | same pad |
| LED_DATA | 7 (21) | 18 (24) | pad 21 has no connection |
| HOLD_IO | 6 (20) | 19 (25) | pad 20 is GPIO15, a start-up pin |
| Pull-up R17, BOOT | 8 (22), 9 (23) | 8 (22), 9 (23) | same |
| UART_RXD, UART_TXD | 20 (30), 21 (31) | 17 (30), 16 (31) | same pads |
| Pull-up R16 | 2 (5) | none | R16 goes: GPIO2 is not a start-up pin |

**Result of step 0 (`docs/verification/reports/esp32-c6-facts.md`):** GPIO18 and GPIO19 have a pull-up at reset. HOLD_IO has no problem. For LED_DATA the margin with R11 = 10 kohm is small, so **R11 becomes 4.7 kohm** in step 7 (proposal, for the owner to accept with this change).

Not connected on the C6: GPIO2, 4, 5, 15, 20, 21, 22 and 23. The firmware makes them inputs with the internal pull-down. GPIO3, 16 and 17 also get the pull-down; GPIO3 keeps it until the sensor firmware exists, so the pin does not float when the sensor is not fitted.

**Open start-up pins:** GPIO4, 5 and 15 stay open. GPIO4 and 5 set only the clock edge of SDIO, which the board does not use. For GPIO15 the datasheet asks for a fixed level (section 4.4), but its table 4-7 says "Ignored" with the eFuses of the factory. The project burns no eFuse, so this is accepted. It must be looked at again before any eFuse plan.

### 4.2 Sensor
This table replaces sections 4.1 to 4.5 of plan 30 for the nets and references. The values and reasons stay as in plan 30.

| Net | Connections |
|---|---|
| I2C_SDA | U9 GPIO6, U17 pin 4, R33 pin 2, TP17 |
| I2C_SCL | U9 GPIO1, U17 pin 1, R34 pin 2, TP18 |
| ORI_INT1 | U17 pin 12, R35 pin 1, TP19 |
| ORI_IO | R35 pin 2, U9 GPIO3 |
| +3V3 | U17 pins 2 (CS), 9 (VDD) and 10 (VDD_IO); R33 pin 1, R34 pin 1; C62, C63 and C64 pin 1 |
| GND | U17 pins 3 (SA0, address 0x18), 5, 6, 7 and 8; C62, C63 and C64 pin 2 |
| no connection | U17 pin 11 (INT2) |

- R33 and R34: 4.7 kohm. C62: 100 nF and C63: 10 uF, at pin 9. C64: 100 nF, at pin 10.
- **R35: 1 kohm** in the interrupt line (D142). Largest current into a side without power: 3.3 V / 1 kohm = 3.3 mA.
- TP17, TP18 and TP19 are on the bottom, as TP13 and TP14. Nothing may drive them while the board has no power.
- The centre of U17 can move (D141). Its direction stays: X axis from the ring centre to the LED at chain position 1, Z normal to the board, top side (D111).

**Gates of plan 30:** G1 and G2 are closed (D111, D141). G3 is closed for the pin by the change of SW-009; the sensor firmware is not in this plan. G4 is closed (D143). G5 and G6 are closed (journals of 2026-12-18 on the branch: regulator evidence, top side). G7: an alternate of the same maker is accepted (D109).

### 4.3 Power rule
The LED budget is the total limit minus (radio peak + processor) x 1.2. All values are calculated.

**Radio modes**
- **LIMITED:** no 802.11b rates on both interfaces, and at most 18 dBm. Load without the LEDs: [424.8] mA.
- **FULL:** no limit of ours. Load without the LEDs: [504.0] mA.

**Choice, one time in each start, before the first scan**
1. The start holds the cap at DEFAULT, as now. New: the count of SW-005 goes on while the cap is held, and only the raise waits. So no raise comes before the last erase (SW-024).
2. Before the network areas are loaded, the main thread waits for 6 equal readings, at most [1.5] s. This is the hold-off of 0.6 s plus the longest count of 0.85 s.
3. The mode is FULL only when all of these are true: the 6 readings show 1.5 A or more; no lock and no back-off (SW-007); no word "weak source" from an earlier restart.
4. In all other cases the mode is LIMITED. It does not change until the next start.

The first raise of the cap does not come later than now: the wait of about 0.6 s is before the work of the start, in the place of a count of the same length after it.

**LED budget**
"Source is good now" means: this pass reads 1.5 A or more, and the supply is good. The lock and the back-off are not part of it. The firmware reads this in each pass, also while the cap is held.

| Cap | Mode | Source is good now | LED budget | Largest total |
|---|---|---|---|---|
| DEFAULT | LIMITED | each | **75 200 uA** (D140) | 500 mA |
| DEFAULT (start, update, trial, back-off, lock) | FULL | yes | 75 200 uA | 579 mA of at least 1500 mA |
| DEFAULT | FULL | no | **0** | see "Short overload" |
| each | the limit failed and the radio does not stop | each | **0** | 547 mA |
| HIGH_LOCKED | each | yes | 346 000 uA | 850 mA |
| HIGH (locked until TC-213) | each | yes | 846 000 uA | 1350 mA |

**The charger gets weaker while the mode is FULL**
1. The cap goes to DEFAULT with budget 0 within 100 ms (SW-009). One case is slower: during an upload, the erase of a slot can stop the processor for up to 500 ms (SW-024), so the time is [600] ms there. The cap is then DEFAULT already.
2. When the source is good again within 1 s, for example after a loose cable, there is no restart. 1 s is longer than the hold-off of 600 ms. A back-off that the fall started (SW-007) goes on, with 75 200 uA.
3. When it is not good for 1 s, the firmware writes the word "weak source" and restarts. Wi-Fi comes back in LIMITED.
4. The word stays until the power is removed. So there is **at most one such restart for each power-up**, also with a charger that changes all the time.

A restart during an upload ends the upload; the old version stays and the user starts again. A restart in the trial of a new version brings the old version back (SW-041 to SW-044). Both are safe, and rare by A3.

**Start of the radio in LIMITED**, before the first scan and after each stop: stop; 802.11b off for the station and for the access point; start; 18 dBm; read the power back. After each scan, join and change of the access point, the firmware reads the power again, and sets it again when it is above 18 dBm. The driver can stop the library itself when the setup network ends; the firmware then starts the radio as after its own stop.

**Failures**
- A call fails: close the ports of the server, then stop the radio (the trial of step 1 found a loop when a port stays open), write the event `EV_RADIO` (17), try again after 30 s. The lights go on.
- At the first start without an identity, `radio_on()` in `app_start.c` calls `port->on()` up to three times, 1 s apart, with passes in the wait. `on()` in `wifi_port_zephyr.c` calls `radio_limit_try_now()` first, on its own object. After that the present rule stays: no network until the next start, and the ring shows the fault.
- The stop fails also: the LED budget is 0 until a stop or a start succeeds. There is no restart, so no loop.

**Short overload, for the owner to accept (annex, SYS-020):** on a charger that now offers 500 mA, the load can be:
- up to 850 mA for at most 100 ms, or 579 mA for at most [600] ms during an upload, until the LEDs are dark. The first part exists today also, with the C3;
- then up to 547 mA until the restart, at most [1.5] s after the fall. The LEDs take up to 43 mA even when they are dark (assumed).

The USB Type-C specification asks for at most 60 ms (step 0, `docs/verification/reports/esp32-c6-facts.md`, section 3). So the short overload is outside the specification. The owner decides if this stays accepted.

### 4.4 Software structure
- `sw/app/src/power_cap.c/.h`: the choice, the budget table and the wish to restart. The hold becomes its own flag, apart from "inputs not valid". No Zephyr.
- `sw/app/src/wifi/radio_limit.c/.h` (new): the order of the calls, the read-back and the new try. It gets the five calls as function pointers, so a test on the PC uses false ones. No Zephyr.
- `sw/app/src/wifi/wifi_radio_esp.c`: the real calls. `wifi_port_zephyr.c` uses `radio_limit` in `on`, `scan`, `join`, `ap` and `off`. `struct wifi_port` gets the call `full`, and `wifi_port_sim.c` records it.
- `sw/app/src/power_cap_zephyr.c/.h`: reads the pins also during a hold. `power_cap_zephyr_pass()` looks at `power_cap_restart_wanted()`, writes the word and calls `restart_hw_now()`. This is so in each pass: start, normal use, update and trial.
- `sw/app/src/restart_hw.c`: a third retained word, "weak source" (`LUMNAL_WEAK_SOURCE` in the simulation).
- **Threads:** the main thread writes the mode before it starts the Wi-Fi thread, and never again. The Wi-Fi thread writes one atomic flag, "radio stuck" (the limit and the stop both failed), and the main loop reads it. No other data is shared.
- Kconfig `LUMNAL_RADIO_LIMIT`: on for the C6 board and for the simulation, off for the C3. The C3 keeps its budgets and its behaviour, with one exception: its cap can also rise directly after a hold (SW-005). The simulation keeps the budgets of the C3, on purpose: its tests check the rule, and U2 checks the values of the C6.
- `LUMNAL_HARDWARE` is **3** for the C6 board, so an update file for one chip is refused on the other (SW-040).
- The unused pins are a list of any length in the devicetree, not exactly three.
- The board files of the trial (branch `spike/esp32c6-build`, commit 1f9a2e44) are the base. They get the pins of 4.1, uart0 disabled (but not for QEMU), and 4 MB of flash in place of the 8 MB of the kit.

### 4.5 Board
- Module footprint `CUSTOM:ESP32-C6-MINI-1`, made by script from the KiCad library as now for the C3. DEV-004 (overlap with four LEDs, hook area) stays as it is; its count must not rise.
- The USB pair goes to pads 17 and 18, on the side of the module that looks at the board centre. The button SW1 is in the direct line, so the pair goes around it. HW-025 stays. The pair is drawn by `hw/kicad/hand/pair_coupled.py` and `usb_gnd_patch.py`.
- **Order of the placement:** first the corridor of the USB pair, then R31 and R32, then the sensor with the corridor as a closed area. The old sensor place (30, 40) is in front of the new USB pads, so it is not used.
- The search for the sensor place uses the router of stage 0 as its check: a place counts only when all pads of U17 have an escape. The coordinates in `sensor_stubs.py` are old and are made again from the result.
- Pads 26 and 27 are free after this, which gives room for HOLD_IO.
- The sensor stays out of the antenna area (HW-005) and away from LED_DATA and the USB pair.

### 4.6 Non-functional
- **Testability:** UART, BOOT, EN, I2C and the interrupt have test points. Each can be reached on the assembled board.
- **Repair:** the download mode starts with BOOT low and EN pulsed, over USB or UART.
- **Security:** no change of the login. The update gets one new hardware number. No eFuse.
- **Regulation:** another radio module needs its own certificates in the technical file. The regulatory check is step 8.
- **Heat:** the average current matters, not the peak. `regulator_heat.py` runs again with the values of the C6. With the C3 values, the case "firmware download" is already above the limit on a poor board.
- **Temperature grade:** the main part is the version H4 (to 105 degC), as on the C3 board. N4 (to 85 degC) is the alternate.

## 5. Detailed implementation plan

| Step | Work | Files | Gate before the step |
|---|---|---|---|
| 0 | Facts. Claims for the C6 module and chip with page and quote: pins, state of each used pin at reset, open start-up pins, currents. Limits of USB Type-C for a falling advertisement. Live price, stock and state of the module and the sensor. A second reader, a fresh agent or a person, checks each claim (HW-012) | `hw/evidence/parts/esp32-c6-mini-1.yaml` (new), `sourcing/snapshots/` | plan approved |
| 1 | **Trial of the radio calls on the C3 kit** (section 6.3). Branch only, not merged | `spike/radio-limit`, report in `docs/verification/reports/` | plan approved |
| 2 | Requirements of the annex, without HW-011; TC-407 as a test case; RISK-076 with its tests; the note "GPIO5" in the draft HW-007 becomes GPIO14 for the C6; budget table for each chip, its script and its check, in one change with the Kconfig values | `docs/requirements/`, ADR-0054 (new: the mode is chosen at the start, a change of condition 1 of ADR-0053, with the alternatives of section 3; the owner accepts it), `docs/verification/power-budgets.json`, `hw/sim/scripts/power_budget.py`, `scripts/check_power_budgets.py` and the tests of both scripts, `sw/app/Kconfig.lumnal` | 0 (pins at reset) |
| 3 | C6 in the software: board files, parts for the C3 only, pin list, hardware number, limits for each chip, CI build and QEMU. The pin file and the software half of U11 | `hw/pins/u9-esp32-c6.json` (new), `scripts/check_pins.py` (new), `sw/app/boards/`, `sw/app/src/{power_cap_zephyr,power_cap_hw,restart_hw,stack_guard}.c`, `scripts/sim_target.sh`, `scripts/ci_sim.sh`, `scripts/check_wifi_image.py`, `sw/app/dts/bindings/lumnal,pins.yaml`, `sw/app/src/power_cap_zephyr.h`, `sw/app/board_tests/stack_guard/`, `sw/app/wifi_check.conf`, `.github/workflows/ci.yml` | 2 |
| 4 | `flash_board.sh` for both chips. C6: ROM functions 0x40000804 and 0x4000080c, registers 0x600b09cc and 0x600b09d4. The chip comes from the build, and the script refuses another chip | `scripts/flash_board.sh`, `scripts/tests/test_flash_board.py` | 3 |
| 5 | Power rule of 4.3 | files of 4.4, `sw/app/src/app_start.c`, `sw/app/src/event_log.h` and the text of the event on the web page, `sw/app/tests/radio_limit/` (new), and the present tests `power_cap`, `power_cap_zephyr`, `app_start`, `restart_hw`, `event_log` and `wifi_port` | 1 passed, 2, 3, ADR-0054 accepted |
| 6 | Merge main into the branch of pull request 30. The 12 files: `CHANGELOG.md`, RV-039, `layout_full.py`, `part_functions.py`, `plan.json`, `route_all.py`, `board-generated.net` (made again, not merged by hand) and five test files. New numbers, because main uses the old ones: the sensor decision becomes **ADR-0055** and the review of the sensor plan becomes **RV-057**, in each file that names them (found with a search). Plan 30 of the sensor gets the status "Superseded by plan 41". HW-011 gets its text of the annex | branch `docs-led-data-bits` | 0 |
| 7 | Schematic: module, pins of 4.1, sensor of 4.2, R16 gone. Each fixed C3 name, pad and R16 in `pcb_full.py`, `pcb_rules.py`, `render_models.py`, `fixed_tracks.py`, `route_all.py`, `pair_coupled.py`, `make_esp32_marking.py`, `custom_fp.py`, `layout_full.py`, `part_functions.py`, `supply_windows.py`, `mech_outline.py`, `button_zone.py`, `load_switch.py`, `docs_art.py`, `render_pcb_photoreal.py`, `mech/analysis/render_board_housing.py`, `docs/site/circuits/`, and the tests. A search for the old names shows that none stays, except for the development kit. TP17 to TP19 in `pcb_finish.py`. The sensor tests of plan 30 (`test_orientation_sensor.py`) get the references and pins of 4.2. The netlist half of U11. The two controlled files below and their hashes. Records for the module and the sensor; alternates in `sourcing/alternates.yaml`. Analyses again | `hw/kicad/gen/`, `hw/kicad/hand/`, `hw/kicad/tests/`, `scripts/hwq/`, `sourcing/`, `hw/sim/` | 2, 6 |
| 8 | Placement as in 4.5. **Pictures to the owner.** Then routing, finishing and all gates. The open points of the journal of 2026-12-22 are closed: GND near U11 pad 1, `EARLY_NETS` test. Store after the word of the owner | `hw/kicad/hand/`, `hw/kicad/board/` | 7, owner gate for the controlled files, place accepted |
| 9 | Documents: READMEs, diagrams, site, technical file, regulatory check, procedure of 6.5, the board part of TC-407, TC-211 | `docs/`, also `docs/site/reference/processor-pins.md`, `hw/kicad/board/README.md` | 8 |

**Controlled files (step 7).** The owner approves each change of these files with its hash in `scripts/hwq/approved-hashes.json`. The assistant shows the differences in plain words first.
- `scripts/hwq/policy/lumnal.json`: debug pins GPIO16 and GPIO17; start-up pins GPIO8 and GPIO9; GPIO4, GPIO5 and GPIO15 in `reserved_pins` with the reason of 4.1; no reserved pin for the sensor.
- `hw/kicad/gen/pcb_power_check.py`: +3V3 case from 0.5 A to 0.638 A. The limits stay.

**New data.** `hw/pins/u9-esp32-c6.json` is a list of `{"gpio": 7, "pad": 16, "net": "FAULT_IO", "use": "input", "pull": "none"}`. `power-budgets.json` gets `"chips": {"esp32c3": {...}, "esp32c6": {...}}`, each with `non_led_load_ua` and `budget_ua`; the C6 has `limited` and `full` loads. Each chip has its own `status` with the note of the owner; the approval of the annex is the note for the C6. In Kconfig each budget gets `default 75200 if SOC_SERIES_ESP32C6` before the present value, and `check_power_budgets.py` reads the conditions.

**Counts in tests.** `test_docs_registers.py` has fixed numbers of claims and risks. Each step that adds one changes them.

Steps 1 to 5 and steps 6 to 8 do not wait for each other, except where the table says so. Each step is one pull request. Steps 6 to 8 are together in pull request 30: the sourcing check needs the stored schematic, so a record without its part fails CI.

**Interfaces of step 5:**
```c
/* power_cap.h: struct power_cap_config gets source_gone_ms [1000], Kconfig LUMNAL_SOURCE_GONE_MS */
void power_cap_set_hold(struct power_cap_ctx *c, bool hold);   /* counts, samples, and does not raise */
bool power_cap_counted(const struct power_cap_ctx *c);         /* 6 equal readings, of each value */
bool power_cap_choose_full(const struct power_cap_ctx *c);     /* 1.5 A counted, no lock, no back-off */
bool power_cap_source_good_now(const struct power_cap_ctx *c); /* the last pass; an edge clears it */
void power_cap_set_radio_full(struct power_cap_ctx *c, bool full);      /* before the Wi-Fi thread */
void power_cap_set_radio_stuck(struct power_cap_ctx *c, bool stuck);    /* limit and stop both failed */
bool power_cap_restart_wanted(const struct power_cap_ctx *c);  /* FULL, and not good for source_gone_ms */
uint32_t power_cap_budget_ua(const struct power_cap_ctx *c);   /* the table of 4.3 */

/* power_cap_zephyr.h */
bool power_cap_zephyr_choose_radio(bool weak_source);  /* at most 1.5 s, with passes; true: FULL */
void power_cap_zephyr_radio_stuck(bool stuck);         /* any thread */

/* wifi/wifi_port.h, struct wifi_port: one time, before on() */
void (*full)(bool full);

/* wifi/radio_limit.h: 0 or a negative errno in each call */
struct radio_limit_ops {
	int (*stop)(void);
	int (*start)(void);
	int (*no_11b)(bool access_point);
	int (*set_power)(int8_t quarter_dbm);
	int (*get_power)(int8_t *quarter_dbm);
};
struct radio_limit { const struct radio_limit_ops *ops; bool full; bool running; bool waits; uint32_t failed_ms; };
int radio_limit_before(struct radio_limit *r, uint32_t now_ms); /* -EAGAIN: wait for the new try */
int radio_limit_after(struct radio_limit *r, uint32_t now_ms);  /* after a scan, join or access point */
int radio_limit_stop(struct radio_limit *r);
void radio_limit_try_now(struct radio_limit *r);                 /* ends the wait of 30 s */
/* When step 1 shows that the mode of the interface must be set first, the ops get a sixth call, set_mode. */

/* restart_hw.h */
void restart_hw_set_weak_source(void);
bool restart_hw_weak_source(void);                 /* false after a power-up */
```

## 6. Test and verification plan

### 6.1 Software, on the PC
| Test | Pass |
|---|---|
| U1 Choice of the mode: 1.5 A, 500 mA, a reading that changes, no supply, lock, back-off, word "weak source" | FULL only in the first case |
| U2 Budget: each row of 4.3, in each pass, also with the cap held | The table. Never above 0 with FULL and a source that is not good now |
| U3 Source falls for 20 ms, 600 ms, 999 ms and 1001 ms, from DEFAULT and from HIGH_LOCKED, with a pass each 1 ms. The time runs from the first pass that sees the fall; the CC line, HOLD_OK and FAULT_N each alone | Budget 0 in each case; a restart only in the last |
| U4 Source that changes each 2 s for 10 minutes | One restart, then LIMITED |
| U5 `radio_limit`: order of the calls; each call fails alone; stop fails too; power reads too high after a join | Order and actions of 4.3; a new try after 30 s |
| U13 `wifi_port_zephyr.c` with the false driver of `sw/app/tests/wifi_port/` | Limit before the first scan; read-back after scan, join and access point; a stop by the driver gives a new start with the limit |
| U6 Update on 1.5 A with FULL: start, upload, trial | The upload goes on and its picture is not dark |
| U7 Source falls during an upload, during the erase of a slot, and during a trial | LEDs dark within 100 ms, or [600] ms in the erase. Restart. The old version runs |
| U8 Start: empty identity area; an erase of the settings; a radio that fails one time and three times | The mode is chosen before the first scan. No raise before the last erase. The first raise comes at most [50] ms after the hold ends |
| U9 Update file with each of the three hardware numbers on each of the others | Refused |
| U10 `flash_board.sh` with false images for both chips | Each eFuse function and register is found. Another chip is refused |
| U11 `scripts/check_pins.py` (new): `hw/pins/u9-esp32-c6.json` against the built devicetree and the netlist | No difference, in CI |
| U12 Simulation: the charger gets weaker while a person uses the page, and while a phone is on the setup page | The page comes back. No LED frame above the budget |
| Coverage and mutants of `radio_limit.c` and the changed lines of `power_cap.c` | 100 % of lines and branches. All mutants killed |

### 6.2 Image of the C6, in CI
Build with and without Wi-Fi; static RAM at most 410 000 bytes; signed file at most 1 376 256 bytes; no eFuse write; the budgets in the built `.config` are those of the table; 4 MB of flash in the header; uart0 disabled and `CONFIG_UART_ESP32` not set, except in the QEMU image; start in QEMU for 20 s with the stack guard. QEMU has no Wi-Fi and no random numbers for this chip, and the report says so.

### 6.3 Trial of the radio calls on the C3 kit (step 1)
A test image with a fixed mode, and no eFuse write. The settings of the owner stay.

| Check | Pass |
|---|---|
| T1 Each call of 4.3, for both interfaces | Result 0 |
| T2 Power read after: start, scan, join, setup network on and off with and without a station, stop and start | At most 72 each time. When a driver call raises it, the next read-back corrects it |
| T3 Messages to everyone on the access point, timed on the PC (changed by the owner, D146; the list of rates does not change and shows nothing) | In FULL they go at 1 Mbit/s. In LIMITED more of them arrive than 1 Mbit/s can carry |
| T4 50 times stop and start, with a join after each | 50 joins, no error |
| T5 Page, push and update in LIMITED | As in FULL |
| T6 Signal at the PC, LIMITED against FULL | Recorded, no pass value |

The trial shows the order of the calls. It does not show the currents of the C6, and the C6 can behave differently. **When T1 to T5 do not pass, step 5 does not start and the plan goes back to the owner.** Alternative b with a limit in the build is then the first proposal.

### 6.4 Board, without hardware
| Check | Pass |
|---|---|
| H1 Netlist tests: pins of 4.1, nets of 4.2, straps, R16 gone, no other net changed | All pass |
| H2 ERC, strict DRC, quality gate | No finding that is not in the list of known ones. DEV-004 count not higher |
| H3 USB pair | 0 points without GND; GND via within 2 mm of each pair via; lengths differ by at most 0.5 mm; impedance calculated and reported against 90 ohm, not measured |
| H4 Power check and ampacity at 638 mA on +3V3 | The present limits of `pcb_power_check.py`, with the new current |
| H5 Supply margin: (382 + 38 + 5) mA x 1.5 = 638 mA | Below the 1000 mA of the regulator |
| H6 Regulator heat: ambient 35 degC, housing rise 20 K, resistance of the JEDEC board (231 K/W, the worst of the four) | At most 110 degC for "push" and "poll". "Firmware download" and "100 % transmit" are reported only: the method gives 55 to 161 degC for a download, by resistance, housing and radio mode, so it cannot decide. Section 6.5 measures it |
| H7 Antenna area | No part, track or via of the sensor in the area of HW-005 |
| H8 Price and stock on a live page | Sensor at most EUR 1.00 at 10 pieces (D143). Date in the record |
| H9 Footprint U9 and U17 against the datasheet drawing | Each dimension is equal; a second reader checks |

### 6.5 First boards (procedure written in step 9, run after an order)
The supply limit is 200 mA in steps 1 to 5, and 1 A from step 6, with the image with Wi-Fi. A radio test at 200 mA looks like a fault of the board.
1. Visual check, resistance of +5V and +3V3 to ground, then power.
2. ROM text on the UART, chip and revision read, **no eFuse command**.
3. Flash an image **without Wi-Fi** over USB. Repeat with the UART.
4. Pins: each input and output of 4.1. Start with the button held.
5. Stack guard (TC-399), watchdogs (TC-110), retained words over a restart.
6. Peak current at 5 V in LIMITED and FULL, and of the dark LEDs. Pass: at most [424.8] and [504.0] mA with the margin of 1.2 taken out. New budget when LIMITED is higher: 500 mA minus 1.2 x the measured value.
7. Time from the fall of the source to dark LEDs and to the restart (TC-105, TC-109, TC-407).
8. Wi-Fi procedure of plan 39, TLS, setup network, lowest free heap.
9. Updates B1 to B5 of plan 40. Temperature of the regulator at the end of an upload: at most [75] K above the room.
10. Sensor: address 0x18, direction in 12 positions (TC-211).

**Pass:** two boards pass each step. **Stop rule:** when step 1, 2 or 3 fails on two boards, no more boards get power before the cause is known.

## 7. Risks and open questions
| Risk | Answer |
|---|---|
| The first C6 is on our own board (RISK-076) | Small lot, repair over two paths, the C3 kit for the shared code, procedure 6.5 |
| The USB pair finds no good way around the button | Step 8 starts with the pair. If it fails, the owner gets pictures and options before other work |
| The sensor again finds no place | The search uses the router as its check. Fallback: alternative 3, without the parts |
| LIMITED takes more current than 316 mA (A1) | Measured in 6.5. Fallback: a lower transmit limit or a lower LED budget |
| LIMITED gives too little range | Measured at the place of the owner. Fallback: alternative d, or a smaller LED budget |
| The Wi-Fi library ignores a limit without an error | Read-back in the firmware, T3 on the kit, current measured on the first board |
| A charger that says 1.5 A and cannot give it | SW-007: after a brown-out the next start is LIMITED |
| The USB adapter or port switches off in the short overload | The device restarts and comes back in LIMITED, because it then reads 500 mA |
| No stock of the module in the 4 MB versions | Two versions in the records (N4 and H4). Checked again on the day of an order |
| A changed pin in the schematic but not in the firmware | Test U11 compares both |

**Open for the owner:** ADR-0054 in step 2; the controlled files in step 7; the place of the sensor in step 8; the size of the first lot, at the order.

## 8. Rollout, rollback and traceability
- **Rollback of the board:** the stored board of the C3 stays in git and gets a tag before step 8. It is restored from git, not generated again.
- **Rollback of the software:** each step is one pull request. The C3 image does not change its behaviour.
- **IDs:** ADR-0053, ADR-0054 and ADR-0055 (both new), SYS-020, HW-005, HW-011, SW-005, SW-007, SW-009, SW-011, SW-024, SW-036, SW-040, SW-045 (new), TC-105, TC-109, TC-110, TC-211, TC-399, TC-407 (new), RISK-004, RISK-076.
