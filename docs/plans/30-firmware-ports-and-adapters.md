# 30 -- Firmware ports and adapters (design and record)

- **Status:** Draft. Step 1 to 7 are done on the branch (a single platform table, verified on the host). Steps 8 to 10 (the role ports of ADR-0040) are not started. ADR-0040 is Proposed; the owner decides it.
- **Date:** 2026-12-19 (revised the same day to match ADR-0040)  **Owner:** Ben Spoor
- **Area:** sw (`sw/app/src`, `sw/app/tests`, `scripts/ci_sw.sh`)
- **Requirements addressed:** SW-005, SW-006, SW-007, SW-008, SW-009, SW-010, SW-011 (all approved). No new requirement (owner decision, 2026-12-19).
- **Decision record:** ADR-0040 (Proposed; role ports owned by the core, alternatives A to E).
- **EGM review record:** not run. The owner did not ask for goldfish subagents in this session.

## 1. Goal

Structure the power cap firmware as ports and adapters in C (ADR-0040): the core owns its ports, named by the role they play for the core; adapters translate devices into port calls; the behaviour does not change.

## 2. Where the code is, and where ADR-0040 says it should go

The code has one step of the target design so far. The table below separates them.

| Layer | Now (in code, branch) | Target (ADR-0040) |
|-------|-----------------------|-------------------|
| Domain | `power_cap.c/.h`, `led_out.c/.h`, unchanged | same |
| Application | `app/power_cap_app.c/.h`: boot sequence and loop pass, calling one platform table | same sequence, calling the role ports |
| Ports | `ports/platform_port.h`: one table with every platform call; `led_driver.h` for LED frames | role ports, owned by the core (section 3) |
| Adapters (Zephyr) | `power_cap_zephyr.c` fills the table; `power_cap_hw.c` (store, reset cause, watchdog) | one adapter per role: GPIO pins and edges, power-state store, device services, LED driver |
| Composition | `main.c` calls `power_cap_zephyr_init` and `power_cap_zephyr_run` | same |

Dependency rule (both): the domain and the application include no Zephyr header and no adapter header. The LED port is called only from `led_out.c` (`scripts/check_led_choke_point.py`).

## 3. Port mapping: current table to role ports

The current `struct platform_port` fields and where each goes under ADR-0040:

| Current field | Role port (ADR-0040) | Direction | Note |
|---------------|----------------------|-----------|------|
| `read_input` (CC, supply) | Supply state | outbound | intent-named: "supply state", not "pin" |
| `configure_inputs`, `disarm_edges`, `arm_edges` | adapter internals of Supply events and Supply state | — | GPIO setup stays in the adapter |
| edge callback passed to `arm_edges` | Supply events | inbound | today a function pointer inside the table; becomes a port the core owns |
| `store_read`, `store_write` | Power-state store | outbound | one record, as now |
| `reset_cause` | Power-state store (boot input) | outbound | open point: ADR-0040 does not name it. It is read once at boot with the store, so it is placed there. Confirm before coding |
| `wdt_start`, `wdt_feed` | Device services | outbound | ADR-0040 bundles watchdog and time on purpose |
| `now_ms` | Device services | outbound | as above |
| `event` | not a port: a logging utility injected as a plain function | — | ADR-0040: logging is a utility |
| (main loop calling `power_cap_app_pass`) | Timing tick | inbound | today a direct call from the adapter |
| (LED frames, `led_driver.h`) | LED frames | outbound | already a port, unchanged |
| (planned) button, Jenkins poll and push | Operator commands, Status feed | inbound | not coded: requirements are draft |

## 4. Steps and what was done

1. Port header `sw/app/src/ports/platform_port.h`: done (single table; to be split, step 8).
2. Application `sw/app/src/app/power_cap_app.c/.h` with the boot sequence and the pass, same order of calls: done.
3. Adapter `sw/app/src/power_cap_zephyr.c` filling the table; entry points `power_cap_zephyr_init/pass/run/led_out/ctx` kept, so `sw/app/tests/power_cap_zephyr` (glue suite) and its fakes are unchanged: done.
4. CMake: `sw/app/CMakeLists.txt` adds `src` as an include root and the application file; the glue suite's CMake adds the application file: done.
5. Host check of the application: `scripts/ci_sw.sh` compiles it pure (`-Werror`) and runs clang-tidy on it: done in the script; run locally (section 5).
6. Test suite `sw/app/tests/power_cap_app` with a fake of the single table (ten cases, section 6): written and run locally through a ztest shim.
7. ADR-0040 (revised to role ports), this plan, `sw/app/tests/README.md`, `CHANGELOG.md`, the figure `docs/diagrams/graphviz/sw-ports-adapters.dot` (role ports, neato): done.
8. **Split the single table into the role ports** of section 3. Not started. Each role port gets: a fake for the core tests, an adapter in the Zephyr glue, and a test per port. The inbound edge callback becomes a port. The loop calls the timing tick port.
9. **Structural check** that the core and application include no Zephyr header and no adapter header, in the style of `check_led_choke_point.py`. Not started.
10. **Logging utility**: replace the `event` field with a plain logging function injected into the application. Not started.

Steps 8 to 10 are the change the ADR asks for. Until they are done, the code does not match ADR-0040.

## 5. Verification record (step 1 to 7, this change)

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

The figure (`sw-ports-adapters.dot`) is rendered with `neato -n2`; the render was checked by eye, not by `build_diagrams.sh --check` (needs the Mermaid and WaveDrom tools).

## 6. Test cases of the new suite

`power_cap_app`: boot order and the started event; refusal of bad arguments before any platform call; configure failure; watchdog failure reported with its code; arm failure; led_out refusal; pass reads and one feed; edges from the platform latch in the domain; cap change reaches the held frame and the event; lock reported once. These test the single table; steps 8 and 9 add one test per role port.

## 7. Open points

- Zephyr build and native_sim suites must run before this is merged (section 5).
- ADR-0040 needs the owner's acceptance. Goldfish review not run.
- Where `reset_cause` belongs (section 3). Decide with the owner before step 8.
- Whether the device services port should be split into watchdog and time. ADR-0040 keeps them together; split only when a second implementation exists.
- `docs/architecture/blocks.md` ARCH-011 names a `core/` directory for a PC runtime; reconcile the layer names with it when the first feature port is planned.
- Future ports (operator commands, status feed) need approved requirements before code (CLAUDE.md rule 1).
