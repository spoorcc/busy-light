# Board check with 14 questions before an order

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Draft result for the owner. No board file was changed.
- **Asked by:** the owner, who gave an article with 14 questions for a board before an order.
- **Subject:** `hw/kicad/board/lumnal.kicad_{pcb,sch}` of commit `781afa1` (58.5 mm round, 4 layers, 133 parts).
- **Traces:** HW-003, HW-004, HW-006, HW-008, HW-009, HW-018, HW-020, HW-021, RISK-046, RISK-056; independent review: RV-045.
- **Answer:** **Do not order this board yet.** The board is clean under the project checks, but 6 points need a change or a decision first.

## 1. What must change before an order

| # | Severity | Point | Evidence | Proposed change |
|---|----------|-------|----------|-----------------|
| 1 | High | **The zener DZ1 can pull the supply of the CC chip U1 below its minimum.** This occurs at a normal USB voltage, not only in a surge. | R_SU1 is 470 ohm. The zener range is 4.8 to 5.4 V at 5 mA, with up to 480 ohm at 1 mA. Calculated `VDD_U1` at VBUS 5.0 V: 4.23 V for the worst part, 4.40 V for a 5.1 V part with the same knee. U1 needs 4.5 V. The surge analysis names this current as "not covered". | Choose another clamp or resistor, and calculate with the knee curve. Measure `VDD_U1` at 4.5, 4.75 and 5.0 V |
| 2 | High | **No part has a pin-1 or cathode mark on the board.** The silkscreen has names only: 23 on the top, 0 lines or dots. | All 46 parts with a direction: 8 ICs with the module, DZ1, 36 LEDs, and the connector. `design-hw.md` section 2 asks for these marks. No gate rule tests it. | Add a mark to each polarised part, and a gate rule |
| 3 | High | **An owner decision is not on the board.** Decision D1 of 2026-12-16 removes the inverter U2. U2 is still there, with no record of a change of mind. | `docs/journal/2026-12-16-design-review-decisions.md`; U2 and C56 on the board | Remove U2, R28 and C56. Pull `CC_OUT1_N` up to 3V3 with R1. This also corrects point 7. Firmware and HW-021 change with it |
| 4 | High | **A hot plug can go above the 7 V limit of the switch U7.** | RLC estimate without the clamp: 7.0 to 9.4 V. TVS1 clamps at 10 to 14 V, which is too high to help. ADR-0021 chose to measure first (RISK-046). C2 is 4.0 mm from U7 pin 1, and U7 has no 100 nF. | Add a footprint for a damping capacitor with a series resistor, and 100 nF at U7. Then measure |
| 5 | High | **The LED supply can be 5.5 V; the LED limit is 5.3 V.** | RISK-056. The owner accepted this for the prototype on 2026-11-29. | Confirm for this order, or limit the rail |
| 6 | Medium | **The order package leaves out the USB connector J1.** The owner decided on 2026-11-29 that JLCPCB fits it. | `fab_check` prints "J1 (through-hole footprint (hand-soldered); --ignore)" | Read the through-hole option and price, or decide to solder J1 by hand |

These points are smaller. Do them in the same board change:

| # | Severity | Point | Proposed change |
|---|----------|-------|-----------------|
| 7 | Medium | R1 and R28 pull `CC_OUT1_N` to `VBUS_IC`, above the supply of U1 (limit: supply + 0.3 V) | Point 3 corrects this |
| 8 | Medium | `HOLD_OK` (GPIO6) and `FAULT_N` (GPIO10) go directly to open-drain outputs. A wrong pin setting in the firmware overloads U5 (limit 5 mA) or U7 | About 1 kohm in series at each pin. GPIO0 has 10 kohm |
| 9 | Medium | Regulator U8: 0.68 W at constant Wi-Fi transmit and 5.25 V. Rise 69 to 158 degC, from the two values of the datasheet. Its ground pad has 1 via within 3 mm | More copper and vias at U8. Limit the transmit time in the test of HW-004 |
| 10 | Medium | All 223 vias have a ring of 0.15 mm, the absolute minimum of the shop. The shop recommends 0.20 mm. `design-hw.md` asks for 20 % margin | Drill 0.2 mm in the same 0.6 mm via gives 0.20 mm. The shop page gives no extra cost for this pair. Check the via current again |
| 11 | Medium | The panel tabs are 3.0 mm wide. The shop page asks for at least 5 mm with mouse bites (known since RV-021) | Wider tabs. The nearest LED pad is 2.17 mm from a cut |
| 12 | Medium | No ground test point near BOOT (23.6 mm) and EN (29.4 mm) | A ground pad beside TP5 and TP6 |

## 2. The 14 questions

**1. Combine chips.** The board has 7 ICs plus the radio module. The parts of one board cost USD 12.53 (prices of 2026-12-18; no fees, tax or board).

| Part | Function | USD | Can it go? |
|------|----------|-----|-----------|
| U2 74LVC1G04 | Inverts the CC signal | 0.13 | **Yes**, decided on 2026-12-16 (point 3) |
| U5 TPS3808 with C1, R26, R27, C34 | Supply monitor and delay | 1.85 + 0.15 | **Perhaps.** It is the most expensive IC after U9. Its gate is gone. The processor can measure the supply and count the delay. This changes HW-021 and RISK-044, so it needs an ADR |
| U1 TUSB321 | Reads the USB-C current | 1.29 | Not advised: the ADC option was rejected (plan 27, D1). Its record says "active" and also "not recommended for new designs". Resolve this (HW-028) |
| U7 TPS2553 | Current limit, soft start | 0.55 | No, owner decision D2 |
| U8, U11, U16 | 3.3 V, LED level, ESD | 0.21, 0.15, 0.10 | No. Each has one function that no other part has |

No single chip was searched that replaces U1, U5 and U7 together. That is not run.

**2. Test points.** 14 pads of 1.5 mm on the bottom, all with a label.

| Pad | Signal | Expected value |
|-----|--------|----------------|
| TP8 | `VBUS_IC` | USB voltage |
| TP1 | +5V | USB voltage less the drop of U7 |
| TP2 | +3V3 | 3.3 V |
| TP3, TP10 | Ground | 0 V |
| TP11, TP12 | Shunt R22, 5 mohm | 5 mV for each ampere |
| TP7 | `FAULT_N` | 3.3 V; low is a fault |
| TP9 | `CC_OK_1A5` | 3.3 V on a source of 1.5 A or more |
| TP4 | LED data | 3.3 V pulses |
| TP5, TP6 | EN, BOOT | 3.3 V; low for reset or download |
| TP13, TP14 | UART | 3.3 V when idle |

`VDD_U1`, `HOLD_OK` and ILIM have no pad. **Add one for `VDD_U1`** (point 1). The two ground pads are both at the ring, 17 to 30 mm from the other pads (point 12). There is no 0 ohm link between the supplies; R22 is the only place to open the input.

**3. Programming.** The first program goes through USB-C: a blank module starts in download mode. Later programs also go through USB. If the firmware breaks the USB pins, a person must connect BOOT to ground at reset. Those pads are inside the case. The user button is on GPIO5, not on BOOT. A bootloader with a recovery mode is a firmware task without an Approved requirement. The bring-up procedure in the repository describes an older board, so **there is no valid bring-up procedure**.

**4. Parts as insurance.** C4 and C32 (1206, +5V) are empty, and are in neither the BOM nor the placement file. They raise the +5V capacitance up to the limit of HW-014. A useful addition is the damping pair of point 4 (start value from a simulation, empty is harmless).

**5. Fabrication review.** Measured with KiCad 10.0.9, against the JLCPCB capability page read on 2026-12-24.

| Item | Board | JLCPCB, multilayer 1 oz | Result |
|------|-------|--------------------------|--------|
| Track width, gap | 0.20, 0.15 mm | 0.09, 0.09 mm | Good |
| Via hole, ring | 0.30, 0.15 mm | ring minimum 0.15, recommended 0.20 mm | At the limit (point 10) |
| J1 pads: ring, hole distance | 0.15, 0.45 mm | 0.15, 0.45 mm | At the limit; the connector sets it |
| Via hole to a track of another net | 0.31 mm | 0.20 mm | Good |
| Copper to the edge | 0.3 mm (rule) | 0.2 mm | Good |
| Text | 1.0 mm high, 0.15 mm line | 1.0, 0.15 mm | At the limit |
| Vias near an open pad | 208 vias are closer than 0.35 mm, 4 at 0.06 mm | 0.35 mm, for vias filled with mask | Choose "tented", not "filled". Look at the 4 vias at R23, U1, U2 and U9 |
| Copper gaps of one net under 0.09 mm | 37 on the top, 2 on the bottom, all at joints of a track with a pad, a via or another track | 0.25 mm "same-net track spacing" | A short is harmless, because it is one net. Expect a remark of the shop; close them at the next route |

**6. Orientation.** See point 2. The parts that do the most damage when reversed: U7 and U8 (supply), then the LEDs (one reversed LED stops the rest of its data line), then U9 and U1. DZ1 reversed holds `VDD_U1` near 0.7 V. TVS1 and TVS2 work in both directions. The placement file uses the KiCad angles with no correction for the shop library. U9 has its origin 2.7 mm from the centre of its body (RV-021). Only the preview of the shop shows the result.

**7. Parts near the edge.** Within 2.5 mm: the module and J1 (intended), and the 32 ring LEDs (2.23 mm; D8 1.24 mm and D9 0.94 mm from the notch). No ceramic capacitor is within 2.5 mm; the nearest to a tab cut is 4.45 mm.

**8. Heat and small parts.** The outer layers have no copper areas. All pads connect with tracks, and the ground pads of J1 have thermal reliefs in the inner ground copper. So no pad is hard to solder, but U7 and U8 also lose little heat (point 9). 15 small parts have more track copper on one side. The largest differences are at C2 and TVS1 (2.15 and 1.3 mm against 0.25 mm). Of the 0402 parts, C56 and R16 have the largest (0.9 mm against 0.25 and 0.20 mm). No area touches a pad, so the risk of a lifted part seems low. That is a judgement.

**9. Decoupling.** "Return" is the track from the capacitor ground pad to its via.

| Supply pin | Capacitor | Distance (mm) | Return (mm) |
|------------|-----------|---------------|-------------|
| U7 output (+5V) | C54, 100 nF | 5.6, by the plane | 4.4 |
| U7 input | C2, 4.7 uF | 4.0 (enable pin 2.1) | 1.0 |
| 36 LEDs | 100 nF each | up to 2.7, by the plane | about 1.0 |
| U8 output | C6, 10 uF | 2.4 | 1.0 |
| U11 | C60, 100 nF | 2.3, by the plane | 0.9 |
| U1 | C26, 100 nF | 2.2 | 0.9 |
| U5 | C33, 100 nF | 2.1 | 0.9 |
| U8 input | C3, 10 uF; C5, 2.2 uF | 1.9 | 1.0 |
| U2 | C56, 100 nF | 1.9 | 0.9 |
| U9 | C55, 100 nF | 1.5 | 0.9 |

The ground track of an LED to its via is up to 3.4 mm. U7 has the longest path, on both sides. It is also the part with the hardest work.

**10. Mounting.** The board has no screw holes. Three hooks and three posts of the case hold it. No pad is below them. Up to 2 covered vias or tracks are below a post, and the posts are plastic. The case model uses a board tolerance of 0.15 mm; the shop gives 0.2 mm for normal routing. The tolerance script passes with both values. Correct the value in `housing_params.py`.

**11. Leftover copper.** 664 tracks and 223 vias tested: 0 loose track ends, 0 stacked tracks, 0 vias that connect fewer than 2 layers.

**12. EMC.** From the largest risk to the smallest. These are judgements from the layout, not measurements.
1. The 5 V layer goes to the board edge, the same as the ground layer. **No ground via is outside a radius of 24.5 mm.** The outer layers have no ground area, so nothing closes the edge.
2. Signals on the bottom use the 5 V layer as their return, not ground. 23 signal vias have no ground via within 2 mm; the worst is 4.4 mm (`CC_OK_1A5`).
3. The USB pair is 42 mm long. The check of HW-025 ran again and passes: ground is below the full pair.
4. The largest distance to a ground via is 8.8 mm, near (-4, -14) mm from the centre.
5. The shell of J1 connects directly to ground. There is no filter on the supply cable.

The board has no switching regulator, which is good. The case, the cable and the LED data edges need a measurement.

**13. Rules and net classes.** Five classes: Default 0.15 mm, +3V3 0.3 mm, +5V 0.6 mm, `VBUS` and `VBUS_IC` 0.65 mm. All use a gap of 0.15 mm and a 0.6/0.3 mm via. The board does use wider signal tracks (0.20 mm), as the gate asks. The file still says 0.15 mm. Set the Default class to 0.20 mm. The Default class has no separate class for the USB pair.

**14. Independent review.** A fresh reviewer without the history of the project looked at the schematic, the layout and the datasheets. Record: RV-045. Verdict: do not order yet. The reviewer found points 1, 4, 5, 7, 8 and 9. The pinouts of all ICs agree with the data.

## 3. Proposed new checks
A gate rule or a changed limit needs a decision of the owner.

| Check | Finds | Board today |
|-------|-------|-------------|
| Each polarised part has a pin-1 or cathode mark on the silkscreen | Point 2 | Fails |
| Each owner decision to remove a part names the part, and the board does not have it | Point 3 | Fails |
| Each supply pin with a zener stays above its minimum at the lowest and the normal input voltage | Point 1 | Fails |
| A processor pin on an open-drain output has a series resistor | Point 8 | Fails |
| Ring at least 0.18 mm (20 % above the minimum) | Point 10 | Fails |
| BOOT and EN have a ground pad within 10 mm | Point 12 | Fails |
| Tab width at least 5 mm | Point 11 | Fails |

## 4. What was run
KiCad 10.0.9 in this container; CI uses 10.0.x.

| Check | Result |
|-------|--------|
| Strict ERC | 0 findings |
| Strict DRC | 5 findings, all in the waivers of DEV-004; 0 open connections |
| Quality gate | 35 rules pass, 2 waived findings |
| Power check | Pass; largest drop to an LED 16.2 mV |
| `scripts/fab.sh` with KiKit 1.8.1 | All gates pass; 116 placed parts; marked not for order |

The measurements used scripts in a work folder. They are not in the repository. The checks of section 3 replace them after approval.

**Not run:** the JLCPCB file check and placement preview (they need the account of the owner), prices and stock of today, a bench test, a circuit simulation of points 1 and 4, a heat or EMC simulation, and a search for replacement chips.
