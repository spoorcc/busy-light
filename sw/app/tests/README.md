# Tests

Every code change in `sw/` is accompanied by tests here (Zephyr ztest, run via `west twister -T sw/app/tests`).
Each test cites the `TC-nnn` it implements. See `docs/process/verification-strategy.md`.

| Suite | Platform | Cases | Covers |
|-------|----------|-------|--------|
| `power_cap/` (`lumnal.power_cap`) | `native_sim/native/64` | 59 | `sw/app/src/power_cap.c`: TC-105 to TC-110 at unit level (SW-005, SW-006, SW-007, SW-008, SW-009, SW-010), explicit clock, fake store |
| `led_out/` (`lumnal.led_out`) | `native_sim/native/64` | 20 | `sw/app/src/led_out.c`: TC-111 (SW-011), one-LED exhaustive, 10 million random frames, a recording driver stub |
| `power_cap_zephyr/` (`lumnal.power_cap_zephyr`) | `native_sim/native/64` | 18 | `sw/app/src/power_cap_zephyr.c` (the Zephyr adapter), `app_config.c`: Kconfig values, pins, call order, edges, watchdog feed, `led_out` hookup. GPIO emulator; `fakes.c` replaces `power_cap_hw.c` |
| `power_cap_app/` (`lumnal.power_cap_app`) | `native_sim/native/64` | 12 | `sw/app/src/app/power_cap_app.c` (ADR-0041): the application layer through fake role ports (`struct power_cap_ports`); boot order, failure paths, pass, edges, cap change, lock, optional log. No GPIO |
| `status_core/` (`lumnal.status_core`) | `native_sim/native/64` | 40 | `sw/app/src/core/` and `app/`, `ports/` (plan 31 steps 1 and 2 host part): restricted JSON extraction (ADR-0005 items 2 and 3), table, level and Jenkins mappers (items 4 to 6), poll interval and failed-poll counter (SYS-006, SYS-007, SYS-010, SYS-032), push handler (SYS-003, SYS-004, SYS-005; 10 000-request random run), poll application over a fake fetch port; pure C |
| `mutants/` | none | none | The named mutants of plan 13 section 6 as patches. Not a Twister suite: `scripts/run_mutants.sh` applies each patch to a scratch copy and expects a failing suite |

The case counts are the `ZTEST` lines in each suite (`python3 scripts/readme_facts.py` counts them).

Run them as `scripts/ci_sw.sh` does:

```sh
ZEPHYR_TOOLCHAIN_VARIANT=host west twister -T sw/app/tests -p native_sim/native/64 --inline-logs
```

Extra checks in `scripts/ci_sw.sh`: gcov coverage thresholds (100 % statement and branch for `led_out.c` and
`power_cap.c`; 90 % and 80 % for the other files), the sanitizers (ASan, LSan, UBSan), a host compile with
`-Wall -Wextra -Werror`, clang-tidy, `scripts/check_led_choke_point.py` and `scripts/check_power_budgets.py`.
The mutation check is a separate command, about 5 minutes: `scripts/run_mutants.sh`.

Each suite has its own devicetree overlay or none (`sw/app/boards/*.overlay` does not apply to a test directory);
`power_cap_zephyr/app.overlay` includes the app overlay of `native_sim`.

What the tests do **not** show: retention of the store over a brown-out and a power-on reset, the real watchdog,
the reset-cause mapping on the ESP32-C3, the interrupt context (the emulator calls the edge callback from the
calling thread), the real LED driver (SW-011 criterion 8), and the target build. These are bench steps or need
the toolchain. The record of the last run is `docs/verification/reports/sw-power-cap-unit-tests.md`.
