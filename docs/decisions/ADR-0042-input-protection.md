# ADR-0042: Protection between the USB-C connector and the board: a 28 V eFuse with cut-off

- **Status:** Accepted (by the owner, Ben Spoor, 2026-12-24, chat answer "Go for the full version"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-input-protection.md` D21). Not yet in the board
- **Date:** 2026-12-24
- **Deciders / reviewers:** Ben Spoor (owner). No independent review yet
- **Related:** HW-031, HW-032, SYS-065, HW-003, HW-017, HW-020, RISK-046, RISK-073, RISK-083, ADR-0010, ADR-0021, ADR-0030, TC-372, TC-394; issue 41, issue 70

## Context and problem
Two faults at the USB-C input have no protection today:

1. **A short circuit before the load switch.** The source supplies all it can, 15 W or more. HW-031 (Approved) asks for a safe end.
2. **A source with a wrong voltage for a long time,** 9 V to 20 V. Examples are a faulty charger, or a simple 12 V adapter with a USB-C plug. SYS-065 (Draft) asks for no fire.

They are one problem, because the over-voltage can cause the short. TVS1 is made for pulses. From about 9.5 V it conducts all the time, and at 3 A it takes 16 W to 42 W in a part of 2 mm (`docs/verification/reports/analysis-input-protection.md`).

**Not known:** the text of EN IEC 62368-1, the surge of a real cable, and how real chargers react to a short. Nothing was measured. A circuit simulation and a stock check exist since 2026-12-24.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| No danger with 9 V to 21 V for a long time | 5 | SYS-065, RISK-073 |
| Safe end of a short circuit before the switch | 5 | HW-031, RISK-083 |
| Parts stay inside their rating at plug-in | 4 | HW-003, RISK-046 |
| Current limit and voltage drop as approved; known behaviour in a fault | 3 | HW-020, HW-017 |
| Cost and board area | 3 | SYS-021, HW-008 |
| Small change, part easy to buy | 3 | HW-008, HW-028 |

## Alternatives considered

### A. Keep the circuit and prove by test that it ends safely (do nothing)
**Strongest case:** no change and no cost. HW-031 permits a proof by test. A correct USB-C source gives only 5 V to this board, because the board never asks for more. **Against:** the calculation predicts a failure. A test on two units with one charger does not cover other chargers.

### B. A fuse and a strong 5 V clamp diode
**Strongest case:** the classic circuit, understood by each laboratory. The clamp forces a high current, and the fuse opens for ever. It works well with a source of 5 A or more. **Against:** it does not work with a 3 A source. The fuse must carry 1.72 A, so it needs a rating of 2.5 A. The datasheet of the MFU series (Vishay) says that it holds for more than one hour at 1.25 times the rating, and 3 A is only 1.2 times. The diode then heats without end. The fuse also uses 84 mV of the 100 mV of HW-017.

### C. A resettable fuse (PTC) and a strong 5 V clamp diode
**Strongest case:** as B, but the unit works again after the fault. **Against:** the same problem with the current. It also stays hot after it trips, near a plastic housing, and its trip current falls when the board is warm. No datasheet was read, so the scores are a judgement.

### D. Replace the switch by the TPS25200
**Strongest case:** the smallest real improvement. It withstands 20 V, clamps its output at 5.25 V to 5.55 V, and switches off above 7.6 V. TI calls it pin-to-pin compatible with the TPS2553. On 2026-12-24 LCSC had 8 841 and JLCPCB 9 987 in stock, at 0.67 USD for 100 (TPS2553: 0.32 USD). **Against:** 20 V is its maximum, with no margin. A 12 V adapter can ring to 23.6 V at plug-in (simulated). A resistor in series with C2 lowers this to 14.1 V, but at 21 V the peak stays at 25.6 V. A clamp diode that permits 20 V all the time cannot also stop a pulse below 20 V. The same package as the present part does not exist, so the footprint changes.

### E. Replace the switch by a 28 V eFuse, TPS25947, with a flat clamp diode, TVS2200
**Strongest case:** it works to 23 V and withstands 28 V, so it covers each voltage that USB-C sources use up to 20 V. It switches off at a voltage that we set. The datasheet describes an open and a shorted limit pin: the part shuts down in both cases. The datasheets of the present switch and the TPS25200 say nothing about it. Its datasheet names an IEC 62368-1 CB certificate. The "L" version stays off after an overload, so a short on the LED rail does not heat for hours. The TPS259474L has more than 6 000 pieces in stock, at 0.90 USD for 100. Its resistance is 45 mohm at most, against 135 mohm. **Against:** about 9 more small parts, a package with 0.45 mm pitch, and one maker only. **The clamp alone does not protect the switch:** the simulation gives 29.0 V at 21 V. A resistor of 1 ohm in series with C2 lowers the peak to 25.6 V.

**Not taken further:** the TPS259472 of the same family. It clamps at up to 6.12 V, above the 6.0 V of the 3.3 V regulator. Also the TPS25961 (21 V maximum). Its limit accuracy of 18 % does not fit HW-020.

## Comparison
Scores 0 to 5 (5 is best). They are the judgement of the assistant. The highest possible sum is 115.

| Criterion (weight) | A | B | C | D | E |
|--------------------|---|---|---|---|---|
| Lasting over-voltage (5) | 1 | 2 | 2 | 3 | 5 |
| Short before the switch (5) | 2 | 3 | 3 | 3 | 3 |
| Plug-in (4) | 1 | 2 | 2 | 3 | 5 |
| Limit, drop, known faults (3) | 5 | 2 | 1 | 3 | 4 |
| Cost and area (3) | 5 | 3 | 2 | 4 | 2 |
| Change and supply (3) | 5 | 3 | 3 | 3 | 3 |
| **Weighted sum** | **64** | **57** | **51** | **72** | **87** |

**Reading the table honestly:** E wins on one fact: D has no margin at 20 V, and the hazard is defined up to 20 V. The scores for D (plug-in) and E (supply) changed after the simulation and the stock check; before them, the sums were 76 and 84. A person who accepts 15 V as the highest fault voltage can choose D. **No option scores high on the short circuit.** A switch cannot protect what stands before it.

## Decision
**E with the TPS259474L, together with these six changes.** The switch alone is not enough.

1. **TVS1 becomes a clamp with 22 V stand-off** (TVS2200 type). It does not conduct at a lasting 20 V. The part of TI has no stock, so the first source is the ESTVS2200DRVR of ElecSuper.
2. **C2 gets a rating of 50 V, and a 1 ohm resistor in series.** The resistor damps the ring at plug-in. It also limits the current if C2 fails short; it then probably burns open *(verify by test)*. A capacitor of 100 nF, 50 V stays directly at the switch. No capacitor with soft terminations was in stock.
3. **The supply of U1 and U5 (R_SU1, DZ1) and the pull-ups R1 and R28 move behind the switch.** Else they burn or exceed a rating at 12 V to 20 V.
4. **The place of link R22 moves to the connector side of TVS1 and C2.** Then only the connector, the tracks and the sense resistors are not behind it. It stays a link. If TC-394 fails, a fuse goes into the same place, without a new board.

5. **The cut-off is set to about 5.7 V** (5.60 V to 5.83 V with tolerances). It stays above the 5.5 V that USB permits and below the 6.0 V of the regulator.
6. **A resistor from the cut-off divider to the "power good" pin.** Without it, the unit can stay dark after a normal plug-in.

Thus the short circuit is treated in three ways: fewer parts before the switch, parts that do not fail so easily, and a test (HW-031). No fuse is fitted at first, because it does not promise to open at 3 A.

**Variant.** The first choice was the TPS259470L. Only 23 pieces are in stock, at 12 USD. The TPS259474L also stays off after a fault, but it is a breaker: it does not hold the current at the limit, it switches off. The TPS259470A (5 800 pieces) limits the current and tries again each 110 ms. It fits the same place, with some other resistors.

**Condition, checked on 2026-12-24** (`sourcing/snapshots/stock-check-input-protection.md`): price and stock are acceptable. **A second maker for the switch does not exist.** The clamp has two makers. D stays the way back, with a recorded gap above 15 V.

## Consequences
- Positive: a wrong charger switches the unit off instead of heating it. The present overload at plug-in (RISK-046) becomes much smaller. The switch stays cooler.
- **Negative / trade-offs accepted:** more parts, a smaller pitch and a new layout of the input. The unit stays off after an overload until the user pulls the plug. The CC and data pins are **not** protected against 20 V; this decision does not cover a cable that connects them to VBUS.
- **Open for the schematic:** the TPS259474L has no fault output, only "power good". HW-021 reads the fault output of the present switch. The same pin carries the resistor of change 6, and a pull-up on it can shift the cut-off voltage. The schematic must separate the two uses.
- New risk: RISK-086, a wrong switch-off in normal use.
- Requirements created or changed, approved by the owner with this decision (HW-015 stays Draft):
  - **HW-032 (new):** "With 5.5 V to 21 V on the USB-C input for [60] min, the board shall not cause a flame, molten metal or an open housing, and the 5 V rail shall stay at or below [6.0] V."
  - **HW-020:** the limit becomes a breaker that switches off, and the bracket [1.45] A to [1.72] A becomes [1.42] A to [1.76] A. With 2.10 kohm the lowest limit stays 71 mA above the LED budget of 1350 mA. The heat at the limit rises by 2 %.
  - **HW-017:** TVS1 moves to the other side of the footprint.
  - **HW-015** (Draft): it counts only capacitors without a series resistor. The text must permit C2 with 1 ohm.
  - **HW-003:** the diode on VBUS gets a higher stand-off voltage.
- Decisions changed: ADR-0010 point 5 (keep the TPS2553) and the choice of ADR-0021 to wait for a measurement.
- Next steps: evidence files for the parts, part records, schematic, layout.

## Verification and revisit
- **Done:** the circuit simulation (`docs/verification/reports/analysis-input-protection.md`). It uses functional models and assumed cables. The 5 V rail stays below 6.0 V (5.86 V) only if the fast over-current trip reacts as typical in the datasheet. Without this trip, a change to 21 V in 1 us gives 7.9 V.
- Before the schematic: choose a 1 ohm resistor with a pulse rating (about 21 A at the start, about 1 mJ), and read the voltage curve of C2.
- On the bench: 9 V, 12 V, 15 V and 20 V for one hour (TC-372), each short before the switch (TC-394), the plug-in surge (TC-217), a fast change from 5 V to 20 V, and C2 bridged behind its resistor.
- Revisit when a part before the switch causes a flame, when the surge goes above 26 V, or when the switch turns off in normal use.

## Critical review notes
1. **"A correct charger never gives more than 5 V here. This is effort for a rare fault."** Partly accepted. The fault is rare, but the unit is always on, also when nobody is there, and simple 12 V adapters with a USB-C plug exist. The cost is a few parts now, against a new board later.
2. **"ADR-0021 said: measure first."** The measurement is about a surge of microseconds. It cannot tell if the board survives 12 V for an hour. TC-217 on the prototype stays useful for the clamp.
3. **"The short circuit is not solved."** Correct. It becomes less probable, and the test decides. This is why the place for a fuse stays.
4. **The assistant wrote and scored this alone.** An independent review has not run.
