# 34 -- Input protection circuit of the USB-C input (design doc)

- **Status:** Draft
- **Date:** 2026-12-24  **Owner:** Ben Spoor
- **Area:** hw
- **Requirements addressed:** HW-032, HW-031, HW-020, HW-021, HW-016, HW-017, HW-003 (Approved); HW-014, HW-015 (Draft). Decision: ADR-0042 (Accepted)
- **EGM review record:** [RV-044](../reviews/RV-044-plan-34-goldfish.md)

## 1. Problem definition
ADR-0042 decides how the board survives a wrong voltage at the USB-C input: a 28 V load switch with cut-off, a 22 V clamp, and a damped input capacitor. This plan turns that decision into a circuit, part values, a placement and tests.

**Two phases.** The review of the first draft (RV-044) showed that some values need proof before the board changes.
- **Phase A** makes the proof: simulation, part choice, and a trial of the space. It changes no schematic and no board.
- **Gate G1:** the owner reads the results and decides the amendments of section 7.
- **Phase B** changes the schematic and the board. It starts only after G1.

**In scope:** the nets `VBUS`, `VBUS_IC`, `/VDD_U1`, `/CC_OUT1_N`, `/SUP_SENSE`, `Net-(U1-VBUS_DET)`, `/ILIM`, `/FAULT_N` and `+5V`; the parts on them; the generators, checks, analyses and documents that name the old parts.

**Out of scope:** over-voltage on the CC and data pins; firmware code (section 4.6); ordering boards.

## 2. Constraints and assumptions
- **C1** The 5 V rail stays at or below 6.0 V (HW-032). This is the absolute maximum of the 3.3 V regulator U8.
- **C2** The unit starts on 5.25 V and on 5.5 V, and stays on when the load changes.
- **C3** Limits of the switch input (TI SLVSFC9C, section 6.1): 28 V; a rise of at most 100 V/us; a fall of at most 10 V/us. Pins EN, OVLO, PG and PGTH: 6.5 V.
- **C4** All assembled parts are on the top side (HW-008). The board is 58.5 mm round.
- **C5** U1 (TUSB321): supply 4.5 V to 5.5 V, 6 V at most.
- **C6** The LEDs have a maximum of 5.3 V. A USB source can give 5.5 V. The owner accepted this for the prototype (RISK-056, 2026-11-29). This circuit does not improve it: up to its cut-off, a lasting 5.86 V can reach the LEDs. HW-032 permits up to 6.0 V.
- **A1 (assumption)** Cable 0.3 uH to 1.8 uH; C2 falls to half its capacitance at 25 V.
- **A2 (assumption)** The datasheet gives only typical reaction times (1.2 us over-voltage, 0.5 us fast trip). Phase A also uses twice these values.
- **A3 (assumption)** U1 presents its CC pull-down also without a supply. Today its supply also comes only after VBUS. Phase A checks the datasheet.

## 3. Alternatives considered
**How the unit starts although the ring at plug-in passes the cut-off voltage**

| Way | For | Against |
|---|---|---|
| Plain divider | Two resistors | In the simulation the unit stays dark after a normal plug-in at 5.25 V |
| Resistor from the divider to "power good" (ADR-0042, change 6) | The datasheet describes the pin | A source of 6.0 V to 6.4 V reaches the rail for up to about 1 ms, above C1. The leakage of the pin shifts the cut-off. The same pin must feed `/FAULT_N` |
| **Resistor from the divider to the 5 V rail (proposed)** | The cut-off falls smoothly while the rail rises. "Power good" stays free | A narrow band in which the unit switches on and off. A hidden fault if the resistor is open (4.6) |

**How the rail stays below 6.0 V while the switch reacts**

| Way | For | Against |
|---|---|---|
| **More capacitance on the rail (proposed)** | Two parts in the present spare places C4 and C32. It also prevents a false cut-off when the load falls | Ceramic parts lose much of their value at 5 V; passes the 100 uF of HW-014 |
| Lower cut-off | No part | The unit then fails at a legal 5.5 V |
| Clamp diode on the rail | Fast | No diode found that is off at 5.5 V and holds 6.0 V |

**What limits the heat when C2 fails short.** R30 then takes up to 9 W on a 3 A source, without an end.

| Way | For | Against |
|---|---|---|
| **Two capacitors in series (proposed)** | One short leaves a working capacitor. No part has to burn | One more 1206 part |
| Resistor that opens safely | No extra part | No 1 ohm part with a stated opening time found yet |
| Fuse in the place of R22 | Known principle | The earlier analysis found no fuse that opens safely on a 3 A source |

## 4. Technical plan

### 4.1 Circuit
| Net | Pins after the change |
|---|---|
| `VBUS` | J1 (A4, A9, B4, B9), R22.1 |
| `VBUS_IC` | R22.2, TVS1 (IO), R30.1, C61.1, U7.5 (IN), R31.1, R32.1, TP8 |
| `/C2_DAMP` | R30.2, C2.1 |
| `/C2_MID` | C2.2, C64.1 (C64.2 to GND) |
| `/OVLO` | U7.2, R32.2, R33.1, R34.1, TP15 |
| `/SW_EN` | U7.1, R31.2, DZ2 cathode |
| `/SW_PGTH` | U7.4, R35.2, R36.1 |
| `/SW_DVDT`, `/SW_ITIMER` | U7.7, C62.1; U7.10, C63.1 |
| `/ILIM` | U7.9, R_ILIM1.1 |
| `/FAULT_N` | U7.3 (PG), R8.2, TP7, U9.16 |
| `+5V` | as today with U7.6 (OUT), plus R34.2, R35.1, R_SU1.1, R26.1, R21.1, C4.1, C32.1 |
| `/VDD_U1` | R_SU1.2, DZ1, C26, C33, R6, U1.12, U5.6 as today, plus R1.1, R28.1 |

U7.8 is GND. The Kelvin nets and TP11, TP12 stay on R22. `/SW_PGTH`, `/SW_DVDT` and `/SW_ITIMER` get no test point: a probe changes them, and the rail shows their effect.

### 4.2 Parts
| Ref | Value | Package | State |
|---|---|---|---|
| U7 | TPS259474LRPWR | VQFN-HR, 2 x 2 mm, RPW0010A | fixed by ADR-0042 |
| TVS1 | ESTVS2200DRVR; second source TVS2200DRVR | WSON-6, 2 x 2 mm | fixed. For surge and ESD only: its breakdown can be as high as 27.6 V |
| C2, C64 | 2 x 10 uF 50 V X7R in series | 1206 | part from Phase A |
| R30 | 1 ohm, pulse type, 25 A peak | 1206 | part from Phase A |
| C61 | 0.1 uF or 0.22 uF, 50 V X7R | 0603 | value and part from Phase A |
| C4, C32 | 2 x 47 uF X5R, 16 V or 25 V | 1206 | part from Phase A: all capacitors of the rail together at least 50 uF at 5.5 V, with tolerance |
| R31, DZ2 | 470 kohm, BZT52C5V1S | 0402, SOD-323 | fixed |
| R32, R33 | 24.0 kohm, 5.76 kohm, 0.1 %, class with a total of 0.40 % (Yageo AT, Vishay MCT) | 0603 | part from Phase A |
| R34 | 220 kohm 1 % | 0402 | value confirmed in Phase A |
| R35, R36 | 100 kohm 1 %, 40.2 kohm 1 % | 0402 | fixed: "power good" from about 4.2 V |
| C62, C63 | 2.2 nF 50 V X7R | 0402 | values confirmed in Phase A |
| TP15 | test pad on `/OVLO` | bottom | fixed |
| R_ILIM1 | 2.05 kohm 0.1 %, 0.40 % class | 0603 | value confirmed in Phase A |

Four parts change (U7, TVS1, C2, R_ILIM1). Two spare places are filled (C4, C32). Twelve parts are new (R30 to R36, C61 to C64, DZ2), and one test pad. ADR-0042 said "about 9".

### 4.3 Cut-off
`V(OVLO) = a x V(in) + b x V(rail)`, `a = 0.190`, `b = 0.021`. U7 switches off above 1.183 V to 1.223 V at the pin. It starts again below 1.076 V to 1.116 V. This start needs no action of the user.

Formulas, with `G = 1/R32 + 1/R33 + 1/R34`, `K_on = G / (1/R32 + 1/R34)`, `K_off = G / (1/R32)` and `e` = 0.1 uA x R32:

| Case | Formula | Resistors 0.40 % | Resistors 1.25 % | Limit |
|---|---|---|---|---|
| Lowest cut-off, rail on | 1.183 x K_on,min - e | 5.58 V | 5.51 V | above 5.5 V |
| Highest cut-off, rail on (highest lasting rail) | 1.223 x K_on,max + e | 5.86 V | 5.94 V | below 6.0 V |
| Lowest input for a new start (R34 counts as R34 + 140 kohm) | 1.076 x K_off,min - e | 5.59 V | 5.52 V | above 5.5 V |
| Highest cut-off with R34 open | 1.223 x (1 + R32/R33)max + e | 6.36 V | 6.45 V | **above 6.0 V: see 4.6** |

R34 has 2 % in all cases. The usual 0.1 % resistors drift to 1.25 % in their life (`analysis-ilim-drift.md`), so the 0.40 % class is necessary.

**On and off again:** for one part, the cut-off and the new start are up to about 0.07 V apart, somewhere between 5.6 V and 5.9 V. In this band the unit never settles. One cycle takes about 5 ms to 20 ms (estimate). USB does not permit this input voltage.

### 4.4 Peaks (provisional)
These values come from trial scripts outside the repository. **They are not evidence.** Phase A repeats them with tests.

Highest rail voltage while the source goes from 5 V to 9 V or 21 V in 10 us to 100 us, worst of three cables, two values of C2, and 0.02 A or 1.35 A load:

| Capacitance of the rail at 5.5 V | Typical reaction time | Twice that time |
|---|---|---|
| 7 uF (about the present board) | **6.51 V** | **7.09 V** |
| 35 uF | 5.83 V | 5.98 V |
| 40 uF | 5.80 V | 5.93 V |

**Correction:** the report `analysis-input-protection.md` for ADR-0042 used 15 uF, mostly at full load. The present parts give about 7 uF to 8 uF at 5.5 V. So the ADR needs the extra rail capacitance as a new point.

| Other event | Result | Limit |
|---|---|---|
| Plug into 21 V, C61 = 0.22 uF | 26.0 V, 41 V/us; 27.3 V with R30 = 0.8 ohm | 28 V, 100 V/us |
| 5 V to 21 V in 1 us, C61 = 0.22 uF | 27.5 V; **28.1 V** at twice the typical time | 28 V |
| The same, C61 = 0.1 uF, typical time | 26.0 V | 28 V |
| Load goes from 1.35 A to 0.05 A at 5.5 V, 40 uF (section 6 uses 0.02 A) | OVLO pin 1.176 V | 1.183 V: **7 mV left**. With 50 uF: 15 mV, and 6 mV with all tolerances |
| The same, 8 uF | OVLO pin 1.30 V | **trips** |
| Hard short on the rail (20 mohm) | input falls with 113 V/us | 10 V/us: **not met** |

No simulated value meets the limit for the falling input at a hard short. C61 = 1 uF gives 45 V/us, but 27.6 V at a plug-in. A3 looks for the meaning of this limit in the documents of the maker. The bench repeats a hard short.

### 4.5 Supply of U1 and U5
R_SU1, R26 and R21 move to `+5V`, R1 and R28 to `/VDD_U1`. So no pin of U1 or U5 sees the input voltage. R21 moves too, because U1 has no supply during an over-voltage. Without VBUS the rail falls, and U1 detects the removal a little later.

At 4.75 V at the connector and 1.35 A, `/VDD_U1` has about 4.52 V to 4.57 V, without the leakage of DZ1 and the highest current of U1. The limit is 4.5 V. R1 and R28 take 43 mV of this. Phase A calculates the worst case. The result is probably below 4.5 V, and R_SU1 then gets smaller.

The start-up slope is 0.3 V/ms to 1.6 V/ms, so the rail needs 3 ms to 16 ms. The hold-off starts when the rail passes 4.3 V.

### 4.6 Failure behaviour
| Fault | Result | How it shows |
|---|---|---|
| Overload | U7 opens after about 0.9 ms to 4.0 ms | unit dark |
| Hard short on the rail | U7 opens, tries again once with limited current, heats to about 154 degC, then stays off | unit dark |
| Start into a short | limited current, then as above | unit dark |
| Reset after a fault | the input must fall below about 0.45 V, about 0.4 s without the plug (estimate) | user manual: wait 5 s |
| R32 open, R33 shorted, OVLO to GND | **no cut-off** | hidden: test at production |
| R34 open | cut-off up to 6.36 V, **above C1** | hidden: test at production |
| R33 open, R34 shorted | unit stays off, or cuts off early | unit dark |
| R31 open or DZ2 shorted | unit stays off | unit dark |
| DZ2 open | EN above 6.5 V only at a wrong voltage | hidden: test at production |
| R35, R36, C62, C63 open or shorted | wrong `/FAULT_N`, no start, no soft start, or no wait time | exact result in A2 |
| C2 or C64 shorted | the other capacitor works on | hidden, safe |
| C61 or TVS1 shorted | the source must switch off; no resistor in the path | TC-394 |

A hidden fault becomes a danger only together with a wrong source. The production test applies 6.0 V, and 21 V with a current limit, and measures that the rail stays off.

**`/FAULT_N` becomes "rail good".** The wire, the level and the firmware code stay. After a fault of U7 the processor has no supply, so it cannot report the fault. The line also falls when the rail is below 3.6 V to 4.0 V. The firmware then lowers the LED current, which is the safe direction. SW-009 counts such an event.

### 4.7 Current limit
The table of the datasheet is wider than the 10 % that the first analysis used: -10.9 % at 1.65 kohm and -15.4 % at 3.32 kohm.

| R_ILIM1 | Lowest limit | Highest limit |
|---|---|---|
| 2.10 kohm (ADR-0042) | 1.385 A | 1.767 A |
| **2.05 kohm (proposed)** | **1.42 A** | **1.81 A** |

The LED budget is 1.35 A. The new switch opens and stays off, so the lowest limit matters more than before.

## 5. Detailed implementation plan

### Phase A -- proof (no schematic, no board)
**Order:** A3, A1, A2, A4, A5. If a curve of a capacitor cannot be read, A1 uses 50 uF, the report marks the value as open, and G1 waits. The pages of Samsung, Murata and TDK are blocked in this container.

**A1 -- simulation:** `hw/sim/scripts/input_transients.py` and `test_input_transients.py`.
- `Switch` gets the fields `a`, `b`, `vr`, `vf` for the sense equation of 4.3. `trip`, `reset`, `reset_off` stay for the other candidates. `_switch` writes the source `BSEN sen 0 V = a*V(in) + b*V(out)` for it.
- `plug`, `step` and `short` get the keyword arguments `c_out`, `load_a`, `c_hf`, with the old values as defaults. So the old tests stay valid. `plug` also gets `slew` and runs until 5 ms after the end of the ramp.
- New `release(sw, clamp, v, i_from, i_to, cable, c2, rd, c_out, c_hf) -> dict`. It starts in the steady state at `i_from` and changes the load in 0.1 us.
- New result keys, added to `RESULTS`: `senmax` (V, OVLO pin), `risemax` and `fallmax` (V/us of the input, over 50 ns).
- New `ovlo_limits(rt, rb, rf, tol, tol_f, leak=1e-7) -> dict` with the keys `cut_min`, `cut_max`, `start_min`, `cut_max_rf_open`.
- `step` also gets the start voltage, and its run time follows the ramp. The reaction time is set with `Switch.delay` and `fast_s`. "Highest cut-off" means the worst `a` and `b` with 1.223 V.
- `short` gets the keyword `diode` (default none); its defaults stay 0 for load and output capacitor. The default of `slew` keeps the present 5 V/ms and the run of 2.5 ms.
- **Pass sweep, all combinations:** start at 5.1 V and 5.5 V; ramp 10, 20, 40, 70, 100, 400 and 1000 us; end voltage 6, 9, 12, 15 and 21 V; load 0.02 A and 1.35 A; reaction time 1 and 2 times typical; rail at its lowest capacitance; C2 at 0.6 and 1.1 times; R30 +-20 %; three cables; both clamps; highest cut-off. The fast trip is at 3 x 1.81 A, the slower of the two values in the datasheet. The slope 0.3 V/ms and 1.6 V/ms applies to `plug`, at 5.25, 5.5, 9, 12, 15 and 21 V.
- **C61:** sweep both values with their tolerance. Choose the one with the larger distance to its nearer limit (28 V or 100 V/us, in percent). Report both.
- **Clamp models:** TVS2200 27.3 V + 30 mohm (as today); ESTVS2200 27.6 V + 10 mohm, through its highest values in the datasheet (28.0 V at 40 A).
- **Information only, shown to the owner at G1:** a ramp of 1 us, rail 7 uF to 100 uF, reaction time 3 times typical, and a hard short with and without a Schottky diode at the output.
- A run without a result is repeated once with half the time step. If it fails again, the script stops with an error. It does not leave the point out.
- The full sweep is a script. The tests run its worst points in less than 60 s.

**A2 -- limits:** `hw/sim/scripts/input_protection.py` and `test_input_protection.py`.
- `ilim_a(r_k, drift=0.004) -> (min, max)` replaces `limit_tps25947`, in `main()` and in its three tests: the nominal value is `3.334 / r_k`. The relative error is a straight line over `log(r_k)` between the table points at 1.65 kohm and 3.32 kohm.
- `vdd_u1_v(v_conn=4.75, i_load=1.35, r_su1=470.0, i_dz1=..., i_u1=..., i_u5=...) -> float`: the lowest supply of U1. The path drop is 100 mV at 1.81 A (HW-017), in proportion to the current, plus 45 mohm for U7. R1 and R28 are 100 kohm each to 0 V. The three currents come from A3. Where the datasheet gives no maximum, use three times the typical value and mark it as an assumption. If the result is below 4.5 V, use the largest E24 value that gives 4.5 V, and check the power of DZ1 at 6.0 V. The review expects 190 ohm to 290 ohm.
- `itimer_ms(c_nf, tol) -> (min, max)`: from the currents and voltages of the datasheet. C63 has +-10 % and 15 % for temperature. 2.2 nF then gives about 0.9 ms to 4.0 ms. The firmware cap of 1350 mA contains the full transmit current of the Wi-Fi module, so no load step above the lowest limit is planned. The longest known pulse above the cap is the charge of capacitors. A2 calculates it as `C x 0.5 V / 0.5 A` for the 3.3 V side.
- A table with each new part open and shorted, its result, and how it shows. It completes 4.6, and it is the list of HW-031, criterion 1. A test makes sure that each new reference is in it, open and shorted.

**A3 -- parts:** new files in `hw/evidence/parts/` for U7, TVS1, C2, C61, R30, R32, R33, R_ILIM1, C4, C62 and DZ1/DZ2 (BZT52C5V1S), with `selection: candidate` and `used_in: []`. The present files cover R31 and R34 to R36. Read also:
- the capacitance at 5.5 V from curves of the maker, with the method of `dc_bias_caps.py` (0.90 for tolerance, 0.85 for temperature);
- the pulse curve of R30;
- the stock at LCSC and the class at JLCPCB (Basic or Extended), with date;
- the leakage of BZT52C5V1S near 4.6 V, and the highest supply currents of U1 and U5;
- the CC pull-down of U1 without a supply (A3 of section 2);
- the meaning of the 10 V/us limit.

The stock and the class go into `sourcing/snapshots/stock-check-input-circuit.md`.

Check: `scripts/check_part_evidence.py` without errors, with the variable `LUMNAL_DATASHEETS` set. Without it, the quotes stay unchecked. No record in `sourcing/avl/` yet, because each record needs a part in the stored schematic (check SC-03).

**A4 -- space trial:** `hw/kicad/gen/trial_input_place.py` and `hw/kicad/tests/test_trial_input_place.py`. The script places the parts of 4.2 and TP15 on a copy of the stored board, in a folder outside the repository. TP15 goes to the bottom, as TP7.
- Distances, centre to centre unless the table says other:

| Part | To | At most |
|---|---|---|
| TVS1 | nearest `VBUS` pad of J1 | 6 mm |
| TVS1 | R22 | 5 mm |
| R22 | nearest `VBUS` pad of J1; U7 | 8 mm; 6 mm |
| C61 | pad 5 of U7 | 2.5 mm |
| R30, C2 and C64 | U7 | 8 mm |
| R32, R33, R34 | pad 2 of U7 | 4 mm |
| R_ILIM1, C62, C63 | U7 | 5 mm |
| R31, DZ2, R35, R36 | U7 | 8 mm |
| C4, C32 | U7 | 7 mm |
| TP11, TP12 | R22 | 6 mm |

- Tracks, vias and copper areas of the nets of 4.1 are removed from the copy. So are the GND vias of the parts that move. Those of all other nets stay and count as obstacles for pads and vias.
- The footprint of U7 starts here: `custom_fp.py` gets the function for `CUSTOM:VQFN-HR-10_RPW` from the TI drawing RPW0010A, with a test. No schematic uses it yet. TVS1 uses the KiCad library footprint `Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm`, if its pads agree with the datasheet. If not, `custom_fp.py` gets a second footprint. The corner pads of U7 are L-shaped, so `custom_fp.py` needs a custom pad shape.
- If a distance cannot be met, the report gives the value reached, and G1 decides.
- Only these present parts may move: U7, TVS1, C2, R_ILIM1, R8, R22, TP8, TP11, TP12, C4, C32.
- The distance from TVS1 to J1 is measured as in `_INPUT_PATH_RULES`: centre of the part to the nearest `VBUS` pad centre.
- Pads 5 and 6 of U7 are 0.3 mm x 2.4 mm, 0.5 mm apart, and open only at their ends. A 0.65 mm track does not fit there. The trial draws copper areas on the top layer, 35 um. The test calculates the drop of IN and of OUT, each alone, from the middle of the long side of the pad to a line 3 mm outside the pad end, with the method of `effective_resistance()` in `pcb_power_check.py`. That file is locked, so the trial has its own function with a start point and a grid of 0.05 mm. The current leaves at both ends if both are open. Vias and inner layers do not count.
- It needs `pcbnew`. KiCad 10.0.9 is in the package source of the KiCad project for this Ubuntu version (listed, not installed yet). If it cannot run here, A4 waits, and G1 waits too. The CI repeats the test in its image `kicad/kicad:10.0` when a pull request exists.

**A5 -- report:** `docs/verification/reports/analysis-input-circuit.md` with all results, what was not run, and the decisions for G1. It also gets an entry in `CHANGELOG.md`, in the table of `hw/sim/README.md`, and in the evidence line of TC-401. The tests of A4 run with `cd hw/kicad && python3 -m pytest tests`.

**Gate G1:** go to Phase B only if each pass value of section 6 for Phase A is met, all parts have a source, and the owner approves the amendments. If not, this plan changes and gets a new review.

### Phase B -- circuit and board (outline)
Phase A decides values and places. So this part is an outline. It gets exact values and its own readiness review at G1.

**B1 -- schematic:** `gen/layout_full.py`, `lib_tables.py`, `custom_fp.py` (footprint `CUSTOM:VQFN-HR-10_RPW`), `part_functions.py`; the tests and the netlists in `tests/data/`. Then the part records in `sourcing/avl/`.

**B2 -- rules.** Pins of U7:

| Function | Old pin | New pin |
|---|---|---|
| IN | 1 | 5 |
| OVLO, PGTH, DVDT, ITIMER | none | 2, 4, 7, 10 |
| GND | 2 | 8 |
| EN | 3 | 1 |
| FAULT / PG | 4 | 3 |
| ILIM | 5 | 9 |
| OUT | 6 | 6 |

- `pcb_rules.py`: `MAIN_PATH_PADS`, `NET_WIDTH`, `_PIN_TIES`, `MULTI_VIA`; C4 and C32 become fitted parts in `layout_full.DNP`, `pcb_full.DNP_REFS` and `pcb_spare_caps.py`; `pcb_full.py`: `_LAYOUT_RULES`, `_INPUT_PATH_RULES`; `route_all.py`: `EARLY_FANOUT`, `MULTI_VIA`; `pcb_power_check.py`, `pcb_layout_check.py`, `pcb_finish.py`, `pcb_fix.py`, `pcb_pick.py`, `pcb_dsn.py`, `pcb_check.py`, `pcb_spare_caps.py`, `route_grid.py`.
- Track width of `VBUS` and `VBUS_IC`: at least 0.75 mm. HW-031 asks for 3 A with a rise of 30 K, and `ampacity.py` gives 0.70 mm for that.
- `scripts/fab_check.py`: the value of R_ILIM1 and the list `MUST_PLACE` (add TVS1, R30 to R36, C61 to C64, DZ2, C4, C32).
- Models: `ilim_steps.py`, `vdd_u1_clamp.py`, `powerup.cir`, `surge_supply_pin.py`, `power_budget.py`, `u7_thermal.py`, `bulk_cap_bounds.py`, `dc_bias_caps.py`, `neck_pieces.py`.

**B3 -- hand flow.** Four corrections, each with a failing test first:
- `sync_netlist.py` keeps the old footprint when the part of a reference changes. It must replace it. It also keeps the old value, the other fields and the do-not-populate mark.
- `fixed_tracks.py` has `VBUS_IC` tracks to R21, R1, R_SU1 and R26, and to the old pads of C2 and U7. The first four would short `VBUS_IC` to `+5V` and `/VDD_U1`. A new test compares the net of each track end with the net of its pad.
- `run_hand.sh` takes the order numbers from the stored schematic. It must take them from the new one.
- `plan.json` needs a pose for each new and each changed part.

**B4 -- route, finish, gates:** `run_hand.sh`, `run_finish.sh`, `scripts/ci_hw.sh`, pictures of each layer.

**B5 -- documents:** the files that `git grep -lE "TPS2553|PESD5V0S1BA|VBUS_IC|FAULT_N|R_ILIM1"` finds. Each gets a mark in the report: changed, history, or no change. Among them are `lumnal,pins.yaml` (text only), `p1-bring-up-procedure.md`, `usb-input.md`, the compliance matrix, the risk register, and TC-203, TC-214 to TC-217, TC-219, TC-394 and TC-401.

**B6 -- store:** `gen/store_board.sh`, only on the word of the owner. The checks compare the part records and rules with the stored board. So the branch stays red for these checks from B1 to B6, and it merges only after B6.

**Dependencies on other branches.** Nothing of these is on `main` or on the branch of this plan.

| Branch | Content | Effect here |
|---|---|---|
| `claude/quirky-babbage-moz57s` | A newer stored board (R29, TVS1, TVS2, C2 and other part records). TVS1 there is H5VHD3BC, 5 V, chosen for its low order cost | Phase B starts from the merged board. The 5 V part does not meet HW-032, so this plan replaces it |
| the same | Plan 31 (Draft): the processor reads the CC level. U1 and U5 go away, or only U1 | Section 4.5, O4, `vdd_u1_v` and some of the parts then fall away, and space becomes free |
| `docs-led-data-bits` | Plan 30, step 1: a sensor on the same schematic | One layout for all plans costs less than three |

Phase A does not wait for them. A1 and A3 do not depend on them. `vdd_u1_v` in A2 is necessary only if U1 stays. A4 uses the stored board of this branch, and runs a second time on the merged board before G1 if they are merged by then.

**Order cost:** the order service asks USD 3.07 for each "Extended" part type and order (source: plan 31). The parts of this plan can add several such types. A3 records the class of each part, prefers "Basic" parts, and gives the sum for G1.

## 6. Test and verification plan
| Phase | What | How | Pass |
|---|---|---|---|
| A | Cut-off (4.3) | test of `ovlo_limits` | cut-off above 5.5 V and below 6.0 V, start above 5.5 V |
| A | Rail in the pass sweep | ngspice | at most 6.0 V, also at twice the typical time |
| A | Input in the pass sweep | ngspice | below 28.0 V, also at twice the typical time |
| A | Input at a change from 5 V to 21 V in 1 us | ngspice | no pass value: the owner decides at G1. **Expected: 27.4 V to 28.3 V, so the limit of 28 V can be passed** |
| A | Rise of the input | ngspice | at most 100 V/us |
| A | Fall of the input at a hard short | document of the maker, or the owner | a written answer, or the owner accepts the open point at G1 |
| A | Start at 5.25 V and 5.5 V, both slopes | ngspice | rail on at the end |
| A | Load from 1.35 A to 0.02 A at 5.5 V, all tolerances | ngspice | OVLO pin at most 1.178 V (lowest switch-off level 1.183 V) |
| A | Current limit | test of `ilim_a` | lowest limit at least 1.42 A. The highest is about 1.81 A, above the 1.76 A of HW-020: O3 |
| A | Wait time | test of `itimer_ms` | longer than the calculated capacitor pulse, with a factor of 2 |
| A | Supply of U1 | test of `vdd_u1_v` | at least 4.5 V at 4.75 V and 1.35 A |
| A | Parts | evidence files, `check_part_evidence.py` | rail at least 50 uF at 5.5 V; R30 at least 25 A and 1.5 mJ; each part in stock or with a second source |
| A | Space | trial script | no overlap of courtyards; the distances of A4; IN and OUT each at most 10 mV at 1.81 A |
| B | Netlist | test against 4.1 | exactly these pins |
| B | Voltage drop (HW-017), width (HW-031) | `pcb_power_check.py`, `ampacity.py` | 100 mV; 3 A at 30 K |
| B | Layout | `ci_hw.sh`, `gnd_coverage.py` | no finding outside the approved waivers |
| Bench | Over-voltage, also 60 min at 5.6 V and a slow change from 5.5 V to 6.5 V | TC-401 | HW-032; the memory of the processor stays correct |
| Bench | Shorts before the switch | TC-394 | HW-031 |
| Bench | Limit, wait time, hard short, start into a short, reset | TC-219 | HW-020, HW-021 |

The trials suggest that 50 uF meets the values for the rail, with a small margin. The input is less sure: a change in 1 us can pass 28 V with each of the two clamps. This is an ideal source without resistance, which a real source does not reach (assumption). Phase A can also show that a value cannot be met. Then the plan changes (gate G1).

**Not possible here:** each bench test. No board exists.

## 7. Risks and open questions
- **RISK-086** (wrong switch-off), RISK-073, RISK-083, RISK-046, RISK-056.
- The rail limit depends on typical reaction times. Three units on the bench cannot prove a worst case.
- The space: an estimate by the review gives 69 mm2 for the new input parts, against 29 mm2 today. The free top area within 7 mm of U7 is about 113 mm2.
- One maker for U7.
- Three branches change the same board. Two other branches also use the number ADR-0042 for other decisions. The numbers need an order before the merge.

**Decision now**
- **O1:** approve Phase A.

**Decisions at G1, with the results of Phase A**
- **O2** ADR-0042: the resistor goes to the 5 V rail; two capacitors on the rail; two capacitors in series at the input.
- **O3** HW-020: the limit [1.42] A to [1.81] A; the wait time [0.9] ms to [4.0] ms; reverse current at most [20] uA with R34 counted; after a short the switch stays off until the plug is out for [5] s.
- **O4** HW-021: the supply net is `+5V`. Criteria 3, 6 and 8 and the dips of criterion 4 then refer to `+5V`. The fault level becomes "rail good", also in SW-009. The new capacitance can hide a dip of 10 us.
- **O5** HW-014: a new upper limit (100 uF came from the TPS2553). HW-015: the resistor is [1] ohm nominal.
- **O6** HW-016: C4 and C32 are fitted parts, no longer spare places. HW-017: the drop of 100 mV is measured at 1.81 A.
- **O7** HW-032 and TC-401: a test between 5.5 V and 6.5 V; and the change from 5 V to 21 V in [1] us, which can pass 28 V at the input.
- **O8** Locked files: `scripts/hwq/policy/lumnal.json`, `pcb_power_check.py`, `pcb_layout_check.py`. DEV-011 and its waiver name `CC_OUT1_N/VBUS_IC`; the new rail is `VDD_U1`. TVS1 is no longer on a connector net, so the rules SQ-09 and RQ-07 need a decision.
- **O9** The order of this plan, plan 30 and plans 31 to 33, and the extra order cost.

## 8. Rollout / rollback and traceability
Phase A adds scripts, tests, evidence and a report. It can be undone without an effect on the board. Phase B stays on a branch until the owner releases the board. Tests: TC-401, TC-394, TC-219, TC-203, TC-214 to TC-217.
