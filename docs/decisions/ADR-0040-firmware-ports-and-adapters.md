# ADR-0040: Firmware structure: ports and adapters in C

- **Status:** Proposed. The owner chose the direction on 2026-12-19 ("stay in C, ports for all, no new requirement required"). Not Accepted until the owner accepts this record.
- **Date:** 2026-12-19
- **Deciders / reviewers:** Ben Spoor (owner). Not reviewed by a goldfish subagent (the owner did not ask for one in this session; see plan 30).
- **Related:** SW-005, SW-006, SW-007, SW-008, SW-009, SW-010, SW-011, ADR-0001 (coding standard), ADR-0004 (LED limiter), ADR-0036, plan 13, plan 30

## Context and problem

The power cap and the LED limiter (SW-005 to SW-011) are the only software in `sw/app/src` today. The logic is in `power_cap.c` and `led_out.c`, which have no Zephyr include and are tested on the host. The glue `power_cap_zephyr.c` mixes four things: the application sequence (boot, watchdog, edges, pass), the GPIO wiring, the Zephyr clock and log, and the composition. The hardware seam `power_cap_hw.h` is already a link-time seam, which is replaced by fakes in the glue test. The planned software (sources, mapping, network, web) is not yet approved; its structure should not be decided by the glue of today.

The owner has fixed two constraints: the implementation stays in C, and every external dependency goes through a port. The owner has also decided that no new software requirement is needed for this structure change. The change must keep behaviour identical to the approved requirements.

Not known yet: how the unbuilt features (SYS-003 to SYS-040) map onto ports. This ADR fixes the rule and the port mechanism, not those ports.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Domain runs and is tested on the host without Zephyr | 5 | SW-011 criterion (2) and the 100 % host coverage of `led_out.c`, `power_cap.c` (`scripts/ci_sw.sh`) |
| Behaviour unchanged by the structure change | 5 | SW-005 to SW-011 (approved) |
| One place for the LED output (choke point) | 5 | SW-011 criterion (12), `scripts/check_led_choke_point.py` |
| Fits the coding standard (CERT C, MISRA C subset) and the toolchain | 4 | ADR-0001, CLAUDE.md rule 5 |
| Testability of the application with fakes (no GPIO emulator needed) | 4 | Verification strategy (`docs/process/verification-strategy.md`) |
| Size of the change and the risk to the approved, tested glue | 3 | Process: change only against approved requirements |
| Fits the features still to come (more ports) | 3 | SYS-003 to SYS-040 (not approved) |

## Alternatives considered

### A. Keep the current layout (do nothing / defer)
Leave the glue as it is and add new features into `power_cap_zephyr.c` when they come.
- Pros: no change, no risk to the tested glue.
- Cons: the Zephyr calls stay in the same file as the sequence; each new feature adds to the mix; the sequence can be tested only through the native_sim GPIO emulator; the owner's constraint "ports for all" is not met.

### B. Ports and adapters in C (chosen)
A pure-C application layer `sw/app/src/app/power_cap_app.c` calls the platform only through `struct platform_port` (`sw/app/src/ports/platform_port.h`), a table of function pointers, in the style of `power_cap_ops` that already exists. The Zephyr adapter `power_cap_zephyr.c` fills the table. The LED output stays on the existing port `led_driver.h`, called only by `led_out.c`.
- Pros: same language, toolchain and coding rules; the application compiles and runs on the host with a fake table (ten tests in `sw/app/tests/power_cap_app`, run on gcc during this change); the domain files and their suites are unchanged; the public entry points `power_cap_zephyr_*` and the fakes of the glue suite are unchanged.
- Cons: a function-pointer table has no compile-time check that every port is filled in (the adapter must fill all fields; the application does not check for NULL); a `void *user` argument is passed by hand; a new port is a manual addition to the struct and the adapter.

### C. C++ with abstract interface classes
Ports as abstract classes, adapters as subclasses.
- Pros: compile-time check of overrides; a common idiom for hexagonal design.
- Cons: the owner chose C; the coding standard is CERT C and a MISRA C subset (ADR-0001), so C++ would need a new standard basis and deviations (`DEV-nnn`); Zephyr's C++ support is a separate configuration; more change to the toolchain than the gain is worth here.

### D. Zephyr driver API as the port (no own table)
Let the application call the Zephyr driver API (`gpio_*`, `wdt_*`, `k_*`) directly, and fake the drivers.
- Pros: no table; Zephyr already has device abstractions.
- Cons: the application depends on Zephyr headers, so it cannot run on the host without the Zephyr tree; the fakes must emulate driver behaviour rather than a simple port; the dependency rule of the onion is broken.

## Comparison

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| Host-testable domain and application (5) | 2 | 5 | 5 | 2 |
| Behaviour unchanged (5) | 5 | 5 | 4 | 4 |
| One LED choke point (5) | 5 | 5 | 5 | 5 |
| Standard and toolchain fit (4) | 5 | 5 | 2 | 4 |
| Testability with fakes (4) | 2 | 5 | 5 | 2 |
| Size and risk of change (3) | 5 | 3 | 2 | 2 |
| Fits future ports (3) | 1 | 4 | 5 | 3 |
| **Weighted total** | **106** | **136** | **119** | **94** |

Scores are 1 (poor) to 5 (good); total = sum of weight x score. The totals are the author's scoring and not reviewed.

## Decision

We choose B: ports and adapters in C (weighted total 136, highest of the four; the next is C at 119). The application layer owns the sequence and reaches the platform only through `struct platform_port`. The LED output stays on `led_driver.h`, the existing port and choke point. The domain files do not change.

## Consequences

- Positive: the application is tested on the host; the platform table documents every external dependency in one header; the glue keeps its entry points, so the approved tests of the glue suite still apply.
- **Negative / trade-offs accepted:**
  - The table is not checked by the compiler for completeness. A test that fills all fields (in `power_cap_app` and in `power_cap_zephyr`) is the check.
  - The application does not check its table for NULL function pointers. The adapter is the only creator of the table and is reviewed as such.
  - Two places now name the same events (`PLATFORM_EVENT_*` and the log text in the adapter). A change to one needs the other.
  - The LED output is not in the table: it stays a link-time port, so its test is still the stub of `led_out`.
  - Behaviour is claimed unchanged on the host only. The Zephyr build and the native_sim suites were not run in this change (no Zephyr toolchain in the working container); see plan 30, section 5.
- New risks (to add to the risk register): a mis-filled port field in a future adapter silently falls back to nothing (a NULL call would fault). Mitigation: a test per port in the adapter suite.
- Requirements created or changed: none. Owner decision, 2026-12-19: no new SW requirement for this structure. Traceability is to SW-005 to SW-011 as they are approved.

## Verification and revisit

- Host: `gcc -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only` on `app/power_cap_app.c` (in `scripts/ci_sw.sh`); clang-tidy with `sw/.clang-tidy`; the host suite `sw/app/tests/power_cap_app` built with a ztest shim (recorded in plan 30, section 5).
- Zephyr: `west twister -T sw/app/tests` on native_sim (the power_cap, led_out, power_cap_zephyr and power_cap_app suites) and the 100 % / 90 % gates of `scripts/ci_sw.sh`. Not run here.
- Revisit when: a second adapter target is added (a port then needs a second implementation), or when the first feature port (source, network or web) is approved. If a port table grows past about 15 fields, reconsider C++ (alternative C) with a new ADR.
