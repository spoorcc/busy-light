# Calculations for the USB input with the TPS25200

- **Date:** 2026-12-24  **Author:** assistant
- **Status:** Analysis. No measurement; no board with this circuit exists
- **For:** HW-014, HW-015, HW-020, HW-021; ADR-0043; plan 34, step 1
- **Run again:** `python3 -I hw/sim/scripts/load_switch.py`, `u7_thermal.py`, `bulk_cap_bounds.py`, `dc_bias_caps.py`, `board_supply_options.py`. Each has a test file.

## Result
Each value is inside its requirement, so plan 34 goes on. Two values have little margin: the highest limit with leakage, and the supply of U1 at 4.75 V.

| Item | Value | Limit | Margin |
|------|-------|-------|--------|
| Lowest limit of U7 | 1427 mA | 1390 mA (HW-020) | 37 mA |
| The same, against the firmware limit | 1427 mA | 1350 mA | 77 mA |
| Highest limit of U7, dry board | 1718 mA | 1760 mA (HW-020) | 42 mA |
| Highest limit, leakage 0.35 uA at the set pin | 1753 mA | 1760 mA | **7 mA** |
| VDD_U1 at 4.75 V at J1, 1.35 A | 4.578 V | 4.5 V (U1) | **78 mV** |
| Current of U1 that still gives 4.5 V | 451 uA | 100 uA typical | 4.5 times |
| HOLD_OK, high level | 0.99 of 3.3 V | 0.75 | |
| FAULT level, high | 0.97 of 3.3 V | 0.75 | |
| CC level, low | 0.20 of 3.3 V | 0.25 | at 0.4 V from U1, which is its value at a much higher current |
| Threshold of U5, highest value (rising) | 4.38 V | below VDD_U1 at 4.75 V | 0.2 V |
| Threshold of U5, highest value (falling) | 4.25 V | below VDD_U1 at 4.5 V and full load (4.33 V) | 0.08 V |
| Time from plug-in to HOLD_OK | 580 ms at most | 2 s (SYS-020), less 850 ms for the count and the start | |
| U7 at 1.76 A and 70 degC | 89 degC | 125 degC | 36 K |
| U7 in the clamp state, 5.5 V input, 1.76 A, 70 degC | 99 degC | 125 degC | 26 K |
| Capacitance on VBUS_IC (HW-015) | 1.69 to 6.07 uF | 1.0 to 10.0 uF | |
| Capacitance on +5V (HW-014) | 20.1 uF | 100 uF | |
| Highest peak at a plug-in from zero | 10.4 V at the input of U7 | 20 V | |

## Notes
- **Leakage.** The set pin gives only 16 uA. So 1 uA of leakage moves the limit by 101 mA; with the old part it was 26 mA. The bracket permits 0.42 uA. Clean flux at this resistor is important. A resistor with less drift gives a window of 1439 to 1704 mA. No such part of 61.9 kohm was found: the search page of LCSC gave no result that a script can read.
- **U1 has no maximum supply current in its datasheet**, only 100 uA typical (active and unattached). A chip that takes more than 451 uA gets less than 4.5 V at 4.75 V input.
- **At 4.5 V at J1 and full load, VDD_U1 is 4.33 V.** This is below the minimum of U1. It is open point M4 of ADR-0016, and it is not solved.
- **A clamp voltage of 5.55 V is above the recommended 5.5 V of U1**, but below its absolute maximum of 6 V. It occurs only when the source gives more than 5.5 V.
- **A supply of 6 V or more makes U7 too hot** at full load in 70 degC (137 degC and more). The switch then stops and starts again. USB does not give such a voltage.
- **Overload.** When the load wants more than the limit, U7 takes a large part of the input voltage and cycles on its thermal stop. The old part did the same. Only the bench shows this (TC-219, rows 6 and 7).
- **Start with a default source.** The datasheet has no minimum rise time. With half of the typical value, 100 uF takes 529 mA and the 20 uF on the board take 217 mA. So the spare capacitors must not go up to 100 uF without a measurement.
- **Vias.** A via with a hole of 0.2 mm carries 0.53 A at a rise of 10 K (IPC-2221, inner-layer constant, plating of 18 um). The path of U7 needs at least 5 vias for 1.76 A with 20 % margin.
- The path resistance from J1 to U7 is the value of the present board (11 mohm). The power check calculates it again for the new board.

## Not done
No bench test. No thermal simulation of the board: the thermal resistance is the value of the JEDEC board in the datasheet.
