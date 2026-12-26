# Hardware and mechanical test cases

- **Status:** Draft (stubs; procedures are written when the requirements are approved)

### TC-201 LED ring layout

- **Verifies:** HW-001
- **Level:** Inspection
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-001
- **Automated:** TBD
- **Evidence:** TBD

### TC-202 LED data drive

- **Verifies:** HW-002
- **Level:** Analysis
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-002
- **Automated:** TBD
- **Evidence:** TBD

### TC-203 USB-C power input

- **Verifies:** HW-003
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-003
- **Automated:** TBD
- **Evidence:** TBD

### TC-204 Power budget and supply margin

- **Verifies:** HW-004
- **Level:** Analysis and prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-004
- **Automated:** TBD
- **Evidence:** TBD

### TC-205 Antenna keep-out

- **Verifies:** HW-005
- **Level:** Inspection
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-005
- **Automated:** TBD
- **Evidence:** TBD

### TC-206 Test points and programming access

- **Verifies:** HW-006
- **Level:** Prototype
- **Procedure:** Approved (owner, 2026-12-05; not run). Part A, layout (no hardware): run `hw/kicad/tests/test_testpoints_rev8.py` on the finished board; for TP1 to TP12 it checks net, layer, pad size (at least [1.0] mm), exclusion from BOM and CPL, a reference text on the silkscreen, and a centre spacing of at least [2.5] mm. Part B, bench (unpowered): for each of TP8 to TP12 touch a probe to the pad and read continuity to its net (`VBUS_IC`, `CC_OK_1A5`, GND, `/VBUS_KS`, `/VBUS_IC_KS`); read each sense pad to its power pad within the shunt plus meter tolerance. Part C, bench (powered, one board from USB-C): program and run the self-test through the USB-C cable alone. The probe rule for the two R_ILIM1 pads is in the bring-up procedure.
- **Expected result / pass criteria:** see acceptance criteria of HW-006
- **Automated:** TBD
- **Evidence:** TBD

### TC-207 Button input

- **Verifies:** HW-007
- **Level:** Analysis
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-007
- **Automated:** TBD
- **Evidence:** TBD

### TC-208 Shop manufacturability

- **Verifies:** HW-008
- **Level:** Inspection
- **Procedure (drafted 2026-11-17 for P1, plan 08; not run):**
  1. Build the order package with `scripts/fab_p1.sh` from the tagged release commit (or take it from the published release).
  2. Run `scripts/fab_check.py` on the package. Record every finding (empty LCSC lines, refs not on the top side).
  3. Count the parts per side in the CPL. Expected: every assembled part on the top side; J1 is the only through-hole part.
  4. Upload the Gerbers to the shop's design check (DFM viewer). Record its findings and the date.
  5. Upload BOM and CPL to the shop. Record the stock, the price and basic or extended per BOM line.
  6. Count the extended part types and write the number in the BOM record.
  7. Check the module part number names chip revision v0.3 or later (module datasheet).
- **Expected result / pass criteria:** see acceptance criteria of HW-008; step 4 has no error; step 5 shows stock for every line.
- **Automated:** steps 1 to 3 (`fab_check.py`, CI); steps 4 to 7 manual at the shop
- **Evidence:** none yet

### TC-209 Design checks

- **Verifies:** HW-009
- **Level:** Inspection
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-009
- **Automated:** TBD
- **Evidence:** TBD

### TC-301 Housing size

- **Verifies:** MECH-001
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-001
- **Automated:** TBD
- **Evidence:** TBD

### TC-302 Light diffuser

- **Verifies:** MECH-002
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-002
- **Automated:** TBD
- **Evidence:** TBD

### TC-303 Antenna clearance

- **Verifies:** MECH-003
- **Level:** Inspection
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-003
- **Automated:** TBD
- **Evidence:** TBD

### TC-304 Access to USB-C and button

- **Verifies:** MECH-004
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-004
- **Automated:** TBD
- **Evidence:** TBD

### TC-305 Thermal and material

- **Verifies:** MECH-005
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-005
- **Automated:** TBD
- **Evidence:** TBD

### TC-306 Label area

- **Verifies:** MECH-006
- **Level:** Inspection
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-006
- **Automated:** TBD
- **Evidence:** TBD

### TC-210 Hardware current limit on the USB input

- **Verifies:** HW-010
- **Level:** Prototype
- **Procedure:** see the procedure below. Scope: scope of the IC supply, the IC output and each gate enable at plug-in on a default source and on a 1.5 A source; the hold-off time of at least [200] ms; the IC output forced low during the hold-off; repeated plug-in and a brown-out of the IC supply; a VBUS dip to about 3.5 V for 10 to 100 ms after the hold-off is done (the full hold-off must start again; measure the discharge time of the delay capacitor of the supervisor, RISK-044); a shorted and an open delay capacitor and a supervisor output forced high (the gate must be shown to lose the hold-off, to size RISK-044)
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; values in brackets are the open values of the requirement; not run):** Equipment: adjustable USB-C source simulator or lab supply with Rp resistors for default, 1.5 A and 3 A advertisement; electronic load; 4-channel scope with a 10x probe and one high-impedance probe; thermal chamber or hot plate for the 70 degC runs; at least [10] built units; a log sheet per unit. Steps: (1) Static: with the gate enabled by a bench override, measure each ILIM step with the electronic load and compare with the windows of HW-010 (step 1 at most 623 mA, step 2 850 to 1150 mA, step 3 1366 to 1577 mA), at 25 degC and at 70 degC. (2) Exclusive steps: apply every pattern of the two select inputs and record that Q2 and Q3 are never on together in steady state; scope the change from step 2 to step 3 for overlap. (3) Hold-off: ramp VBUS in at most [10] ms; record the time from VBUS_IC through [4.3] V to each enable output through [1.65] V, [10] repeats per unit; pass limits are the requirement limits [200] to [600] ms narrowed by the measurement uncertainty of the scope setup (state it as a number before the run), and the calculated window 203.2 to 553.2 ms is compared as information. Compare the minimum with the CC IC debounce measured at plug-in and at a source change; the margin is [20] ms or more (HW-010 criterion 1; the datasheet gives no maximum debounce, so this is the only evidence). (4) Scope capture for DEV-001 (criterion 4) and for the surge decision of 2026-11-07 (measure first, `analysis-vbus-5v-part-ratings.md`): at every plug-in and unplug capture the peak of VBUS_IC (TPS2553 IN) and of +5V against the ratings of that report (TPS2553 7 V, TLV75733P 6 V, SN74AHCT1G125 7 V, the LED part when chosen); a peak above a rating triggers the options S2 or S3 of that report and is not a silent pass; use at least 3 cables of different length and 3 sources, 10 plug-ins each, hot-plug at default and at 1.5 A advertisement; VBUS_IC, +5V, 3V3 and the ILIM node at plug-in and at VBUS dropout; record the time with 3V3 below 0.5 V, the peak of ILIM minus 3V3 (must stay at or below VBUS_IC + 0.5 V), the limit error, and the voltage at the TMUX1101 and TUSB321 supply pins during a hot-plug (below 5.7 V; the TVS1 clamp is recorded, it is expected above 6 V, `shortlist-tvs1-3v3-regulator.md`), with the 1 kohm / 470 ohm resistors and 5.1 V zeners of the Proposed amendment fitted. (5) Sag band M4: ramp VBUS_IC from 3.5 V to 5 V with a default source, then a loaded source that sags to 4.2 V and to 4.4 V; no enable output may rise. Record the result either way; a fail opens a design change and does not edit the pass limit. (6) Advertisement change and cable wobble with VBUS up: no raised step before the CC IC has settled (criterion 6). (7) VBUS dip to about 3.5 V for 10 to 100 ms after the hold-off: the full hold-off starts again; record the discharge time of the delay capacitor (RISK-044). (8) Fault injection, one row per fault, expected state written before the run: CC IC unpowered; IC output shorted high and low; gate input open; GPIO stuck high; both select GPIOs high; supervisor output stuck high and low; delay capacitor open and short; supply-pin series resistor open and shorted; supply-pin zener shorted and open; IC supply between 4.0 and 4.5 V; 3V3 absent with VBUS present. The shorted select switch and the stuck-high AND output are not covered (RISK-029) and are listed as such. (9) Unplug: record VBUS_IC, +5V, 3V3 and FAULT_N decay (criterion 8). (10) First boot with a scope on GPIO21 during the ROM print: the readback never shows a valid high (criterion 9). Records: scope captures and the log sheet go to `docs/verification/reports/`, unit serial numbers and instrument IDs included. Pass: criteria 1 to 9 of the HW-010 approved revision, with criterion 4 and the surge steps as in the Proposed amendment (conditional on its approval; the limits are restated here with their source after approval); the debounce margin of [20] ms is not demonstrable until a maximum debounce is found; results that are only recorded (step 5, the fault table rows not covered) are marked as such. Not run.
- **Expected result / pass criteria:** see acceptance criteria of HW-010
- **Automated:** TBD
- **Evidence:** TBD
- **Proposed procedure outline (Draft, 2026-11-05, owner decision; proposal P6 of `docs/verification/reports/analysis-sw005-holdoff-timing.md`; it belongs to the Proposed amendment of HW-010 and is not Approved; "Procedure: TBD" above stays until the owner approves the amendment):** Add to the points listed in the procedure above: (a) hold-off measured as the time from VBUS_IC passing [4.3] V to the rise of each enable output through [1.65] V, with a VBUS ramp of at most [10] ms, on at least [10] units or [10] repeats, against the window 203.2 to 553.2 ms of the capacitor set 6 x 100 nF C0G 5 % (owner choice 2026-11-06, HW-010 Proposed revision, table of current values; the set 220 + 220 + 100 + 68 nF gave 205.9 to 560.6 ms), and against the CC IC debounce (scope on the CC IC outputs at plug-in and at a source change; margin of at least [20] ms); (b) each limit step measured with an electronic load: step 1 at most 623 mA, step 2 within 850 to 1150 mA, step 3 within 1366 to 1577 mA (calculated: 504.2 to 616.6, 934.9 to 1091.7 and 1381.2 to 1566.6 mA), also at 70 C ambient if the setup allows (leakage of the select switches); (c) truth table of the exclusive steps: no input pattern turns Q2 and Q3 on together; (d) with a scope, VBUS_IC, +5V, 3V3 and the ILIM node (one high-impedance probe) at plug-in and at VBUS dropout, for each build: time with 3V3 below 0.5 V, peak of the ILIM node minus 3V3, and the limit error in that window (evidence for DEV-001 and RISK-045; fallback TS5A3166 if not acceptable); (e) ramp VBUS_IC slowly from 3.5 V to 5 V with a default-current source: no enable output rises; (f) VBUS_IC, +5V, 3V3 and FAULT_N during the unplug decay and with 5 V on TP1 only; (g) the VBUS dip of 10 us to 100 ms and the full-restart question (RISK-044). Not run: nothing was measured.
- **Proposed addition to step 8 (Draft, 2026-11-29, plan 08 S6a; follows the HW-010 amendments of ADR-0024 and ADR-0025, which are for the owner to confirm; not Approved; not run):** fault rows to add, expected state written before the run: SENSE divider resistor R26 open (the threshold rises: the hold-off ends early or the gate never opens); R27 open (SENSE high: the gate opens early); FAULT_N forced low with the gate open (GATE_OK_RB falls, the step does not); GPIO6 driven high during the hold-off (the step stays low); GPIO0 driven high with a default-current source (the step stays low); VBUS_IC below 1 V with 3V3 up (HOLD_OK low, the step low); R6 open (HOLD_OK floats after the release; not covered); R8 open (FAULT_N floats; GATE_OK_RB undefined); U5 missing (the gate opens without a hold-off; not covered, RISK-047). Expected states are those of the amendment texts in HW-010; the stored board has R26, R27, R6, R8 and U5 placed (`docs/verification/reports/p1-board.md`).
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** Superseded with HW-010 by TC-219: its fault rows move to TC-219 and no link to TC-210 remains in a requirement that is not history (annex B).

### TC-211 Orientation sensor

- **Verifies:** HW-011
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of HW-011
- **Automated:** TBD
- **Evidence:** TBD

### TC-212 Datasheet evidence for analysed part values

- **Verifies:** HW-012
- **Level:** Inspection
- **Procedure:** TBD (draft: run `python3 -I scripts/check_part_evidence.py --netlist <board netlist>` with the datasheets folder present; list the claims used by each script in `hw/sim/` and their status)
- **Expected result / pass criteria:** see acceptance criteria of HW-012
- **Automated:** `scripts/check_part_evidence.py` and `scripts/test_check_part_evidence.py` (pytest) cover the format checks; the review of claim values is manual
- **Evidence:** TBD

### TC-307 Back mounting interface

- **Verifies:** MECH-007
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-007
- **Automated:** TBD
- **Evidence:** TBD

### TC-308 Accessory retention

- **Verifies:** MECH-008
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-008
- **Automated:** TBD
- **Evidence:** TBD

### TC-213 Thermal limit in the closed housing at the top current step

- **Verifies:** HW-013
- **Level:** Prototype
- **Procedure:** see the procedure below
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; values in brackets are the open values of the requirement; not run):** Equipment: closed housing with the board as built (TC-305 setup), thermocouples (type K, calibrated) on the CC detection IC, the TPS2553, the regulator, the LED driver parts, the module and the housing wall near the LEDs, or a thermal camera with emissivity noted; temperature chamber or a room kept at [35] degC; electronic or LED load that draws the top step; the USB source with 1.5 A advertisement; data logger. Steps: (1) Soak the closed unit at [35] degC ambient until all sensors agree within 1 K. (2) Run constant white at the top step current (advertised value minus the SYS-020 margin, at most [1350] mA at the connector) for [60] min after the first reading of equilibrium (change below 1 K in 10 min); log all channels every 10 s. (3) Record the maximum of each channel, the CC IC ambient and the housing temperature; compare with the part ratings in the evidence files (HW-012) and the softening limit named in RISK-005. (4) Hung-firmware run: a test build holds a select output high at the maximum hardware limit (1577 mA); run [10] min, record the temperatures, abort at any part rating exceeded. (5) Repeat the main run with the unit in the vertical and in the horizontal mounting (ADR-0011, RV-004 A1). Pass: no part above its rating, CC IC ambient at most [70] degC, housing below the softening limit. Step (4) is recorded, not a pass criterion (HW-013). Also record whether the middle step still earns its place (the owner may drop it after this test, RV-010 finding 9). Not run; no hardware exists.
- **Expected result / pass criteria:** see acceptance criteria of HW-013
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** step (4) is rewritten: "Cap-not-applied run: a test build sends full white at every level whatever the cap, on a source that does not limit, so that U7 limits at the HW-020 maximum; run for [10] min; every part at or below its rating (a pass criterion of HW-020 (6)); the margin is stated." The run at the top step comes first at HIGH_LOCKED; the result unlocks HIGH.

### TC-214 Bulk capacitance of the +5V rail

- **Verifies:** HW-014
- **Level:** Analysis and prototype
- **Procedure:** TBD (the four parts of the HW-014 acceptance criteria; the analysis part uses `hw/sim/scripts/bulk_cap_bounds.py`)
- **Expected result / pass criteria:** see acceptance criteria of HW-014
- **Automated:** partly (`hw/sim/scripts/test_bulk_cap_bounds.py` checks the bound arithmetic only)
- **Evidence:** `docs/verification/reports/analysis-5v-bulk-capacitance.md` (bounds, draft); no bench data
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** Bounds re-derived at both corners (annex A.6): the minimum limit for the FAULT deglitch and the source side for the plug-in inrush; the 100 uF is not relaxed.

### TC-215 Capacitance on VBUS before the current-limit switch

- **Verifies:** HW-015
- **Level:** Analysis and prototype
- **Procedure:** TBD (the two parts of the HW-015 acceptance criteria)
- **Expected result / pass criteria:** see acceptance criteria of HW-015
- **Automated:** no
- **Evidence:** none yet
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** Bounds re-derived at both corners (annex A.6): the source side (500 mA default, 10 uF rule) for the plug-in inrush; C24 and C25 are removed from the count.

### TC-216 Spare capacitor footprints on the +5V rail of the prototype

- **Verifies:** HW-016
- **Level:** Inspection
- **Procedure (drafted 2026-11-17, plan 08):** run `tests/test_board_p1.py` in `hw/kicad/` on the stored P1 board. It
  measures the distance from the pad centres of C4 and C32 to U7 pad 6, checks their nets (+5V, GND) and that both are
  do-not-populate in the BOM. Run the strict DRC on the same board.
- **Expected result / pass criteria:** see acceptance criteria of HW-016 ([10] mm, owner 2026-11-17)
- **Automated:** yes (pytest, board inspection)
- **Evidence:** none yet

### TC-217 Damping footprint and hot-plug surge record on the prototype

- **Verifies:** HW-017
- **Level:** Inspection, then prototype
- **Procedure (drafted 2026-11-17, plan 08; not run):**
  - Board part (automated; corrected 2026-11-22 after RV-016 row 37 to what the tests check): `tests/test_board_p1.py`
    checks R22 pin 1 on VBUS and pin 2 on VBUS_IC, its 1206 footprint and its side
    (`test_hw017_link_between_vbus_and_vbus_ic`); `test_main_path_is_0_6_mm_wide` checks a copper path of tracks at least
    0.6 mm wide on both nets (expected failure on board-p1: 0.45 mm segments, RV-016 row 13). TVS1 and U6 on the VBUS side
    are checked in the netlist (`tests/test_layout_full.py::DampingLink`), their distance to J1 by `src/pcb_layout_check.py`.
    `src/pcb_power_check.py` reports the drop of VBUS (J1 to R22), VBUS_IC (R22 to U7) and their sum with R22 at 10 and
    20 mohm (`input_path`). Add the jumper's datasheet resistance at 1.5 A and compare with [10] mohm.
  - Bench part (surge option S1, ADR-0021). Probe points: VBUS at TVS1 pin 1, VBUS_IC at C2 pin 1, +5V at TP1, supply pins at
    C26 pin 1 (U1), C24 pin 1 (U14), C25 pin 1 (U15); ground at TP3 or the nearest GND pad with a short ground spring.
    > **CAUTION:** Use a current-limited lab supply and a short cable for the first plug-ins. A surge above the part ratings can damage U1, U7, U8, U14 or U15.
    1. Set the lab supply to 5.0 V and 0.7 A.
    2. Connect the scope to VBUS and VBUS_IC. Trigger on VBUS rising, single shot.
    3. Plug the cable into J1. Record the peak and the ringing time on both channels.
    4. Repeat step 3 [20] times. Record the highest peak of each channel.
    5. Move the probes to +5V and each supply pin in turn. Repeat steps 3 and 4.
    6. Repeat steps 2 to 5 with a USB-C source and its own cable.
    7. Replace R22 with the ferrite or resistor that ADR-0021 option S3 describes, once the owner has chosen the part (ADR-0021
       names none; RV-016 row 14: the part lowers VBUS_IC at step 3). Repeat steps 2 to 6.
- **Expected result / pass criteria:** board part: see acceptance criteria of HW-017. Bench part: the record itself is the result; peaks above 6 V (7 V at the TPS2553) trigger the revisit of ADR-0021.
- **Automated:** no
- **Evidence:** none yet
- **Approved change (plan 34; owner, 2026-12-24, `docs/journal/2026-12-24-board-plan-approval.md`; recorded by the assistant):** U7 is a TPS25200. Probe points: VBUS_IC at C2 pin 1, +5V at TP1, VDD_U1 at TP15. The
  probes at C24 and C25 go. New step after step 5: with the board on, move the plug so that the contact opens and closes. Record the highest peak on VBUS_IC, +5V and VDD_U1. The pass
  criterion "7 V at the TPS2553" becomes: VBUS_IC below 20 V, and +5V below 7 V. VDD_U1 below 6 V. Peaks above these values trigger the revisit of ADR-0043. +5V above 6 V is recorded too, because of U8 (6 V).

### TC-218 Hardware quality gate

- **Verifies:** HW-019
- **Level:** Test (script), with an inspection step
- **Procedure (drafted 2026-12-02, plan 12; not run on a released revision):** (1) Export the netlist: `kicad-cli sch export netlist --format kicadsexpr`. (2) Run `python3 -I scripts/hwq/gate.py` with every input of the call in `scripts/ci_hw.sh` and no `--only`. (3) Run `python3 -I scripts/hwq/drc_strict.py` on the board. (4) Store the text outputs of steps 2 and 3 and the JSON of step 2 next to the revision (its `inputs` and `tool_files` hold the SHA-256 of the board files, the policy, the thresholds, the strict rule file and the deviation register; the report of `drc_strict.py` is the raw KiCad report without hashes). (5) Read each waiver in the policy and its `DEV-nnn` entry. (6) Read the rendered schematic blocks and layer pictures against section 5 of `docs/standards/hw-quality-rules.md` (the review items no script checks); this step is not part of the pass criterion of HW-019, it is how a human catches what the proxies miss.
- **Expected result / pass criteria:** see acceptance criteria of HW-019. TC-218 is not passed while `drc_strict.py` exits 2 with "rule file load not proven" (plan 12 step S6).
- **Automated:** steps 1 to 3 run in `scripts/ci_hw.sh` (report-only until plan 22 S6 makes the `hardware-quality` CI job blocking, ADR-0033); step (5) of HW-019 is checked by `scripts/tests/test_hwq_approved_hashes.py` against `scripts/hwq/approved-hashes.json` (plan 22 S0); steps 5 and 6 are inspection
- **Evidence:** none for a released revision; baseline on the stored P1 files: `docs/verification/reports/hw-quality-gate-baseline-2026-11-30.md`

### TC-219 Load switch limit, hold-off and supply-valid level on the P1 board

- **Verifies:** HW-020, HW-021
- **Level:** Bench (P1 board); not run, no hardware
- **Procedure:** the table below; open values stay in brackets (plan 13 annex B)
- **Expected result / pass criteria:** see acceptance criteria of HW-020 and HW-021
- **Automated:** no (bench)
- **Evidence:** none; no board exists

| No | Row (criterion) | Stimulus and set-up | Expected result | Pass value |
|----|-----------------|---------------------|-----------------|------------|
| 1 | HW-020 (2) limit at 25 degC | three boards, source for at least 2 A, electronic load ramped on +5V until the switch limits | limit current | inside [1.45] to [1.72] A |
| 2 | HW-020 (2) limit at 70 degC | one board in a chamber at 70 degC, as row 1 | limit current | inside the bracket |
| 3 | HW-020 (2) R_ILIM1 per board | in-circuit resistance after reflow on every P1 board | resistance | inside the S1 band |
| 4 | HW-020 (3) soft-start, plug-in | scope on VBUS_IC and +5V, plug-in on a source emulator limited to 500 mA | rise time recorded, peak current | peak at most [value from S1 and the USB-IF text] |
| 5 | HW-020 (4) reverse current | +5V at 5.0 V, VBUS_IC at 0 V | reverse current, blocking delay recorded | at most [datasheet value] |
| 6 | HW-020 (5) LED-supply short | short +5V after U7 to GND for [1] h | input current, thermal cycling, recovery after the short is removed | at most the bracket maximum; no damage; every part below its rating |
| 7 | HW-020 (6) cap not applied | build that sends full white at every level whatever the cap, a source that does not limit, closed housing at [25] degC room ambient, [10] min | part temperatures logged | every part at or below its rating; CC IC ambient at most [70] degC |
| 8 | HW-021 (1) level thresholds | CC held at 0.55 V and at 0.75 V | OUT1 level | default and "1.5 A or more"; nothing required from 0.61 to 0.70 V |
| 9 | HW-021 (2) PORT open | reworked board | behaviour recorded | record |
| 10 | HW-021 (3) hold-off | VBUS_IC ramp at most [10] ms; OUT1 forced low in the hold-off; loss of the IC supply | time from [4.3] V to GATE_OK_RB at [1.65] V | [200] to [600] ms, restarts after the loss, minimum exceeds the measured debounce by [20] ms |
| 11 | HW-021 (4) IC unpowered, 3V3 up |  | level reads high, GATE_OK_RB low | cap DEFAULT |
| 12 | HW-021 (4) OUT1 stuck low |  | reads "1.5 A" | not detectable: cap in force and input current recorded |
| 13 | HW-021 (4) OUT1 stuck high |  | reads default | cap DEFAULT |
| 14 | HW-021 (4) R1 open with R28; R1 and R28 open |  | OUT1 stays high; second case recorded | first: cap DEFAULT; second: record |
| 15 | HW-021 (4) VBUS dip with 3V3 up | dips of 10 us, 10 ms and 100 ms | GATE_OK_RB falls | cap in force DEFAULT within [100] ms of the edge (logic analyser, GPIO in the loop) |
| 16 | HW-021 (4) FAULT_N forced low |  | GATE_OK_RB falls, load shed, event counted | as row 15; event count plus one |
| 17 | HW-021 (4) U5 chain | supervisor output stuck high and low; C1 open and short; IC supply 4.0 to 4.5 V; 3V3 absent with VBUS present; R26 open; R27 open | GATE_OK_RB and cap as in HW-010 criterion 7 | cap DEFAULT, or recorded where HW-010 recorded it |
| 18 | HW-021 (4) U10 output stuck high | dip or FAULT_N low | no fall edge, no shed | recorded as not detected |
| 19 | HW-021 (4) R6 or R8 open; U5 missing |  | not covered | recorded (RISK-047) |
| 20 | HW-021 (5) power-on order | all orders of VBUS and 3V3 | both levels at or below the processor input rating | pass |
| 21 | HW-021 (6) slow ramp and sag | VBUS_IC 3.5 to 5 V; sag to 4.2 V and to 4.4 V | GATE_OK_RB stays low | pass; M4 recorded |
| 22 | HW-021 (7) advertisement change | Rp default to 1.5 A and back; cable wobble | cap DEFAULT on the edge; raise after six equal reads only | pass |
| 23 | HW-021 (8) unplug decay | cable unplugged | VBUS_IC, +5V, 3V3 and FAULT_N decay | record |
| 24 | RISK-043 CC IC temperature | board at 0 degC and at 70 degC ambient | level and GATE_OK_RB behaviour | record |

- **Approved change (ADR-0036; owner, 2026-12-16, decision D91 in `docs/journal/2026-12-16-design-review-decisions.md`; recorded by the assistant):** U10 is gone. Read "GATE_OK_RB" as HOLD_OK (GPIO6) high and
  FAULT_N (GPIO10) high, measured on both lines. Row 18 (U10 output stuck high) does not apply. Add: HOLD_OK at the processor
  pin is between 2.48 V and 3.6 V with VDD_U1 from 4.0 V to 5.4 V.
- **Approved change (plan 34; owner, 2026-12-24, `docs/journal/2026-12-24-board-plan-approval.md`; recorded by the assistant):** the board has the TPS25200 and no inverter. Row 1 and row 2: bracket [1.39] to [1.76] A. Row 5: with the enable pin low, at
  most [5] uA; no blocking delay. Row 10: time from VDD_U1 at [4.09] V to HOLD_OK at [1.65] V. Row 11: remove R_SU1; HOLD_OK is low and the cap is DEFAULT. Row 14: R1, R23 and R28
  open, one at a time; the level reads default for R1 and R23, and works for R28. Add: +5V at 3 V with VBUS_IC at 5 V; HOLD_OK is low. Add: VDD_U1 at TP15 at full load, with VBUS_IC at
  4.5, 4.75 and 5.0 V (record; at least 4.5 V from 4.75 V at J1).

### TC-318 Route lint

- **Verifies:** HW-023
- **Level:** Test (script)
- **Procedure (drafted 2026-12-04, plan 14; not run):** (1) Run the unit tests of rules RQ-08 to RQ-15, the spec loader, the generator-match test, the picker test and the store-script test (plan 14 section 6). (2) Run `python3 -I scripts/hwq/route_lint.py` on the board of the revision with its policy and ratchet. (3) Run the same command on a copy of the board with one rail width changed; the count must rise. (4) Store the outputs next to the revision.
- **Expected result / pass criteria:** see acceptance criteria of HW-023
- **Automated:** steps 1 to 3 (planned in `scripts/ci_hw.sh`); step 4 manual
- **Evidence:** none; code and baseline do not exist yet

### TC-319 Strict schematic lint

- **Verifies:** HW-022
- **Level:** Test (script)
- **Procedure (drafted 2026-12-04, plan 16; not run):** (1) Run the unit tests of `svg_geom.py` and of rules SQ-00b and SQ-11 to SQ-17 (plan 16 section 6). (2) In the CI image, render the synthetic fixtures and the stored schematic with `kicad-cli sch export svg`; render twice and compare the SHA-256. (3) Run `python3 -I scripts/hwq/gate.py --only sch --svg ...` on the fixtures: each failing fixture gives its named finding, each passing fixture gives none. (4) Run it on the stored schematic and compare with the baseline report. (5) Store the outputs next to the revision.
- **Expected result / pass criteria:** see acceptance criteria of HW-022
- **Automated:** steps 1 to 4 (planned in `scripts/ci_hw.sh` and `ci.yml`); step 5 manual
- **Evidence:** none; code and baseline do not exist yet

### TC-309 PCB retention and reopening

- **Verifies:** MECH-009
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-009
- **Automated:** TBD
- **Evidence:** TBD

### TC-310 Button actuation force and position map

- **Verifies:** MECH-010
- **Level:** Coupon, then prototype
- **Procedure:** TBD (outline in plan 09 section 6: [4] mm probe with a 1 mm pad, 1 mm/s, gauge accuracy 0.1 N, actuation read from the button net on a scope)
- **Expected result / pass criteria:** see acceptance criteria of MECH-010
- **Automated:** TBD (the model checks of plan 17 run in `scripts/ci_mech.sh`; the measurement is manual)
- **Evidence:** TBD

### TC-311 Button click and life

- **Verifies:** MECH-013
- **Level:** Prototype
- **Procedure:** TBD (servo jig to define)
- **Expected result / pass criteria:** see acceptance criteria of MECH-013
- **Automated:** TBD
- **Evidence:** TBD

### TC-313 No unintended button actuation

- **Verifies:** MECH-012
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-012
- **Automated:** TBD
- **Evidence:** TBD

### TC-315 Button overload

- **Verifies:** MECH-011
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-011
- **Automated:** TBD
- **Evidence:** TBD

### TC-317 Sharp ends of the light arcs

- **Verifies:** MECH-015
- **Level:** Prototype
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of MECH-015
- **Automated:** TBD (the model in `mech/analysis/light_edge.py` has unit tests; the measurement is manual)
- **Evidence:** TBD

### TC-220 Board marking on the ordered board

- **Verifies:** HW-024 (1)
- **Level:** Inspection (bare board, after the first order)
- **Procedure:** Hold the bare board at arm's length under room light. Read the bottom silkscreen text. Compare it with `hw_revision` in `manifest.json` of the package the board was ordered from.
- **Expected result / pass criteria:** the text reads `lumnal <tag>`, legible without magnification, and `<tag>` equals the manifest's `hw_revision` and the release tag.
- **Automated:** no
- **Evidence:** none; no board is ordered

### TC-221 Revision stamp and order marking of the fab package

- **Verifies:** HW-024 (2), (3)
- **Level:** Test (unit and end to end)
- **Procedure:** `scripts/tests/test_fab_identity.py`, `test_fab_package.py`, `test_fab_script.py`, `test_fab_release_workflow.py`, `test_hwq_rules_id.py`, `hw/kicad/tests/test_stored_board.py`; the `fab.sh` runs (a) to (c) of plan 21 section 6.2 in a throwaway clone.
- **Expected result / pass criteria:** see acceptance criteria (2) and (3) of HW-024; run (a) gives `orderable: true` and the panel check passes; runs (b) and (c) give `NOT-FOR-ORDER.txt` with the reason.
- **Automated:** yes (tests); runs (a) to (c) once per change of the fab flow
- **Evidence:** `docs/verification/reports/plan-21-identity.md` (plan 21 S3)

### TC-320 Ground reference under the USB pair

- **Verifies:** HW-025
- **Level:** Test (script) and Analysis
- **Procedure (drafted 2026-12-11, plan 24; not run):** (1) Run `hw/kicad/tests/test_gnd_coverage.py` (unit tests on synthetic boards, with the slash names, the no-pair-track case and the exempt ring and pad field of the proposed amendment). (2) Fill the zones of the board and run `python3 hw/kicad/gen/gnd_coverage.py <board>`; read `usb_pair_over_gnd` and `pair_tracks`. (3) Check the GND return vias of the layer changes of the pair (check to be written, plan 24 section 4.6).
- **Expected result / pass criteria:** see acceptance criteria of HW-025; `pair_tracks` above 0 and `usb_pair_over_gnd` True; every pair layer change has a GND via within the limit.
- **Automated:** steps 1 and 2 (the script exists); step 3 not yet
- **Evidence:** unit tests pass (`hw/kicad/tests/test_gnd_coverage.py`, 15 tests); the stored board gives 0 points not over GND with the amended check, 19 pair tracks (2026-12-11)

### TC-322 Stored board unchanged except names

- **Verifies:** SYS-048 (3)
- **Level:** Test (needs `pcbnew` and `kicad-cli`, not available in the cloud container)
- **Procedure:** (1) Compare the stored files with the pinned "before" files (sha256 in `docs/verification/reports/plan-25-baseline.md`, content from git): the text of the "after" files equals the independent closed-pattern substitution of the "before" files, byte for byte. (2) With `pcbnew` and `kicad-cli`: footprints, tracks, vias, zones, nets and pad-net assignments identical; netlist equal except the library nickname. (3) The "stored schematic equals generator output" tests and the generator-equals-stored tests pass.
- **Expected result / pass criteria:** (1) to (3) hold. The allowed difference is the title, company, board text, library nickname, generator strings and file names.
- **Automated:** planned in S3 (`hw/kicad/tests/test_rename_geometry.py`); the byte comparison is a recorded S3 run, the permanent CI test is `rename_product.py --check`
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-323 Gate results unchanged by the rename

- **Verifies:** SYS-048 (3)
- **Level:** Test (needs the KiCad container)
- **Procedure:** Run strict ERC, strict DRC, the fab check, the power check and the hardware quality gate on the stored board before and after the rename; compare the results with the baseline (failing rules by message).
- **Expected result / pass criteria:** equal to the baseline observed in S3. The CHANGELOG values (ERC 0, DRC 5 tolerated, quality gate 25 of 27 with DQ-05 and DQ-06 failing) are claims until observed.
- **Automated:** yes (scripts exist; the baseline is not observed yet)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-324 Board marking and fab gate carry the new name

- **Verifies:** SYS-048 (4); with TC-220 and TC-221 for HW-024
- **Level:** Test
- **Procedure:** Run `scripts/tests/test_fab_identity.py` and `hw/kicad/tests/test_identity.py`, including the fit test of `lumnal 0000000-dirty` inside the strip of `RESERVE_STRIP_TEXT`, and a dry run of `scripts/fab.sh`. A package stamped before the change must fail the new gate.
- **Expected result / pass criteria:** the stamped board and panel carry exactly `lumnal <text>`; the text fits the pinned strip; the old stamp is refused.
- **Automated:** yes (S3)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-327 Approved hashes of the gate files

- **Verifies:** SYS-048
- **Level:** Test
- **Procedure:** Run `python3 -m pytest scripts/tests/test_hwq_approved_hashes.py` and the loader test that finds the renamed policy by its new path through every loader.
- **Expected result / pass criteria:** pass with the hashes the owner approved after seeing the diff (plan 25 S3 item 7), not before.
- **Automated:** yes (S3)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-330 Every populated symbol has one part record

- **Verifies:** HW-026
- **Level:** Test (unit and stored files)
- **Procedure:** Run `python3 -m pytest scripts/tests/test_check_sourcing.py -k resolve` and `python3 scripts/check_sourcing.py` on the stored repository. Fixtures: an unknown value, footprint precedence, a DNP symbol, a test point, an unused record, a duplicate, a footprint with and without library prefix, a value with a trailing space.
- **Expected result / pass criteria:** the stored schematic reports no SC-01 or SC-03; each fixture gives the stated result.
- **Automated:** yes (S3)
- **Evidence:** not run (planned for S3 of plan 26)

### TC-331 Schematic part fields equal the part record

- **Verifies:** HW-027
- **Level:** Test (unit and stored files)
- **Procedure:** Run `python3 scripts/check_sourcing.py` on the stored schematic. Run it on a copy with an edited `LCSC`, `MPN` and `Manufacturer` field.
- **Expected result / pass criteria:** no SC-02 on the stored schematic; the copy fails with SC-02; a part with no order number gives an empty `LCSC` field.
- **Automated:** yes (S3)
- **Evidence:** not run (planned for S3 of plan 26)

### TC-332 Not-recommended and end-of-life parts need a decision

- **Verifies:** HW-028
- **Level:** Test (unit)
- **Procedure:** Run `python3 -m pytest scripts/tests/test_check_sourcing.py -k decision`. Fixtures: state `nrnd` without decision; a Proposed ADR; a missing file; a missing or duplicate journal row; an Accepted ADR; one journal row.
- **Expected result / pass criteria:** the first four fixtures fail with SC-05; the Accepted ADR and the journal row pass.
- **Automated:** yes (S3)
- **Evidence:** not run (planned for S3 of plan 26)

### TC-333 Shop facts and snapshots carry a date and a source

- **Verifies:** HW-029
- **Level:** Test (unit) and inspection
- **Procedure:** Run `python3 -m pytest scripts/tests/test_check_sourcing.py -k source`. Fixtures: a lifecycle state without date or source; a shop fact without source or date; a type error; an integer key; an unquoted date; an unknown field; a slug collision; an unknown shop name in `order_numbers`; SC-07 on a listed reference with an LCSC number. Inspect the snapshots in `sourcing/snapshots/` once.
- **Expected result / pass criteria:** each fixture fails with its stated error; the snapshots each name a date and a source.
- **Automated:** yes (fixtures); inspection by hand (snapshots)
- **Evidence:** not run (planned for S3 of plan 26)

### TC-334 Migration keeps the schematic and the order package unchanged

- **Verifies:** HW-026, HW-027
- **Level:** Test
- **Procedure:** Compare the generated rows for the used keys with the golden file written before the change (plan 26 S2.0). Run the identity, sourcing, board and layout tests in the container; the fab tests with the new waiver paths; `ref_closure.py`, `check_traceability.py`, `check_docs_style.py`, `check_version_names.py`, `ruff` and `mypy scripts`.
- **Expected result / pass criteria:** golden rows equal; all listed tests pass; no schematic or board byte changes.
- **Automated:** yes (S2 and S3)
- **Evidence:** not run (planned for S2 and S3 of plan 26)

### TC-383 Loads of the USB cable

- **Verifies:** MECH-016
- **Level:** Analysis, then prototype
- **Procedure:** plan 37, section 6, rows M1, M3 and M9.
- **Expected result / pass criteria:** see acceptance criteria of MECH-016
- **Automated:** model and calculation: `mech/freecad/housing.py`, `mech/analysis/check_accessories.py`, run by `scripts/ci_mech.sh`; the print tests are manual
- **Evidence:** model and calculation of 2026-12-25: `docs/verification/reports/mech-usb-and-accessories.md`. Print tests: none

### TC-384 Desk stand

- **Verifies:** MECH-017
- **Level:** Analysis, then prototype
- **Procedure:** plan 37, section 6, rows M5 and M9.
- **Expected result / pass criteria:** see acceptance criteria of MECH-017
- **Automated:** model and calculation: `mech/freecad/accessory_desk_stand.py`, `mech/analysis/check_accessories.py`, run by `scripts/ci_mech.sh`; the print tests are manual
- **Evidence:** model and calculation of 2026-12-25: `docs/verification/reports/mech-usb-and-accessories.md`. Print tests: none

### TC-385 Monitor mount

- **Verifies:** MECH-018
- **Level:** Analysis, then prototype
- **Procedure:** plan 37, section 6, rows M6 and M9.
- **Expected result / pass criteria:** see acceptance criteria of MECH-018
- **Automated:** model and calculation: `mech/freecad/accessory_monitor_mount.py`, `mech/analysis/check_accessories.py`, run by `scripts/ci_mech.sh`; the print tests are manual
- **Evidence:** model and calculation of 2026-12-25: `docs/verification/reports/mech-usb-and-accessories.md`. Print tests: none

### TC-386 Screw ring

- **Verifies:** MECH-019
- **Level:** Analysis, then prototype
- **Procedure:** plan 37, section 6, rows M4, M7 and M9.
- **Expected result / pass criteria:** see acceptance criteria of MECH-019
- **Automated:** model and calculation: `mech/freecad/accessory_screw_ring.py`, run by `scripts/ci_mech.sh`; the print tests are manual
- **Evidence:** model and calculation of 2026-12-25: `docs/verification/reports/mech-usb-and-accessories.md`. Print tests: none
