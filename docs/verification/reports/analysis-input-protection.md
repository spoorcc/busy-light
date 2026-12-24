# Analysis: parts between the USB-C connector and the load switch (HW-031, RISK-073, RISK-083, ADR-0042)

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Draft analysis. Nothing Approved, nothing measured, not reviewed.
- **Script and tests:** `hw/sim/scripts/input_protection.py`, `hw/sim/scripts/test_input_protection.py` (11 tests, pass). It is arithmetic. The circuit simulation has its own section below.
- **Board:** `hw/kicad/board/lumnal.kicad_pcb`, nets `VBUS` and `VBUS_IC`, read on 2026-12-24.

> **Correction, 2026-12-24 (RV-044):** the simulation below uses 15 uF on the 5 V rail, and most cases have the full load. The present parts give only about 7 uF to 8 uF at 5.5 V. A trial with these values gave a rail of up to 6.5 V during a fast change of the source, above the limit of 6.0 V. The choice of the switch and the clamp does not change, but the rail needs more capacitance. The limit values of the switch in this report (10 %) are also too narrow. Plan 34, Phase A repeats the analysis.

## What stands before the load switch
| Part | Net | Rating against a lasting voltage |
|---|---|---|
| TVS1 PESD5V0S1BA, SOD-323 | VBUS | Stand-off 5 V, breakdown 5.5 V to 9.5 V. Made for pulses |
| R22, 5 mohm link | VBUS to VBUS_IC | Not limited by voltage |
| C2, 4.7 uF | VBUS_IC | 16 V |
| U7 TPS2553, pins IN and EN | VBUS_IC | 7 V |
| R_SU1 470 ohm (0402) and zener DZ1, supply of U1 and U5 | VBUS_IC | See table 1 |
| R1 and R28, 100 kohm, pull-ups of an output of U1 | VBUS_IC | The output of U1 permits its supply plus 0.3 V |
| R21 887 kohm, R26 910 kohm, sense dividers | VBUS_IC | No problem found |

## Datasheets read
| Part | Document | SHA-256 |
|---|---|---|
| TPS25200 | SLVSCJ0F, July 2025 | `a73f82cc605addc515814fa83c1e629c2d7478a2d8cfd738c52d6d4810e6dd03` |
| TPS25947 | SLVSFC9C, May 2026 | `8f96de389903091650d4f462dcfad3210071c3ae7093623a7978f34baf8a65b4` |
| TPS25961 | SLVSGT8, December 2022 | `bc97224bc1ab87f7f8072e40fc4372285f6602e4052a3f5d5962942b43a04a3f` |
| TPS2553 | SLVS841G, October 2026 | `b6a2d18ce02fb21eafcc7e1f1d8c4d69074cac38fad44d496682f3393f26445e` |
| ESTVS2200DRVR, ElecSuper | Rev 1.1 | `a5752844838cc55819371dbef3a6db955e62e9a6bc646a1384f0b629b4c96a15` |
| TVS2200 | SLVSED5C, August 2023 | `9379eb8e99006741a825187fbbcc94c04ba95272d44c22c35fbdaec8962d4a26` |
| Fuse MFU series, Vishay | 28747, 11 March 2013 | `9030e042634b653a61d52732524856f53e7ba5e4a8b5a7f6453e4c35dab0ea74` |

They have no evidence file in `hw/evidence/parts/` yet. The chosen part needs one.

## Script output

Table 1: power in the present parts, with a source that limits its current to 3 A. Table 2: fuse. Table 3: limit of each switch. Table 4: peak at plug-in, for 0.5 uH to 1.5 uH, 2.0 uF to 4.7 uF and 0.1 ohm to 0.3 ohm (assumed).

| Source | R_SU1 (W) | DZ1 (W) | TVS1 (W) | C2 (V over rating) |
|---|---|---|---|---|
| 5.5 V | 0.00 | 0.00 | 0 to 0 | 0 |
| 9 V | 0.03 | 0.04 | 0 to 27 | 0 |
| 12 V | 0.10 | 0.07 | 16 to 36 | 0 |
| 15 V | 0.21 | 0.11 | 16 to 42 | 0 |
| 20 V | 0.47 | 0.16 | 16 to 42 | 4 |
| 21 V | 0.54 | 0.17 | 16 to 42 | 5 |

| Fuse must carry | Rated at least | Next value | On 3 A |
|---|---|---|---|
| 1.35 A | 1.93 A | 2.0 A | no promise |
| 1.72 A | 2.46 A | 2.5 A | holds for more than 1 h |

| Switch | Resistor | Limit |
|---|---|---|
| TPS25200 | 60.4 kohm | 1.478 to 1.743 A |
| TPS25200 | 61.2 kohm | 1.458 to 1.721 A |
| TPS25200 | 61.9 kohm | 1.441 to 1.702 A |
| TPS25947 | 2050 ohm | 1.456 to 1.799 A |
| TPS25947 | 2100 ohm | 1.421 to 1.756 A |
| TPS25947 | 2150 ohm | 1.388 to 1.715 A |

| Live source | Ring, lowest | Ring, highest |
|---|---|---|
| 5.5 V | 6.6 V | 10.1 V |
| 9 V | 10.8 V | 16.5 V |
| 12 V | 14.4 V | 22.0 V |
| 15 V | 17.9 V | 27.5 V |
| 20 V | 23.9 V | 36.7 V |
| 21 V | 25.1 V | 38.5 V |

## Reading
1. **TVS1 is the weakest point.** From about 9.5 V it conducts all the time. At 3 A it takes 16 W to 42 W in a part of 2 mm. If it then fails short, the source supplies the short, and nothing on the board can stop it.
2. **R_SU1 is overloaded from 12 V** (0.10 W against an assumed 0.063 W; 0.47 W at 20 V). This path exists behind each new switch also, unless the supply of U1 moves.
3. **A fuse does not solve the short circuit on a 3 A source.** To carry 1.72 A all the time, the MFU series needs 2.5 A. 3 A is then 1.2 times the rating, and the datasheet says that the fuse holds for more than one hour at 1.25 times. A 2 A fuse carries only the 1.35 A budget, and the datasheet promises nothing at 3 A.
4. **A fuse adds voltage drop.** 49 mohm at 2.5 A rating (typical, cold) gives 84 mV at 1.72 A. The approved limit for the complete input path is 100 mV (HW-017).
5. **The fuse still helps with a source that gives 5 A or more.**
6. **The TPS25200 can be exceeded by a 12 V adapter.** Its maximum is 20 V, and the calculated ring at plug-in goes to 22.0 V. A source with 20 V plus 5 % is also above it.
7. **The TPS25947 stays inside 28 V only with a flat clamp.** The TVS2200 has 22 V stand-off and clamps at 28.35 V at most at 40 A, and at lower currents below 28 V. The margin is small. **The simulation below shows that it is not enough.**
8. **Neither switch fits the bracket of HW-020 exactly.** The best TPS25200 value is 1 mA too high. The TPS25947 with 2.10 kohm gives 1.421 A to 1.756 A, so 29 mA low and 36 mA high.
9. **The present switch is not safe at a normal plug-in either.** 5.5 V can ring to 10.1 V against its 7 V. This is the known open point of ADR-0021 (RISK-046, TC-217).

## Circuit simulation
Script: `hw/sim/scripts/input_transients.py` with `test_input_transients.py` (ngspice 42). Each value is the worst of three cables (0.5 m, 1 m, 3 m) and two values of C2 (-40 % and +10 %). C2 loses capacitance with voltage in the model: 50 % at 25 V (assumed). "Resistor" is a resistor in series with C2.

**Plug into a live source**

| Parts | Plug into | Input peak | Maximum | 5 V rail peak | 5 V rail after 2.4 ms |
|---|---|---|---|---|---|
| TPS25200, no clamp, no resistor | 5.25 V | 9.5 V | 20 V | 5.23 V | 5.21 V |
| TPS25200, no clamp, no resistor | 5.5 V | 9.9 V | 20 V | 5.48 V | 5.46 V |
| TPS25200, no clamp, no resistor | 12 V | 23.6 V | 20 V | 0.02 V | 0.00 V |
| TPS25200, no clamp, no resistor | 15 V | 31.2 V | 20 V | 0.01 V | 0.00 V |
| TPS25200, no clamp, no resistor | 21 V | 49.9 V | 20 V | 0.01 V | 0.00 V |
| TPS25200, no clamp, 1 ohm | 5.25 V | 6.0 V | 20 V | 5.23 V | 5.21 V |
| TPS25200, no clamp, 1 ohm | 5.5 V | 6.3 V | 20 V | 5.48 V | 5.46 V |
| TPS25200, no clamp, 1 ohm | 12 V | 14.1 V | 20 V | 0.01 V | 0.00 V |
| TPS25200, no clamp, 1 ohm | 15 V | 17.8 V | 20 V | 0.00 V | 0.00 V |
| TPS25200, no clamp, 1 ohm | 21 V | 25.6 V | 20 V | 0.00 V | 0.00 V |
| TPS259474L, clamp, no resistor | 5.25 V | 9.5 V | 28 V | 5.24 V | 5.22 V |
| TPS259474L, clamp, no resistor | 5.5 V | 9.9 V | 28 V | 5.49 V | 5.47 V |
| TPS259474L, clamp, no resistor | 12 V | 23.6 V | 28 V | 0.02 V | 0.01 V |
| TPS259474L, clamp, no resistor | 15 V | 27.8 V | 28 V | 0.02 V | 0.01 V |
| TPS259474L, clamp, no resistor | 21 V | 29.0 V | 28 V | 0.02 V | 0.01 V |
| TPS259474L, clamp, 0.47 ohm | 5.25 V | 7.0 V | 28 V | 5.24 V | 5.22 V |
| TPS259474L, clamp, 0.47 ohm | 5.5 V | 7.3 V | 28 V | 5.49 V | 5.47 V |
| TPS259474L, clamp, 0.47 ohm | 12 V | 16.6 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 0.47 ohm | 15 V | 21.3 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 0.47 ohm | 21 V | 27.5 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 1 ohm | 5.25 V | 6.0 V | 28 V | 5.24 V | 5.22 V |
| TPS259474L, clamp, 1 ohm | 5.5 V | 6.3 V | 28 V | 5.49 V | 5.47 V |
| TPS259474L, clamp, 1 ohm | 12 V | 14.1 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 1 ohm | 15 V | 17.8 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 1 ohm | 21 V | 25.6 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, no clamp, 1 ohm | 5.25 V | 6.0 V | 28 V | 5.24 V | 5.22 V |
| TPS259474L, no clamp, 1 ohm | 5.5 V | 6.3 V | 28 V | 5.49 V | 5.47 V |
| TPS259474L, no clamp, 1 ohm | 12 V | 14.1 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, no clamp, 1 ohm | 15 V | 17.8 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, no clamp, 1 ohm | 21 V | 25.6 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 1 ohm, plain divider | 5.25 V | 6.1 V | 28 V | 5.24 V | 0.02 V |
| TPS259474L, clamp, 1 ohm, plain divider | 5.5 V | 6.4 V | 28 V | 5.49 V | 0.01 V |
| TPS259474L, clamp, 1 ohm, plain divider | 12 V | 14.1 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 1 ohm, plain divider | 15 V | 17.8 V | 28 V | 0.01 V | 0.00 V |
| TPS259474L, clamp, 1 ohm, plain divider | 21 V | 25.6 V | 28 V | 0.01 V | 0.00 V |
| TPS259472A, clamp, 1 ohm | 5.25 V | 6.0 V | 28 V | 5.24 V | 5.22 V |
| TPS259472A, clamp, 1 ohm | 5.5 V | 6.3 V | 28 V | 5.49 V | 5.47 V |
| TPS259472A, clamp, 1 ohm | 12 V | 14.0 V | 28 V | 6.11 V | 6.11 V |
| TPS259472A, clamp, 1 ohm | 15 V | 17.7 V | 28 V | 6.11 V | 6.11 V |
| TPS259472A, clamp, 1 ohm | 21 V | 25.6 V | 28 V | 6.11 V | 6.11 V |

**The source goes wrong during operation, at full load**

| Parts | 5 V goes to | In | Input peak | Maximum | 5 V rail peak |
|---|---|---|---|---|---|
| TPS25200, no clamp, 1 ohm | 9 V | 1 us | 12.3 V | 20 V | 5.21 V |
| TPS25200, no clamp, 1 ohm | 21 V | 1 us | 26.0 V | 20 V | 5.15 V |
| TPS25200, no clamp, 1 ohm | 21 V | 20 us | 21.7 V | 20 V | 5.15 V |
| TPS25200, no clamp, 1 ohm | 21 V | 40 us | 21.3 V | 20 V | 5.01 V |
| TPS25200, no clamp, 1 ohm | 21 V | 100 us | 21.1 V | 20 V | 4.96 V |
| TPS259474L, clamp, no resistor | 9 V | 1 us | 14.2 V | 28 V | 5.47 V |
| TPS259474L, clamp, no resistor | 21 V | 1 us | 28.4 V | 28 V | 5.30 V |
| TPS259474L, clamp, no resistor | 21 V | 20 us | 24.3 V | 28 V | 5.90 V |
| TPS259474L, clamp, no resistor | 21 V | 40 us | 22.2 V | 28 V | 5.88 V |
| TPS259474L, clamp, no resistor | 21 V | 100 us | 21.3 V | 28 V | 5.83 V |
| TPS259474L, clamp, 1 ohm | 9 V | 1 us | 13.8 V | 28 V | 5.33 V |
| TPS259474L, clamp, 1 ohm | 21 V | 1 us | 25.8 V | 28 V | 5.40 V |
| TPS259474L, clamp, 1 ohm | 21 V | 20 us | 21.7 V | 28 V | 5.43 V |
| TPS259474L, clamp, 1 ohm | 21 V | 40 us | 21.3 V | 28 V | 5.78 V |
| TPS259474L, clamp, 1 ohm | 21 V | 100 us | 21.1 V | 28 V | 5.86 V |
| the same, fast trip ignored | 9 V | 1 us | 19.7 V | 28 V | 6.39 V |
| the same, fast trip ignored | 21 V | 1 us | 28.5 V | 28 V | 7.93 V |
| the same, fast trip ignored | 21 V | 20 us | 21.7 V | 28 V | 6.15 V |
| the same, fast trip ignored | 21 V | 40 us | 21.3 V | 28 V | 5.99 V |
| the same, fast trip ignored | 21 V | 100 us | 21.1 V | 28 V | 5.86 V |

**A short circuit on the 5 V rail**

| Parts | Short on the 5 V rail at 5.5 V: input peak | Maximum |
|---|---|---|
| TPS25200, no clamp, no resistor | 16.2 V | 20 V |
| TPS25200, no clamp, 1 ohm | 28.2 V | 20 V |
| TPS259474L, clamp, no resistor | 10.1 V | 28 V |
| TPS259474L, clamp, 1 ohm | 11.3 V | 28 V |

### Reading of the simulation
1. **A clamp diode alone is not enough.** At 21 V the input goes to 29.0 V, above the 28 V of the TPS25947.
2. **1 ohm in series with C2 solves it.** The peak is then 25.6 V. At a normal 5.5 V the peak falls from 9.9 V to 6.3 V. The clamp stays useful for the fast change (25.8 V) and for a surge.
3. **A plain divider for the cut-off is a trap.** The small ring at a normal plug-in switches the part off. The switch-on level is lower than the supply, so the unit can stay dark at 5.25 V. A resistor to the "power good" pin raises this level while the rail is off, and the unit starts.
4. **The TPS25200 goes above its 20 V** when it is plugged into 21 V (25.6 V) also with the resistor, and at a short circuit without a clamp (28.2 V). At 15 V it stays inside (17.8 V).
5. **The clamping variant TPS259472 is not suitable.** It lets 6.11 V through for as long as the fault lasts. The 3.3 V regulator has a maximum of 6.0 V.
6. **The 5 V rail stays below 6.0 V only with the fast over-current trip.** With it, the highest value is 5.86 V. Without it, a change to 21 V in 1 us gives 7.9 V. The datasheet gives only typical response times.

### Limits of the simulation
- The switches are functional models from datasheet values, not models of TI. The slow current limit and heat are not in the model.
- The source has no current limit of its own, so the peaks are probably too high. The cable values are assumed.
- A solver step of about one third moved no result by more than 0.1 V.
- The voltage curve of the proposed C2 was not read.

## Not done
No measurement, no thermal model, no reaction of a real charger. The ring in table 4 is without the fall of the capacitance of C2 with voltage; the simulation includes it. No datasheet of a resettable fuse was read, because the host of the maker was not reachable. EN IEC 62368-1 was not read.
