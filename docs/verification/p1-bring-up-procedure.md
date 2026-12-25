# P1 order-day checks, first power-up and gate bench steps (draft procedure)

> **Historical draft (note of 2026-12-07, plan 20, owner decision D24):** this procedure describes the hardware gate that plan 13 removed (U14, U15, R_ILIM2, R_ILIM3). It keeps its name as a record; it is not the bring-up procedure of the current board. Use [the bring-up procedure](bring-up-procedure.md) (plan 34).

- **Status:** Draft (assistant, 2026-11-29; the owner has not read or approved it; **no step was run**: no board exists).
- **Traces:** HW-010, HW-014, HW-015, HW-017, TC-210 (draft replacement steps, section 4), TC-213, RISK-044, ADR-0021, ADR-0024, ADR-0025, ADR-0027; review RV-021 findings G1 to G13, S2, S5, S7, M4 to M6.
- **Why this file exists:** review RV-021 (finding G10) found that HW-010 and the owner-approved TC-210 procedure describe an older gate (TPS3840, six 100 nF capacitors, a NOR gate). The steps in section 4 describe the stored gate (U5 TPS3808G01DBVR, C1 68 nF, R_ILIM1 47.0 k, R_ILIM2 56.2 k, R_ILIM3 54.9 k, U14 and U15 TMUX1101). They do not replace TC-210 until the owner approves them.
- **Values in square brackets are working values of the assistant, not requirements.** Expected windows in plain numbers come from ADR-0024 and ADR-0025 and were re-derived by a reviewer (RV-021).

## 1. Order day (steps O0 to O8 of plan 08, section 6, as changed by RV-021)
Do these in order. Any "stop" blocks the order.

1. **O0** Order only from a published, tagged release of the order package. Write down the hash of `manifest.json` in the log.
2. **O1** Read the JLCPCB Economic PCBA rules on the order page. Check: one side, 4 layers, board size, panel acceptance, 0.4 mm pitch parts.
3. **O2** Run `python3 scripts/sourcing_check.py --bom bom_full.csv --boards 2 --out-md sourcing.md` with network access and no cache. Stop on any blocking line.
   - U5 (TPS3808G01DBVR) needs stock of 2 or more. If not, the owner adds a waiver line to `sourcing/waivers/fab_owner_waivers.txt` and a new release is made. Then JLCPCB does not fit U5; the owner buys 2 and fits one by hand before section 2.
   - Do **not** replace U5 by the Q1 variant: its reset delay is up to 18 % longer, which breaks the HW-010 window.
4. **O3** Upload the Gerbers to the JLCPCB DFM viewer. Record every finding. Expected: via ring at the minimum (0.15 mm), silkscreen text smaller than the JLCPCB minimum, 3.0 mm tabs.
5. **O4** Check the pick-and-place preview. KiKit made no rotation correction. Check pin 1 and polarity of: U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U14, U15, DZ1, DZ14, DZ15, TVS1 to TVS4, all 36 LEDs, SW1, J1. U9 has its footprint origin 2.7 mm from the body centre: check its position too.
6. **O5** Choose the surface finish. The owner decides HASL or ENIG (the 0.4 mm pitch X2QFN of U1 favours ENIG). Choose the stackup and write it into the order notes (ADR-0020 is Proposed).
7. **O6** Read the total price and the extended-part fee (26 extended types in the BOM). Stop if the total is over EUR 100.
8. **O7** Reflow warning: the V6 LED datasheet gives a peak of 245 degC and moisture level 5a; the Economic line uses 255 +-5 degC. The owner accepts this risk in writing for a prototype, or does not order.
9. **O8** J1 is a through-hole part in stock at JLCPCB (2,107). The owner decides whether JLCPCB fits it or it is hand-soldered.

## 2. Before the first power-up
> **WARNING:** Do not connect a USB source before steps 1 to 6 are done. A wrong part or a bridge can draw more than the source can give.

1. Inspect every part under magnification. Check polarity of the LEDs, U1 to U11, U14, U15 and the zeners DZ1, DZ14, DZ15.
2. Check that U5 is present and its pin 1 is at the dot.
3. Check that C4 and C32 are empty (do-not-populate spares).
4. Measure resistance from +5V (TP1) to GND (TP3). Record it. Stop if below [100] ohm.
5. Measure resistance from 3V3 (TP2) to GND (TP3), and from the J1 VBUS pad to GND. Record both. Stop if below [100] ohm.
6. Measure R_ILIM1, R_ILIM2 and R_ILIM3 in circuit. Record them. Expected as parallel paths, not as single values (RV-021 G6).
7. Connect a current-limited lab supply to the J1 VBUS pin. Set 5.0 V and [100] mA.
8. Raise the supply slowly. Record the current at 5.0 V. Stop if it reaches the limit.
9. Measure 3V3 (TP2). Expected 3.3 V +-5 %.
10. With the gate closed (no CC source), measure the ILIM limit of step 1 with an electronic load at +5V: **expected 504.2 to 616.6 mA** (ADR-0025). Do this before any USB source (ADR-0021).

## 3. First USB source (one unit at a time)
1. Connect a default-current source first, then a 1.5 A source, then a 3 A source. Use a source simulator with Rp resistors, not a charger, for the first run.
2. At each plug-in, record on the scope: VBUS_IC, HOLD_OK (R6 pin 2), ILIM_STEP2_EN and ILIM_STEP3_EN (R18 and R19 pin 1), GATE_OK_RB (R15 pin 2).
3. Expected: both enables stay low for the hold-off (**221.8 to 572.7 ms** for 68 nF C0G 5 %, ADR-0025), then follow the advertisement.
4. Measure the hold-off on [10] plug-ins. Record the minimum and the maximum. Stop if one is outside 200 to 600 ms.

## 4. Gate bench steps for the stored gate (draft replacement of the TC-210 steps)
Equipment: adjustable source with Rp for default, 1.5 A and 3 A; electronic load; 4-channel scope; lab supply; thermal chamber for 70 degC; log sheet per unit; at least [3] units for the first pass. Write the expected state **before** each run.

> **WARNING:** Steps 7 to 10 inject faults on the board. Use a unit that you do not keep. Limit the lab supply current to [2] A.

1. **Static steps.** With a load on +5V, measure the three limits at 25 degC. Expected: step 1 504.2 to 616.6 mA, step 2 934.9 to 1091.7 mA, step 3 1379.1 to 1564.3 mA. Repeat at 70 degC.
2. **Switch 3 alone.** Enable only U15. Expected 945.1 to 1102.7 mA (the HW-010 text still quotes the 56.2 k value).
3. **Open-drain output.** Plug in a default source and a 1.5 A source. Record OUT1_N and CC_OK_1A5. Expected: CC_OK_1A5 follows the advertisement.
4. **Supply band (RV-021 G3).** Lower VBUS_IC slowly from 5.0 V to 4.0 V. Record VDD_U1, OUT1_N and HOLD_OK at 4.5, 4.4, 4.3 and 4.2 V. Find the voltage where OUT1_N leaves its valid state.
5. **Dip restart (RV-021 G4).** After the hold-off, dip VBUS to 3.5 V for 0.1, 1, 10 and 100 ms. After each dip record the new hold-off. Expected: the full window each time. If less, write the shortest value found.
6. **Advertisement drops (RV-021 G5).** Change Rp from 1.5 A to default while attached. Record the time until the step enables fall. Write the longest of [10] runs.
7. **R1 open (RV-021 G2).** Lift one end of R1. Plug in a default source. Expected: step stays at 1. Record what GPIO0 reads.
8. **Supply-pin short (RV-021 G1).** Short C24 (U14 supply), then C25 (U15 supply), then both. Measure the step 1 limit each time. Expected: 504.2 to 616.6 mA. Record the real value.
9. **C1 open and short (RV-021 G12).** Lift C1, then short it. Record the hold-off and the enable state at plug-in.
10. **R26 open, R27 open, R6 open, FAULT_N low, GPIO6 high, GPIO0 high with a default source.** Use the expected states of the draft addition to TC-210 step 8 (`docs/verification/test-cases-hw-mech.md`).
11. **Production check (RV-021 G13).** On every unit measure steps 1, 2 and 3 once. Keep the numbers with the serial number.

## 5. Other checks that need a built unit
- **Antenna range (SYS-038, RV-021 L2):** compare one P1 in its housing with an ESP32-C3-DevKitM-1 at [3] places and [8] azimuths: access-point RSSI and ping loss, LEDs off and white.
- **Thermal (TC-213, RV-021 L6, S7):** closed housing, constant white at the top step, record U7, U8 and the LED area.
- **Surge on plug-in (ADR-0021, RV-021 S2):** measure the VBUS_IC peak at hot-plug on a 5 V source with a long cable, before the first 1.5 A source.
- **LED data timing (V6):** the driver must use a timing inside both windows: T0H 220 to 380 ns, T1H, T0L and T1L at least 580 ns, cycle at least 1.25 us, reset over 280 us. No driver code exists yet.

## 6. Record
Keep one log per unit: serial number, release hash, every number above, the date, the person, and the equipment. Put the log in `docs/verification/reports/` and link it from TC-210. Do not write "verified" on any line that was not measured.

## 7. Draft additions for revision 8 (assistant, 2026-12-05, plan 11 section 6 item 4; the owner approved the text on 2026-12-05; the file stays Draft as a whole; no step was run)
These steps apply to a board of profile `r58r8` only. Sections 1 to 6 describe the stored board and plan 13 changes them in its own steps.
1. **Test points.** Check continuity from TP8 to VBUS_IC, TP9 to CC_OK_1A5, TP10 to GND, TP11 to `/VBUS_KS` and TP12 to `/VBUS_IC_KS` (TC-206 part B). Do this with the power off.
2. **Sense pads.** With the power off, measure resistance from each sense pad to its power pad. Expect the shunt plus meter tolerance. Record both. Stop if open.
3. **R_ILIM1.** After reflow, measure R_ILIM1 in circuit on the two pads of R_ILIM1 (TC-219 row 3). There is no ILIM test point. Do this on a clean, dry board.
4. **R28 open.** Remove R1 on one scratch board and check that OUT1 stays high through R28. Then remove R28 and record the result (TC-219 row 14).
