# ADR-0042: Settings are added as complete copies, and the flash is erased only at start

- **Status:** Accepted (owner, Ben Spoor, 2026-12-24; `docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`)
- **Date:** 2026-12-24
- **Deciders / reviewers:** the owner. Drafted by the assistant.
- **Related:** SYS-019, SYS-029, SYS-041, SW-005, SW-006, SW-011, SW-017, ARCH-018, RISK-017, ADR-0007, plan 33

## Context and problem

The device must keep its settings through a power cut, also when the cut comes during a write (SYS-019). Plan 02, section 4.10 recommended the Zephyr settings subsystem on NVS. That recommendation was made before anyone tested it with power cuts.

The ESP32-C3 has one core and runs its program from the same flash. During an erase, the program waits. So an erase can delay the reaction to a weaker USB source (SW-006, [100] ms) and the main loop (SW-011, [50] ms).

**Not known:** the erase time of the flash in the module, and how a real flash behaves when the power falls during an erase. Both need the board.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|---|---|---|
| No loss of settings at a power cut | 5 | SYS-019 |
| No erase while the LEDs are in use | 5 | SW-006, SW-011 |
| Several settings change together, or not at all | 3 | SYS-019 |
| Little own code to maintain | 3 | - |
| Works after an update and after a rollback | 3 | SYS-029 |
| Easy to test without hardware | 3 | - |

## Alternatives considered

### A. Zephyr settings subsystem on NVS

Upstream code with many users. Each setting is written separately. NVS erases a sector when the old one is full, so a save sometimes erases and sometimes does not. The metadata of NVS has a CRC of 8 bits.

### B. NVS with fixed numbers, without the settings subsystem

As A, with one entry for each setting and easier tests. The same metadata.

### C. Four sectors in turn, one complete copy in each

A save erases the oldest sector and writes all settings there. The last good copy is never touched. Each save needs an erase while the device runs. This was the first proposal. The review (RV-044) showed what it costs: the main loop stops for up to 0.6 s, and the light must go almost dark at each save.

### E. Complete copies added one after the other, erase only at start

A save adds a complete copy of all settings behind the last one, in small pieces. Each copy has a sequence number and a CRC-32. The start uses the valid copy with the highest number and then erases the old sectors, before the LEDs are in use. Own code, estimated at 300 to 400 lines of C. When all sectors are full, the device refuses changes until the next start.

### D. Do nothing

The device forgets the chosen flow at each power cut. SYS-019 is not met.

ZMS, the newer storage of Zephyr, was also tried. The trial gave results that look like a fault in the trial, so there is no statement about ZMS.

## Evidence

Throwaway programs, 2026-12-24. They are not in the repository. A, B and C ran on `native_sim` with Zephyr v4.5.0, E ran as a program on the PC. The power stops at a random byte. That byte is programmed in part, or the sector is erased in part. Some starts are also cut.

| Candidate | Cuts | Cuts after which a setting was lost |
|---|---|---|
| A | 400 000 | 2. One of them lost all settings |
| B | 400 000 | 3 |
| C | 400 000 | 0 |
| E | 188 000 | 0. No old byte stayed after 30 496 cuts in a wipe, if the wipe was in force |
| E with write faults, and with a second good copy | 125 000 | 0 |

The first version of E lost settings in 13 % of the cuts: a new copy started inside the declared length of a damaged copy, and the next start skipped it. Plan 33 prevents this (revision 4: rules 1 and 8), and a mutant must test it. With write faults, E also lost settings when the next copy came directly after a failed one (395 of 30 000). Rule 7 prevents this.

Limits of this evidence: the damage model is an assumption and not a measurement. The programs of E and of the others are not the same. The cuts hit writes far more often than erases. The difference between the candidates is small in number. A and B would probably pass the 1000 cuts of SYS-019.

## Comparison

Points from 1 (bad) to 5 (good), times the weight.

| Criterion | A | B | C | D | E |
|---|---|---|---|---|---|
| No loss at a power cut (5) | 4 | 4 | 5 | 1 | 5 |
| No erase while the LEDs are in use (5) | 2 | 2 | 1 | 5 | 5 |
| Change together (3) | 2 | 3 | 5 | 1 | 5 |
| Little own code (3) | 5 | 4 | 2 | 5 | 1 |
| Update and rollback (3) | 4 | 3 | 4 | 1 | 4 |
| Easy to test (3) | 2 | 4 | 5 | 3 | 5 |
| **Sum** | **69** | **72** | **78** | **60** | **95** |

The points are a judgement of the assistant. With weight 5 for "little own code" and weight 2 for "no erase while the LEDs are in use", E still has the most points (82; C 79, B 74, A 73).

## Decision

E. While the device runs it only adds small pieces, so the LEDs, the power cap and the flash limit are not affected. The erase happens at start, with the LEDs dark and the cap at DEFAULT.

## Consequences

- **Positive:** all settings change together. No dimming at a save. The core is plain C and runs in a test on a PC.
- **Negative / trade-offs accepted:** we maintain the code. The device can save at least 10 times between two starts, and about 60 times with settings of 300 bytes. Then it must start again to save more. A start after a save takes longer (one sector for each 4 KiB of saves, [600] ms at most for each). All settings together are limited to [2016] bytes. Parts of Zephyr that need the settings subsystem (for example its list of Wi-Fi networks) cannot use this store without an adapter.
- **New risks:** RISK-067.
- **Requirements created or changed:** SW-023, SW-024, SW-025.

## Verification and revisit

TC-371 to TC-373 on the PC, and TC-019 with a real power switch on the board. Revisit if the settings need more than [2016] bytes, if users reach the limit of saves, if a needed Zephyr part requires its settings subsystem, or if the board test loses a setting.

## Critical review notes

Strongest objection: "Do not write your own storage." The answer: upstream code would probably pass the requirement, and this remains the fallback. NVS erases while the device runs, and that breaks SW-011 as written. E is chosen for this reason, not for the few lost cases in 400 000.
