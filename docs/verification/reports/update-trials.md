# Trials before the firmware update, step 1 of plan 40

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2026-12-31
- **Traces:** SYS-029, SW-004, SW-007, SW-024, SYS-026, plan 40 (section 2), D135
- **Board:** ESP32-C3 development kit, chip revision v1.1, 4 MB flash. No eFuse was written. Each image was searched by address for the ROM functions that write eFuses: none.
- **Code:** the Wi-Fi firmware of SW-038 with the bootloader, `measure.conf` and [update-trials.patch](update-trials.patch). The patch is never merged. The two big stacks have 6144 bytes in the place of 8192, because else the image does not fit (see "Memory").

## Result

| Trial | Limit | Measured | |
|---|---|---|---|
| A1: longest stop of the main loop for one block | 500 ms | 43 ms in 5 uploads, 39 ms in 800 blocks. Slowest erase: 30 ms | Pass |
| A2: upload of the maximum size, with a push each 5 s | 3 minutes | 57.8 to 59.2 s, 5 of 5 | Pass |
| A3: restart after a hang before our watchdog | 8 to 12 s | 9.65 to 9.76 s, 3 restarts at each of 3 places | Pass |
| A4: lowest free heap during the uploads | 25 % | System 25 280 of 63 280 (40 %). TLS 37 660 of 52 000 (72 %) | Pass |
| A5: hash and signature of the maximum size | 10 s | 1.02 to 1.03 s and 0.35 s, 5 of 5 | Pass |
| Bootloader in QEMU | none | It swaps, and goes back at the next start | S5 is possible |

## Details

- **A2:** 16 or 17 connections for each upload, with about 21 pieces each. In each upload, 2 to 6 pieces were stored but their answer was lost, because the connection ended. So the rule for a repeated piece (plan 40, 4.3) is necessary. All 40 pushes got 200, the slowest after 2.8 s.
- **A2, first try:** the first test client did not know that rule, and its uploads stopped after 90 112 to 438 272 bytes. This was a fault of the client.
- **A3, places:** PRE_KERNEL_2, POST_KERNEL and the start of `main`. The reset cause is `RTCWDT_SYS_RST`, and the firmware reads it as a watchdog reset. A counter in `.rtc_noinit` survived each restart, so the store of SW-007 survives too.
- **The complete way back:** a version that hangs in PRE_KERNEL_2 was put into slot 1 with the mark. It started after a swap of 11 s. The old version ran again 21.7 s after the start of the bad one. The swap takes longer than the 10 s of the watchdog, so the feed during a swap works.
- **QEMU:** the real bootloader with "offset", ECDSA P-256 and two images with the versions 0 and 2. Start 1: version 2 in slot 0. Start 2: version 0 again. Start 3: version 0.

## Memory

The first report was not complete. With the bootloader, the linker has 360 208 bytes for static RAM, because the bootloader needs the end of the RAM for itself. Without it, the linker has 378 640.

| Image | Static RAM | Free to the limit of the linker |
|---|---|---|
| Without the bootloader | 362 672 | 15 968 |
| With the bootloader | 354 928 | 5 280 |
| With the bootloader and stacks of 6144 bytes | 350 832 (calculated) | 9 376 |

So the bootloader does not give free RAM. It takes about 10.7 KB of the room for growth. The smaller stacks give back 4 KB.

## Not done

- No real power cut. No check of a file, no page and no confirmation: they do not exist yet.
- One board at room temperature, with a flash that is nearly new.
- The heap during an upload with a second client, and with a phone in the setup network.
- The uploads had no Jenkins poll, as in the plan.
