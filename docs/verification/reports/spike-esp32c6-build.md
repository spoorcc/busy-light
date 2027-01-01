# Trial build for the ESP32-C6

- **Status:** Draft (record of the assistant, no review). The code of the trial is on the branch `spike/esp32c6-build` and is not merged
- **Date:** 2027-01-01
- **Traces:** ADR-0002 (alternative B, section "Verification and revisit"), SYS-026, SYS-029, SW-037
- **Question:** does the firmware of Lumnal build for the ESP32-C6, and how much memory is then free?

No C6 board was available. All results are from a build or from the emulator.

## Result: memory

The configuration is the same for both chips: Wi-Fi, bootloader, push, Jenkins poll and update.

| Static RAM | ESP32-C3 | ESP32-C6 |
|---|---|---|
| Limit of the linker | 360 208 | 491 024 |
| Used | 351 904 | 388 928 |
| **Free** | **8 304 (2 %)** | **102 096 (21 %)** |
| Free in the measuring image | 976 | 94 640 |
| Free without two speed options of the Wi-Fi library | | 122 592 |
| Signed file (maximum 1 376 256) | 971 642 | 988 378 |
| Bootloader (maximum 65 536) | 43 584 | 43 872 |

- The C6 uses 37 024 bytes more for the same functions. Two speed options of Zephyr, which are on by default for this chip, take 20 496 of them.
- **A roomy configuration also fits:** the system heap from 63 576 to 100 000 bytes, the TLS heap from 52 000 to 72 000 bytes, and the default number of Wi-Fi receive buffers. The measuring image then has 38 208 bytes free.

## Result: code

- The bootloader and the partitions needed no change.
- Three files had a part for the C3 only: the stack guard, the memory that survives a restart, and the stop of the bootloader watchdog. About 20 lines are different.
- The image without a network starts in the emulator of Espressif and runs for 20 s. The stack guard is on, and the default flow starts. The emulator has no random numbers and no Wi-Fi for this chip.

## Result: board

- **Same footprint:** the 53 pads of the ESP32-C6-MINI-1 in the KiCad library have the place and size of our ESP32-C3-MINI-1 footprint. **Correction, 2027-01-01:** this was no evidence, because our footprint is made from that KiCad footprint. The land pattern drawings in both datasheets were compared after that (C6 v1.5, page 44; C3 v2.3, page 38), and all dimensions are equal.
- **Other pin functions:** the nets of the module must move. USB is on GPIO12 and GPIO13 (pads 17 and 18). The module has no GPIO10, which is FAULT_N now. So the schematic and the routes near the module change.
- **More current:** the datasheet v1.5 (table 6-4) gives a peak of 382 mA at 3.3 V. The power budget uses 350 mA for the C3. See the next section.
- **Not checked:** price and stock on the day of an order, the radio certificates, and the keep-out of the antenna.

## Result: power from a source of 500 mA

The method is that of [the present budget](power-budget-no-gate.md): (transmit peak + processor) x 1.2. The processor takes 28 mA on the C3, and 38 mA on the C6 (table 6-7, all clocks on).

| Case | Without the LEDs | Left for the LEDs |
|---|---|---|
| C3, now | 453.6 mA | 46.4 mA |
| C6, the same settings | 504.0 mA | **-4.0 mA: nothing** |
| C6 without the 802.11b rates (316 mA at 54 Mbps) | 424.8 mA | 75.2 mA |

- The C6 needs a limit on its transmitter before the LEDs can light on such a source.
- Without the 802.11b rates the range can be shorter. The size of this effect is not known.
- The values are for a transmitter that sends all the time, with a margin of 20 %. They are not measured.

## Not run

- Anything on a C6 chip: Wi-Fi, the setup network, TLS, an update, the lowest free heap, and the watchdog of the bootloader.
- `scripts/flash_board.sh` refuses a C6 image. Its search for eFuse functions has the addresses of the C3. **It needs the addresses of the C6 before the first flash of a C6 board.**
- The tests of the repository with these changes.
