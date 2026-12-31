# Stack guard and watchdog on a development board

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2026-12-31
- **Traces:** SW-037, SW-010, TC-399, TC-110, ADR-0050
- **Board:** ESP32-C3 revision v1.1, the one of [wifi-board-2026-12-30](wifi-board-2026-12-30.md). No eFuse was written. The images have no reference to the ROM functions that write eFuses, searched by address.

## Six cases (TC-399 step 2)

`sw/app/board_tests/stack_guard`, one run: 6 of 6 cases good.

| Case | Found by |
|---|---|
| A thread in its limits, with an interrupt | Nothing, as expected |
| Deep calls | The guard |
| Deep calls while interrupts are off | The guard, when they are on again |
| Deep calls in an interrupt | The guard, after the interrupt |
| A jump over the marks | The guard |
| 40 zeros in a buffer of 16 bytes | The canary |

Comparison, from trial builds of the same day:

| Build | Result |
|---|---|
| No protection | Deep calls gave no sign, and the program continued. The write past a buffer gave an exception |
| Only the canaries and the sentinel | The jump gave no sign. Deep calls in an interrupt gave an exception without the cause |

Time: 39.2 µs for two thread switches with the guard, 38.2 µs without it.

## Restart of a complete image (TC-399 step 3, TC-110)

The time is from the text on the console to the message of the next start, measured on the PC. One run each.

| Case | Before the correction | After |
|---|---|---|
| A thread that never stops, with interrupts on | 16.1 s | 8.1 s |
| Stack overflow | 16.1 s | 8.1 s |

**Finding:** the driver of Zephyr v4.5.0 waits the time of the watchdog twice, so SW-010 ([10] s) was not met on the chip. `power_cap_hw.c` now gives it half of the [8] s. After the restart the light starts with the default flow, about 1 s later.

## Size

The Wi-Fi image, from `scripts/sim_target.sh`: 362 608 of 364 000 bytes of static RAM, and 899 860 of 1 376 256 bytes of flash. The image without the protections has 361 664 and 899 780 bytes.

## Load (TC-399 step 4)

The image with `measure.conf`, the guard and the corrected watchdog. Runs of about one minute each, three starts in total:

| Load | Result |
|---|---|
| Polls of a Jenkins on the PC, with page requests and messages at the same time | 14 of 14 good. Messages: 43 of 43 |
| A server that floods the poll with TLS alerts | 61 of 61 messages, the slowest in 0.77 s |
| 40 s of malformed web requests | No restart |
| Detections and watchdog resets | 0 |
| Lowest free memory | Wi-Fi heap 25 344 bytes, TLS heap 22 728 bytes |

## Not run

- A run of hours or days with the guard.
- The repeated hang of TC-110 (three times in 10 min), its scope measurement and its current measurement.
- An overflow in the closed Wi-Fi library.
- An overflow before the start of the guard, in the drivers of Zephyr.
