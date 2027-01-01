# Firmware for the ESP32-C6: build and start in an emulator (plan 41 step 3)

- **Status:** Draft. Date: 2027-01-01. Author: the assistant
- **Traces:** SW-009, SW-011, SW-037, SW-040, SYS-029, HW-007, ADR-0053, plan 41 (step 3, test U11)
- **Command:** `scripts/sim_target.sh c6`. CI runs it in the job `simulation-target-c6`
- **No ESP32-C6 was used.** The first one is on our own board (D137)

## Results

| Check | Result |
|---|---|
| Build without Wi-Fi, and with Wi-Fi and the bootloader | Both build |
| Static RAM of the Wi-Fi image | 388 400 of 491 024 bytes; 102 624 bytes stay free. The limit of the check is 410 000 |
| Signed file | 988 090 of 1 376 256 bytes |
| Bootloader | 43 936 of 65 536 bytes. Its header says 4 MB of flash, and it is in its own partition |
| Hardware number | 3. A file for the ESP32-C3 has number 2 |
| LED budgets | 75 200, 346 000 and 846 000 uA, as in `docs/verification/power-budgets.json` |
| Pins | The 22 pins of `hw/pins/u9-esp32-c6.json` agree with the datasheet evidence and with both builds. The comparison with the schematic comes in step 7 |
| eFuses (step 4) | `scripts/flash_board.sh --check` finds no way to write an eFuse and no option that locks the chip, in the firmware and the bootloader |
| UART0 | Off, and its driver is not in the image. The log goes to the USB connector |
| QEMU, 20 s | One start and no reset. The power cap, the stack guard and the flow `default-status` start |
| Tests on the PC with the pins and registers of the ESP32-C6 | `power_cap_zephyr` and `stack_guard` pass |
| Same checks for the ESP32-C3 | Pass. Static RAM 351 904 of 356 000 bytes |

## Faults found and corrected in this step

1. **The bootloader did not check the signature of the firmware at each start.** The board file of the development kit in Zephyr adds the default settings of the chip after our settings, and they turn this check off. `sw/app/sysbuild.cmake` now sets it last. `check_wifi_image.py` refuses a build without it.
2. **The bootloader was built for 8 MB of flash.** The module has 4 MB. The check now reads the header.

Both faults were only in the new build for the ESP32-C6. No device had it.

## Not shown

- QEMU has no Wi-Fi, no LED signal and no levels on the pins for this chip. Its image uses random numbers for tests, and it is not an image for a device.
- That the stack guard finds an overflow on this chip, that the watchdogs restart it, and the real use of memory with Wi-Fi: measurements on our board (plan 41 section 6.5).
