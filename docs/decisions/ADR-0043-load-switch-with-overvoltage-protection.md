# ADR-0043: Load switch with overvoltage protection, and the CC chip on its output

- **Status:** Proposed
- **Date:** 2026-12-24
- **Deciders / reviewers:** owner; review record of plan 34
- **Related:** HW-015, HW-017, HW-020, HW-021, RISK-046, RISK-056, ADR-0010, ADR-0021, ADR-0036, plan 34

## Context and problem
Two faults of the board come from the same place, the USB input (`docs/verification/reports/board-check-14-questions.md`, points 1 and 4).
1. A live plug-in can bring `VBUS_IC` above 7.0 V. That is the absolute maximum of the load switch U7 (TPS2553). ADR-0021 chose to measure this first.
2. The zener DZ1 protects the CC chip U1 (absolute maximum 6 V), but it also conducts at a normal USB voltage. U1 needs 4.5 V.

New analysis: `hw/sim/scripts/board_supply_options.py`. It uses assumed cable values; nothing is measured.

| Question | Result |
|----------|--------|
| Highest `VBUS_IC` at a plug-in, no damping | 6.4 to 10.4 V |
| The same, with a damping pair of 5 uF effective | up to 8.3 V |
| The same, with 10 uF effective (HW-015 permits at most 10 uF in total, so this is already too much) | up to 7.6 V |
| `VDD_U1` at 5.0 V, zener at its lowest and middle value | 4.14 to 4.53 V |

So a damping pair inside HW-015 does not keep U7 below 7 V in the worst case.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Parts stay inside their absolute maximum at a plug-in | 5 | RISK-046, RISK-056 |
| U1 has at least 4.5 V when the USB input has | 5 | HW-021 |
| Fault current in the bracket | 4 | HW-020 |
| Few parts, small change of the board | 3 | HW-008 |
| Works with known data, not with a later measurement | 3 | `docs/process/verification-strategy.md` |

## Alternatives considered

### A. TPS25200DRVR for U7, U1 and U5 on +5V, no zener
The TPS25200 has a 20 V absolute maximum at its input. It limits the output to 5.25 to 5.55 V and opens at 6.8 to 8.45 V (datasheet SLVSCJ0F, sections 5.1 and 5.5). U1 and U5 then get their supply from the protected +5V. R_SU1 and DZ1 go.
Against it: a new footprint (WSON-6, 2 x 2 mm), another limit resistor, and no block of reverse current while the switch is on. The last point conflicts with the text of HW-020.

### B. Keep the TPS2553, add a damping pair, and a zener of a higher voltage
The smallest change. Against it: the plug-in peak stays above 7 V in the worst case. A 5.6 V zener can let `VDD_U1` go above the 6 V of U1. Both faults become smaller, but neither goes away.

### C. Keep the TPS2553 and use a TVS with a lower clamp voltage
No part was found in the earlier search (`shortlist-tvs1-3v3-regulator.md`: 8 to 15 V). The input capacitor also stores the peak.

### D. Do nothing, measure on the prototype (ADR-0021)
No work now. Against it: point 1 occurs at a normal voltage, so a prototype can read the USB current incorrectly. A damaged U7 costs a full board.

## Comparison
Scores 1 to 5, judged by the assistant.

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| Absolute maximum (5) | 5 | 2 | 2 | 1 |
| Supply of U1 (5) | 5 | 3 | 1 | 1 |
| Fault current (4) | 4 | 5 | 5 | 5 |
| Small change (3) | 2 | 3 | 4 | 5 |
| Known data (3) | 4 | 2 | 2 | 1 |
| **Total** | **84** | **60** | **53** | **48** |

## Decision
Proposed: **A**.
- U7: TPS25200DRVR, LCSC C128401. Read on 2026-12-24: 9 981 at JLCPCB, 8 850 at LCSC, USD 0.91 each for 10.
- R_ILIM1: 61.9 kohm 0.1 % 0603, RT0603BRE0761K9L, LCSC C326740, 2 009 at JLCPCB on the same day.
- U1 and U5 go to +5V. U5 still measures `VBUS_IC`. The pull-up of `HOLD_OK` goes to +3V3 (plan 34, section 4.1).
- R_SU1, DZ1 and R29 are removed.

The owner chose on 2026-12-16 to keep the TPS2553 (D2). That choice was against a polyfuse. This alternative was not on the table.

## Consequences
- Positive: the switch, the CC chip, the monitor and the regulator stay inside their absolute maximum at a plug-in, by calculation.
- **The LEDs do not.** Their absolute maximum is 5.3 V and the clamp is 5.25 to 5.55 V. The excess becomes smaller: 0.25 V, not the full plug-in peak. RISK-056 stays open.
- The limit is 1444 to 1699 mA with the tolerance and temperature of the resistor, and 1425 to 1720 mA with the drift of the RT class too (equations of the datasheet). The bracket of HW-020 starts at 1450 mA. Its lower end must become 1420 mA. That is still 5 % above the 1350 mA budget. A resistor of 61.2 kohm fits the bracket without drift, but no stock was found.
- Reverse current: HW-020 must say "while the switch is off". USB is the only supply of the board, so +5V is not above `VBUS_IC` for longer than the discharge of the capacitors.
- U1 gets its supply up to 7.3 ms later than now (turn-on time of the switch). The hold-off of 200 ms covers this, but the margin of HW-021 (3) must be calculated again.
- At a short on +5V, U1 has no supply. Its output is then high, and with the active-low signal of plan 34 this reads as "default", the safe side.
- Requirements changed: HW-015, HW-017 (part names), HW-020, HW-021. ADR-0021 becomes Superseded in part.

## Verification and revisit
The limit on three boards (TC-219), the plug-in peak (TC-217), `VDD_U1` at 4.5, 4.75 and 5.0 V. Revisit if the stock of the TPS25200 goes below ten times the need.

## Critical review notes
- Strongest objection: a part change just before an order adds the risk of a wrong footprint or pinout. Answer: the footprint needs a pin check against the datasheet by a second reader, and the netlist test must name each pin.
- The cable values are assumptions. With a soft cable the peak stays below 7 V (6.4 V). The choice does not depend on that, because point 1 stays.
- Not known: how the clamp behaves in the first microseconds of a plug-in. The output is off then (turn-on 5 ms typical), so the peak is over before the switch closes. This is a reading of the datasheet, not a test.
