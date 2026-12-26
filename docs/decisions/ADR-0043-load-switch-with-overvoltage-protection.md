# ADR-0043: Load switch with overvoltage protection, and the CC chip on its output

- **Status:** Accepted (owner, Ben Spoor, 2026-12-24, option A; recorded by the assistant, `docs/journal/2026-12-24-board-plan-approval.md`)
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

### A. TPS25200DRVR for U7, U1 behind it, U5 on +3V3, no zener
The TPS25200 has a 20 V absolute maximum at its input. It limits the output to 5.25 to 5.55 V and opens at 6.8 to 8.45 V (datasheet SLVSCJ0F, sections 5.1 and 5.5). U1 then gets its supply from the protected +5V, through a resistor. U5 gets its supply from +3V3 (it permits 1.7 to 6.5 V) and measures the supply of U1. DZ1 goes.
Its enable pin permits only 7 V. The datasheet (7.3.1) asks for a resistor of 300 kohm between the input and this pin; an internal zener then limits it.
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
| Supply of U1 (5) | 4 | 3 | 1 | 1 |
| Fault current (4) | 4 | 5 | 5 | 5 |
| Small change (3) | 2 | 3 | 4 | 5 |
| Known data (3) | 4 | 2 | 2 | 1 |
| **Total** | **79** | **60** | **53** | **48** |

## Decision
**A**.
- U7: TPS25200DRVR, LCSC C128401. Read on 2026-12-24: 9 981 at JLCPCB, 8 850 at LCSC, USD 0.91 each for 10.
- R_ILIM1: 61.9 kohm 0.1 % 0603, RT0603BRE0761K9L, LCSC C326740, 2 009 at JLCPCB on the same day.
- The enable pin of U7 goes to `VBUS_IC` through 300 kohm. It never connects directly.
- `VDD_U1` (U1 and C26) comes from +5V through R_SU1, 220 ohm. U5 measures `VDD_U1`, so it monitors the true supply of U1. The supply of U5 and the pull-up of `HOLD_OK` go to +3V3 (plan 34, section 4.1).
- DZ1 and R29 are removed.

The owner chose on 2026-12-16 to keep the TPS2553 (D2). That choice was against a polyfuse. This alternative was not on the table.

## Consequences
- Positive: the switch, the CC chip, the monitor and the regulator stay inside their absolute maximum at a plug-in from zero, by calculation. A loose plug is a different case, see the review notes.
- **The LEDs do not.** Their absolute maximum is 5.3 V and the clamp is 5.25 to 5.55 V. The excess becomes smaller: 0.25 V, not the full plug-in peak. RISK-056 stays open.
- The limit is 1444 to 1699 mA with the tolerance and temperature of the resistor, and 1425 to 1720 mA with the drift of the RT class too (equations of the datasheet). A leakage of 0.35 uA at the set pin moves it by about 34 mA more (V_ILIM of 1.0 V is an assumption). So the bracket of HW-020 must become 1.39 to 1.76 A. The lower end is 3 % above the 1350 mA budget. The upper end is inside the 1.8 A that the owner used as outer reference. A resistor with less drift makes the window smaller; step 1 of plan 34 looks for one.
- Reverse current: HW-020 must say "while the switch is off". The leakage back through the switch is at most 5 uA (HW-020 (4) permits 1 uA today). USB is the only supply of the board, so +5V is not above `VBUS_IC` for longer than the discharge of the capacitors.
- U1 gets its supply up to 7.3 ms later than now (turn-on time of the switch). The hold-off of 200 ms covers this, but the margin of HW-021 (3) must be calculated again.
- **U1 gets less voltage at full load.** At 1.35 A the switch takes up to 134 mV, and R_SU1 takes 22 mV at 100 uA. So U1 has 4.5 V only if `VBUS_IC` is 4.66 V or more. The 100 uA is a typical value for a chip without a source; no value for the attached state was read. Below that, the datasheet of U1 gives no guarantee. Today the zener takes more, at each load.
- The pins are different from the present part: 1 OUT, 2 ILIM, 3 FAULT, 4 EN, 5 GND, 6 IN, and a pad for ground. Pin 6 was the output. Requirements and scripts that say "U7 pin 6" must change.
- At a short on +5V, +3V3 also goes away, so the processor stops. If only U1 has no supply (R_SU1 open), its output level is **not defined**, because the pull-up can feed the chip through its output. U5 then sees no `VDD_U1`, `HOLD_OK` is low, and the firmware uses the default cap.
- Requirements changed: see the table in plan 34, section 5. ADR-0021 becomes Superseded in part.

## Verification and revisit
The limit on three boards (TC-219), the plug-in peak (TC-217), `VDD_U1` at 4.5, 4.75 and 5.0 V. Revisit if the stock of the TPS25200 goes below ten times the need.

## Critical review notes
- Revision 2 put U5 on `VDD_U1` with its pull-up on +3V3. Then one open resistor could give "supply valid" with U1 off. The second review found it; U5 on +3V3 corrects it without a new part.
- Strongest objection: a part change just before an order adds the risk of a wrong footprint or pinout. Answer: the footprint needs a pin check against the datasheet by a second reader, and the netlist test must name each pin.
- The cable values are assumptions. With a soft cable the peak stays below 7 V (6.4 V). The choice does not depend on that, because point 1 stays.
- A loose plug can make contact again while the switch is on. The bound without the clamp and the limit is 7.2 V on +5V (`recontact` in the script). Behind 220 ohm, `VDD_U1` stays at 5.5 V; with 100 ohm it gets 6.1 V. So U1 keeps a resistor. When the switch opens under current, the cable also lifts `VBUS_IC`. A reviewer calculated 11 V for a loose plug and 9 to 16 V for a short on +5V, with the typical 3.5 us of the datasheet. U7 permits 20 V; C2 has a rating of 16 V. The regulator U8 (6 V) and the LEDs see the peak on +5V for some microseconds. The clamp makes it lower, but the datasheet gives no speed for it. TC-217 must measure this case.
- The first draft of this ADR connected the enable pin directly to `VBUS_IC`. That breaks its 7 V limit. The review of plan 34 found it (RV-046).
