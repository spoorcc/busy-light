# Energy use and light source rules

- **Status:** Draft. Not reviewed. **Nothing was measured.** All values are calculations from datasheets and assumptions.
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** Regulation (EU) 2023/826 (standby), (EU) 2019/2020 (light sources) and (EU) 2019/2015 (energy label), all read. The scope is not settled (issue #57, issue #58).

## 1. States of the unit

| State | What works | Name in (EU) 2023/826, if in scope | Limit |
|-------|------------|------------------------------------|-------|
| Light on | Ring, network | Main function | none |
| Ring off, network on | Network, waits for a new state | Networked standby | 2.00 W |
| Ring off, network lost | Tries to connect again | Networked standby | 2.00 W |
| Set-up network open | Web page; at most [10] min | Main function *(verify)* | none |
| Off | Does not exist: **there is no off switch** | Off mode | 0.50 W, if it existed |

The limit of 0.50 W for standby applies when the user has switched the wireless connection off. A product that relies on one wireless connection needs no such switch. So this state does not exist on Lumnal. An earlier version of this document used 0.50 W for a lost network. That was wrong.

**A question of principle:** is a dark ring a standby, or is it the state "nothing to show"? A dark ring can carry information. The working position is the strict one: a dark ring is standby.

## 2. Power with the ring off

The current at 5 V is almost the same as at 3.3 V, because the regulator is linear.

| Part | Best case | Worst case | Source |
|------|-----------|------------|--------|
| Radio module | 28 mA: radio sleeps between packets | 82 mA: receives all the time | Module datasheet, `docs/verification/reports/spike-7-5-power-budget-paper.md` |
| Other logic | 5 mA | 5 mA | Assumption of that report |
| 36 dark LEDs | 0.04 mA: 1 uA each, no data | 43 mA: 1.2 mA each | Datasheet for the best case; assumption of SW-011 for the worst case |
| **Total at 5 V** | **33 mA, 0.17 W** | **130 mA, 0.65 W** | Sum |
| At the mains side | about 0.3 W | about 1.0 W | Assumed: efficiency 0.7 and 0.1 W for the charger itself |

**Meaning:**

- 2.00 W with network looks reachable, with a margin of 1 W or more.
- A lost network is the worst case, because the radio then listens all the time. It must pass also.
- The dark current of the LEDs is the largest unknown. It is one quick measurement on the prototype.
- The charger of the user is part of the result. The information must name the charger that was used.

## 3. Requirements of (EU) 2023/826, if in scope

| Requirement | Carried by | Gap |
|-------------|------------|-----|
| Networked standby at most 2.00 W | SYS-071 (Draft) | Measurement TC-378 |
| Goes to networked standby by itself after at most 20 min, on at delivery and after a reset | SYS-082 (Draft): 20 min without a change | Test TC-398 |
| The user can switch this off, but not during set-up, and gets a warning about the energy | SYS-082 (Draft) | Text in the interface and in the manual |
| The user can turn off the wireless connection | not needed | The unit relies on one wireless connection |
| Information on power, times and settings | SYS-070 (Draft) | Text M21 of the information list |
| Technical file with the values and the method | This document | Values |

## 4. Is the ring a light source?

A light source in the sense of (EU) 2019/2020 has a white light **and** a flux from 60 lm to 82 000 lm. The estimates are from section 4.3 of `../03-risk-and-safety/product-safety-risk-assessment.md`.

| Cap | Typical flux | Highest bin | Below 60 lm |
|-----|--------------|-------------|-------------|
| 500 mA (default) | 6 lm | 12 lm | Yes |
| 850 mA (interim) | 50 lm | 100 lm | **Not sure** |
| 1350 mA (top, locked) | 113 lm | 227 lm | No |

The diffuser takes a part of the light, so the unit gives less than the bare LEDs.

Three arguments, from strong to weak:

1. **The unit stays below 60 lm.** This is a measurement, and it ends the discussion.
2. **It is made for signals.** Annex III has an exemption for signalling. The text of the product and its advertising must agree with this.
3. **It cannot show white.** This is not true for RGB LEDs, so do not use it.

**Recommendation:** measure the flux together with the optical test (SYS-075, TC-385). Keep a cap for sold units that stays below 60 lm. It costs little: a status light does not need to light a room. The same cap makes the surface cooler (H-04) and the glare lower (H-06).

## 5. Points for the owner

1. Is a brightness limit of less than 60 lm acceptable for sold units?
2. Answered on 2026-12-24: the ring turns off by itself, as a setting that is on by default (SYS-082, Draft). Still open: leave one weak LED on in the colour of the state? A dark ring can hide a failure (RISK-085). The regulation does not treat a simple light indicator as a status display.
3. Ask the laboratory for its opinion on both scopes in the same question (issue #51).
