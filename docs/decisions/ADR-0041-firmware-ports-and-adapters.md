# ADR-0041: Firmware structure: ports and adapters in C

- **Status:** Proposed. Revised 2026-12-19 (role-based ports, replacing the first draft's single platform table and device-named ports). Amended 2026-12-19: the supply-state port carries arm and disarm of the supply edges; the power-state port carries the reset-cause read (both owner decisions, plan 30 section 7). Amended 2026-12-19 (owner decision 3, RV-039): failure contract for a start after the watchdog has started: the watchdog is not fed, so the device resets into a known state (a watchdog reset, counted by SW-007), and the edges are disarmed before the start returns. A failure of `wdt_start` itself is not covered and stays open. Not Accepted until the owner accepts this record.
- **Date:** 2026-12-19
- **Deciders / reviewers:** Ben Spoor (owner). Not reviewed by a goldfish subagent (the owner did not ask for one in this session; see plan 30).
- **Related:** SW-005, SW-006, SW-007, SW-008, SW-009, SW-010, SW-011, ADR-0001 (coding standard), ADR-0004 (LED limiter), ADR-0036, plan 13, plan 30

## Context and problem

The power cap and the LED limiter (SW-005 to SW-011) are the only software in `sw/app/src` today. The logic is in `power_cap.c` and `led_out.c`, which have no Zephyr include and are tested on the host. The Zephyr glue reaches the GPIO pins, the interrupts, the retained store, the watchdog, the clock and the log.

The owner has fixed two constraints: the implementation stays in C, and every external dependency goes through a port, with no new requirement needed for this structure.

Two things are still open. The planned features (the operator button, the Jenkins poll and push, SYS-003 to SYS-040) have draft requirements, so their ports can be named but not coded. And the first draft of this ADR bundled all platform calls into one table and named the inbound ports after devices (`on_edge`, `on_press`, `on_source`). Review against the ports-and-adapters sources showed that this is not the pattern: a port names what the core needs or offers, and the core owns it. Cockburn's own preference is a small number of ports per application ([Noback's summary](https://matthiasnoback.nl/2017/08/layers-ports-and-adapters-part-3-ports-and-adapters/)); [Kokonatt](https://www.kokonatt.com/blog/hexagonal-architecture-python/) names port proliferation as the usual failure; and [Stubert](https://embeddeduse.com/2023/08/24/ports-and-adapters-architecture-the-pattern/) keeps I/O in the adapters. The sources are summaries; the original 2005 paper by [Cockburn](https://alistair.cockburn.us/hexagonal-architecture) has not been checked line by line for this ADR.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Core runs and is tested on the host without Zephyr | 5 | SW-011 criterion (2); 100 % host coverage of `led_out.c`, `power_cap.c` (`scripts/ci_sw.sh`) |
| Behaviour unchanged by the structure change | 5 | SW-005 to SW-011 (approved) |
| One place for the LED output (choke point) | 5 | SW-011 criterion (12), `scripts/check_led_choke_point.py` |
| Port count proportionate to the code (a few per boundary) | 4 | Ports-and-adapters sources (Cockburn, Kokonatt): small number, no proliferation |
| Ports named by intent, not by device or transport | 4 | Ports-and-adapters sources (Kokonatt, Stubert) |
| Fits the toolchain and the coding standard (CERT C, MISRA C subset) | 4 | ADR-0001, CLAUDE.md rule 5 |
| Size of the change and the risk to the approved, tested glue | 3 | Process: change only against approved requirements |
| Fits the planned features still to come | 3 | SYS-003 to SYS-040 (not approved) |

## Alternatives considered

### A. One platform table (the first draft's code)
One struct holds every platform call: pin reads, interrupt arming, the retained store, the watchdog, the clock and the log. The application is pure C and tested with a fake table.
- Pros: works today; the application is host-testable; no further change.
- Cons: one port with many reasons to change; the names are GPIO and Zephyr names, not intent; the table grows with every feature; a fake must fake all of it.

### B. Role ports, named by intent (chosen)
Inbound ports are what the outside world asks of the core; outbound ports are what the core needs from the platform. Each port has one role and one reason to change. Adapters translate devices and protocols into port calls. Time and logging are utilities, not ports.
- Pros: a few ports, each named for a role the requirements already state; the core names no device; each port has a clear fake; the same ports will serve the button and the Jenkins adapters later.
- Cons: a refactor of the current table; the boundary is a judgement, and wrong boundaries are costly to move; more small files.

### C. One port per device (the first draft's diagram)
A port per GPIO line, per button, per server, per storage area.
- Pros: each adapter has one port.
- Cons: the core is coupled to the hardware layout; a rewired pin changes the core's interface; the port count grows with the hardware.

### D. One port per use case
Each use case of the core gets its own port (for example one per requirement).
- Pros: maximal separation; fits a command-handler style.
- Cons: the extreme Cockburn describes as "hundreds of ports" for large applications ([Noback](https://matthiasnoback.nl/2017/08/layers-ports-and-adapters-part-3-ports-and-adapters/)); the power cap has about six use cases, so the ports would be one-method interfaces with a single implementation each.

### E. Zephyr APIs called from the application
The application calls `gpio_*`, `wdt_*` and `k_*` directly, and the tests use the Zephyr emulators.
- Pros: no port code.
- Cons: the application depends on Zephyr headers and cannot be compiled on the host; the tests need the emulator; the dependency rule is broken.

## Comparison

Scores 1 (poor) to 5 (good); total = sum of weight x score. Scores are the author's judgement, not reviewed. Checked with a script: A 123, B 156, C 117, D 129, E 107.

| Criterion (weight) | A | B | C | D | E |
|--------------------|---|---|---|---|---|
| Host-testable core (5) | 4 | 5 | 5 | 5 | 2 |
| Behaviour unchanged (5) | 5 | 5 | 4 | 4 | 4 |
| One LED choke point (5) | 5 | 5 | 5 | 5 | 5 |
| Port count proportionate (4) | 2 | 5 | 1 | 1 | 4 |
| Named by intent (4) | 1 | 5 | 2 | 5 | 2 |
| Toolchain and standard fit (4) | 5 | 5 | 5 | 5 | 4 |
| Size and risk of change (3) | 5 | 3 | 2 | 1 | 2 |
| Fits planned features (3) | 2 | 4 | 3 | 4 | 2 |
| **Weighted total** | **123** | **156** | **117** | **129** | **107** |

## Decision

We choose B: role ports named by intent. The core owns the ports. The ports are:

**Inbound (the core is told things):**

| Port | Role | Adapter today | Requirement | Status |
|------|------|---------------|-------------|--------|
| Supply events | supply lost (falling edge), advertised current changed | GPIO interrupts (supply, CC, fault pins) | SW-008, SW-009 | in code (`ports/supply_events.h`, plan 30 step 7). "Supply restored" is not an event in the code or the requirements. |
| Timing tick | the loop asks the core to run one pass | Zephyr main loop | SW-005, SW-010 | not a port yet: a direct call from the adapter; it becomes a port when a second caller exists (plan 30, section 7) |
| Operator commands | a user request from the button or the web API | none | SYS-017 (button, draft), ARCH-016 (web, draft) | planned, not coded; provisional, not decided (payload, auth and parsing side open) |
| Status feed | a status received from a source | none | ARCH-012 (draft), SYS-003 to SYS-006 | planned, not coded |

**Outbound (the core needs things from the platform):**

| Port | Role | Adapter today | Requirement |
|------|------|---------------|-------------|
| Supply state | read the current supply and advertised-current state; configure the input pins; arm and disarm the supply-edge interrupts, which act on the same pins (`prepare`, `arm`, `disarm`) | GPIO pins | SW-009 |
| Power-state store | load and save the retained power state (one record); read the reset cause once at boot (`reset_cause`), since it is read together with the store | `.rtc_noinit` via `power_cap_hw`; reset cause from the hardware info driver | SW-007 |
| Device services | kick the watchdog; read the time in milliseconds | watchdog driver; Zephyr kernel clock | SW-010, SW-005 |
| LED frames | send one frame through the choke point | `led_driver.h` (stub today) | SW-011 |

**Utilities, not ports:** logging (Zephyr log) is injected as a plain function, not a port. A port is added only when a second implementation is needed.

The first draft's diagram (device-named ports, one table) is withdrawn. The inbound ports of the first draft (`on_edge`, `on_press`, `on_source`) are replaced by the table above.

## Consequences

- Positive: the core owns a few ports, each with one role; the port names match the requirements; the planned button and Jenkins adapters plug into existing roles without touching the core.
- **Negative / trade-offs accepted:**
  - The role ports are in the code on the working branch (plan 30, steps 7 to 9): the single platform table is removed and the Zephyr adapter implements each role. The Zephyr build is not yet run, so the match to this ADR is verified on the host only.
  - Amended (owner decisions, plan 30 section 7). (a) Arm and disarm of the supply edges are part of the supply state port, because they act on the same pins as the reads; the port is no longer read-only. A separate port was rejected to keep the port count down (criterion weight 4); split it when a second implementation exists. (b) The reset cause is read once at boot in the power-state port, with the store, so the port also names it.
  - The device services port bundles two roles (watchdog and time). That is a deliberate trade: two small functions do not justify two ports yet. If one of them needs a second implementation, split it.
  - Logging is not a port, so a Zephyr log call could appear in the core by mistake. Mitigation: the structural check `scripts/check_port_boundary.py` (16 pytest cases) fails when one of 11 listed core files includes a `zephyr/` header or a named adapter header. It is a denylist over a fixed file list: a new core file is not scanned until it is added, legacy names such as `<zephyr.h>` are not caught, and includes are not followed. It checks includes only, not symbols.
  - The boundary can still be wrong. The Operator commands and Status feed ports are drawn from draft requirements and may change when those are approved.
- New risks (to add to the risk register): a wrong port boundary is costly to change once adapters exist. Mitigation: keep the planned ports unbuilt until their requirements are approved.
- Requirements created or changed: none. Owner decision, 2026-12-19: no new SW requirement for this structure.

## Verification and revisit

- Host: the core and application compile with the CI flags (`scripts/ci_sw.sh`); the host suite `sw/app/tests/power_cap_app` runs against a fake of each port.
- Zephyr: `west twister -T sw/app/tests` on native_sim, including the glue suite, and the coverage gates. Not run in the working container.
- After the refactor: one fake and one adapter test per port; a structural check that the core includes no Zephyr header and no adapter header.
- Revisit when: the operator-command or status-feed requirements are approved (add the inbound ports then); a second hardware target needs a second adapter for a port; or any port is found to have two reasons to change.
