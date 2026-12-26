# ADR-0041: Simulate the firmware with native_sim, and check the ESP32-C3 build in QEMU

- **Status:** Accepted (owner, Ben Spoor, 2026-12-24, chat answer "Accept and go"; recorded by the assistant, `docs/journal/2026-12-24-simulator-and-flow-text-approval.md`)
- **Date:** 2026-12-24
- **Deciders / reviewers:** owner (the choice); RV-042 (goldfish review of plan 32)
- **Related:** SYS-037, SYS-025, SW-011, ADR-0002, ADR-0008, plan 32

## Context and problem
The owner wants to develop the firmware without hardware, use its web interface in a browser and see the LEDs. The request named Renode or the
Zephyr simulator. No open simulator that we found models the Wi-Fi radio of the ESP32-C3.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| The browser reaches the web server of the firmware | 5 | SYS-037 |
| The test reads the 36 LED values after the limiter | 5 | SYS-037, SW-011 |
| Little own simulator code to maintain | 4 | NEED-011 |
| Runs the real ESP32-C3 image | 3 | SYS-037 |
| Open tools, usable in CI | 4 | SYS-024, SYS-037 |

## Alternatives considered

### A. native_sim for development, Espressif QEMU for the target image
Both are in Zephyr v4.5.0. Tried on 2026-12-24: web page, LED frame, HTTPS and stored settings on `native_sim`; the firmware boots in QEMU. QEMU has no Wi-Fi, SPI, RMT or GPIO matrix.
### B. native_sim only
The least work. Faults of the RISC-V build show only on a dev kit.
### C. Renode
Renode 1.17.1 has models for the ESP32, S2 and S3 only (source read). We would write the ESP32-C3 platform and a network path.
### D. Do nothing: dev kit only
Real Wi-Fi and LEDs. No repeatable test in CI.

## Comparison
Scores 1 to 5, judgement of the assistant.

| Criterion | A | B | C | D |
|-----------|---|---|---|---|
| Browser (5) | 5 | 5 | 2 | 5 |
| LED values (5) | 5 | 5 | 2 | 2 |
| Little own code (4) | 4 | 5 | 1 | 5 |
| Real image (3) | 3 | 1 | 4 | 5 |
| Open, CI (4) | 4 | 5 | 4 | 1 |
| **Total (max 105)** | **91** | **93** | **52** | **74** |

## Decision
Option A. Option B scores two points more, because QEMU adds a large download and a script. We take A because the target build ran in no CI job until now, and
the QEMU job closes that gap at the same time.

## Consequences
- Positive: the web interface and the LED behaviour can be developed and tested on a PC and in CI.
- **Negative / trade-offs accepted:** two simulators; about 240 MB of downloads in one CI job; Wi-Fi, SoftAP, LED timing and heap limits are not shown and still need a dev kit.
- New risks: a green simulation is taken as proof for the target. The guide lists what is not covered.
- Requirements created or changed: SYS-037.

## Verification and revisit
TC-037. Revisit when Renode gets an ESP32-C3 platform, or Zephyr gets a network driver for the ESP32-C3 in QEMU.

## Critical review notes
Strongest objection: `native_sim` runs PC code, so it hides memory and timing faults. Answer: true; the target size is recorded and dev kit tests stay mandatory.
