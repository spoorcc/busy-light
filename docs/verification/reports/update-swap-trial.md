# Trial: time to swap two firmware images

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2026-12-31
- **Traces:** SYS-029, SYS-026, ADR-0007, plan 40
- **Board:** ESP32-C3 development kit, chip revision v1.1, 4 MB flash. No eFuse was written. Both images were searched by address for the ROM functions that write eFuses: none.

## Method

The Wi-Fi firmware of SW-038 was built with `west build --sysbuild`, MCUboot, ECDSA P-256 and the default key of MCUboot. A signed copy of 967 516 bytes was written to the second slot over USB, with the mark for a trial start. The board was then reset four times over the serial line. The time is from the reset to the first line of the firmware.
The firmware did not confirm itself. So the first start swaps to the new image, and the second one swaps back.

## Result

| Start | Swap with "offset" | Swap with "move" |
|---|---|---|
| 1, to the new image | 12.02 s | 17.13 s |
| 2, back to the old image | 12.07 s | 17.15 s |
| 3 and 4, no swap | 1.20 s | 1.20 s |

| Size | Bytes |
|---|---|
| Bootloader, "offset" (space: 65 536) | 42 560 |
| Bootloader, "move" | 41 728 |
| Static RAM of the firmware, with the bootloader | 354 928 |
| Static RAM of the firmware, without the bootloader | 362 672 |

The two RAM values do not show the free room: with the bootloader, the limit of the linker is lower too. See [update-trials](update-trials.md).

## Limits of this trial

- One board, one image size, room temperature, one swap in each direction. Flash becomes slower with age.
- Both slots had the same firmware.
- No power cut, no upload over the network, no wrong signature.
- The previous firmware is on the board again, with its settings.
