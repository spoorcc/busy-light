# 30 -- Firmware ports and adapters (design and record)

- **Status:** Draft. Implemented on the branch; the owner decides ADR-0040 (Proposed). Not reviewed by goldfish subagents: the owner did not ask for them in this session.
- **Date:** 2026-12-19  **Owner:** Ben Spoor
- **Area:** sw (`sw/app/src`, `sw/app/tests`, `scripts/ci_sw.sh`)
- **Requirements addressed:** SW-005, SW-006, SW-007, SW-008, SW-009, SW-010, SW-011 (all approved). No new requirement (owner decision, 2026-12-19).
- **Decision record:** ADR-0040 (Proposed, alternatives A to D).

## 1. Goal

Structure the existing power cap firmware as ports and adapters in C (ADR-0040): the application sequence depends on no platform; every external dependency is reached through a port; the behaviour does not change.

## 2. Layers after this change

| Layer | Files | Depends on |
|-------|-------|-----------|
| Domain | `power_cap.c/.h`, `led_out.c/.h` (unchanged) | nothing outside the project |
| Application | `app/power_cap_app.c/.h` (new) | domain, `ports/platform_port.h` |
| Ports | `ports/platform_port.h` (new): platform table; `led_driver.h` (existing): LED output | domain types only |
| Adapters (Zephyr) | `power_cap_zephyr.c/.h` (rewritten: fills the table), `power_cap_hw.c/.h` (unchanged: retained store, reset cause, watchdog), `led_driver_stub.c`, `app_config.c` | Zephyr, ports, application |
| Composition | `main.c` (unchanged) calls `power_cap_zephyr_init` and `power_cap_zephyr_run` | adapters |

The dependency rule: the domain and the application include no Zephyr header and no adapter header. The LED port is called only from `led_out.c` (`scripts/check_led_choke_point.py`).

## 3. Port inventory

| Port (field of `struct platform_port`) | Replaces, in the Zephyr adapter | Requirement |
|-----------------------------------------|----------------------------------|-------------|
| `configure_inputs`, `read_input`, `disarm_edges`, `arm_edges` | GPIO configuration, reads, interrupt install | SW-009 |
| `reset_cause`, `store_read`, `store_write` | `power_cap_hw_*` | SW-007 |
| `wdt_start`, `wdt_feed` | `power_cap_hw_wdt_*` | SW-010 |
| `now_ms` | `k_uptime_get_32` | SW-005, SW-010 |
| `event` | `LOG_*` of the start, the cap change, the lock and the watchdog failure | observability (plan 13) |
| (LED output, `led_driver.h`) | `led_driver_send` (called only by `led_out.c`) | SW-011 |

## 4. Steps and what was done

1. Port header `sw/app/src/ports/platform_port.h`: done.
2. Application `sw/app/src/app/power_cap_app.c/.h` with the boot sequence and the pass moved from the glue, same order of calls: done.
3. Adapter `sw/app/src/power_cap_zephyr.c` rewritten to fill the table; entry points `power_cap_zephyr_init/pass/run/led_out/ctx` kept, so `sw/app/tests/power_cap_zephyr` (glue suite) and its fakes are unchanged: done.
4. CMake: `sw/app/CMakeLists.txt` adds `src` as an include root and the application file; the glue suite's CMake adds the application file: done.
5. Host check of the application: `scripts/ci_sw.sh` compiles it pure (`-Werror`) and runs clang-tidy on it: done in the script; run locally (see section 5).
6. Test suite `sw/app/tests/power_cap_app` with a fake platform table (ten cases, sections 5 and 6): written and run locally through a ztest shim.
7. ADR-0040, this plan, `sw/app/tests/README.md`, `CHANGELOG.md`: done.

## 5. Verification record (this change)

| Check | Result |
|-------|--------|
| `gcc -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only` on `power_cap_app.c` (CI flags) | passed after one fix (missing `<stddef.h>`, found by this check) |
| Same flags on `power_cap.c`, `led_out.c` (unchanged) | passed |
| `clang-tidy --config-file=sw/.clang-tidy` on `power_cap_app.c` | no findings in project code (warnings from system headers suppressed, as in CI) |
| `scripts/check_led_choke_point.py` | passed |
| `scripts/check_power_budgets.py` | passed |
| `sw/app/tests/power_cap_app`, built with gcc against a local ztest shim (`-Werror`), run | 10 of 10 passed |
| gcov on `power_cap_app.c` from that run | 98.46 % lines (gate 90 %), 96.15 % branches taken (gate 80 %) |
| Zephyr build and twister (`west twister -T sw/app/tests`, native_sim), the glue suite, the coverage gates of `ci_sw.sh` | **not run**: no Zephyr toolchain in the working container. Needed before merge. |
| Target build `esp32c3_devkitm` | not run (RISC-V toolchain), as before |

The adapter `power_cap_zephyr.c` is not compiled here (it needs Zephyr headers). Its review is by reading against the previous version: the same calls in the same order; the GPIO code and the interrupt code are unchanged; the events map one to one to the old log lines.

## 6. Test cases of the new suite

`power_cap_app`: boot order and the started event; refusal of bad arguments before any platform call; configure failure; watchdog failure reported with its code; arm failure; led_out refusal; pass reads and one feed; edges from the platform latch in the domain; cap change reaches the held frame and the event; lock reported once.

## 7. Open points

- Zephyr build and native_sim suites must run before this is merged (section 5).
- ADR-0040 needs the owner's acceptance. Goldfish review not run.
- `docs/architecture/blocks.md` ARCH-011 names a `core/` directory for a PC runtime; the naming of the future layers should be reconciled with it when the first feature port is planned.
- Future ports (source, network, web) need approved requirements before code (CLAUDE.md rule 1).
