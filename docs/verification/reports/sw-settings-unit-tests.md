# Evidence: host tests of the settings store (plan 33; SYS-019, SW-023, SW-024, SW-025)

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Evidence of runs on a PC and in QEMU. Nothing ran on hardware, so SYS-019 (TC-019) and the board part of SW-024 (TC-372) are not verified.
- **Basis:** plan 33 revision 8, ADR-0042, review RV-044 (GO on revision 6 with corrections). No other reader reviewed revisions 7 and 8 or the code.
- **Code:** `sw/app/src/cfg/`, `sw/app/src/crc32.c`, `app_start.c`, `app_frame.c`, `flow_thread.c`, `main.c`, the partitions in `sw/app/boards/`, and the simulation page.
- **Tests:** `sw/app/tests/cfg_store/` (44 cases), `cfg_records/` (9), `cfg_service/` (17), `cfg_flash/` (2), `app_start/` (6), `sw/app/sim_tests/`, `scripts/tests/test_sim_settings_image.py`.

## What was run

Environment: Zephyr v4.5.0, host gcc, `native_sim/native/64`; Zephyr SDK 1.0.1 and Espressif QEMU for the ESP32-C3. The commands of `scripts/ci_sw.sh` and `scripts/ci_sim.sh` were run one by one. The scripts themselves were not run from start to end.

| Step | Result as observed |
|---|---|
| All 18 suites with gcov | 300 of 300 cases passed |
| Coverage of `cfg_store.c`, `cfg_records.c` and `crc32.c` | 100 % of lines and branches |
| Coverage of the other new files, lines | `cfg_service.c` 100 %, `app_frame.c` 100 %, `app_start.c` 95 %, `cfg_flash_zephyr.c` 92 % (the missing lines are error returns) |
| Random power cuts in the suite (TC-371) | At least 100 000 cuts, checked by the test itself. No loss |
| Longer random run with three other seeds, outside the suite | 1 980 000 starts, of which 90 000 with flash errors and 90 000 with wrong bits. No loss |
| `cfg_store` and `cfg_records` with ASan, LSan and UBSan | 53 of 53 cases passed |
| `cfg_service`, `cfg_flash`, `app_start` and the changed suites with the same sanitizers | 99 of 99 cases passed |
| Mutants of the store and the records | 27 of 27 killed with a host build of the suites. The random tests were short in this run. One of the 27 was also run with `scripts/run_mutants.sh` |
| Mutants of the service and the start | 11 of 11 killed with `scripts/run_mutants.sh` |
| No erase after the first pass, at most 64 bytes in a pass (TC-372) | Passed on the simulated flash of Zephyr, during saves, a full area and a wipe |
| Wipe (TC-373) | Passed: no byte of the old settings after the next complete start |
| The simulation by HTTP and in a browser | 50 of 50 cases passed. The process was killed after a save, and the next start had the chosen flow |
| ESP32-C3 image (`scripts/sim_target.sh`) | Builds: flash 149 284 bytes, data RAM 93 888 bytes. Starts once in QEMU with an empty area, and with settings made by `scripts/sim_settings_image.py` it starts the stored flow |
| Stack of the main thread in QEMU | At most 1308 of 2048 bytes, at a start that copies damaged settings. A save was not in this run |
| Host compile and clang-tidy of the pure C files | no finding |

## Defects found on the way

- The C library of the ESP32-C3 has no `EUCLEAN`, so the image did not build. The code is now `-ENOTEMPTY`. The PC build did not show this.
- The patch of the older mutant `mux-dead-thread-not-seen` did not compile with `-Werror`. It is corrected and is killed.
- Ten script tests failed after the earlier commits of the day: eight counts of requirements, risks and test cases, the mutant above, and the list of permitted calls of the flow files. They are corrected.

## What this does not show

- Real power cuts (TC-019: 1000 cuts with a switched supply).
- The time of an erase and of a write on the module, and the loop period during a write.
- Two faults at the same time. Plan 33 section 7 names two such cases that can lose settings or bring old settings back.
- A wipe by a user: no button or page starts it yet.
