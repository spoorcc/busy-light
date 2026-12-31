# The bootloader in the build, step 2 of plan 40

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2026-12-31
- **Traces:** SYS-029, SW-004, SW-007, SW-040, SW-041, SW-044, SYS-026, plan 40 (step 2), DEV-015, D132
- **Board:** ESP32-C3 development kit, chip revision v1.1, 4 MB flash. No eFuse was written. `scripts/flash_board.sh` searched each image before the flash.

## Result

| Check | Limit | Result |
|---|---|---|
| Static RAM of the Wi-Fi image | 356 000 bytes, the linker has 360 208 | 350 832 |
| Signed file | 1 376 256 bytes | 967 547 |
| Bootloader | 65 536 bytes | 43 584 |
| Start on the board with the new bootloader | It joins the Wi-Fi with the settings that were there | Port 443 open 4.5 s after the start of the firmware, page answered |
| The firmware stops the watchdog of the bootloader | No reset for 45 s | No reset |
| A firmware that hangs at the start of `main` | Reset by the RTC watchdog, 8 to 12 s | 3 resets, 9.6 s to 9.7 s apart, cause `RTCWDT_SYS_RST` |
| Signature check at each start (`BOOT_VALIDATE_SLOT0`) | None | 0.95 s for this image. Port 443 then opens 6.5 s after a reset; without the check 5.6 s |
| One changed byte in the firmware on the board | It does not start | It does not start |
| Release build with the published key | Refused | Refused |
| Release build without the bootloader | Refused | Refused |
| Release build with a new key | Accepted | Configuration accepted; the image was not built |

The measuring image has 359 168 bytes of static RAM, so only 1040 bytes are free there. The next large addition needs less in `measure.conf`.

## The signature check at each start

The files of MCUboot for this chip switch this check off. Then the bootloader checks a new firmware before the update, but starts a damaged one later. The assistant switched it on, as MCUboot recommends. A firmware that is damaged in the flash then needs USB: the bootloader does not take the other slot by itself.
The runs with the hanging firmware were done before this change, without the check.

## An update stopped at each flash step (S4)

`scripts/mcuboot_sim.sh` runs the swap code of MCUboot on a PC, with our slots, block size and write size, and with images of the largest size. 25 of 25 tests passed, in 3 min 48 s. The large ones:

- Update stopped at each of 3655 steps: after the next start the new firmware is complete, and the old one is in slot 1.
- Way back stopped at each step: the old firmware is complete.
- A new firmware with a bad signature: the old one stays.

Check of the test: two changed copies of the bootloader do not write one part of the progress of the swap. For the update, the stops at each step and at random steps fail. For the way back, the run stops on an assertion of MCUboot.

This is a simulation. It shows nothing about the flash chip at a real power cut.

## Not run

- An update over the network: the code does not exist yet (steps 3 to 6 of plan 40).
- The way back to the old firmware with this build. Step 1 tested it with a trial build: [update-trials.md](update-trials.md).
- The real bootloader in QEMU as a test of the repository (S5).
- A power cut.
- Load on the stacks of 6144 bytes with this build. Step 1 measured at most 4280 bytes under load.
- The hash of the image in the log. It needs the code of step 3.
