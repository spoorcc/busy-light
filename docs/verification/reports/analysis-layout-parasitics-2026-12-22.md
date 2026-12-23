# Layout parasitics of the board: copper R and L (2026-12-22)

- **Status:** estimate from closed formulas, not a field solver and not a measurement. It changes no design file and no document status.
- **Trace:** HW-003 (ESD protection), HW-018 (copper voltage drop).
- **Method:** `hw/sim/scripts/parasitics.py` reads tracks, vias, pads and plane fills from the stored board. Test: `test_parasitics.py`.
  A path is the lowest-inductance way between two pads. A track is a microstrip over the nearest plane (0.21 mm, or 1.29 mm
  where the near plane is missing). A via is `0.2 h (ln(4h/d) + 1)` nH. The stack is JLC04161H-7628, FR-4 with 4.4 and 18 um
  via plating are assumed.

## 1. Result

- **USB pair:** the two legs match (17.0 nH and 95 mohm from the array to the module on both). The short part without a
  near plane is at the connector (2.6 and 3.5 mm). HW-025 (approved amendment of 2026-12-11) exempts only points within
  0.35 mm of a pair pad or via, or inside the through-hole field of a connector pad. A rough check by a reviewer (not in the
  repository) puts about 0.7 mm of D+ and 1.2 mm of D- outside both; `gnd_coverage.py` has not been run on this stretch.
- **CC1 does not pass through the ESD array U16; CC2 does.** CC1 branches at the via beside U16. The array sits on a side
  branch: 2.5 nH to ground instead of 0.47 nH. At the first peak of an 8 kV discharge this adds about 60 V for about
  1 ns, using the script's 24 A (8 kV / 330 ohm). With the 30 A of the IEC first peak it is about 76 V. The 100 ohm of R24
  lies behind the array and does not limit this peak. Which peak the model should use is open (`parasitics.py`, line 323). Proposal for the next board revision: route CC1 in at U16 pad 4 and out at pad 7 to R24.
  **Owner decision.** The layout intent of the route skill asks for this.
- **Model limit:** the path graph joins copper only where track ends, pads and vias meet a track end. Copper that touches the
  side of a track is not joined. A second check with such joins (a reviewer's script, not in the repository) changes 12 of
  61 results, by up to 37 %; the VBUS path from J1 to TVS1 falls from 1.19 to 0.75 nH. Treat the values for those links as
  upper bounds.
- **Button:** TVS2 is also on a side branch (3.0 nH). R12 (1 kohm) is ahead of it, so the current and the added voltage
  (about 23 V) are small. No change proposed.
- **DP, DN, CC2 and VBUS** pass through their protection part. The ground connection of each part is 0.5 nH or less.
- **Capacitor loops:** 1.4 to 2.3 nH where a track joins the pins, 4.1 to 5.4 nH where the loop goes through the +5V plane.
  All 36 LEDs have a capacitor within 5.3 nH. The capacitor and the package add to these values.
- **ESD model of 2026-12-22:** it assumed 14 nH between the array and the module and 0.5 nH in the array ground. The
  board gives 17.0 nH and 0.47 nH. At 8 kV with 22 ohm the peak into the pin goes from 1.14 to 1.07 A and the value at
  30 ns stays 0.64 A. The conclusions of that report stand.
- **Resistance cross-check:** J1 to R22 is 5 mohm here and 4.5 mohm from the finite-element run with padne (6.1 mV at 1.35 A).

## 2. Paths

| Path | Length mm | Without adjacent plane mm | Vias | R mohm | L nH |
|---|---|---|---|---|---|
| USB D+ J1 to array | 6.3 | 2.6 | 1 | 17 | 4.9 |
| USB D+ array to module | 38.7 | 0.8 | 0 | 95 | 17.0 |
| USB D- J1 to array | 5.8 | 3.5 | 1 | 16 | 5.0 |
| USB D- array to module | 38.6 | 1.0 | 0 | 95 | 17.0 |
| CC1 array to series resistor | 6.8 | 2.9 | 2 | 20 | 6.5 |
| CC1 series resistor to controller | 2.9 | 0.0 | 0 | 7 | 1.2 |
| VBUS J1 to TVS1 | 4.0 | 0.8 | 0 | 3 | 1.2 |
| VBUS J1 to link R22 | 6.8 | 0.8 | 0 | 5 | 1.8 |
| VBUS_IC link to switch | 3.7 | 0.0 | 0 | 3 | 0.9 |
| VBUS_IC link to C2 | 8.7 | 0.0 | 0 | 7 | 2.0 |
| Button contact to array TVS2 | 5.9 | 0.0 | 0 | 15 | 2.6 |

## 3. Protection parts

| Protection part (line) | Stub to the line nH | Ground via path nH | Shunt nH | L di/dt at 8 kV, V |
|---|---|---|---|---|
| U16 (USB_DP) | 0.00 | 0.47 | 0.47 | 14 |
| U16 (USB_DN) | 0.00 | 0.47 | 0.47 | 14 |
| U16 (CC1) | 2.03 | 0.47 | 2.50 | 76 |
| U16 (CC2) | 0.00 | 0.47 | 0.47 | 14 |
| TVS1 (VBUS) | 0.00 | 0.43 | 0.43 | 13 |
| TVS2 (BUTTON) | 2.56 | 0.43 | 3.00 | 23 |

## 4. Capacitor loops

| Supply pin | Capacitor | Joined by | Supply side nH | Ground connections nH | Loop nH |
|---|---|---|---|---|---|
| U9 +3V3 | C55 | track | 0.6 | 0.9 | 1.4 |
| U8 +3V3 | C6 | track | 0.9 | 1.0 | 1.9 |
| U8 +5V | C3 | +5V plane | 3.0 | 1.1 | 4.1 |
| U7 VBUS_IC | C2 | track | 0.9 | 1.0 | 1.9 |
| U7 +5V | C54 | +5V plane | 3.2 | 2.3 | 5.4 |
| U11 +5V | C60 | +5V plane | 3.3 | 0.9 | 4.2 |
| U1 VDD_U1 | C26 | track | 0.9 | 0.8 | 1.7 |
| U5 VDD_U1 | C33 | track | 1.3 | 1.0 | 2.3 |

LED supply loops: 36 of 36 found (32 through the +5V plane). Lowest 1.2 nH (D35), median 4.9 nH, highest 5.3 nH (D32).

## 5. Not covered

- No mutual inductance, no skin effect, no capacitance to the planes. A path over planes or pours counts as zero.
- Parallel vias are not combined: one path is taken, so a ground connection with several vias reads high.
- Capacitor ESL, package and connector inductance are not included.
- No field solver, no TDR and no ESD gun test.
