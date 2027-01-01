# ADR-0053: ESP32-C6 in place of the ESP32-C3

- **Status:** Accepted (owner, Ben Spoor, 2027-01-01, D138, in the working session, with the rule of condition 1; recorded by the assistant, `docs/journal/2027-01-01-owner-decision-esp32c6.md`)
- **Date:** 2027-01-01
- **Deciders / reviewers:** Ben Spoor (owner); no review yet
- **Related:** NEED-009, NEED-014, SYS-012, SYS-020, SYS-021, SYS-023, SYS-026, SYS-029, SYS-043, SW-011, SW-037, ADR-0002, ADR-0003, ADR-0007, ADR-0050, ADR-0052, RISK-004, RISK-072

This record supersedes ADR-0002.

## Context and problem
The firmware for the ESP32-C3 is almost at the limit of the chip: 8 304 of 360 208 bytes of static RAM are free (2 %). ADR-0002 asks for a new look at the choice when less than 25 % is free. New functions, such as a post-quantum signature (ADR-0052), need more.

The board is not ordered, so a change costs least now. On 2027-01-01 the owner decided to switch, and not to order a development kit (D137).

What was found in the [trial build](../verification/reports/spike-esp32c6-build.md):

| Fact | Evidence |
|---|---|
| 102 096 of 491 024 bytes of static RAM are free with the same functions (21 %) | build |
| The bootloader and the partitions need no change, the firmware about 20 lines | build |
| The image without a network starts | emulator |
| The module has the same 53 pads in the same places | KiCad library |
| Pins have other functions. USB moves, and GPIO10 does not exist | datasheet v1.5 |
| At 500 mA nothing is left for the LEDs, unless the transmitter gets a limit | calculation |

**Not known:** whether Wi-Fi, TLS, the setup network, an update and the watchdogs work on a C6 chip. Nothing ran on one.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|---|---|---|
| RAM for later functions | 5 | SYS-026, SYS-029 |
| The first board works | 4 | SYS-012, SYS-023 |
| Light and Wi-Fi from a source of 500 mA | 4 | SYS-020, SW-011 |
| Board area | 4 | NEED-014 |
| Unit cost | 3 | NEED-009, SYS-021 |
| Work and time before the order | 3 | owner |
| Protection in the chip | 3 | SYS-043, ADR-0007 |

## Alternatives considered
### A. Keep the ESP32-C3
Its best point: everything is tested on a development kit, with 40 updates and a run of 12 hours. The board design exists. Con: each new function must first free memory. Later, a change of the chip needs a new board and new radio tests.
### B. ESP32-C6, with a development kit first
A kit shows each fault of the software before the board order. Con: the price of a kit and the delivery time.
### C. ESP32-C6, with our own board as the first hardware
No kit, and the board order does not wait for one. Con: when the first board does not work, the fault can be in the board, in the solder work or in the software. There is no good example to compare it with.
### D. Do nothing now, and decide later
Con: the order of the board then fixes the C3, and a later change costs a second board.

### E. A second USB port for power
A question of the owner, next to the choice of the chip. It gives more current only with two cables. Each port needs a connector, protection and a current limit, and a circuit must keep one source from feeding the other. The present port already takes 850 mA from a source of 1.5 A. Refused (D138).

The ESP32-S3 also has 512 KB of RAM. It is not scored: its module is larger (from memory, verify), and it was not built.

## Comparison
Scores 1 to 5, judgement of the assistant. D is the same as A until the order.

| Criterion (weight) | A | B | C |
|---|---|---|---|
| RAM (5) | 1 | 4 | 4 |
| The first board works (4) | 5 | 4 | 2 |
| Source of 500 mA (4) | 3 | 2 | 2 |
| Board area (4) | 5 | 5 | 5 |
| Unit cost (3) | 5 | 4 | 4 |
| Work and time (3) | 4 | 2 | 3 |
| Protection in the chip (3) | 2 | 4 | 4 |
| **Sum (max 130)** | **90** | **94** | **89** |

The sums are close. They do not decide alone.

## Decision
**C: the ESP32-C6-MINI-1 with 4 MB of flash, and our own board as the first hardware.** The owner chose this. The assistant recommends B, because a kit removes the largest risk for little money. C is acceptable with these conditions:

1. **Power first.** The LED budget is calculated again before the schematic changes, and the owner approves it (SW-011). Rule of the owner (D138): **the 802.11b rates are off on a source of 500 mA, and can be used on a source of 1.5 A or more.** The Wi-Fi library can change this only before the radio starts. So the plan must design this order:
   - Wi-Fi starts after the stable reading of the source (SW-005). Without a clear reading, the rates are off.
   - When the source falls to 500 mA, the radio stops and the LEDs go to the lowest cap at once. Wi-Fi then starts again without the rates.
   - When the source rises to 1.5 A, the LEDs get more at once. The rates can wait for the next start of Wi-Fi.
2. **The first order is a small test lot** and never a lot for users. The quantity is an owner decision at the order.
3. **The board can always be repaired:** the USB of the chip, the serial lines and the start pin for the download mode can be reached on each test board.
4. **No eFuse** is written on these boards. `scripts/flash_board.sh` gets the addresses of the C6 before the first flash.
5. **The emulator and a build for the C6** are in the checks of each pull request.
6. **The ESP32-C3 build stays** until a C6 board passed the tests. So the code that both chips share is still tested on the C3 kit.

## Consequences
- Positive: about 12 times as much free RAM. The stack guard and the bootloader stay. The secure boot of this chip can use elliptic curves (ADR-0052).
- **Negative / trade-offs accepted:** the first boards can need a second version. The board tests of plans 39 and 40 must be done again. On a source of 500 mA the range can be shorter. Wi-Fi is away for some seconds when the source falls to 500 mA.
- New risks: RISK-076 (the first C6 hardware is our own board), and a note at RISK-004.
- Requirements created or changed: SW-011 (budgets), the pin requirements in `hw.md`, and the texts that name the ESP32-C3. Each change needs approval. Schematic, routing, parts record, 3.3 V regulator and technical file follow in a plan.

## Verification and revisit
- Before the order: a new power budget, a check of the regulator at the higher peak, the rule checks of the board, and a stock check.
- On the first board: start over USB, the Wi-Fi procedure of plan 39, tests B1 to B5 of plan 40, the lowest free heap, and the current at 5 V.
- Revisit when a first board does not join a network, when the transmitter limit gives too little range in the home of the owner, or when the module has no stock.

## Critical review notes
"A kit costs less than one failed board." True, and the assistant advises it. Conditions 2 and 3 limit the loss to one small lot and its delivery time. The owner can still order a kit until the board order.

"The C6 makes the power problem worse." True at full transmit power. Without the 802.11b rates, the calculation leaves more for the LEDs than now: 75.2 mA in place of 46.4 mA. The C3 could get the same limit, so this is not an advantage of the C6.
