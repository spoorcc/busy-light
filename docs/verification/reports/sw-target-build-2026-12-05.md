# Evidence: target build of `sw/app` after plan 13 S2 (SW-009, SW-010, SW-011)

- **Status:** Draft (author's record; no goldfish or owner review). **Date:** 2026-12-05. **Author:** assistant.
- **Result in one line:** **target build not run, and target build not in CI.** No RISC-V toolchain was available in this session (no Zephyr SDK, no `riscv64-zephyr-elf-gcc`), so `sw/app` was built for `native_sim` only. Nothing was flashed. No hardware, no dev kit and no bench were used.
- **Plan:** `docs/plans/13-no-hardware-current-gate.md` section 4 and step S2. The previous target build, `sw-target-build-2026-11-18.md`, built the app of plan 07 increment 1 (no gate logic in the image); it says nothing about the code of this change set.

## What was built and run
| Item | Result |
|---|---|
| `west build -b native_sim/native/64 sw/app --pristine` (host gcc 13.3.0, `ZEPHYR_TOOLCHAIN_VARIANT=host`) | built, no warning (`-Wall -Wextra -Werror` is set in `sw/app/CMakeLists.txt`) |
| run of the native_sim binary | prints "busy-light starting", a warning that watchdog0 is absent on this board (counted no-op feed), then "power cap started: reset cause 0, locked 0" |
| `west build -b esp32c3_devkitm sw/app` | **not run** |

## What the target build must show (open, for the person who has the toolchain)
Run `ZEPHYR_TOOLCHAIN_VARIANT=zephyr west build -b esp32c3_devkitm sw/app --pristine` and record the exact toolchain version, the warnings, and the FLASH and RAM use, as `sw-target-build-2026-11-18.md` does. Points that only this build or the bench can settle:
1. `sw/app/boards/esp32c3_devkitm.overlay` builds with the binding `sw/app/dts/bindings/busy-light,pins.yaml`, and `BUILD_ASSERT` in `power_cap_hw.c` does not fire (the board has `watchdog0`; read in `zephyr/boards/espressif/esp32c3_devkitm/esp32c3_devkitm.dts`, line 30, not built).
2. The retained store: `power_cap_hw.c` puts it in `.rtc_noinit`. The section exists in `zephyr/soc/espressif/esp32c3/default.ld` (read, not built). Retention over a forced brown-out, and clearing on a power cycle, are bench steps (TC-107).
3. The reset-cause mapping: `hwinfo_esp32.c` reports `RESET_BROWNOUT` (read, not run). Which ESP32-C3 reset reasons the brown-out detector and the supply collapse really give is a bench step.
4. The real watchdog (`wdt_install_timeout`, `wdt_setup` on `wdt0`) is never run in any host test.
5. The pull-down on the four unused pins and the absence of a pull on GPIO0 are tested on the GPIO emulator only (flags set by the glue); the real pin state needs a probe on the board.

## Why the target build is not in CI
No CI job builds the target today: the `software` job installs a host compiler for `native_sim` only (`.github/workflows/ci.yml`). Adding a target job needs the Zephyr SDK or the RISC-V toolchain on the runner; this change set does not add one. `scripts/ci_sw.sh` states this in its header.
