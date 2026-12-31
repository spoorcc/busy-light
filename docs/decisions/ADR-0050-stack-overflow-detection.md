# ADR-0050: Detection of a stack overflow on the ESP32-C3

- **Status:** Accepted (owner, 2026-12-31, D126)
- **Date:** 2026-12-31
- **Deciders / reviewers:** Ben Spoor (owner)
- **Related:** SW-037, SW-010, SW-002, RISK-018, RISK-072

## Context and problem
SW-037 asks for the detection of a stack overflow. Zephyr v4.5.0 has no hardware protection for the ESP32-C3. The chip has two units that can do it: the memory protection of the CPU (PMP), and a debug assist unit that compares the stack pointer with a limit. RAM is the scarcest resource (RISK-072).

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Finds each case of TC-399 | 5 | SW-037 |
| Little RAM | 5 | SW-002 |
| No change to Zephyr itself | 3 | SYS-025 |
| Little time at each thread switch | 2 | SW-002 |

## Alternatives considered

### A. The debug assist unit, with the software marks
Zephyr has a connection for a guard of the chip (`CONFIG_CUSTOM_STACK_GUARD`). Strongest case: no RAM for each stack, and it finds a jump over all marks. Cons: about 60 lines of our own near the interrupt entry. The hit is an interrupt, so it comes late while interrupts are off.

### B. PMP, with the software marks
Strongest case: the code is in Zephyr and other chips use it. The CPU stops at the wrong access itself. Cons: a closed area below each stack, 512 bytes by default. With 18 threads that is about 9 KB, and [1.2] KB is free. The linker file of Zephyr for this chip has no support for it.

### C. Only the software marks (canaries and sentinel)
Strongest case: options only. Cons: on the board it did not find a jump over the marks, and an overflow in an interrupt gave an exception without its cause.

## Comparison
Scores 0 to 5, judgement of the assistant.

| Criterion (weight) | A | B | C |
|--------------------|---|---|---|
| Finds each case (5) | 5 | 4 | 2 |
| Little RAM (5) | 4 | 0 | 5 |
| No change to Zephyr (3) | 4 | 1 | 5 |
| Little time (2) | 4 | 3 | 5 |
| **Sum (max 75)** | **65** | **29** | **60** |

B was not built. Its score for "finds each case" is an estimate: a jump larger than the closed area can miss it.

## Decision
Option A: `sw/app/src/stack_guard.c`, the default canaries and the sentinel.
- The canary is in the data of each thread (`CONFIG_STACK_CANARIES_TLS`). The Wi-Fi image is then 65 KB smaller than with one value for all threads, and each thread has its own value.
- When the guard cannot start, the device writes an error and continues with the software checks. The light has priority.
- After a hit the device stops, and the watchdog restarts it. No restart by the fault handler: SW-007 counts the resets of the watchdog.

## Consequences
- Positive: an overflow no longer passes without a sign.
- Negative: static RAM is about 1.1 KB more. The names of the functions are internal to Zephyr, so an update of Zephyr can change them. Then the build fails.
- The drivers of Zephyr start before the guard, without it.

## Verification and revisit
- TC-399.
- Revisit when: Zephyr supports the hardware protection of this chip, or the chip changes.

## Critical review notes
Strongest objection: "C has almost the same score with no code of our own." The case that C misses is the one that an attacker wants, because nothing stops the device. The owner asked for the hardware.
