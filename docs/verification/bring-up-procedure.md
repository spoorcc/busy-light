# Bring-up procedure for the first boards

- **Status:** Draft (assistant, 2026-12-25; the owner has not approved it; **no step was run**, because no board exists).
- **Traces:** HW-010 (superseded), HW-014, HW-017, HW-020, HW-021, TC-206, TC-217, TC-219, ADR-0043, plan 34 step 9.
- **Replaces:** [the procedure for the board with the current gate](p1-bring-up-procedure.md), which is a record only.
- Values in square brackets are working values of the assistant. The calculated values come from `hw/sim/scripts/load_switch.py`.

Use one log sheet for each board. Write the serial number, the revision text of the board, each value, the date and the equipment.
Do not write "verified" for a value that you did not measure.

## Order day

**Tools:** computer, order package of the release (`scripts/fab.sh`)

1. Use only the order package of a released revision. The file `NOT-FOR-ORDER.txt` must not be in it.
2. Write the hash of `manifest.json` in the log.
3. Do each item of `order_notes.txt`.
4. Record each finding of the design check of the shop.
5. Compare each part in the placement preview with the assembly drawing.

   Expected result: pin 1 of each part is at its dot. Stop if a part is in the wrong direction or position.
6. Record the total price. Ask the owner before you pay.

## Check the board before you apply power

**Time:** 20 minutes for each board  **Tools:** magnifier, multimeter

> **WARNING:** Do not connect a USB source before all steps of this section are done. A bridge can overload the source.

1. Compare the board with the assembly drawing under the magnifier.
2. Make sure that the pin 1 or cathode of each marked part is at its dot on the board.
3. Make sure that C4 and C32 are empty.
4. Examine the solder joints of the connector J1.
5. Measure the resistance from TP8 (VBUS_IC) to TP3 (GND). Stop if it is less than [100] ohm.
6. Measure the resistance from TP1 (+5V) to TP3. Stop if it is less than [100] ohm.
7. Measure the resistance from TP2 (+3V3) to TP3. Stop if it is less than [100] ohm.
8. Measure the resistance of R_ILIM1 on its two pads.

   Expected result: 60.0 to 63.9 kohm. Stop if the value is outside this range. A wrong value gives a wrong current limit.

## Apply power for the first time

**Time:** 20 minutes  **Tools:** lab supply with current limit, oscilloscope, multimeter

> **WARNING:** Do not touch the parts while power is on. A part with a fault can be hot.

1. Set the lab supply to 5.0 V and [100] mA. Keep its output off.
2. Connect the lab supply to the pads of TP8 (plus) and TP3 (minus).
3. Set the output on.

   Expected result: the current stays below the limit of the supply. Stop if it does not.
4. Measure +5V at TP1. Expected result: less than 0.1 V below the voltage at TP8.
5. Measure +3V3 at TP2. Expected result: [3.2] to [3.4] V.
6. Measure VDD_U1 at TP15. Expected result: more than 4.5 V.
7. Measure CC_OUT1_N at TP9. Expected result: more than [2.5] V, because no source offers 1.5 A.
8. Measure FAULT_N at TP7. Expected result: more than [2.5] V.

**If it does not work:** set the output off. Find the part that is hot or in the wrong direction. Do not increase the current limit.

## Load the firmware

**Tools:** USB cable, computer, two probe clips

1. Set the output of the lab supply off and disconnect it.
2. Connect the board to the computer with the USB cable.
3. If the computer does not find the board, connect TP6 (BOOT) to TP16 (GND).
4. Connect TP5 (CHIP_EN) to TP16 for one second. Then remove the two connections.
5. Load the firmware.
6. Measure CC_OUT1_N at TP9 with a source of 1.5 A or more. Expected result: less than 0.5 V.

NOTE: CC_OUT1_N is active low. A low level means that the source permits 1.5 A or more.

## Measure the input circuit

> **CAUTION:** Use a current-limited supply for the first plug-ins. A voltage peak can damage U1, U7 and U8.

1. Do the procedure of TC-217 for the voltage peaks at a plug-in and at a loose plug.
2. Do the rows of TC-219 for the current limit, the hold-off time and the faults.
3. Do the fault rows on a board that you do not keep.

Expected results that the calculation gives:

| Quantity | Calculated value | Limit |
|---|---|---|
| Current limit of U7 | 1427 to 1718 mA | [1.39] to [1.76] A (HW-020) |
| Time from plug-in to HOLD_OK | at most 580 ms | [200] to [600] ms (HW-021) |
| VDD_U1 at 4.75 V input and full load | 4.58 V | at least 4.5 V |
| +5V at an input voltage above 5.55 V | at most 5.55 V | 5.55 V (HW-020) |

These faults are not detected by the board: R6 shorted, R26 shorted, R27 open and R_ILIM1 shorted. The owner accepted them for the
first boards on 2026-12-24.

## Record

1. Put the log sheet in `docs/verification/reports/`.
2. Put a link to the log sheet in the evidence line of each test case.
