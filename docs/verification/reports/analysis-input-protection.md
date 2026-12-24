# Analysis: parts between the USB-C connector and the load switch (HW-031, RISK-073, RISK-083, ADR-0042)

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Draft analysis. Nothing Approved, nothing measured, not reviewed.
- **Script and tests:** `hw/sim/scripts/input_protection.py`, `hw/sim/scripts/test_input_protection.py` (11 tests, pass). It is arithmetic, not a circuit simulation.
- **Board:** `hw/kicad/board/lumnal.kicad_pcb`, nets `VBUS` and `VBUS_IC`, read on 2026-12-24.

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
7. **The TPS25947 stays inside 28 V only with a flat clamp.** The TVS2200 has 22 V stand-off and clamps at 28.35 V at most at 40 A, and at lower currents below 28 V. The margin is small.
8. **Neither switch fits the bracket of HW-020 exactly.** The best TPS25200 value is 1 mA too high. The TPS25947 with 2.10 kohm gives 1.421 A to 1.756 A, so 29 mA low and 36 mA high.
9. **The present switch is not safe at a normal plug-in either.** 5.5 V can ring to 10.1 V against its 7 V. This is the known open point of ADR-0021 (RISK-046, TC-217).

## Not done
No measurement, no circuit simulation, no thermal model, no reaction of a real charger. The fall of the capacitance of C2 with voltage makes the ring higher than calculated. No datasheet of a resettable fuse was read, because the host of the maker was not reachable. EN IEC 62368-1 was not read.
