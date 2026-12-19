# 30 -- Firmware ports and adapters (design and record)

- **Status:** Draft. Steps 1 to 9 are done on the branch: the application calls role ports, the Zephyr adapter implements them, the host suite passes on the author's machine with a scratchpad ztest shim (not in the repo; twister not run), and the structural check runs in `ci_sw.sh`. ADR-0040 is Proposed and amended for the arm/disarm and reset-cause decisions (section 7); the owner decides it. Goldfish review RV-039: readiness NO-GO, not approved; re-review pending the remaining decisions.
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
| `disarm_edges`, `arm_edges` | Supply state, `disarm`, `arm` | outbound | Amended into ADR-0040 (owner decision 1): the supply state port includes arm and disarm, since they act on the same pins. |
| edge callback passed to `arm_edges` | Supply events (`supply_event_sink`) | inbound | the core owns the sink; the adapter keeps the pointer until disarm |
| `store_read`, `store_write` | Power-state, `load`, `save` | outbound | one record, as now |
| `reset_cause` | Power-state, `reset_cause` | outbound | Amended into ADR-0040 (owner decision 2): read once at boot with the store, so it stays in the power-state port. |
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
| gcov on `power_cap_app.c` from that run | 100 % lines, 100 % branches. The CI gate for `power_cap_app.c` is 90 % lines and 80 % branches (`scripts/ci_sw.sh`, the `app/` gate); it is not in the 100 % list (`PURE_C`: `power_cap`, `led_out`). |
| `west twister -T sw/app/tests -p native_sim/native/64 --enable-coverage` (all four app suites, host gcc) | **passed**: 4 of 4 configurations, 109 of 109 test cases, including `power_cap_app` (12) and the `power_cap_zephyr` glue suite (18). Run on the branch at d440ea8 with `ZEPHYR_TOOLCHAIN_VARIANT=host` (no Zephyr SDK in the container). |
| Coverage gates of `ci_sw.sh` on that run | **passed**: `power_cap.c` 100 % lines and branches, `led_out.c` 100 %, the other `app/` and `src/` files at or above 90 % lines and 80 % branches (`power_cap_app.c` 100 %, `power_cap_zephyr.c` 96 %) |
| Sanitizers (`--enable-asan --enable-lsan --enable-ubsan`) | **passed**: 109 of 109 test cases |
| `west build -b native_sim/native/64 sw/app --pristine` | **passed** |
| Zephyr build with the Zephyr SDK toolchain (CI) | not run here: the container has no SDK. CI uses it, so the result there is not yet seen. |
| Target build `esp32c3_devkitm` | not run (RISC-V toolchain), as before |

The adapter `power_cap_zephyr.c` is compiled and tested by the native_sim glue suite (twister row above). The earlier review by reading still applies to the GPIO calls and the interrupt code on the target, which only the hardware bench test can confirm.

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

- **Owner decision 3 (safety review, RV-039), decided 2026-12-19 and implemented:** a failed start after `wdt_start` keeps the watchdog running and unfed, so the device resets into a known state (a WATCHDOG cause, counted toward the SW-007 lock), and the edges are disarmed before the start returns. Done in `sw/app/src/app/power_cap_app.c` (disarm after a failed `arm` and after a failed `led_out_init`); the `main.c` comment is corrected; the tests `test_arm_failure_fails_the_start` and `test_led_out_refusal_fails_the_start` check the disarm, the unfed watchdog and the order. Verified only on the host, compiled against a minimal ztest stand-in (the Zephyr SDK and `west twister` were not available in this session); the twister and CI runs are still to be seen.
- **Not covered by decision 3, open:** if `wdt_start` itself fails, no watchdog runs, so nothing resets the device and `main` returns with no feed. The decision covers a failure after the watchdog started. The owner decides what the device does without a watchdog (for example a deliberate halt with the outputs dark, or a reset loop bounded by SW-007).
- **Edges armed after a failed start (review RV-039, high):** resolved with decision 3 for the app layer. The adapter's arm rollback (below) is still open.
- **Owner decision 4, open: edge ISR writes the retained store (review RV-039, high):** `power_cap_on_edge` calls `store_save` (`power_cap.c:175-180`), so the interrupt context does a store write, not only a latch. Recorded direction: correct the "latches only" wording in `ports/supply_events.h` (not yet done), and measure ISR duration on target against the SW-009 latency budget. The store is `.rtc_noinit` (RAM), so the cost is likely small. Defer the write to the loop only if that breaks SW-007 persistence.
- **Possible lost update of the supply flag (review RV-039, medium, unconfirmed by test):** the loop reads and clears `supply_flag` (`power_cap.c:296-297`) with no atomic guard against the ISR that sets it (`power_cap.c:175`). Not confirmed on target.
- Arm rollback: if the second or third edge install fails, the edges already installed stay enabled (`power_cap_zephyr.c:163-171`). Not changed by this refactor; pre-existing.
- Unreadable reset cause: `hwinfo_get_reset_cause` errors map to `POWER_RESET_OTHER`, which never counts as an event (`power_cap_hw.c:47-49`). Pre-existing; owner decision on the fallback.
- The 12-case host run is now reproduced by twister in the repo (section 5); the scratchpad ztest shim is no longer needed for the record.

- Native_sim twister, sanitizers, coverage gates and the native_sim application build now pass (section 5). The CI run with the Zephyr SDK toolchain and the target build `esp32c3_devkitm` are still to be seen before merge.
- ADR-0040 needs the owner's acceptance. The goldfish review ran (record: `docs/reviews/RV-039-adr-0040-goldfish.md`); the implementation-readiness check returned NO-GO, so the design is not accepted and the branch code depends on an unaccepted ADR.
- **Decided (2026-12-19):** `reset_cause` stays in the power-state port; arm and disarm stay in the supply-state port. Both are recorded as amendments in ADR-0040.
- **Owner decision 5, open:** accept ADR-0040 after the amendments above and the decisions still open, then re-run `egm-review`. Merge only after the Zephyr SDK CI build passes.
- Whether the device services port should be split into watchdog and time. ADR-0040 keeps them together; split only when a second implementation exists.
- The timing tick (main loop) is still a direct call from the adapter. It becomes a port only when a second caller exists.
- `docs/architecture/blocks.md` ARCH-011 names a `core/` directory for a PC runtime; reconcile the layer names with it when the first feature port is planned.
- Future ports (operator commands, status feed) need approved requirements before code (CLAUDE.md rule 1).
