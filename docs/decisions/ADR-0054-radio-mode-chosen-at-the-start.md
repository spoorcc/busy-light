# ADR-0054: The radio mode is chosen one time at the start

- **Status:** Accepted (owner, Ben Spoor, 2027-01-01, D149; recorded by the assistant, `docs/journal/2027-01-01-owner-acceptance-adr-0054.md`)
- **Date:** 2027-01-01
- **Deciders / reviewers:** Ben Spoor (owner); goldfish review of plan 41 (RV-056)
- **Related:** SYS-020, SYS-012, SW-005, SW-007, SW-009, SW-011, SW-045, ADR-0053, RISK-076, DEV-016, plan 41

This record changes condition 1 of ADR-0053. The other conditions stay.

## Context and problem
The ESP32-C6 takes up to 504 mA without the LEDs when the radio is at full power. A weak source gives 500 mA. So the radio needs a limit on a weak source: no 802.11b rates and at most 18 dBm. The load is then 425 mA. On a source of 1.5 A the limit is not necessary (D138).

ADR-0053 says how: when the source falls to 500 mA, the radio stops and starts again with the limit. When the source rises, the rates can come back later. So the mode changes while the device works.

The review of plan 41 found that this is hard to do right. The radio can be in a scan, in a join, in the setup network or in an update when it must stop. Each of these needs its own way back.

The [trial on the ESP32-C3](../verification/reports/trial-radio-limit.md) showed that the driver keeps the limit after a start, a join and a setup network. It does not show the current of the ESP32-C6. No such chip was measured.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|---|---|---|
| The current stays in the limit of the source | 5 | SYS-020 |
| Few states, so each can be tested | 5 | SW-045, SW-011 |
| An update or a setup is not broken by a change of the source | 4 | SYS-029, SYS-012 |
| Range and speed on a strong source | 3 | SYS-012, D138 |
| Wi-Fi stays when the source changes | 2 | SYS-012 |

## Alternatives considered
### A. Chosen one time at each start, with one restart when the source gets weaker
The firmware reads the source before the first scan. At 1.5 A or more the radio is full, and in each other case it is limited. When the source gets weaker, the LEDs go dark at once. After 1 s the device restarts and is then limited, until the power is removed.

Pro: one place for the choice. The start is already tested, so there is no new way back. Con: the load can be 547 mA for up to 1.5 s. This is outside USB Type-C, which asks for 60 ms (DEV-016). A restart ends an update that runs.
### B. Always limited
Pro: the simplest, and never an overload. Con: less range on a strong source, also in a home where the charger never changes. The loss of range is not measured.
### C. Changed while the radio works (ADR-0053, condition 1)
Pro: no restart, and the overload can be shorter. Con: new states for a scan, a join, the setup network and an update. Each of them also needs tests. Wi-Fi stops for some seconds in this case also.
### D. Only 18 dBm, with the 802.11b rates
Pro: one call, and the slow rates give range. Con: the datasheet gives no current for this, so the budget has no basis. A measurement on the first board can change this.
### E. Do nothing
The LED budget on a weak source is then below zero. The ring stays dark.

## Comparison
Scores 1 to 5, judgement of the assistant.

| Criterion (weight) | A | B | C | D | E |
|---|---|---|---|---|---|
| Current in the limit (5) | 4 | 5 | 4 | 2 | 1 |
| Few states (5) | 4 | 5 | 1 | 5 | 5 |
| Update and setup not broken (4) | 3 | 5 | 2 | 5 | 5 |
| Range on a strong source (3) | 5 | 2 | 5 | 3 | 5 |
| Wi-Fi stays (2) | 3 | 5 | 3 | 5 | 5 |
| **Sum (max 95)** | **73** | **86** | **54** | **74** | **75** |

B has the highest sum. E is not possible: a dark ring does not meet SYS-020 or the purpose of the product.

## Decision
**A: the mode is chosen one time at the start.** The owner wants the full radio on a strong source and accepts the restart: the typical installation has a fixed charger, and a weaker charger is rare (D138, D144). This weighs more than the sum of the table. The exact rule is SW-045 and plan 41, section 4.3.

B stays ready. It is the same code with a fixed mode, so a later change is small.

## Consequences
- Positive: one choice, before the radio starts. No radio state changes under an update or a setup.
- **Negative / trade-offs accepted:** the short overload (D145, D148, DEV-016). One restart when the source gets weaker. When a stronger source comes later, the radio stays limited until the next start.
- New risks: none. RISK-076 stays: nothing ran on an ESP32-C6.
- Requirements created or changed: SW-045 is new. SYS-020, SW-005, SW-009, SW-011 and SW-036 changed (D145).

## Verification and revisit
- On the PC: TC-407, TC-105, TC-109 and TC-111 in step 5 of plan 41.
- On the first board: the current in both modes, and the time from the fall of the source to the restart (plan 41, section 6.5).
- Revisit when the limited mode takes more than 354 mA at 3.3 V, when it gives too little range at the place of the owner, or when the restart happens in normal use. B or D is then the first proposal.

## Critical review notes
"The highest sum is B. Why not B?" B is safer and simpler. The difference is the range on a strong source, and nobody measured it. The owner gave it more weight and knows the typical installation. When the first board shows a small difference, B is the better choice.

"A restart is a strong answer to a small change." True. It happens at most one time between two power-ups, and it uses a way that is tested for each start. The alternative C needs four new ways.
