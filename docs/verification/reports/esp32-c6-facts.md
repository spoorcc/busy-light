# Facts for the ESP32-C6 module (plan 41 step 0)

- **Status:** Draft. Date: 2027-01-01. Author: the assistant
- **Traces:** HW-012, SW-009, SW-045 (draft), SYS-020, ADR-0053, plan 41
- **Claims:** `hw/evidence/parts/esp32-c6-mini-1.yaml` and `hw/evidence/parts/usb-type-c.yaml`
- **Sources:** module datasheet v1.5, chip datasheet v1.6, USB Type-C Release 2.5 (March 2026). The documents are not in the repository

## 1. Pins at reset

The pin table of plan 41, section 4.1, agrees with the datasheets. The state of each used pin at reset:

| Signal | GPIO | At reset | After reset, before the firmware | Effect on the board |
|---|---|---|---|---|
| CC_IO_N | 0 | nothing on | nothing on | none |
| I2C_SCL | 1 | nothing on | nothing on | R34 holds it high |
| ORI_IO | 3 | input | input | follows the sensor |
| I2C_SDA | 6 | nothing on | input, pull-up | same direction as R33 |
| FAULT_IO | 7 | nothing on | input | R8 gives the level |
| R17 | 8 | input | input | R17 holds it high |
| BOOT | 9 | input, pull-up | input, pull-up | as on the C3 |
| USB_DP | 13 | USB pull-up | USB pull-up | as the USB function needs |
| BUTTON | 14 | nothing on | input | floats until the firmware starts; it is not a start-up pin |
| UART_TXD, UART_RXD | 16, 17 | nothing on | output and pull-up; input and pull-up | test points only |
| **LED_DATA** | 18 | **pull-up** | input | see below |
| HOLD_IO | 19 | pull-up | input | U5 pulls the line low through R31 (1 kohm): about 0.07 V plus the low level of U5. No effect |

**LED_DATA has a small margin.** At reset the pull-up of the chip works against R11 (10 kohm to GND). With the typical pull-up of 45 kohm the level is 3.3 V x 10 / 55 = **0.60 V**. U11 reads a low level up to 0.8 V. The datasheet gives no minimum for the pull-up. Below 31 kohm the level is above 0.8 V, and it is then not a defined low level.

**Effect when it goes wrong:** one long pulse on the data line of the LEDs, which is not a complete colour for an LED. So no light is expected. This is an estimate, not a test.

**Proposal:** R11 becomes 4.7 kohm, the value that R33 and R34 have also. The level is then 0.31 V with the typical pull-up, and a low level is sure down to a pull-up of 14.7 kohm. The pin gives 0.7 mA more at a high level. No new part type is necessary.

**Start-up pins.** GPIO8 and GPIO9 both low is not allowed. R17 holds GPIO8 high, also when BOOT is pressed. GPIO4, GPIO5 and GPIO15 stay open, as the plan says: with the eFuses of the factory the level of GPIO15 is ignored.

## 2. Currents

The values of the plan agree with the datasheet: 382 mA (802.11b at 20.5 dBm), 316 mA (802.11g at 19 dBm), 295 mA (802.11n at 18 dBm) and 38 mA for the processor at 160 MHz. The processor value is typical, and it can be higher when the flash is used.

## 3. USB Type-C: a source that lowers its current

The specification says: a device that uses 1.5 A shall come back into the new limit within `tSinkAdj`, which is **at most 60 ms**. A new value must first be stable for 10 ms to 20 ms. This closes the question of finding F16 in the compliance matrix.

| Case, when a 1.5 A source now offers 500 mA | Our limit | Specification |
|---|---|---|
| LEDs go dark (C3 and C6, SW-009) | [100] ms; 51 ms calculated | 60 ms |
| LEDs go dark during an erase of an update | [600] ms, at no more than [579] mA | 60 ms |
| C6 in the full radio mode: up to [547] mA until the restart | [1.5] s | 60 ms |

U1 adds its own delay before the firmware sees the change: 133 ms typical for the first connection. Its value for a change is not in the evidence.

So the short overload that the owner accepted (D145) **is outside the specification**. It is 47 mA, or 9 %, above 500 mA for about one second, in a case that is rare (D144). The specification does not say what a source does then.

**Decision of the owner:** option 1 (D148, DEV-016). R11 = 4.7 kohm is accepted also (D147).

**Options**

1. **Keep the design and record the deviation (recommended).** Nothing more to build. The case is rare and the overload is small.
2. Stop the radio when the source gets weaker, and not after 1 s. The load is then below 500 mA much sooner. But each short fall of the advertised value ends the Wi-Fi connection for some seconds, and it needs more firmware and tests. The time to stop the radio is not measured. The 60 ms is still not sure during an erase.

## 4. Stock and price

See `sourcing/snapshots/stock-check-esp32-c6-and-sensor.md`. The module H4 has **1 piece** in stock, and N4 has more than 2000.

## 5. Second reader (HW-012)

A fresh agent read each cited page, and looked at pictures of the tables with empty columns. It checked all 26 pin entries and all 41 claims. It found no wrong pad, name, value or unit. One condition was not on the page (3.3 V for the processor current), and it is removed. Two notes are more exact now. The signal names of our board were not part of this check.

`check_part_evidence.py` finds each quote on its page, and the hash of each of the three documents is right. It reports 36 errors for three older parts, because their documents are not on this computer.

## 6. Not done

- No measurement: there is no C6 hardware.
- The minimum of the pull-up of the chip is not in the datasheet.
- No check of USB Type-C texts other than the timing of a lower advertised current.
