# 30 -- Firmware ports and adapters (design and record)

- **Status:** Draft. Steps 1 to 9 are done on the branch: the application calls role ports, the Zephyr adapter implements them, the host suite passes, and the structural check runs in `ci_sw.sh`. ADR-0040 is Proposed; the owner decides it.
- **Date:** 2026-12-19 (revised the same day to match ADR-0040 and the role ports)  **Owner:** Ben Spoor
- **Area:** sw (`sw/app/src`, `sw/app/tests`, `scripts/ci_sw.sh`)
- **Requirements addressed:** SW-005, SW-006, SW-007, SW-008, SW-009, SW-010, SW-011 (all approved). No new requirement (owner decision, 2026-12-19).
- **Decision record:** ADR-0040 (Proposed; role ports owned by the core, alternatives A to E).
- **EGM review record:** not run. The owner did not ask for goldfish subagents in this session.

## 1. Goal

Structure the power cap firmware as ports and adapters in C (ADR-0040): the core owns its ports, named by the role they play for the core; adapters translate devices into port calls; the behaviour does not change.

## 2. Where the code is, and where ADR-0040 says it should go

| Layer | Now (in code, branch) | Target (ADR-0040) |
|-------|-----------------------|-------------------|
| Domain | `power_cap.c/.h`, `led_out.c/.h`, unchanged | same |
| Application | `app/power_cap_app.c/.h`: boot sequence and loop pass, calling the role ports through `struct power_cap_ports` | same |
| Ports (core-owned) | `ports/supply_events.h` (inbound), `ports/supply_state.h`, `ports/power_state.h`, `ports/device_services.h` (outbound); `ports/app_log.h` (utility, not a port); `led_driver.h` for LED frames | role ports, owned by the core (section 3) |
| Adapters (Zephyr) | `power_cap_zephyr.c` implements the role ports with the GPIO pins and edges, `power_cap_hw.c` (store, reset cause, watchdog), the kernel clock and the log | one adapter per role: GPIO pins and edges, power-state store, device services, LED driver |
| Composition | `main.c` calls `power_cap_zephyr_init` and `power_cap_zephyr_run` | same |

Dependency rule (both): the domain and the application include no Zephyr header and no adapter header. The LED port is called only from `led_out.c` (`scripts/check_led_choke_point.py`).

## 3. Port mapping: the former single table to the role ports

The former `struct platform_port` (one table with every platform call) and where each field went:

| Former field | Role port (ADR-0040) | Direction | Note |
|--------------|----------------------|-----------|------|
| `read_input` (CC) | Supply state, `advertised_high` | outbound | intent-named: "supply state", not "pin" |
| `read_input` (supply) | Supply state, `supply_good` | outbound | GATE_OK_RB (ADR-0036) |
| `configure_inputs` | Supply state, `prepare` | outbound | pin setup (SW-009) |
| `disarm_edges`, `arm_edges` | Supply state, `disarm`, `arm` | outbound | **deviation from ADR-0040, to confirm:** ADR-0040 names the supply state port as a read port only. Arm and disarm act on the same pins, and a separate port would hold one function. |
| edge callback passed to `arm_edges` | Supply events (`supply_event_sink`) | inbound | the core owns the sink; the adapter keeps the pointer until disarm |
| `store_read`, `store_write` | Power-state, `load`, `save` | outbound | one record, as now |
| `reset_cause` | Power-state, `reset_cause` | outbound | **open point:** ADR-0040 does not name it. It is read once at boot with the store, so it is placed there. Confirm with the owner. |
| `wdt_start`, `wdt_feed` | Device services | outbound | ADR-0040 bundles watchdog and time on purpose |
| `now_ms` | Device services, `now_ms` | outbound | as above |
| `event` | Logging utility (`app_log_fn`) | — | ADR-0040: logging is a utility. The core calls a plain function; the adapter maps each event to `LOG_*` |
| (main loop calling `power_cap_app_pass`) | Timing tick | inbound | today a direct call from the adapter's loop; no port yet (see section 7) |
| (LED frames, `led_driver.h`) | LED frames | outbound | already a port, unchanged |
| (planned) button, Jenkins poll and push | Operator commands, Status feed | inbound | not coded: requirements are draft |

## 4. Steps and what was done

1. Application `sw/app/src/app/power_cap_app.c/.h` with the boot sequence and the pass, same order of calls: done.
2. Adapter `sw/app/src/power_cap_zephyr.c` with the entry points `power_cap_zephyr_init/pass/run/led_out/ctx` kept, so `sw/app/tests/power_cap_zephyr` (glue suite) keeps its entry points: done.
3. CMake: `sw/app/CMakeLists.txt` adds `src` as an include root and the application file; the glue suite's CMake adds the application file: done.
4. Host check of the application: `scripts/ci_sw.sh` compiles it pure (`-Werror`) and runs clang-tidy on it: done in the script; run locally (section 5).
5. Test suite `sw/app/tests/power_cap_app` (section 6): done, first against one table, now against the role ports.
6. ADR-0040 (role ports, alternatives A to E), this plan, `sw/app/tests/README.md`, `CHANGELOG.md`, the figure `docs/diagrams/graphviz/sw-ports-adapters.dot`: done.
7. Single table split into role ports (`ports/supply_events.h`, `supply_state.h`, `power_state.h`, `device_services.h`) and `struct power_cap_ports` in `power_cap_app.h`; the Zephyr adapter implements each role; `ports/platform_port.h` is removed: done.
8. Logging as a plain utility (`ports/app_log.h`, `app_log_fn`) replaces the `event` field; the application treats a NULL log as "no log": done (part of step 7 in the code).
9. **Structural check** `scripts/check_port_boundary.py` (tests `scripts/tests/test_check_port_boundary.py`, 16 cases): the core (domain, `app/`, `ports/`) includes no `zephyr/` header and no adapter header (`power_cap_hw.h`, `power_cap_zephyr.h`, `led_driver_stub.h`, `app_config.h`). A missing core file fails. Run in `ci_sw.sh`: done. The check is by include, not by symbol: a core file could still call a Zephyr function through a header it does not include, which only review catches.

Steps 7 to 9 are the change the ADR asks for, and the check that keeps it so.

## 5. Verification record (this change)

| Check | Result |
|-------|--------|
| `gcc -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only` on `app/power_cap_app.c`, `power_cap.c`, `led_out.c` (CI flags) | passed |
| Same flags on each role-port header (`supply_events.h`, `supply_state.h`, `power_state.h`, `device_services.h`, `app_log.h`) | passed |
| `clang-tidy --config-file=sw/.clang-tidy` on `power_cap_app.c` | passed (exit 0; no warnings in project files, 276 suppressed in system headers), re-run on the branch |
| `gcc` with CI flags on `power_cap.c`, `led_out.c` | passed, re-run on the branch |
| `scripts/check_port_boundary.py` and its 16 pytest cases | passed, re-run on the branch |
| `sw/app/tests/power_cap_app`, built with gcc against a local ztest shim (`-std=gnu11 -Wall -Wextra -Wconversion`), run | 12 of 12 passed |
| gcov on `power_cap_app.c` from that run | 100 % lines, 100 % branches (CI gate for pure files: 100 %) |
| Zephyr build and twister (`west twister -T sw/app/tests`, native_sim), the glue suite, the coverage gates of `ci_sw.sh` | **not run**: no Zephyr toolchain in the working container. Needed before merge. |
| Target build `esp32c3_devkitm` | not run (RISC-V toolchain), as before |

The adapter `power_cap_zephyr.c` is not compiled here (it needs Zephyr headers). Its review is by reading against the previous version: the same GPIO calls, the same interrupt code, the same call order in the application; each role port maps one-to-one to the functions of the former table.

The `-Wpedantic` flag is not applied to the test build because the ztest shim's `ZTEST_SUITE` macro ends in a semicolon; the CI pedantic gate covers the application source only.

The figure (`sw-ports-adapters.dot`) is rendered with `neato -n2`; the render was checked by eye, not by `build_diagrams.sh --check` (needs the Mermaid and WaveDrom tools).

## 6. Test cases of the suite

`power_cap_app` (12 cases, one fake per role port, all recording into one call record):

- boot order and the started event (SW-007, SW-009);
- refusal of bad arguments before any port call;
- a NULL log port is allowed and reports nothing;
- configure failure stops before the watchdog and the edges;
- watchdog failure is reported with its code and the edges stay disarmed;
- arm failure fails the start;
- led_out refusal fails the start (SW-011);
- pass reads both inputs, takes the time, feeds the watchdog once (SW-010);
- an edge from the supply sink latches in the domain and does not feed the watchdog;
- cap change reaches the held frame and the log port (SW-011);
- lock reported once per start (SW-007);
- a domain config that breaks the reaction bound (SW-006) is refused after the disarm only.

## 7. Open points

- Zephyr build and native_sim suites must run before this is merged (section 5).
- ADR-0040 needs the owner's acceptance. Goldfish review not run.
- **Owner decision needed:** where `reset_cause` belongs. It is in the power-state port for now (section 3).
- **Owner decision needed:** arm and disarm in the supply-state port. ADR-0040 has no such operation; the code has it. Either amend ADR-0040 or move arm and disarm to a separate port.
- Whether the device services port should be split into watchdog and time. ADR-0040 keeps them together; split only when a second implementation exists.
- The timing tick (main loop) is still a direct call from the adapter. It becomes a port only when a second caller exists.
- `docs/architecture/blocks.md` ARCH-011 names a `core/` directory for a PC runtime; reconcile the layer names with it when the first feature port is planned.
- Future ports (operator commands, status feed) need approved requirements before code (CLAUDE.md rule 1).
