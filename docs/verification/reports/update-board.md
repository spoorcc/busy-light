# Firmware updates on a board, step 7 of plan 40

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2027-01-01
- **Traces:** SYS-029, SW-004, SW-024, SW-039 to SW-043, SYS-018, plan 40 (section 6.4), TC-029, TC-104, TC-372, TC-401 to TC-405, RISK-002, RISK-057, RISK-075
- **Board:** ESP32-C3 development kit, chip revision v1.1, 4 MB flash, on a home Wi-Fi network. No eFuse was written. `scripts/flash_board.sh` searched each image before a flash over USB.
- **Code:** the Wi-Fi firmware of plan 40 step 6 with `measure.conf`, signed with the published test key (DEV-015). The bad files come from `sw/app/board_tests/update_faults`, the client is `scripts/board_update.py`.

**SYS-029 is not verified.** Its criterion asks for 100 real power cuts (B6). The resets of B5 are not power cuts.

## Result

| Test | Limit | Measured | |
|---|---|---|---|
| B1: updates over Wi-Fi, four of the 20 with a file of 1 371 755 or 1 376 251 bytes (maximum: 1 376 256) | 20 of 20, settings the same | 20 of 20, twice | Pass |
| B1: healthy after the start | 3 s | About 0.3 s. Confirmed after 20.3 s | Pass |
| B1: a push each 5 s (second run) | 10 s | 239 accepted, the slowest 7.1 s. 38 more fell in a restart | Pass |
| B1: lowest free heap | 25 % | System 24 560 of 63 264 (38.8 %). TLS 37 660 of 52 000 (72 %) | Pass |
| B1: lowest free stack | 20 % | 21.2 % (log), 33.6 % (main), 36.6 % (network) | Pass |
| B2: nine bad files | All refused, the firmware and the settings stay | 9 of 9 | Pass |
| B3: nine firmware files that do not work | The old one within 60 s of the first start | 9 of 9, at most 46 s | Pass |
| B4: older, new, older, new over USB, then USB over a version on trial | The firmware from USB runs, settings the same | 5 of 5 | Pass |
| B5: 100 resets at random times | A firmware runs, settings the same | 100 of 100 | Pass |
| The page in Chromium | The result is on the page | All six cases below | Pass |
| B6: 100 real power cuts | The same as B5 | | Not run |

## Details

- **Times of an update:** the upload takes 50 to 55 s, or 72 s for the largest files. The board answers again 23 to 27 s after the end of the upload, and confirms after 35 to 39 s.
- **B2, the files:** one changed byte, cut, signed sample program, firmware without Wi-Fi, other hardware, changed signature, no signature, signature of another key, and too large. Each got the correct reason.
- **B3, the old firmware runs again after the first start of the new one:**

| Fault of the new firmware | Time |
|---|---|
| Hangs after 10 s | 32 s |
| Hangs after 24 s and never says that it is healthy | 46 s |
| Never healthy, port 443 does not open, or no identity | 40 to 41 s |
| Hangs before the drivers, after them or at the start of `main`; error in the initialisation | The old one answered 45 s after the restart. This includes the first swap |

- **B3, settings:** three of the files came on the network. There the client changed the name, the highest brightness and the flow. The old firmware had the three new values. The client did not change other settings.
- **B3, an old status on the ring (RISK-002):** from the hang to the start of the old firmware is about 22 s. The accepted time is 25 s.
- **B4:** the older firmware is commit 581d0e91, from before the bootloader. The push token was the same and worked after each change.
- **B5:** 33 resets in an upload (after 99 144 to 953 097 bytes) and 67 after it (0.18 to 44.8 s). A reset during the trial brings the old firmware back: 40 times the last result was "back". This is as designed.
- **The page:** wrong password; file with a bad signature; cancel during the upload; good file; firmware that went back, with the text about it; and the events in "Details". No script error.

## Found during the tests

- **A firmware without the update function got a valid product record.** Lumnal accepted such a file, and then no later update over the network was possible. Corrected, with a test that failed before.
- **A firmware that works for 20 s and then fails is confirmed and stays.** The first file with a hang at 24 s did this, and restarted again and again. Another update over USB repaired it, and the settings stayed. The manual says this. The test file now also never says that it is healthy.
- **A push token is lost when the board restarts at once after it was made.** It is saved after at most 0.3 s. The first run of B1 had such a token, so all its pushes were refused. The second run has the valid result.

## Not run

- B6, real power cuts: they need a power switch.
- A good firmware that confirms itself without Wi-Fi coverage, and with a router that starts late. Unit tests cover the rule.
- The current cap during the trial: the log does not show it. Unit tests cover it.
- The stop of the processor during an erase, in this build. Step 1 measured at most 43 ms: [update-trials.md](update-trials.md).
- The Jenkins settings, with a change during a trial.
- Two people who update at the same time, and a button press during the trial, on the board. They are tested on the PC.
- Other browsers than Chromium, a phone, and a person who follows the manual (TC-397).
- A second board, and the real hardware of Lumnal.
