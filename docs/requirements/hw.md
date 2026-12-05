# Hardware Requirements

- **Status:** Draft
- **Version:** 0.1
- **Owner:**

Entries use IDs `HW-nnn` and follow `docs/templates/requirement.md`.
Process rules: `docs/process/README.md`.

### HW-001 LED ring layout

- **Statement:** The board shall carry [36] single-wire addressable RGB LEDs, all on the same side of the board: [32] ring LEDs in two arcs of [16] on one circle of [52] mm diameter, centred on two opposite azimuths with equal pitch within each arc, and [4] centre LEDs on a circle of [6.4] mm radius at 45, 135, 225 and 315 degrees.
- **Amendment, folded into the text above (2026-11-28, ADR-0027 Accepted; text approved by the owner 2026-11-29, see the status):** the previous text read "16 single-wire addressable RGB LEDs, at equal angular spacing of 22.5 degrees on one circle of at least [38] mm diameter" (46 mm board). Values in brackets are working values until plan 08 revision 7 computes them (the centre radius is the smallest that clears the switch courtyard).
- **Rationale:** SYS-001 and SYS-028 set count, spacing and ring size; ADR-0004 chooses the single-wire LED type. One side keeps assembly at the prototype shop simple (SYS-022).
- **Parent:** SYS-001, SYS-028
- **Acceptance criteria:** In the KiCad layout the ring LED centres lie on one circle within [0.2] mm of the nominal radius and [1] degree of the nominal angle (pitch 131/15 degrees within each arc, arcs centred on 90 and 270 degrees); the centre LEDs lie within [0.2] mm of their nominal position; all LEDs are on the same side.
- **Verification method:** Inspection
- **Verified by:** TC-201
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-11-29, in the working session; recorded by the assistant, `docs/journal/2026-11-29-owner-decisions-requirement-texts.md`; values in square brackets stay open until measured; the centre radius can change with plan 09 revision 10)

### HW-002 LED data drive

- **Statement:** The LED data line shall pass from the processor through a 5 V buffer with a TTL-compatible input, a series resistor of about [330] ohm near the first LED, and a pull-down resistor on the processor side of the buffer, unless spike 7.3 shows that the LED accepts 3.3 V data over the temperature range and the buffer is removed.
- **Rationale:** LED data input thresholds depend on the LED supply and are above a 3.3 V output (ADR-0004 item 2). The pull-down holds the line low at reset (SYS-011).
- **Parent:** SYS-001, SYS-011
- **Acceptance criteria:** The schematic shows the parts and values, or a recorded spike 7.3 result that removes the buffer. A simulation in `hw/sim/` shows valid logic levels at the first LED input at minimum supply and at the highest temperature in the shop's parts data.
- **Verification method:** Analysis
- **Verified by:** TC-202
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Draft

### HW-003 USB-C power input

- **Statement:** The board shall take 5 V from a USB-C connector as a sink, with the two CC pull-down resistors of 5.1 kohm, ESD protection on VBUS and the data lines, and a design input current of at most [1500] mA (the source-advertised maximum of SYS-020). A CC detection IC (TUSB321, owner choice 2026-11-04, ADR-0016) that carries the 5.1 kohm resistors reports the advertised current on open-drain outputs; the firmware reads them on two processor inputs, and the same outputs go to the gate of HW-010 (ADR-0016, Accepted). The IC's resistors are the only load on the CC lines, with an ESD and clamp part and a series resistor value to be chosen from its datasheet (RV-006 S8).
- **Rationale:** SYS-020 sets the supply and the current limit and (owner, 2026-11-04) allows a higher current if the source advertises it, which the firmware can only know if it can read the CC voltage. Without CC resistors some USB-C chargers deliver no power. Connector, track and fuse ratings must cover the highest allowed current.
- **Parent:** SYS-020
- **Acceptance criteria:** The schematic shows the 5.1 kohm Rd on CC1 and CC2 inside the CC detection IC and no discrete Rd in parallel, an ESD device on VBUS, D+ and D-, and the power budget in `hw/sim/` shows the worst-case input current at or below the limit. The schematic shows the CC detection IC, its outputs to the processor and to the gate of HW-010, and the CC protection. The connector, tracks and any protection device are rated for at least [1500] mA with a margin (calculation in `hw/sim/`). The PORT pin of the IC is tied to GND, and the IC ambient temperature on the prototype at full LED load is recorded against its 70 C limit. A prototype powers up from a USB-C to USB-A cable and from a USB-C charger, and the firmware reports the advertised current of three different sources (default, 1.5 A, 3 A) from the two IC outputs (OUT1 low for 1.5 A or 3 A, OUT2 low for 3 A). A PD-capable charger, an e-marked cable, a non-compliant cable (bad Rp) and band-edge Rp (0.61 V and 0.70 V) are also tested; the non-compliant cable is not protected by the gate (RV-008).
- **Verification method:** Test
- **Verified by:** TC-203
- **Category:** Safety
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved
- **Approval:** the owner (Ben Spoor), 2026-11-04, by instruction in the session; recorded by the assistant. The bracketed values stay open until set.
- **Proposed change (ADR-0024, owner decision 4 of 2026-11-22 "P3", for the owner to confirm):** each CC line has a bidirectional 5 V ESD diode (PESD5V0S1BA, the TVS1 part) at the connector pad and a 100 ohm series resistor to the CC IC (CC1_IC, CC2_IC). The source sees 4.70 to 5.70 kohm (TUSB321 RCC_D 4.6 to 5.6 kohm plus 100 ohm); the series resistor alone does not keep the pin under 6 V (`analysis-cc-pin-protection.md`). Acceptance criteria to add: the schematic shows the diode and the resistor on CC1 and CC2; an IEC 61000-4-2 test on CC1 and CC2 (test case to write); the band-edge Rp tests above are repeated with the resistors fitted. Not read: the USB Type-C limits for Rd.

### HW-004 Power budget and supply margin

- **Statement:** The 3.3 V supply shall provide at least [1.5] times the worst-case sum of the processor, radio and logic current, and the board shall not reset when the Wi-Fi transmit peak and the LED peak happen together.
- **Rationale:** RISK-004: brown-out when peaks coincide. The USB budget is shared (ADR-0004). The bulk capacitance of the +5V rail is set by HW-014.
- **Parent:** SYS-020, SYS-027
- **Acceptance criteria:** The power-budget script in `hw/sim/` uses datasheet values and shows the margin. A bench test with the LEDs at the limited maximum and a continuous Wi-Fi transmit shows no reset in [10] min and a 3.3 V minimum above the processor's minimum supply.
- **Verification method:** Analysis
- **Verified by:** TC-204
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Draft

### HW-005 Antenna keep-out

- **Statement:** The ESP32-C3 module shall sit at the board edge with its antenna end flush with the edge. The 4.6 mm antenna strip shall be free of copper, components and wire on every layer. The only parts inside the library courtyard of the module (which holds the vendor keep-out) are [4] ring LEDs, at least [2.4] mm from the strip (DEV-004).
- **Rationale:** ADR-0003: an antenna surrounded by LEDs and ground is the main range risk (RISK-011).
- **Parent:** SYS-038, SYS-022
- **Acceptance criteria:** The rule area over the strip shows no violation on every layer; the design rule check shows only the findings listed in DEV-004. The range test of SYS-038 passes with the finished housing.
- **Verification method:** Inspection
- **Verified by:** TC-205
- **Category:** Performance
- **Regulatory:** RED Art. 3(2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-11-29, in the working session, with the fold below; recorded by the assistant, `docs/journal/2026-11-29-owner-decisions-requirement-texts.md`; values in square brackets stay open until measured; the range test of SYS-038 is part of the acceptance criteria and has not run)
- **Amendment, folded into the text above (2026-11-28; ADR-0027, plan 08 revision 7, DEV-004; text approved by the owner 2026-11-29, see the status; the old statement was "The Wi-Fi module shall be placed according to its datasheet keep-out area, with no copper, LED, component or wire inside that area, and with the antenna at the board edge or in the ring centre only as ADR-0003 allows."):** the module sits at the board edge with the antenna end flush with the edge; the vendor keep-out lies off the board. The antenna strip of the module (4.6 mm) is free of copper, components and wire on every layer (rule area). The end ring LEDs are 2.40 mm (courtyard) to 2.95 mm (body) from the strip and are inside the vendor's 15 mm area, so the statement "no LED inside that area" is not met by them; the range test decides (RISK-011, TC-205).
- **Note (owner decisions of 2026-11-18, ADR-0023 update; for the 46 mm board, superseded by the amendment above):** for P1 the module moves 5 mm towards the antenna-side board edge and the full library courtyard of the module (antenna keep-out included) is kept free of movable parts; the LED ring parts D6 to D12 and their capacitors stay inside the vendor keep-out as before (DEV-004). Not measured: range (TC-205).

### HW-006 Test points and programming access

- **Statement:** The board shall provide test points for 5 V, 3.3 V, ground, the LED data line, and the reset and boot signals, and shall allow programming and the production self-test through the USB-C connector alone.
- **Rationale:** SYS-023: low-cost production testing. Test points make faults findable (design for test). UART transmit and receive test points were removed in the prototype (owner choice 2026-11-04, session): the two processor pins are used for the gate-enable readbacks of HW-010, and programming and self-test use the USB-C connector alone.
- **Parent:** SYS-023
- **Acceptance criteria:** Each test point is on the layout with a label and at least [1.0] mm pad. A new board is programmed and self-tested using only the USB-C cable.
- **Verification method:** Demonstration
- **Verified by:** TC-206
- **Category:** Testability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Draft
- **Proposed change (ADR-0024, for the owner to confirm):** add a test point for FAULT_N (TP7, bottom side; ADR-0018 condition 1), so that TC-210 can tell a limiter fault from the hold-off on the bench.

### HW-007 Button input

- **Statement:** The button shall connect to a processor input with a pull resistor, an ESD-safe path and no effect on the boot mode pins at power-up.
- **Rationale:** SYS-017: one button. A button on a boot-mode pin can stop the unit from starting or open download mode.
- **Parent:** SYS-017, SYS-043
- **Acceptance criteria:** The schematic and the processor datasheet table of boot pins show that the button pin is not a boot-mode pin, or that the button state at power-up cannot select an unsafe mode. A prototype starts normally with the button held at power-up.
- **Verification method:** Analysis
- **Verified by:** TC-207
- **Category:** Safety
- **Regulatory:** none
- **Priority:** Must
- **Status:** Draft
- **Proposed change (ADR-0023, 2026-11-18, for the owner to confirm):** no external pull-up on the button input; the firmware enables the GPIO5 internal pull-up at start-up (R13 removed for one-sided placement). GPIO5 is not a strapping pin, so the floating input before that is harmless.

### HW-008 Shop manufacturability

- **Statement:** All surface-mount parts shall be on one side of the board, all assembled parts shall be available in the chosen shop's parts list, and the board outline, drill and trace rules shall meet the shop's published limits. Through-hole parts (the USB-C receptacle J1) are allowed and are soldered by hand after the shop assembly. The Wi-Fi module shall be a chip revision of at least v0.3, so that secure boot v2 is supported.
- **Rationale:** SYS-022: no hand soldering. SYS-021: the extended-part fees depend on the choice.
- **Parent:** SYS-022, SYS-021
- **Acceptance criteria:** The shop's design check accepts the files; every BOM line shows stock and price (spike 7.4); the number of extended parts is stated in the BOM; the BOM or the module datasheet names a chip revision of at least v0.3.
- **Verification method:** Inspection
- **Verified by:** TC-208
- **Category:** Manufacturability
- **Regulatory:** RoHS Art. 4 *(supplier declarations)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-11-17, in the working session, with the amendment on through-hole parts; recorded by the assistant, `docs/journal/2026-11-17-p1-order-owner-decisions.md`). Shop: JLCPCB Economic PCBA (owner answer); its rules are not read yet. Open: the amendment conflicts with the rationale SYS-022 (no hand soldering, Draft) for a product.

### HW-009 Design checks

- **Statement:** The released board design shall pass the KiCad electrical rule check and design rule check without unexplained violations, and the results shall be stored with the design revision.
- **Rationale:** Verification strategy: hardware is verified by simulation and analysis wherever feasible.
- **Parent:** SYS-022, SYS-020
- **Acceptance criteria:** Both reports show zero errors; each warning has a written reason; reports are in `hw/sim/` or `docs/verification/reports/`.
- **Verification method:** Inspection
- **Verified by:** TC-209
- **Category:** Auditability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Draft

### HW-010 Hardware current limit on the USB input

- **Statement:** The board shall limit the current taken from the USB-C connector in hardware, with a current-limited load switch in the VBUS path whose limit is [500] mA at power-up and can be raised by the firmware, in steps, up to the allowed maximum of SYS-020 only after the advertised current has been read, and only while an output of the CC detection IC, independent of the firmware, reports at least 1.5 A and a start-up hold-off has expired (ADR-0016, Accepted).
- **Rationale:** Owner decision of 2026-11-04. A firmware-only limiter (ADR-0004) cannot protect a source that advertises little if the firmware fails or misreads the CC lines (RISK-003, RISK-025). The hardware limit is the backstop that does not depend on the firmware at start-up.
- **Parent:** SYS-020
- **Acceptance criteria:** With the firmware stopped (held in reset), the input current cannot exceed 623 mA (500 mA plus the tolerance of the limit part with a 1 % set resistor, ADR-0010 open point 1), also with a short circuit on the LED supply. With a source that advertises the default current and each firmware select output forced high in turn (every step above the first), the limit stays at or below 623 mA. Start-up hold-off: after the IC supply becomes valid, every enable output of the gate stays low for at least [200] ms and at most [600] ms (the upper value keeps the limit change inside the [1] s of SYS-020) (longer than the 133 ms CC debounce of the TUSB321 type, `docs/verification/reports/cc-ic-datasheet-evidence.md`), also when the IC output is forced low during that time, and the hold-off restarts after every loss of the IC supply. Fault injection: CC detection IC unpowered, IC output shorted high and low, gate input open, select MOSFET shorted, GPIO stuck high; every open or short on the gate path resolves to the lowest step except the shorted select MOSFET and a stuck-high AND output, which are recorded as not covered (RISK-029). After the firmware has read an advertisement of 1.5 A it can raise the limit, and the input current can then reach the advertised value minus the margin. At the top step the limit is at least 1366 mA and at most 1577 mA (ADR-0010 open point 2); the firmware value is 1350 mA. The limit part has an over-temperature and short-circuit behaviour that is stated in its datasheet (kept in `hw/datasheets/`). The added voltage drop and cost are within the budget of SYS-021 (cost of the part is stated in the BOM).
- **Verification method:** Test
- **Verified by:** TC-210
- **Category:** Safety
- **Regulatory:** EN 62368-1 *(verify)*
- **Priority:** Must
- **Status:** Approved
- **Approval:** the owner (Ben Spoor), 2026-11-04, by instruction in the session; recorded by the assistant. Not covered and still open: a fault of the detection IC itself (RISK-042), a stuck gate output or shorted select MOSFET (RISK-029), a non-compliant cable, hung firmware (ADR-0010 open point 4). Bracketed values stay open.
- **Approved revision (consolidated 2026-11-06; approved by the owner, Ben Spoor, 2026-11-07, in the session; recorded by the assistant). Where this block and the text above differ, this block applies.** The debounce margin (the [20] ms criterion below), the M4 sag band (criterion 5) and the unchosen parts (TVS1, 3V3 regulator) stay open and the bracketed values stay open until measured. This block replaces the three earlier Proposed paragraphs of 2026-11-04 and 2026-11-05 (superseded; their facts are kept below, their E192 resistor values and 220+220+150+33 nF and 220+220+100+68 nF capacitor sets are not). It follows the goldfish review RV-010 (finding numbers in brackets). Evidence level: desk analysis only. No bench, no SPICE, no firmware run.
  - **Statement addition:** "The board shall give the processor a readback input for the hold-off state and one for the gate enable of each gated step, at levels that the processor input accepts (3.3 V logic, no more than the processor rating at any power order), so that the firmware can reduce its load when the gate closes (SW-009)."
  - **Current values (one table):**

    | Item | Value | Source and status |
    |---|---|---|
    | ILIM select switches Q2, Q3 | analog switch TMUX1101DCKR (C2673506, SC70-5, off leakage 0.2 nA maximum to 85 degC), supply (VDD) from VBUS_IC with a 100 nF capacitor (owner decision 2026-11-07, removes the abs-max exceedance of DEV-001, `analysis-tmux1101-supply-from-vbus.md`), active-high control from the 3V3 gates. Fallback TS5A3166DBVR (C353035); the fallback needs its own check and its stock is not checked | owner decision 2026-11-06; `analysis-ilim-switch-replacement.md`; DEV-001, RISK-045 |
    | R_ILIM1 (step 1) | 47.0 kohm 0.1 % 0603, Yageo RT0603BRD0747KL (C326725, 17,621 in stock) | owner choice 2026-11-06, live stock, Extended |
    | R_ILIM2 (step 2) | 56.2 kohm 0.1 % 0603, Yageo RT0603BRD0756K2L (C705784, 7,107) | same |
    | R_ILIM3 (step 3) | 27.4 kohm 0.1 % 0603, Yageo RT0603BRD0727K4L (C861274, 14,937) plus 301 ohm 0.1 % 0603, Panasonic ERA-3AEB3010V (C2074494, 5,222) in series | same; without the 301 ohm the step 3 maximum is 1576.8 mA, margin 0.2 mA |
    | Hold-off capacitor C1 | six 100 nF C0G 5 % 50 V 1206 in parallel, Murata GRM31C5C1H104JA01L (C97946, 96,458), 600 nF in total | owner choice 2026-11-06 |
    | Step 1 window | 504.2 to 616.6 mA (maximum 623 mA, margin 6.4 mA) | calculated, `hw/sim/scripts/amendment2_numbers.py` |
    | Step 2 window | 934.9 to 1091.7 mA, inside the proposed 850 to 1150 mA (margins 84.9 and 58.3 mA). Step 2 is a thermal cap (SYS-020 Proposed text, owner decision 2026-11-07); it is built now and may be dropped after TC-213 (RV-010 9) | calculated; owner decision 2026-11-07 |
    | Step 3 window | 1381.2 to 1566.6 mA, inside 1366 to 1577 mA (margins 15.2 and 10.4 mA) | calculated |
    | Q2 and Q3 both on | 1817 to 2020 mA, prevented by the exclusive gate (see below) | calculated |
    | Hold-off window | 203.2 to 553.2 ms (202.5 to 554.8 ms with the 0.6 % allowance); inside [200] to [600] ms; margin to the lower edge 3.2 ms (2.5 ms) | calculated; ageing, DC bias and C0G leakage taken as 0 and not checked |
    | Supervisor | TPS3840DL40, release 4.115 to 4.285 V | owner decision 2026-11-05, kept (M4) |

    Assumptions of these numbers: 1.0 V on the ILIM pin (the TPS2553 datasheet text read states no value), Rds(on) of the switch 0 to 9.5 ohm, leakage 0.2 nA. Temperature coefficient (25 ppm/degC) and ageing of the resistors are not modelled yet (RV-010 13).
  - **Gate behaviour to state in the requirement (RV-010 5, 20):** The steps are exclusive. The step 3 enable forces step 2 off (a NOR in the spike), so Q2 and Q3 are not on together in steady state; at the change from step 2 to step 3 a few gate delays of overlap are possible and are checked with a scope. One pull-down network is stated. Each gate enable net is also the control (SEL) pin of its ILIM switch. It has a 10 kohm pull-down at the gate output (R2, R3) in parallel with a 100 kohm pull-down at the switch pin (R18, R19), 9.1 kohm in total (owner decision 2026-11-05 (a) for the 100 kohm). With one of the two open, only the other remains; with the 100 kohm alone an open gate output with the internal pull-up of GPIO20 or GPIO21 on can exceed the switch VIL, so the firmware keeps those pull-ups off (SW-009). The firmware select lines have 100 kohm pull-downs (R4, R5) and the readbacks have 100 kohm series resistors (R14, R15). The spike schematic matches this network (clarified 2026-11-07 at the owner's request to follow the recommendation; the earlier wording read as if the 100 kohm parts were extra).
  - **Hold-off measurement (RV-010 3, 25):** the hold-off is the time from VBUS_IC passing [4.3] V to the rise of each enable output through [1.65] V, with a VBUS ramp of at most [10] ms. The parenthesis "(the upper value keeps the limit change inside the [1] s of SYS-020)" is replaced by "(the upper value, with the stable reading time of SW-005, is within the time that SYS-020 gives for the raise of the limit)". The minimum measured hold-off shall exceed the maximum CC debounce of the CC IC by at least [20] ms. The maximum debounce is not found in the datasheet read (the evidence report lists 133 ms and 120 ms typical, which also disagree). If it is 200 ms or more, the hold-off minimum needs a new decision. The pass limit includes the measurement uncertainty.
  - **Acceptance criteria to add (bench, TC-210):**
    1. The measured hold-off against the window above.
    2. Each limit step measured with a load against the step windows, also at 70 degC (mandatory, RV-010 13).
    3. The top step limit of 1577 mA is not overload protection for a 1.5 A source. It protects against an advertisement of 500 mA only (RV-010 24).
    4. With a scope: VBUS_IC, +5V, 3V3 and the ILIM node at plug-in and at VBUS dropout. With the switch supply on VBUS_IC (owner decision 2026-11-07), the ILIM node shall stay at or below VBUS_IC + 0.5 V at all times, also during the dropout fall, and the limit error in the window shall be recorded. This closes DEV-001 (its exceedance is removed by design). The VBUS_IC TVS clamp voltage shall be below the 6 V absolute maximum of the switch supply (part to check).
    5. VBUS_IC ramped slowly from 3.5 V to 5 V with a default-current source, and a loaded source that sags to 4.2 V and to 4.4 V: no enable output rises (M4; the hold-off timer starts at 4.115 to 4.285 V but the CC IC is specified from 4.5 V; a 4.4 V supervisor releases at up to 4.691 V, above the 4.5 V assumed VBUS minimum, so it does not fix this) (RV-010 2).
    6. A change of the advertisement (Rp default to 1.5 A) and a cable wobble that leaves VBUS up: the gate must not give a raised step before the CC IC has settled (RV-010 12).
    7. Fault injection table, each row with the expected state: CC IC unpowered; IC output shorted high and low; gate input open; GPIO stuck high; GPIO2 and GPIO3 both high; supervisor output stuck high and low; delay capacitor open and short; IC supply between 4.0 and 4.5 V; 3V3 absent with VBUS present; shorted select switch and stuck-high AND output (not covered, RISK-029) (RV-010 27).
    8. VBUS_IC, +5V, 3V3 and FAULT_N with the cable unplugged (decay after unplug, and 5 V on the +5V test point only) (M1, RV-010 16). The ESP32-C3 D+ pull-up is enabled after reset (TRM v1.4, 1.1 or 2.2 kohm) and the ESD part (USBLC6-2) has steering diodes to VBUS_IC; with VBUS gone and 3V3 up VBUS_IC would sit near 2.7 V (estimate, 1.2 to 2.5 mA), loaded about 2.0 to 2.6 V, below the CC IC and supervisor thresholds, so the gate stays closed; the TPS2553 UVLO (2.35 to 2.45 V) may be crossed but its reverse-voltage protection keeps the switch off while +5V is above VBUS_IC. Accepted for the prototype. The firmware ignores FAULT_N while HOLD_OK_RB is low (SW-009).
    9. First boot, with a scope on GPIO21 during the ROM print: the gate enable readback never shows a valid high (RV-010 18).
  - **Readbacks and pins (spike, not a decision):** HOLD_OK_RB on GPIO6 through a 74LVC1G125 buffer on 3V3 as level step (its 5 V input tolerance is not read from a datasheet). The gate enable readbacks EN2 and EN3 take GPIO20 and GPIO21, which drops the UART test points (HW-006, owner choice 2026-11-04). The module datasheet (ESP32-C3-MINI-1) gives pin 30 as GPIO20 (U0RXD) and pin 31 as GPIO21 (U0TXD), neither a strapping pin (those are GPIO2, 8, 9); it gives only VDD33 as absolute maximum, and VIH is 0.75 x VDD. The ROM boot messages go to UART0 by default, so GPIO21 is an output at start-up; the 100 kohm readback resistor tolerates the print and the eFuse is not burnt for the prototype (owner decision 2026-11-05). The Zephyr UART console is disabled and USB-Serial-JTAG carries console and logs; the Kconfig symbols are not verified by a build. The eight usable GPIOs are all used, so the pin map is to be recorded (RV-010 21). CC_OK_1A5 reads high when VBUS is gone and 3V3 is up (the open-drain IC outputs are low without VBUS and the 3V3 inverters invert them), so the firmware treats the CC_OK inputs as valid only while HOLD_OK_RB is high (SW-009 proposal). The ADR-0016 truth table is to be rewritten for this (RV-010 1).
  - **Open for the owner (RV-010):** Decided by the owner on 2026-11-07 (`docs/journal/2026-11-07-rv010-owner-decisions.md`): (1) the CC_OK_3A readback of the TUSB321 OUT2 (U12, R7, GPIO1) is deleted, so the gate and the firmware use OUT1 only (OUT2 is not a clean 3 A signal, `cc-ic-datasheet-evidence.md` item 5); the spike still draws it until HW-010 is Approved; (2) the middle step stays and SYS-020 defines it (to draft); (3) the TMUX1101 over-voltage window is removed by design: the switch supply comes from VBUS_IC (analysis in `analysis-tmux1101-supply-from-vbus.md`; ADR-0016 amendment text added; DEV-001 stays until the owner approves the change and TC-210 (d) is recorded); (4) the maximum CC debounce was looked up on 2026-11-07: the TUSB321 datasheet SLLSEO6C gives 133 ms typical and no maximum, so the [20] ms margin criterion cannot be shown from the datasheet; the set stays for now, and the window arithmetic is in the journal entry of 2026-11-07 (a robust [20] ms margin over a 200 ms debounce does not fit inside [200] to [600] ms with 5 % capacitors); (5) a DEV entry for the acceptance of ADR-0016 before its review (to draft); (6) the thermal and watchdog requirements for the hung-firmware case are drafted (ADR-0010 open point 4).
  - **Approved amendment (owner decisions of 2026-11-07, drafted by the assistant; text approved by the owner 2026-11-07, gate part, zener part and TVS1 still to be chosen and read; `docs/journal/2026-11-07-surge-regulator-pins-steps.md`):** (1) Criterion 4 last sentence is replaced by: "The supply pins of the TMUX1101 and the TUSB321 (6 V absolute maximum each, datasheets read) are protected by a series resistor and a 5.1 V zener so that the voltage at each pin stays below 6 V during the hot-plug surge at the clamp of TVS1; values from `analysis-supply-pin-surge.md` (ngspice; zener datasheet not read): 1 kohm for the TMUX1101, 470 ohm for the TUSB321, each with its 100 nF at the pin and a 5.1 V zener; the TUSB321 pin sits up to 47 mV below VBUS_IC, which adds to the M4 question." TVS1 stays a standard 5 V part; a TVS alone clamps at 8 to 15 V (`shortlist-tvs1-3v3-regulator.md`). (2) 3V3 regulator: TLV75733P is the candidate; the Wi-Fi duty-cycle heat estimate is added to HW-013 before it is chosen. (3) GPIO1 and GPIO4 are reserved for the orientation sensor (HW-011); FAULT_N is combined with the hold-off readback by a 2-input AND gate that replaces the 74LVC1G125 buffer, output to GPIO6 (ADR-0018 option E, Accepted 2026-11-07), with a pull-up on the open-drain FAULT_N (value to choose); the gate part and its 5 V input tolerance are to be read (HW-012); criterion 8 and the fault-injection table get a row for FAULT_N forced low with the gate open. Not run: no values derived, no bench. **Owner approved the surge values (1 kohm and 470 ohm, each with 100 nF and a 5.1 V zener) on 2026-11-07; the zener datasheet is still to be read and the check rerun before the schematic changes.** The regulator candidate is the TLV75733P in the standard DBV package with a firmware limit on the average 3V3 current (owner choice 2026-11-07, `analysis-regulator-heat.md`; the limit is about [70] mA on the worst board and is not yet a requirement); the parts named in this amendment are chosen and recorded with datasheet evidence (HW-012) before the schematic changes.
  - **Owner rule for part trims (2026-11-17, owner, Ben Spoor, in the working session; recorded by the assistant, `docs/journal/2026-11-17-p1-order-owner-decisions.md`):** the three steps and the hardware gate stay. The part count may be reduced (for example one ILIM resistor per step, fewer hold-off capacitors) only if a recalculation with a script and a test keeps every step window and the hold-off window inside the limits of this requirement, preferring JLCPCB basic parts. Each such trim is added below as an amendment marked "owner pre-approved by rule, 2026-11-17" and is confirmed or reverted by the owner. The rule does not change any limit of this requirement.
  - **Amendment T1 (owner pre-approved by rule, 2026-11-17; plan 08; superseded by the ADR-0023 amendment below, kept as the record):** R_ILIM3 27.4 kohm + R20 301 ohm in series is replaced by one 27.7 kohm 0.1 % 0805 resistor (Yageo RT0805BRD0727K7L, LCSC C865349, from the JLCPCB library mirror query in `stock-check-ilim-holdoff.md`; stock not confirmed; 0.1 % 27.7 k is not listed in 0603). Recalculation (`hw/kicad/spike-gate/sim/ilim_steps.py`, test `TrimT1`): step 1 504.2 to 616.6 mA, step 2 934.9 to 1091.7 mA, step 3 1381.2 to 1566.7 mA; margins s1_min 4.23, s1_max 6.41, s3_min 15.22, s3_max 10.33 mA (series pair: 15.19 and 10.36 mA). The hold-off set is unchanged. Not applied: option T2 (one zener and resistor for both TMUX1101 supply pins): it changes the text above and RV-014 showed that one fault would then unpower both switches.
  - **Amendment ADR-0023 (owner decisions 1 and 2 of 2026-11-18 in the working session, `docs/journal/2026-11-18-simplification-owner-decisions.md`; text written by the assistant, confirmed by the owner 2026-11-29; its item (2) is withdrawn by the ADR-0024 amendment; replaces amendment T1):** (1) The steps are no longer exclusive: step 2 = the step-2 switch on, step 3 = both switches on, R_ILIM3 = 56.2 kohm 0.1 % (the same part as R_ILIM2, FH TD03G5622BT, LCSC C667119); the NOR gate U13 is removed. Windows (`sim/ilim_steps.py::both_on_windows`, test `BothOnStep3`): step 1 504.2 to 616.6 mA, step 2 934.9 to 1091.7 mA, step-3 switch alone 934.9 to 1091.7 mA, step 3 1368.8 to 1553.5 mA (margins 2.8 and 23.5 mA); no switch state exceeds 1577 mA, so the "Q2 and Q3 both on" row (1817 to 2020 mA) and the text "The steps are exclusive. The step 3 enable forces step 2 off" no longer apply. (2) The TPS3840 RESET and the TPS2553 FAULT (both open drain) are wired on one node GATE_OK_RB with one 10 kohm pull-up to 3V3 (R8); the node feeds the third input of both 3-input ANDs and GPIO6; U10 and the HOLD_OK pull-up R6 (150 kohm to VBUS_IC) are removed; a limiter fault now closes the hardware gate (lowest step). Fault-injection table rows to add for TC-210: R8 open (node floats); one switch open (step 3 falls to the lower state); FAULT forced low with the gate open (lowest step). Not read: the TPS3840 output with VDD absent and the node pulled to 3V3.
  - **Amendment ADR-0024 (owner decisions 1, 2 and 4 of 2026-11-22 in the working session; text written by the assistant, confirmed by the owner 2026-11-29; `docs/decisions/ADR-0024-gate-rework-after-rv017.md`):** (1) Item (2) of the amendment ADR-0023 above is withdrawn (U5 RESET and U7 FAULT on one node GATE_OK_RB, pulled up to 3V3). The approved amendment of 2026-11-07, item 3, applies again: HOLD_OK is the open-drain RESET of U5 with R6, 150 kohm 0402, to VBUS_IC (at least 134 kohm for a valid low near the supervisor VPOR) and is the third input of both 3-input ANDs; FAULT_N is the open-drain FAULT of U7 with R8, 100 kohm, to 3V3; U10 (SN74LVC1G08, SC-70) makes GATE_OK_RB = HOLD_OK AND FAULT_N, which goes only to GPIO6. A limiter fault does not close the gate; the firmware sheds (SW-009). Both U5 and U7 shall have open-drain outputs (RV-017 row 15). (2) GPIO0 reads CC_OK_1A5 through R23, 10 kohm, so that a GPIO0 output cannot hold the gate open; the GPIO0 internal pull-up stays off (at the 30 kohm corner the low level is 0.75 V, equal to VIL). (3) FAULT_N has a test pad TP7 (ADR-0018 condition 1; HW-006). (4) Fault-injection rows to add for TC-210: FAULT_N forced low with the gate open (GATE_OK_RB falls, the step does not); GPIO6 driven high during the hold-off (the step stays low); GPIO0 driven high with a default-current source (the step stays low); VBUS_IC below 1 V with 3V3 up (HOLD_OK low, the step low); R6 open (HOLD_OK floats after the release; not covered); R8 open (FAULT_N floats; GATE_OK_RB undefined); U5 missing (the gate opens without a hold-off; not covered, RISK-047). Checked by `tests/test_gate_logic_full.py` on the generated netlist and by `sim/gate_rework_levels.py` (HOLD_OK high level 2.04 V at VBUS_IC 4.3 V against VIH 2.0 V, worst-case leakage). Not run: no bench.
  - **Drift analysis (owner decision 3 of 2026-11-22; assistant; proposal, the owner decides):** `docs/verification/reports/analysis-ilim-drift.md` adds the SLVS841G table anchor and the resistor TCR, soldering and 1000 h life drift to `sim/ilim_steps.py`. With step 3 = both switches, R_ILIM3 = 56.2 kohm has a drift budget of 0.17 %, below tolerance + TCR (0.25 %), and an anchored step 3 lower margin of 1.0 mA; 54.9 kohm (the E192 optimum) has 0.91 % and 11.3 / 12.7 mA. The guaranteed drift of the in-stock Yageo RT parts (1.25 %) exceeds every budget, step 1 included; the Yageo AT class (0.40 %) fits with 54.9 kohm. Proposed analysis criterion in place of the ADR-0023 revisit trigger: the drift budget of the chosen values is at least the worst-case stack of the chosen parts (`drift_budget` >= `tol_eff`). The BOM names the HW-010 table parts again (Yageo RT0603BRD0747KL C326725, RT0603BRD0756K2L C705784): the FH TD03G parts showed 0 stock at LCSC and JLCPCB.
  - **Amendment ADR-0025 and R_ILIM3 option A (owner decisions of 2026-11-24 in the working session; text written by the assistant, confirmed by the owner 2026-11-29; `docs/decisions/ADR-0025-u5-supervisor-replacement.md`, `docs/verification/reports/analysis-ilim-drift.md`):** (1) Supervisor row: TPS3808G01DBVR (C19653), open drain, threshold set by a SENSE divider from VBUS_IC of 910 k (Panasonic ERJ2RKF9103X, C409936) over 100 k, both 1 % (owner confirmed 2026-11-24): falling 3.915 to 4.271 V, release up to 4.399 V (931 k was planned and is not stocked); VDD and the HOLD_OK pull-up R6 (150 k becomes 100 k, the high level at the release maximum is then 2.77 V with worst-case leakage) are on VDD_U1; a 100 nF capacitor (C33) sits at VDD and a 1 nF capacitor (C34) on SENSE (SBVS050N). (2) Hold-off capacitor row: one 68 nF C0G 5 % 50 V 1206 (Murata GRM3195C1H683JA05D, C3847777) replaces the six 100 nF; hold-off window 221.8 to 572.7 ms inside [200] to [600] ms (the delay spread at 68 nF is extrapolated from the 180 nF row of SBVS050N; TC-210 measures it). (3) R_ILIM3 row: 54.9 kohm 0.1 % 0603 Yageo AT0603BRD0754K9L (C855900) replaces 56.2 kohm; step 3 window 1379.1 to 1564.3 mA (equation limits), anchored margins 11.3 mA low and 12.7 mA high; R_ILIM1 and R_ILIM2 stay Yageo RT, whose guaranteed drift is not proven by the datasheet (deviation record to be written by the owner's decision) and the three ILIM resistances are measured after reflow on every P1 board (TC-210). (4) Criterion 7 fault table adds: SENSE divider R26 open (the threshold rises: the hold-off ends early or the gate never opens) and R27 open (SENSE high: the gate opens early); CT capacitor open or short as before. (5) HW-003 note: VDD_U1 also supplies U5.
  - **Not run:** no bench, no SPICE, no firmware. The 1 V ILIM voltage is an assumption. The live stock of the TMUX1101 (2,258 on 2026-11-06), the three resistor types, the 301 ohm part and the 100 nF part was read. The stock of TS5A3166DBVR and TUSB321 is not checked. A part change on a safety-relevant limit needs an ADR-0016 or ADR-0010 amendment; ADR-0016 Amendment 2 (Proposed) covers the current choice.
  - **Confirmation of the amendments (owner, Ben Spoor, 2026-11-29, in the working session, answer "Confirm; independent gate review stays an order condition"; recorded by the assistant, `docs/journal/2026-11-29-owner-decisions-requirement-texts.md`):** the ADR-0023, ADR-0024 and ADR-0025 amendments above are the current text of this requirement. Conditions that stay open before any order: a goldfish review of the final gate (this requirement with ADR-0024 and ADR-0025; none has looked at it since RV-017), TC-210 on a bench, the deviation record for the Yageo RT drift of R_ILIM1 and R_ILIM2 (ADR-0025 item 3, the owner decides), and DEV-008. Checks that exist: step windows and gate logic as tests on the netlist, desk calculations; not run: any bench measurement.

### HW-011 Orientation sensor

- **Statement:** The board shall carry a 3-axis accelerometer that the processor reads, with a range of at least plus or minus [2] g and an angle error of at most [5] degrees in the static case, with its axes fixed relative to the ring, drawing at most [0.2] mA on average, and with a part cost of at most EUR [0.5] at 10 units.
- **Rationale:** SYS-047 needs the direction of gravity. The values are working figures; no part is chosen, and no datasheet was read for this draft. The part cost and current come from the budget in SYS-020 and SYS-021, not from a part.
- **Parent:** SYS-047
- **Acceptance criteria:** On a prototype board in a test jig, the measured angle in 12 positions differs from the jig angle by at most [5] degrees; the added average current is at most [0.2] mA; the part is on the shop's parts list (HW-008) and the second source with the same footprint is named in the BOM. The sensor does not conflict with the antenna keep-out of HW-005.
- **Verification method:** Test
- **Verified by:** TC-211
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft

### HW-012 Datasheet evidence for analysed part values

- **Statement:** Every value that a hardware analysis in `hw/sim/` or a schematic or PCB check takes from a vendor document shall be recorded as a claim in `hw/evidence/parts/`, with the document hash, page, and a quote of at most one sentence or one table row, and shall have status `verified` (checked by a human or by an agent other than the extractor) before the analysis result supports a released design.
- **Rationale:** Analyses of the USB current-limit chain (HW-010) and the hold-off gate depend on datasheet numbers, and earlier reports copied them by hand and could not show where each came from. A checked record per value makes the source auditable (process rule 11) and keeps vendor documents out of the public repository (ADR-0015 item 8). Proposed by the assistant, not Approved.
- **Parent:** SYS-020, SYS-022
- **Acceptance criteria:** `python3 -I scripts/check_part_evidence.py --netlist <board netlist>` exits 0 with the datasheets folder present; every reference designator of the netlist has an evidence file; no analysis script reads a claim with status other than `verified` unless it prints that it did so; claims without a document have status `source-missing` and no number.
- **Verification method:** Inspection
- **Verified by:** TC-212
- **Category:** Auditability
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft

### HW-013 Thermal limit in the closed housing at the top current step

- **Statement:** With the LEDs at the load that draws the top current step (the advertised value minus the margin of SYS-020, at most [1350] mA at the USB-C connector) for [60] min in the closed housing at an ambient temperature of [35] degC, the temperature of every part of the board shall stay at or below its rated limit, the ambient temperature at the CC detection IC shall stay at or below [70] degC, and the housing surface near the LEDs and the module shall stay below the softening limit of its material (RISK-005).
- **Rationale:** Owner decision of 2026-11-07 (RV-010 finding 14): the hung-firmware case at the top step (ADR-0016 item 5, ADR-0010 open point 4) was deferred to a thermal requirement that did not exist. The CC detection IC is listed for 0 to 70 degC (`cc-ic-datasheet-evidence.md`), and the hardware limit at the top step can reach 1577 mA. Without this requirement neither the top step nor a hung firmware at that step has evidence. The values in brackets are working figures, not derived.
- **Parent:** SYS-020
- **Acceptance criteria:** In a test build and the closed housing, the device runs at the top step with a constant white load for [60] min after thermal equilibrium. Thermocouples or a thermal camera show the temperature of the CC detection IC, the TPS2553, the regulator, the LED driver parts and the housing near the LEDs. No part exceeds its rating, the CC IC ambient is at most [70] degC, and the housing stays below the softening limit named in RISK-005. The same test at the maximum hardware limit (hung firmware, select output high, 1577 mA) is run for [10] min and the result is recorded, not required to pass (it states the hung-firmware margin).
- **Verification method:** Test
- **Verified by:** TC-213
- **Category:** Safety
- **Regulatory:** EN 62368-1 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, 2026-11-07; the bracketed figures stay open; the TC-213 procedure is to be written; the hung-firmware run is recorded, not required to pass)

### HW-014 Capacitance of the +5V rail

- **Statement:** The +5V rail (TPS2553 output) shall have at least the capacitance that the part makers require at its loads (today: 1 uF nominal and more than 0.47 uF effective at the TLV757P input, C5) and at most [100] uF effective at 0 V bias, counting every capacitor on +5V including unpopulated spare footprints if fitted, with the capacitor tolerance applied.
- **Rationale:** HW-004 asks that the board does not reset when peaks coincide, but no requirement gave the +5V capacitance, and C3 and C4 have no value ("tbd"; `analysis-sw005-holdoff-timing.md` G10; ADR-0010 assumed 100 uF). Owner decision 2026-11-08 after RV-013: the lower bound is the part makers' minimum, not a derived value, because a derived value rested on assumptions that RV-013 found unsound (cable resistance, LED PWM edges, CC IC minimum 4.5 V); the prototype measurement decides whether more capacitance is fitted on the spare footprints of HW-016. The upper bound keeps the charge at plug-in, at the lowest step 1 limit (504 mA), inside half of the shortest TPS2553 FAULT deglitch (3 ms), so FAULT_N does not report a fault at every plug-in. Derivation and assumptions: `docs/verification/reports/analysis-5v-bulk-capacitance.md`. The upper bound waits for the USB-IF inrush test text and the surge decision S1/S2/S3 (RV-013 findings 5 and 9).
- **Parent:** SYS-020 (derived with HW-004 and HW-010)
- **Review:** RV-013 (2026-11-08) rejected the first draft; this is the redraft after the owner decision of the same day; not yet reviewed again.
- **Acceptance criteria:** (1) Analysis: a table lists every capacitor on +5V with its part number and its effective capacitance at 0 V and at [5.5] V from the manufacturer DC-bias curve, with tolerance; the loads' minimums are met and the sum at 0 V is at most [100] uF; `hw/sim/scripts/bulk_cap_bounds.py` gives the upper bound for the chosen +3V3 capacitance and start load. (2) Bench, on a test build with the spare footprints populated to the upper bound: at the step 1 limit and a source at 4.75 V, 5.25 V and [5.5] V, [20] plug-ins each show FAULT_N (measured at U7) high from the time its pull-up rail is valid; the time in current limit is at most [1.5] ms. (3) Bench, characterisation (recorded, not pass or fail): VBUS_IC and +5V during LED full white and Wi-Fi transmit at step 3, with [3] sources and a [1] m and a [2] m cable, with and without the spare footprints populated; the owner decides the fit of the spare footprints from this record. (4) The inrush charge at plug-in is measured and compared with the USB-IF inrush test limit, which must be read before this requirement goes In Review.
- **Verification method:** Analysis
- **Verified by:** TC-214 (the bench parts (2) to (4) are tests inside TC-214)
- **Category:** Reliability
- **Regulatory:** none (the USB-IF inrush test is a USB conformance item, not an EU legal requirement)
- **Priority:** Must
- **Status:** Draft

### HW-015 Capacitance on VBUS before the current-limit switch

- **Statement:** The capacitance on VBUS_IC (between the USB-C VBUS pins and the TPS2553 input), shall be at least 1.0 uF at every VBUS voltage from 0 to 5.25 V counting only the capacitors on the net itself, and at most 10.0 uF at 0 V bias counting also those connected through a series resistor and the capacitance of the protection parts from their datasheets, with the capacitor tolerance and the operating temperature range applied.
- **Rationale:** USB 2.0 section 7.2.4.1 and the Device Capacitance ECN (USB-IF package of 2024-06-04, table 7-7 entry CRPB) require 1.0 to 10.0 uF on the VBUS pin over 0 to 5.25 V, powered or unpowered: the upper value limits the inrush at attach (7.2.4.1); the lower value lets OTG devices and embedded hosts detect the attach (ECN summary). C2 is "1u tbd" in 0603; a nominal 1 uF ceramic is below 1.0 uF at 5 V bias, so the design probably fails the lower value today (`docs/verification/reports/analysis-5v-bulk-capacitance.md`, finding on C2). The capacitance behind the TPS2553 is not counted here. This is an open assumption (RV-013): USB 2.0 counts "capacitive effects visible through the regulator", and with the switch on the +5V capacitance is visible at the pin; the USB-IF inrush test procedure decides it and has not been read.
- **Parent:** SYS-020
- **Acceptance criteria:** (1) Analysis: a table lists every capacitor on VBUS_IC and on VDD_U1, VDD_U14 and VDD_U15 (C2, C24, C25, C26 today) with its part number and the effective capacitance read from the manufacturer DC-bias curve at 5.25 V and at 0 V, with tolerance and temperature; the sum at 5.25 V is at least 1.0 uF and the sum at 0 V is at most 10.0 uF. (2) Bench: on a build with U7 not fitted (so the switch cannot turn on), the capacitance at the VBUS pin, measured with an LCR meter at [120] Hz and at [0.5] V and 5.25 V DC bias, is between 1.0 and 10.0 uF; the zener current at 5.25 V is recorded because it loads the meter.
- **Review:** RV-013 (2026-11-08): open points 9 to 12.
- **Verification method:** Analysis
- **Verified by:** TC-215
- **Category:** Performance
- **Regulatory:** none (USB 2.0 conformance, not an EU legal requirement)
- **Priority:** Must
- **Status:** Draft

### HW-016 Spare capacitor footprints on the +5V rail of the prototype

- **Statement:** The prototype board shall have [2] unpopulated capacitor footprints of [1206] size between +5V and GND within [10] mm of the TPS2553 output pin, so that the +5V capacitance can be raised up to the HW-014 upper bound without a new board.
- **Rationale:** Owner decision 2026-11-08 (after RV-013): the +5V capacitance above the part makers' minimum is decided from prototype measurements (HW-014 criterion 3), not from a calculation. Spare footprints make that change a hand-fit of one or two parts. DFx: a first board keeps room for rework (testability first). A 1206 MLCC is at most about [2.5] mm high, which fits under the board (RV-013 finding 24, about 3 mm free).
- **Parent:** SYS-020 (derived with HW-014)
- **Acceptance criteria:** Inspection of the board file: the footprints exist on +5V and GND, are marked do-not-populate in the BOM, and their pad centres lie within [10] mm of U7 pin 6; the DRC passes with them. The HW-014 analysis counts them at the value that may be fitted.
- **Verification method:** Inspection
- **Verified by:** TC-216
- **Category:** Testability
- **Regulatory:** none
- **Priority:** Should
- **Status:** Approved (owner, Ben Spoor, 2026-11-17, in the working session, with [5] mm changed to [10] mm; recorded by the assistant, `docs/journal/2026-11-17-p1-order-owner-decisions.md`)
- **Proposed change (ADR-0023, owner decision 3 of 2026-11-18 left to the assistant's recommendation; for the owner to confirm):** footprint size [1206] becomes [0805] for one-sided placement; a 0805 part limits the spare value (about 10 to 22 uF X5R) and the HW-014 analysis counts the 0805 value.
- **Proposed change withdrawn (assistant, 2026-11-18 evening; the owner confirms):** the 0805 size did not bring the spares within [10] mm on the full top side (batch p1b3: C4 at 24.8 mm, the board failed this requirement). The P1 placer now puts the two spares on the **bottom** side: they are do-not-populate, so the assembly stays one-sided (HW-008), and the bottom has room under U7. The footprints are [1206] again, as approved; measured 2.05 and 2.95 mm from U7 pin 6 on the placement check. Hand-fitting is on the bottom, under the board (about 3 mm free, rationale above). Check: `tests/test_board_p1.py`.

### HW-017 Damping footprint in the VBUS path of the prototype

- **Statement:** The prototype board shall have one series footprint of size [1206] in the VBUS path between the connector-side node (TVS1 and U6) and the input of the current-limit switch, fitted with a 0 ohm link, rated for at least [3] A, so that a ferrite bead or a resistor can be fitted to damp the hot-plug surge without a new board (ADR-0021).
- **Rationale:** Owner choice of surge option S1 on 2026-11-09 (RV-013 finding 9): the surge is measured on the prototype first. If the ring at plug-in exceeds the absolute maximum of the parts, a series element is the cheapest fix to try (option S3). Without a footprint every try needs a new board. DFx: testability first.
- **Parent:** SYS-020 (derived with HW-010)
- **Acceptance criteria:** Inspection of the board file: the footprint is in series in the VBUS path, TVS1 and U6 are on the connector side of it, and all other parts of VBUS_IC (C2, the supply-pin parts, U7 input) are on the switch side. The path is as wide as the VBUS path before it. The fitted 0 ohm link adds at most [10] mohm at 1.5 A (voltage drop in the power check of `hw/kicad/spike-gate` is within the HW-010 budget). DRC and ERC pass. With the link fitted, TC-210 results are unchanged. The BOM names the 0 ohm part with MPN.
- **Verification method:** Inspection
- **Verified by:** TC-217
- **Category:** Testability
- **Regulatory:** none
- **Priority:** Should
- **Status:** Approved (owner, Ben Spoor, 2026-11-17, in the working session, together with ADR-0021; recorded by the assistant, `docs/journal/2026-11-17-p1-order-owner-decisions.md`)
- **Approved amendment (owner, Ben Spoor, 2026-11-22, decisions 6 and 7 in the working session; recorded by the assistant, `docs/journal/2026-11-22-owner-decisions-p1-rework.md`):** "the HW-010 budget" (not defined in HW-010; RV-016 row 14) is replaced by: the voltage drop from the J1 VBUS pins to the TPS2553 input (U7 pin 1), the link included at its maximum resistance, is at most [100] mV at 1.5 A in the power check (`pcb_power_check.py` `input_path`). The fitted link is a 1206 low-ohm current-sense resistor of 2 to 5 mohm rated for at least [3] A (part to be chosen with datasheet evidence), so the [10] mohm criterion stays as approved; the 0 ohm jumper candidate CRCW12060000Z0EA (up to 20 mohm) is not used.
- **Part (assistant, 2026-11-22, inside the approved amendment; the owner confirms):** TA-I Tech RLM12FTCMR005 (LCSC C316225, 125,869 at JLCPCB on 2026-11-22; 5 mohm, 1 %, 1 W, 50 ppm/degC, metal alloy, AEC-Q200; evidence `hw/evidence/parts/rlm12.yaml`, hash and quotes checked). Second source: Prosemi LMS12CF1P0R005 (C5121708, 5,130 in stock; LMS series datasheet seen, not entered). Worst case after assembly and 1000 h: 5 mohm x (1 + 1 % + 0.3 % TCR over 60 K + 0.5 % soldering + 1 % life) = 5.14 mohm, below the [10] mohm criterion; 11 mW at 1.5 A. Side benefit: a known shunt for the bench (7.5 mV at 1.5 A) to measure the TC-210 step windows. The footprint stays R_1206_3216Metric (the datasheet land pattern is larger; not a Kelvin connection). `scripts/fab_missing_lcsc.txt` no longer lists R22.

### HW-019 Hardware quality gate

- **Statement:** The released schematic, board and project settings of each hardware revision after the owner approves this requirement shall pass every rule of the hardware quality gate (`docs/standards/hw-quality-rules.md`), each rule passing or waived by an approved deviation.
- **Rationale:** An external design review of the P1 board (2026-11-30; reviewer not named at the owner's request) found a schematic and a layout that passed ERC and DRC but were not tidy, not explained and not consistent. HW-009 asks for ERC and DRC results only, and 33 rule severities sat at `warning`. The gate checks tidiness, explanation, naming, routing form and settings with numbers, from the KiCad files, independent of the generators. Plan 12 proposes this text.
- **Parent:** SYS-022, SYS-020 (the owner confirms; no Approved requirement is a complete parent)
- **Acceptance criteria:** (1) `python3 -I scripts/hwq/gate.py` runs with no `--only`, with the policy of the revision, the schematic, board, project file and rule file of the revision, a netlist from `kicad-cli sch export netlist` of the same schematic, and the DRC report of the same run, and exits 0 (no rule failed, no rule NOT RUN). (2) `python3 -I scripts/hwq/drc_strict.py` exits 0, and the canary of plan 12 step S6 has shown that KiCad loads `scripts/hwq/rules/strict.kicad_dru`. (3) Every waiver in the policy names a deviation whose status is Approved or Accepted and whose entry names the waived rule. (4) The text output of both commands and the JSON report of the gate are stored in `hw/sim/` or `docs/verification/reports/`; the JSON holds the SHA-256 of every board input (`inputs`) and of the policy, the thresholds file, the strict rule file and the deviation register (`policy_sha256`, `tool_files`). (5) The policy, the thresholds file and the strict rule file are the ones the owner approved: their SHA-256 are written in the journal file of the approval (named in plan 12 section 5, step S0) and equal the hashes in the JSON of (4).
- **Verification method:** Test
- **Verified by:** TC-218
- **Category:** Auditability
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft (plan 12 proposes it; the owner approves)

### HW-020 Load switch with soft-start and one fixed limit

- **Statement:** The board shall take VBUS through a load switch with soft-start whose single overcurrent limit is at least [1.45] A and at most [1.72] A over the temperature range of [-40] to [105] degC, including the tolerance, the temperature coefficient and the drift of the set resistor. The switch shall block reverse current from +5V to VBUS_IC.
- **Rationale:** O-0, A-2. The minimum is above the 1350 mA budget of a 1.5 A source (margin 7.4 % at the bracket minimum). The maximum is the fault current that a firmware fault can draw: 3.44 times the 500 mA default and 14.7 % above 1.5 A. The bracket is the assistant's window around 16.2 kohm, widened from [1.47] to [1.70] A by the owner's answer Q12 (W) of 2026-12-04. The 20 % above 1.5 A (1.8 A) of plan answer 3 is the assistant's reading of A-5, not a tolerance that the owner stated; it is an outer reference only. The independent 623 mA bound of HW-010 is dropped on purpose (owner answer 1 of 2026-12-04, plan section 7). This switch bounds the source against a short and a thermal fault only; it is not a safeguard against a firmware fault on a default source. The set resistor is a 0.1 % part with at most 50 ppm/K; the S1 analysis uses the drift of the AT or MCT class (at most 0.15 %: soldering 0.05 % plus life 0.10 %, `analysis-ilim-drift.md`) as its design basis; the Yageo RT class (1.0 % drift, 1466 to 1701 mA) also fits the bracket [1.45] to [1.72] A. **Terms (the assistant's definitions, RV-024 12-TD-9; the owner confirms them in Q10):** the range [-40] to [105] degC in the statement is the temperature of U7 and of the set resistor in the limit model (`t_range` of `ilim_steps.limits`); "rating" in criteria (5) and (6) is the absolute maximum rating of the part's datasheet; U7 at the HW-020 maximum is above its recommended operating row on paper (compliance-matrix F17: TJ about 81 to 108 degC at 1.72 A and 35 degC ambient, against a row to 105 degC), so the excursion is stated, S1 computes it (`u7_thermal.py`), and the owner accepts it, or returns to option F, in the approval note (12-OB-4). **Form:** one part and two clauses; the reverse-current block is a property of the same switch and criterion (4) verifies it apart; a split would need a new HW ID (HW-022 and HW-023 are taken by plans 16 and 14), so the owner may split it at approval.
- **Parent:** SYS-020
- **Acceptance criteria:** (1) Analysis (S1 report): the limit computed from the ADR-0010 E3 equations, anchored to the datasheet table (`ilim_steps.limits`, `tol_eff`), for R_ILIM1 of the class used in S1 (AT or MCT, 0.15 % drift) is inside the bracket over -40 to 105 degC, with the margin to both edges reported and the shift of the limit per microampere of leakage into the ILIM node (the repository model uses V_ILIM = 1.0 V, which this plan did not read in the datasheet; about 0.35 uA moves the limit by about 9 mA at 16.2 kohm): 16.2 kohm gives 1478 to 1687 mA with the 0.15 % drift of the AT or MCT class (28 mA above the minimum, 33 mA below the maximum; 1481 to 1684 mA without drift); a 1 % resistor with 100 ppm/K (1461 to 1705 mA) and the Yageo RT class (1.0 % drift, 1466 to 1701 mA) are also inside [1.45] to [1.72] A. A result outside the bracket in force stops S1 and returns to the owner (bracket [1.45] to [1.72] A, owner answer Q12). (2) Bench: the limit measured on three boards at 25 degC and on one board at 70 degC is inside the bracket; R_ILIM1 is measured after reflow on every P1 board (ADR-0025 item 3), with the band of the S1 bracket (the band is the range of R_ILIM1 for which the limit model gives a limit inside [1.45] to [1.72] A over -40 to 105 degC; S1 computes `r_min` and `r_max` by inverting `ilim_steps.limits`; a board outside the band is reworked or rejected; `fab_check.py` checks the BOM value, not the measurement). (3) Soft-start: the rise time measured on the board is recorded (the datasheet range of 1.1 to 1.5 ms is for VIN 6.5 V, 1 uF and 100 ohm and is not a board criterion); the peak plug-in current from a 500 mA source emulator is at most [value from S1 and the USB-IF inrush text]; the attach capacitance is the one of HW-014 and TC-215 (at most 10 uF at the device end, evidence F7 and F8). (4) Reverse current: with +5V at 5.0 V and VBUS_IC at 0 V the reverse current is at most [1 uA] (datasheet IREV at VOUT 6.5 V and VIN 0 V, a different condition from 5.0 V; read on 2026-12-04 in a copy whose SHA-256 differs from `hw/evidence/parts/tps2553.yaml`, matrix F18, so unverified; S1 derives the 5.0 V figure or TC-219 measures it), and the blocking delay (3 to 7 ms in the same copy, 4 ms in ADR-0010) is recorded. (5) Short on the LED supply: the input current stays at or below the bracket maximum, the switch thermal-cycles and recovers when the short is removed, for [1] h of continuous cycling without damage and with every part below its rating. (6) Firmware stopped or cap not applied: full white at the limit for [10] min in the closed housing: every part at or below its rating and the CC IC ambient at most [70] degC (the HW-013 run at the HW-020 maximum, required to pass here); it is documented that the current is bounded only by this limit. (7) The added voltage drop and the cost of the switch are within SYS-021 (S1 report).
- **Verification method:** Test, Analysis
- **Verified by:** TC-219 (bench) and the S1 report `power-budget-no-gate.md` (analysis, criteria 1 and 7)
- **Category:** Safety
- **Regulatory:** EN 62368-1 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, 2026-12-05: plan 13 and its annex approved, `docs/journal/2026-12-05-owner-approval-plan-13.md`; values in square brackets stay open until S1 and the bench; criteria verified by TC-219 (bench, not run) and the S1 report)

### HW-021 Advertised-current level and supply-valid readback

- **Statement:** The board shall give the processor the advertised-current level of the source (default, or 1.5 A and more) as one logic level, and a second logic level that is high only while the CC detection IC supply has been valid for the hold-off time and the load switch reports no fault (the supply is the net VBUS_IC, and U5 times the hold-off from VBUS_IC passing its threshold, ADR-0025).
- **Rationale:** the CC IC is the only sensor (A-3, A-4). An unpowered IC reads as "1.5 A or more" through the inverting stage, so the level is valid only while the second signal is high (RISK-042, RISK-044, RISK-049). The owner kept U5 and U10 on 2026-12-04 (plan answer 2, option B); without them the second part of the statement and criteria (3), (4) and (6) would go and the variant would be "unreadable gives default" with no test (option B', not chosen).
- **Parent:** SYS-020
- **Acceptance criteria:** (1) With the CC voltage held at 0.55 V the level reads default; at 0.75 V it reads "1.5 A or more"; between 0.61 V and 0.70 V no value is required (band edges from `cc-ic-datasheet-evidence.md`, item 4). (2) PORT pin not connected (an assembly fault; the board ties PORT to GND): the behaviour of item 7 of that file is recorded; it can be tested only on a reworked board. (3) Hold-off: measured from VBUS_IC passing [4.3] V (VBUS ramp at most [10] ms) to the rise of the supply-valid level through [1.65] V, it is at least [200] ms and at most [600] ms, also when OUT1 is forced low in that time, and restarts after every loss of the IC supply; the minimum exceeds the maximum CC debounce of the IC by at least [20] ms (the maximum is not in the datasheet, so the debounce measured on the board is used). The lower value is above the 133 ms typical debounce; the upper value plus the six reads of SW-005 keeps the raise inside the [2] s of SYS-020 (worst case about 1.4 s, A.7 (1)). (4) Fault injection, each with the expected firmware result: IC unpowered with 3V3 up (level reads high, supply-valid low, so DEFAULT); OUT1 stuck low (reads "1.5 A", **not detectable**, RISK-042); OUT1 stuck high (default, safe); R1 open with R28 present (OUT1 stays high); R1 and R28 open (recorded, no pass value); VBUS dip with 3V3 up (supply-valid falls); FAULT_N low (supply-valid falls); U5 supervisor output stuck high and stuck low; delay capacitor C1 open and short; IC supply between 4.0 and 4.5 V; 3V3 absent with VBUS present; R26 or R27 open; U10 output stuck high (**not detected**: no fall edge, no shed); R6 or R8 open and U5 missing (**not covered**, RISK-047). (5) Both levels stay at or below the processor input rating at every power-on order (kept from HW-010). (6) VBUS_IC ramped slowly from 3.5 V to 5 V with a default source, and a loaded source that sags to 4.2 V and to 4.4 V: the supply-valid level stays low (open point M4, recorded). (7) A change of the advertisement (default to 1.5 A) and a cable wobble that leaves VBUS up: no raise before six equal reads. (8) Unplug: VBUS_IC, +5V, 3V3 and FAULT_N decay is recorded.
- **Verification method:** Test
- **Verified by:** TC-219
- **Category:** Safety
- **Regulatory:** EN 62368-1 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, 2026-12-05: plan 13 and its annex approved, `docs/journal/2026-12-05-owner-approval-plan-13.md`; values in square brackets stay open until S1 and the bench; verified by TC-219 (bench, not run))

### HW-022 Schematic conforms to the strict schematic lint

- **Statement:** The released schematic of each hardware revision after the owner approves this requirement shall pass the strict schematic lint (rules SQ-00b and SQ-11 to SQ-17 of `docs/standards/hw-quality-rules.md`, run by `scripts/hwq/gate.py --only sch --svg`) with no unwaived finding, a finding being waived only by an approved deviation.
- **Rationale:** An external design review of the P1 board (2026-11-30; reviewer not named at the owner's request) found overlapping and missing text in the schematic. The plan 12 gate estimates text boxes, ignores pin text and foreign symbols, has no missing-text rule, and runs report-only. The strict lint measures the picture that pinned KiCad renders and blocks CI at zero findings. Plan 16 proposes this text.
- **Parent:** SYS-022, SYS-020 (the owner confirms; no Approved requirement is a complete parent)
- **Acceptance criteria:** (1) `python3 -I scripts/hwq/gate.py --only sch --svg <render> ...` runs with the schematic, the SVG of the same schematic from the pinned KiCad image, the project file, the netlist and the approved policy, and exits 0 (no rule failed, no rule NOT RUN). (2) The JSON report holds the SHA-256 of the schematic, the SVG, the project file, the policy and the thresholds file, and the digest of the KiCad image. (3) The policy and thresholds are the ones the owner approved; their SHA-256 are in the journal file of the approval. (4) Every waiver names an Approved deviation that names the waived rule. (5) `scripts/ci_hw.sh` fails the job on exit 1 or 2 of this call. (6) Text and JSON output are stored next to the revision.
- **Verification method:** Test
- **Verified by:** TC-319
- **Category:** Auditability
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft (plan 16 proposes it; the owner approves)

### HW-023 Routed copper conforms to the routing spec

- **Statement:** Each board of a hardware revision released after the owner approves this requirement shall pass the route lint (`scripts/hwq/route_lint.py`) against the routing spec of the quality policy, each finding being at or under the ratchet of the previous revision or waived by an approved deviation, and a new revision shall have no finding above zero.
- **Rationale:** The P1 board passed the DRC while its routing was not tidy: rails change width inside a run, the USB pair runs close to other nets, and the router picks a winner without reading the quality rules. A lint after routing, with the allowed widths, layers and pair limits written in one owner-signed file, makes these defects visible before a board is picked or stored. Plan 14 proposes this text.
- **Parent:** SYS-022, SYS-020 (the owner confirms; no Approved requirement is a complete parent)
- **Acceptance criteria:** (1) `python3 -I scripts/hwq/route_lint.py` runs with the board, the policy and the ratchet of the revision and exits 0. (2) The JSON output holds the SHA-256 of the board, the policy, the thresholds file and the ratchet. (3) The policy is the one the owner approved; its SHA-256 is in the journal file of the approval. (4) The route picker and the store script refuse a board whose count for a rule is above the ratchet. (5) The text and JSON output are stored next to the revision.
- **Verification method:** Test
- **Verified by:** TC-318
- **Category:** Auditability
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft (plan 14 proposes it; the owner approves)
