# 31 -- CC sink read by the processor ADC (option A of the fee-free redesign) (design doc)

- **Status:** Draft (2026-12-21). Not approved. No implementation starts before the owner sets `Approved`.
- **Date:** 2026-12-21  **Owner:** Ben Spoor
- **Area:** hw + sw (one revision with plans 32 and 33 and any change of the coupon gate, plan 09)
- **Requirements addressed:** HW-021, HW-003, SW-005, SW-007, SW-009 (all Approved with amendments; amendments are written in the established form "Approved amendment ... the text above stays and the amendment governs", annex A and C), SYS-020 (text unchanged; its hold-off figures in criterion 5 are re-derived); amends or supersedes in part ADR-0025, ADR-0036, ADR-0024 items 2 and 3. Risks touched: RISK-042, RISK-044, RISK-049 (close by removal), RISK-029 (stays closed), new risk R-ADC (section 7).
- **EGM review record:** RV-042 (round 1 written; covers plans 31, 32 and 33; readiness pass pending), `docs/reviews/RV-042-plans-31-33-goldfish.md`
- **Round 1 (2026-12-21):** the draft changed after five antagonistic findings; the resolution of every finding is in annex C. The plan is **not** ready for approval until the gates in section 9 are closed.
- **Source analysis:** `docs/verification/reports/first-principles-fee-free-redesign-2026-12-21.md` (section 3), `hw/sim/scripts/cc_adc_threshold.py`.

## 1. Problem definition

**Who and why.** The owner orders 4 private boards from JLCPCB (B2C, to the Netherlands). The economic assembly charges USD 3.07 per Extended part type. The CC detection path (U1 TUSB321, U2 comparator-class part, U5 supervisor, R21, R26, C1) is 6 Extended lines = USD 18.42, plus its passive parts (R6, R27, R29, C33, C34, DZ1, R_SU1, R1), and the hold-off hardware exists only because a powered IC reads "1.5 A or more" when unpowered. The owner asked (2026-12-21): "could the processor do more, so leave out the comparator?" and selected option A.

**Goal.** Keep the function of HW-021 (the firmware knows if the source advertises 1.5 A or more, and does not trust the reading when it should not) with no CC detection IC: two 5.1 kohm Rd resistors and the ADC1 of the ESP32-C3 read the CC voltage.

**Out of scope.** The current limit (U7, R_ILIM1, HW-020) stays and is the only hardware protection. Power Delivery negotiation, 3 A step (HIGH_LOCKED stays locked until TC-213). The ESD part (plan 33). The LED data stage (plan 32).

## 2. Constraints and assumptions

| # | Statement | Kind | How it is closed |
|---|---|---|---|
| A1 | The CC level is driven by the source (Rp to its VBUS), so it does not depend on any supply of the board. | Fact (USB Type-C spec) | none |
| A2 | The hardware limit (HW-020) holds the input at 1.45 to 1.72 A. That is **3.4 times** a default 500 mA source: a misread "1.5 A or more" on a default source can overload it (source overcurrent, cable heating, brown-out), and HW-020 says it is not a safeguard against a firmware fault on a default source. The ADC becomes the **only** sensor. ADR-0016 wanted independence from firmware faults for the hardware gate; ADR-0030 removed that gate, and the IC output was read only by the firmware since then. | Assumption, **owner accepts or rejects** | gate G1 (section 9): the owner re-scores RISK-003 and RISK-025 before approval |
| A3 | ADC1 total error is 10 mV at ATTEN1 (ESP32-C3 datasheet v2.5, page 57, error figures in Table 5-6; the conditions 25 degC and Wi-Fi off are in the table notes and the section text; read 2026-12-21; the 7 evidence claims are `ESP32-C3-MINI-1.adc_total_error_atten0` to `_atten3`, `adc_dnl`, `adc_inl`, `adc1_factory_calibrated`, **unverified**: one reader). | Datasheet | second reader of the claims (step P1) |
| A4 | The figures hold at 25 degC with Wi-Fi off. Drift over temperature and noise with Wi-Fi on are **not in the datasheet**. | **Unknown** | bench TC (section 6, row 6): 25 and 70 degC, Wi-Fi sending |
| A5 | Pin leakage into 2.2 kohm is at most 1 uA. | **Assumption**, not in the register | bench; the margin without it is +35 mV (section 4.2) |
| A6 | Margin of the chosen threshold is +32.8 mV to each edge of the 0.61 to 0.70 V free band (`cc_adc_threshold.py`). | Analysis | recomputed when A4 and A5 are measured |
| A7 | **GPIO0 (ADC1_CH0) and GPIO3 (ADC1_CH3)** carry CC1 and CC2. GPIO1 and GPIO4 stay reserved for the orientation sensor HW-011 (ADR-0024 item 3; `test_sensor_pins_are_unused` stays as it is). GPIO2 is a strapping pin and is not used. GPIO3 is free today (`unused-io`, pull-down, SW-009). The first draft used GPIO1: the review found it reserved. | Datasheet Table 3-1 (`IO3 ... GPIO3, ADC1_CH3`) | pin tests |
| A8 | The Rd resistors must be 5.1 kohm +-1 % (USB Type-C Rd range 4.59 to 5.61 k). Rd tolerance (about 7 mV at 0.70 V) and the ground shift of the cable return (0.1 to 0.3 ohm x load, which lowers the reading when the cap is raised) are **not in the A6 margin yet**; S1 adds them to `cc_adc_threshold.py` and the firmware takes a hysteresis of [20] mV. | Spec | S1, bench row 7 |

**Challenge to the owner's choice (CLAUDE.md rule 3).** (a) This plan reverses two earlier decisions and answers each reason. Plan 27 D1 says "ADC on CC is not recommended (band edges, calibration, ADR-0009)". ADR-0009 option A was replaced by the IC (ADR-0016) because of a thin ADC margin (S7: about +-35 mV ADC error against a 90 mV gap, the ATTEN3 range) and because the IC gave an independent hardware gate. *Band edges:* with ATTEN1 and 10 mV error the margin is +32.8 mV on paper (not yet with Rd tolerance and ground shift). *Calibration:* the factory calibration claim is unverified (A3) and has a bench check. *ADR-0009 / the gate:* the gate is gone (ADR-0030), so the independence argument no longer applies; the loss is stated in A2. (b) The saving is USD 18.42 on a 4-board order whose parts cost about USD 49 (`order-cost-and-coupon-gate-2026-12-20.md` section 9 holds the full order cost); it is paid with a firmware dependency on an unmeasured analogue path. (c) The hold-off (200 to 600 ms) is a requirement of HW-021 that the IC needed; it becomes a firmware debounce of tCCDebounce (100 to 200 ms), and the hardware proof of the hold-off and the IC rows of TC-219 is replaced by firmware tests plus the bench check.

## 3. Alternatives considered

| Option | Description | Verdict |
|---|---|---|
| 0 | Do nothing (keep U1, U2, U5 and the hold-off) | Keeps USD 18.42 of fees and 14 parts. The robust, already-reviewed path. |
| 1 | LM393-class comparator on 3V3 with a divider | **Rejected** (`cc_comparator_threshold.py`): margin +6.3 and +2.0 mV with 3 % reference tolerance; listed 0 to 70 degC. |
| 2 | **ADC1 reads both CC lines** (this plan) | Recommended. +32.8 mV margin on paper; no active part; both orientations read. |
| 3 | Basic or Promotional CC controller | None found (search 2026-12-21). |
| 4 | Take the ADC but keep U1 as a second opinion | Keeps the fee; no gain. Not chosen. |
| 5 | **A with U5 kept** as the VBUS-sag detector (remove U1, U2, R21 and their parts; keep U5, R26, R27, C1 on GPIO6) | Keeps the only hardware signal that VBUS is collapsing (see section 4.2, gap G2) and keeps 3 Extended lines (U5, R26, C1): saves 3 x USD 3.07 = USD 9.21 instead of USD 18.42. The owner chooses 2 or 5 at gate G2. |

ADR needed: **ADR-0041** "CC sink read by the processor ADC" (write-adr skill; alternatives 0, 1, 2; supersedes ADR-0025 and ADR-0036 in part; the immutable ADRs stay Accepted and get a pointer note only).

## 4. Technical plan

### 4.1 Circuit (per CC line, x2)

```
CC1 (J1 A5, after the ESD array) --+-- Rd1 5.1 k --- GND
                                   +-- Rs1 2.2 k --+-- GPIO0 (ADC1_CH0)
                                                   +-- Cf1 100 nF --- GND
CC2 (J1 B5, after the ESD array) --+-- Rd2 5.1 k --- GND
                                   +-- Rs2 2.2 k --+-- GPIO3 (ADC1_CH3)
                                                   +-- Cf2 100 nF --- GND
```
Rs 2.2 kohm limits the fault current into the pin clamp to about 0.6 mA at 5.5 V on CC **with 3V3 present**. With 3V3 **absent** and CC live (a source plugged in, the regulator not yet on) the clamp current flows into the 3V3 rail: the ESP32-C3 datasheet has no GPIO absolute maximum (Table 5-1), so the limit is unknown; S1 computes the current for 5.5 V and 2 V on CC and the rise of 3V3 from it, and bench row 8 measures the 3V3 rail with CC at 5.5 V and 3V3 off (pass value [0.3] V, owner confirms). R24, R25 and R28 are deleted (section 5, H1). Filter corner 1 / (2 pi 2.2 k 100 nF) = 723 Hz, so a CC edge settles in about 1 ms, far below the debounce.

### 4.2 Firmware (new module, pure C, host-testable)

- `sw/app/src/cc_sense.h` and `cc_sense.c`, no Zephyr include. Input: raw samples in mV per line. Output: `struct cc_sense_state { enum cc_level level; enum cc_line live; bool valid; }` with `enum cc_level { CC_NONE, CC_DEFAULT, CC_1A5_OR_MORE }`.
- Algorithm: per line an average of `samples_per_read` samples (configurable, default 16); `threshold_mv` (655) splits DEFAULT from 1.5 A; `attach_mv` (200, open or Ra only reads below it = no attach); the level changes only after `debounce_ms` (default 150 ms, inside tCCDebounce 100 to 200 ms) of equal readings; the live line is the higher of the two (the other is Ra or open); a reading in the band 610 to 700 mV is "no decision": the cap goes to DEFAULT at once and the six-read count restarts (the same as any change, SW-005 (2)); there is no `undecided_ms`. A hysteresis of [20] mV applies on the way up. The orientation rule is a decision table with one unit test per row: both lines at Rd level (accessory) gives CC_NONE; one line above `attach_mv` and the other below gives that line live; both above gives the higher; a line in the undecided band gives DEFAULT; Rs open on the live line gives CC_NONE (safe side). The ADC taps sit after Rd, on the CC net after the ESD array (plan 33), and the filter (Rs, Cf) is after the tap, so the array clamps before the series resistor.
- `struct cc_sense_config` carries every bracketed value (never constants), like `struct power_cap_config`.
- `sw/app/src/cc_sense_zephyr.c` and `.h`: ADC1 channels 0 and 1 at ATTEN1 (`ADC_GAIN_1` with the ESP32-C3 channel attenuation in the devicetree `zephyr,input-positive`), uses `adc_read` and the factory calibration of the driver; one read thread tick every 10 ms.
- `power_cap.c`: `power_cap_inputs.cc_high` is fed by `cc_sense`. `POWER_EDGE_CC_LEAVES_HIGH` is raised from the sampler (a polled edge, not an interrupt). `POWER_EDGE_SUPPLY_OK_FALL` is raised by the **FAULT_N** falling edge (GPIO10, `fault-n` in the overlay). The HOLD_OK readback on GPIO6 (named GATE_OK_RB in the firmware) is **removed** with U5 (option 2); GPIO6 is free. **Gap G2 (found by the review):** U5 with R26 and R27 is also the only hardware signal that VBUS falls below about 3.9 to 4.3 V; FAULT_N (U7) reports over-current and over-temperature, not a sag of the source. SW-007 counts falls of that signal above DEFAULT. Option 2 drops the detection of a VBUS dip that does not reset the processor; the remaining paths are CC leaving the level, FAULT_N and the brown-out reset of the processor (counted by SW-007). RISK-049 is therefore **not closed by removal**: it becomes an accepted residual risk if the owner chooses option 2, or stays closed with option 5. No ADC pin is free for a VBUS divider (GPIO1 and GPIO4 reserved, GPIO2 strapping). SW-005 keeps its six equal reads (about 500 ms): the `cc_sense` debounce (150 ms) is the first stage and feeds the six reads. SW-005's raise-time bound, today measured from the rise of HOLD_OK_RB, is measured from the first valid `cc_sense` reading. Total from a plug-in: about 150 ms + 6 reads x 100 ms (+ the loop bound) is below 1 s, inside the [2] s of SYS-020 (assistant arithmetic, to be tested with the fake clock).
- Behaviour when the ADC read fails, when the calibration data is absent, or when the module is not yet running: level DEFAULT and `valid = false`. A reading counts as valid only when the sampler has run for at least one debounce period since boot and the ADC reported no error. A test uses an ADC emulator without calibration data.
- Attenuation: the Zephyr gain symbol that selects the ESP32-C3 ATTEN1 range (0 to 1.05 V) is looked up in the driver of the pinned Zephyr (`sw/west.yml`, v4.5.0) at S2 and cited in the code; `ADC_GAIN_1` is **not** assumed to be ATTEN1. A build-time check or ztest asserts the configured attenuation. Readings above range (a 3 A source at 1.3 to 2.0 V, a 1.5 A source up to 1.16 V) saturate and read "1.5 A or more"; a unit test covers a saturated sample.

### 4.3 NFRs

Testability: pure module, fake-clock tests, plus bench. Auditability: every threshold is a config field and a record of `hw/sim/` output. Safety: A2; all failures go to DEFAULT. Security: no new interface. Resource: two ADC channels, ~1 % CPU. Power: the part removal saves the quiescent current of U1/U2/U5 (value read from the datasheets at P3; not stated here). Manufacturability: 18 parts removed (U1, U2, U5, R1, R6, R21, R23, R24, R25, R26, R27, R28, R29, C1, C33, C34, DZ1, R_SU1; C26 or any other capacitor on VBUS_IC and VDD_U1 is closed by the netlist diff at H1) and 6 Basic or already-used parts added (R_RD1, R_RD2, R_CS1, R_CS2, C_CF1, C_CF2), 6 fewer Extended lines (USD 18.42 per order), Rd 1 % Basic parts.

## 5. Detailed implementation plan

**Order of work (increments):** P0 to P3 are no-copper; S1 to S3 firmware; H1 to H3 hardware (hand-flow, owner approval of the copper).

- **P0 (done in this draft, 2026-12-21):** the stored board (`hw/kicad/gen/layout_full.py`, netlist `hw/kicad/tests/data/board.net`) has U1, U2, U5, U7, U8, U9, U11, U16 and **no U10**: ADR-0036 option C is built. GPIO6 reads HOLD_OK (U5 open drain, R6 pull-up to VDD_U1, R29 lower leg); FAULT_N (U7, pull-up R8 to 3V3) is on GPIO10; GPIO0 reads CC_OK_1A5 through R23. The firmware names (`GATE_OK_RB`, `supply_ok`) are older than ADR-0036: S3 renames them (`hold_ok_rb`, `fault_n`). Still open: the plan 27 D1 text is read by the first goldfish round (it is quoted from the analysis, not re-read).
- **P1b** Read the shop class, stock and order numbers of the 5.1 k 1 % and 2.2 k 0402 resistors and C1525 into a dated snapshot (rule 15; the new `sourcing/avl/` records are written at H2).
- **P1** Second reader of the 7 ADC evidence claims in `hw/evidence/parts/esp32-c3-mini-1.yaml` (document `esp32-c3-ds-v25`), then mark verified.
- **P2** Drafts for the owner (this plan's annex A): HW-021 rewrite, HW-003 amendment, SW-005, SW-009 amendments, ADR-0041, RISK changes, TC rewrite. The owner approves them with this plan.
- **P3** One combined power-budget step for plans 31 to 33: the removed quiescent currents of U1, U2, U5 and the R26/R27 divider, against the 5 mA that plan 32 adds (`docs/verification/power-budgets.json` and its test).
- **S1** (test first) `sw/app/tests/cc_sense/` (ztest, host `native_sim`), then `cc_sense.[ch]`. 
- **S2** `cc_sense_zephyr.[ch]`, overlay `sw/app/boards/esp32c3_devkitm.overlay` (adc node, channels 0 and 1, `cc-sense` chosen node), Kconfig `CONFIG_ADC=y`, `app_config` fields; `power_cap` wiring and its tests in `sw/app/tests/power_cap/`.
- **S3** Remove GATE_OK_RB: overlay, `power_cap_zephyr.c`, tests of the removed input; keep FAULT_N.
- **H1** Schematic generator `hw/kicad/gen/layout_full.py`: delete U1, U2, U5, R1, R6, R21, R23, R24, R25, R26, R27, R28, R29, C1, C33, C34, DZ1, R_SU1 and the nets that only they use (`CC_OK_1A5`, `CC_OUT1_N`, `HOLD_OK`, `SENSE`, `VDD_U1`, `CC1_IC`, `CC2_IC`). **`VBUS_IC` stays**: it is the node after the 5 mohm link R22 and feeds U7 (IN, EN), C2 and the Kelvin point; only the U1/U5 branches leave it. Test point TP9 (`TP_CC_OK_1A5`) moves to the CC1 net at the Rd resistor, TP8 stays on `VBUS_IC`; add R_RD1, R_RD2 (5.1 k 1 %, 0402; order number to be read from the shop at P1b, "C25905" is not yet checked), R_CS1, R_CS2 (2.2 k, 0402; order number open), C_CF1, C_CF2 (100 nF 0402: the existing record `sourcing/avl/100n--c-0402-1005metric.yaml`, C1525, not the 0603 C14663); rename nets `CC1`, `CC2`, `CC1_ADC`, `CC2_ADC`. Names of the new refs to be fixed by the generator; the exact list is closed at H1 by the diff of the netlist.
- **H2** Part records `sourcing/avl/` for each new line; remove records of removed parts (HW-028 rule 15; removing needs no sourcing decision, adding Basic parts is a design change under this plan).
- **H3** Hand-routing flow `hw/kicad/hand/` (skill `pcb-route-and-gate`): the CC lines from the array to the new resistors, keep the pair rules; ERC/DRC strict gate; regenerate fab package `scripts/fab.sh`.

## 6. Test and verification plan

| # | What | Level | Tool | Pass criterion | Run? |
|---|---|---|---|---|---|
| 1 | Threshold and margin | Analysis | `cc_adc_threshold.py` (exists, 5 tests) | margin at least +30 mV both edges | yes |
| 2 | `cc_sense` algorithm: levels, debounce, undecided band, orientation, fail-safe | Unit | ztest `sw/app/tests/cc_sense` | TC-new-1; all cases listed in S1 | after approval |
| 3 | Power cap on CC change and on FAULT_N | Unit | `sw/app/tests/power_cap` | SW-005 (2) to (4), SW-006, SW-009 with the new inputs | after approval |
| 4 | Pin map: GPIO0 and GPIO3 ADC; GPIO1 and GPIO4 reserved and unconnected; GPIO6 free with option 2, HOLD_OK with option 5 | Unit | `test_sensor_pins_are_unused`, overlay test | pass | after approval |
| 5 | Netlist: no removed net remains, CC1/CC2 reach R_RD and R_CS | Test | `hw/kicad/tests` | pass | after approval |
| 6 | **ADC bench check**, **before any copper (gate G3)**, on an existing P1 board or a module with the same Rs and Cf: set 0.55, 0.61, 0.655, 0.70 and 0.75 V at the CC node, LED ring at full white, radio transmitting at maximum power (the product uses Wi-Fi; `prj.conf` has no radio yet, so the test firmware enables it), 3 modules at 25 degC and 1 at 70 degC, a calibrated DMM (class stated in the record) | Bench | lab supply, DMM | error of the averaged reading at most 12.2 mV plus the DMM uncertainty (the A6 budget), standard deviation of the 16-sample average stated; three modules cannot bound the module spread, so the datasheet figure plus the margin carry that part and the record says so | **not run** |
| 7 | Source advertisement test: default, 1.5 A and 3 A sources, both cable orientations, 10 plug-ins each, cable wobble as in SW-005 (7), with the load at the raised level and with a long cable | Bench | three chargers, scope on CC | start event = CC edge on the scope; level correct by the bound found at S1 (bracket); 0 of 10 plug-ins with a default source reads 1.5 A; no limit cycle at the raised load (else the hysteresis grows) | not run |
| 8 | Fault injection: Rd open, Rs open, CC at 5.5 V with 3V3 present, CC at 5.5 V and at 2 V with 3V3 absent, slow VBUS ramp from 3.5 to 5 V and a sag to 4.2 and 4.4 V (replaces HW-021 (6)) | Bench | source meter, scope | level DEFAULT or NONE, `valid = false` during the ramp until CC has settled; 3V3 rail at most [0.3] V with 3V3 off; "not damaged" means row 6 repeated and the pin leakage unchanged | not run |
| 8b | `cc_sense_zephyr` with an ADC emulator: error to DEFAULT, absent calibration, 1.3 V and 2 V saturated, 0 V = NONE, attenuation assertion | Unit | ztest (like `power_cap_zephyr`) | pass | after approval |
| 9 | ESD: covered by plan 33 | | | | |

Hardware simulation: ngspice is not installed here; the filter and fault current are computed in Python (section 4.1) and recorded in `hw/sim/`; **say plainly when not run.**

## 7. Risks and open questions

| Risk | Note |
|---|---|
| R-ADC temperature drift / Wi-Fi noise unknown | Bench row 6; if it fails, fall back to option 0 (keep the IC) at the cost of USD 18.42 and a new revision. This is the decisive risk. |
| A weak source misread as 1.5 A | A2: the hardware limit holds; the firmware cap is a second line. SW-005's rationale names RISK-003 and RISK-025 (a higher step overloads the source): the owner re-scores them with this plan, because the second opinion changes from a powered IC to the processor ADC (Q1). |
| Loss of the "unpowered IC" class of faults | Closes RISK-042, 044, 049 by removal: the owner confirms the text of the closing. |
| Firmware crash leaves the cap at the last level | Cap boot value is DEFAULT; watchdog resets; same as today. |
| GPIO0 was reserved "input only, no pull" (ADR-0024) | Still true for the ADC pin; ADR-0024 items 2, 3 amended. |
| One revision for three plans | Copper changes in H1 to H3 and plans 32 and 33 touch the same area; the hand flow is done once. |

**Open questions for the owner (gates G1 to G3 are in section 9):** Q1 is it acceptable that a wrong CC reading is bounded only by the 1.45 to 1.72 A hardware limit (A2)? Q2 **recommended:** the hold-off of 200 to 600 ms of HW-021 (3) goes; the `cc_sense` debounce of 150 ms (inside tCCDebounce 100 to 200 ms) and the six equal reads of SW-005 stay as two stages (the first rejects ADC outliers and attach glitches, the second is the approved rule); the bound of SW-005 (4) is re-derived by the exhaustive fake-clock search at S1 and the total from the edge is expected near 945 ms, inside the [2] s of SYS-020 only if that search confirms it. Q3 the order waits for the coupon result and for bench row 6; there is no date, the gate is those two results. Should the two board changes share one revision? Q4 is the second reader of the ADC claims done by the owner or by a goldfish?

## 8. Rollout / rollback and traceability

IDs: **amended** HW-021, HW-003, SW-005, SW-007, SW-009 (SYS-020 text unchanged); **new** ADR-0041, RV-042, RISK-067 (CC reading error of the ADC), and the reserved test cases of the three plans: software TC-112 (`cc_sense`), TC-113 (`cc_sense_zephyr` and `power_cap` changes), TC-114 (plan 32 inversion); hardware TC-335 (ADC bench, row 6), TC-336 (advertisement and faults, rows 7 and 8), TC-337 (plan 32 edges and power-up), TC-338 (plan 33 array). RISK-042 and 044 close by removal; RISK-049 depends on gate G2; RISK-003 and RISK-025 are re-scored by the owner. Rollback: before the copper step, drop the plan (nothing in `hw/` or `sw/` changed); after, the previous revision files are in git and option 0 stays a clean revert of the H1 commit. CHANGELOG entry at S1 and at H3.

## Annex A -- text for the owner to approve (drafts; not yet applied to the requirements)

- **HW-021 statement (new):** "The board shall give the processor, on two ADC inputs, the voltage of each CC line of the USB-C input, through a series resistor of at least 2 kohm and a filter capacitor of at least 100 nF, with a 5.1 kohm +-1 % pull-down on each CC line, so that the firmware can decide whether the source advertises 1.5 A or more (CC above [0.655] V). A third logic level, low while the load switch reports a fault, stays as in ADR-0036."
- **HW-021 criteria (new):** (1) kept (0.55 V default, 0.75 V 1.5 A or more, band 0.61 to 0.70 V free), now measured at the processor pin as ADC reading within 30 mV. (2) and (3) removed with the IC and the hold-off (the firmware debounce is SW-005). (4) rows with U5, U10, U1, U2, R26, R27 removed; rows kept: FAULT_N low, 3V3 absent with VBUS present, Rd open, Rs open, CC to 5.5 V. (6) removed. (8) kept: cable unplugged, all levels DEFAULT or NONE.
- **SW-009:** "read GATE_OK_RB" becomes "read FAULT_N"; "treat CC_OK_1A5 valid only while GATE_OK_RB high" becomes "treat the CC level as valid only after `cc_sense` has a valid reading".

- **SW-007 (option C; draft, owner choice 2026-12-21; not applied):**
  - *Statement, added after the list of events:* "A fall of the advertised-current level from 1.5 A or more to default or to no reading is an event only if the cap in force was above DEFAULT at the moment of the fall. The moment of the fall is the debounced transition of `cc_sense` out of 1.5 A or more; the firmware tests the cap before it sets the cap to DEFAULT. A fall while the cap is at DEFAULT is not an event. Each such fall is counted once."
  - *Criterion (4), replaced:* "Not counted: a reset with the readback low at the first read; a reset with the retained flag set; a fall while the cap is at DEFAULT; a change of the advertisement that does not leave 1.5 A or more (none to default, default to 1.5 A); a power-on reset (it clears the store)."
  - *Criterion (3), add:* "a fall counted under the statement of this amendment".
  - *Acceptance criteria to add (fake clock, TC-107 cases (i) and (j)):* (c1) the source advertises default; plug and unplug ten times within ten minutes: no event, cap DEFAULT, no lock. (c2) the source advertises 1.5 A; the cap is raised after six equal reads; the source is unplugged: one event, the back-off of [60] s starts. (c3) three raise-then-unplug cycles within [10] min, each with the cap raised first: lock, kept until a power-on reset. (c4) an unplug inside the six-read window, before the cap is raised: not counted. (c5) a wobble that takes the level out of 1.5 A or more with the cap raised: one event per fall, so three wobbles lock.
  - *Not run:* no firmware; the debounce time and the six-read window are the values of SW-005 and section 4.2.

## Annex B -- the rest of the text to approve and the test mapping (drafts)

- **HW-003:** "A CC detection IC (TUSB321 ...)" and "the same outputs go to the gate" are replaced by: "two 5.1 kohm +-1 % pull-down resistors on CC1 and CC2; the CC voltages are read by the processor (HW-021)".
- **SW-005:** the count of six equal reads stays; the input is the `cc_sense` level; the raise bound is measured from the first valid reading (section 4.2).
- **TC mapping.** TC-219 rows that stay: R_ILIM1 measurement, FAULT_N, 3V3 absent with VBUS present, cable unplugged. Rows that go are those that check the hold-off, U1, U2, U5, R26 and R27; they are mapped by content against the current TC-219 table at S1, not by number (the first draft named rows 1, 5 and 7, which are limit and reverse-current rows that stay). New rows: ADC bench check (section 6 row 6), source advertisement test (row 7), CC fault injection (row 8). Final row numbers are written at S1.
- **Risks:** RISK-042, 044, 049 closed by removal; RISK-003 and RISK-025 re-scored by the owner; new risk "CC reading error of the ADC (drift, noise)" opened with row 6 as its test.

## 9. Gates before approval and before copper (added after round 1)

| Gate | Condition | Who |
|---|---|---|
| G1 | The owner re-scores RISK-003 and RISK-025 on the basis that the ADC is the only sensor and a misread can overload a default source (A2). | owner |
| G2 | The owner chooses option 2 (U5 removed, VBUS-dip detection dropped, RISK-049 accepted as residual) or option 5 (U5, R26, R27, C1 kept; USD 9.21 saving). | owner |
| G3 | Bench row 6 passes on an existing board or a module with the same Rs and Cf **before** any copper change (H1 to H3). A fail means option 0. | assistant runs the analysis, the owner or a bench does the measurement; not run |
| G4 | The two cross-plan facts are closed: plan 33 is independent (this plan works with the existing U16 and stands alone), and the combined Extended-line count is produced by a BOM diff (`sourcing/`), not by this text. | assistant |
| G5 | The clause-fate table of annex C is completed from the exact clause text of HW-021, SW-005, SW-007 and SW-009 (method of the plan 13 annex). | assistant, owner approves |

**Status of the gates (2026-12-21):** G1 accepted by the owner as written. G2: option 2 chosen by the owner (U5 removed). G3 waived by the owner (no bench check before copper; the prototype is the test). G4 and G5 done by the assistant in annex D; the Extended-line count is derived, not generated, and needs the shop read at P1b. The plan stays Draft until the owner approves it.

**Increments.** Plan 31 works with the existing U16 and the existing U11; plans 32 and 33 do not depend on it, except that plan 33 is independent in what it changes (the part), while its pin-protection statement is meaningful only with plan 31's chain (J1, U16, Rd tap, Rs, Cf, pin); both statements are true. H1 is split per plan so that a stop in plan 32 or 33 does not block this plan. **If bench row 6 fails after copper is ordered, the cost is a new revision of every plan that shared the hand-routing pass**; that is why G3 comes before copper.

## Annex C -- round 1 findings and resolutions (2026-12-21)

Five reviewers read this plan (safety, testability, integration; plus the comprehension pass). Claims were checked against the repo before the plan changed. "Fixed" means the plan text above changed.

| Finding | Resolution |
|---|---|
| Safety 1 A2 overstates the backstop | Fixed (A2 rewritten; gate G1). |
| Safety 2 and 3, integration 1: loss of the supply-valid qualifier and of VBUS-dip detection | Fixed as gap G2 (section 4.2); option 5 added; RISK-049 no longer "closed by removal"; owner gate G2. |
| Safety 4, integration, testability 8: `ADC_GAIN_1` is not necessarily ATTEN1 | Fixed (section 4.2: look up the mapping in the pinned Zephyr, assert it in a test). Not yet looked up: **unverified** until S2. |
| Safety 5, testability 11: source windows, Rd tolerance, ground shift | Partly fixed: A8 and S1 add Rd tolerance, ground shift and hysteresis to the script; the Rp windows for 56k/22k/10k to 5 V and 36k/12k/4.7k to 3.3 V are computed at S1. The margin is **not** restated until then. |
| Safety 6, testability 7, integration: pin current with 3V3 absent | Fixed as a computation at S1 and bench row 8; the ESP32-C3 datasheet has no GPIO absolute maximum (Table 5-1), so the pass value [0.3] V on 3V3 is a proposal for the owner. |
| Safety 7, testability 10: timing claim | Fixed: Q2 now states the expectation near 945 ms and requires the exhaustive search at S1; not a "below 1 s" claim. |
| Safety 8: undecided band | Fixed: no `undecided_ms`; DEFAULT at once, count restarts. |
| Safety 9, testability 12: orientation and row 7/8 criteria | Fixed: decision table, start event, trial count, "not damaged" defined. |
| Safety 11, testability 17: plan 27 D1 and ADR-0009 reasons | Fixed in section 2 challenge (a): ADR-0009 option A and its replacement by ADR-0016 are now quoted and answered; the calibration answer depends on the unverified A3. |
| Safety 12: GPIO10 pull rule conflict | Open: S3 resolves the conflict between SW-009 (pull-down) and the overlay (no pull) and writes the pin rule for GPIO3 (ADC, no pull), GPIO6 (input, pull-down) and GPIO1 and GPIO4 (reserved, input). |
| Safety 13: hold-off dropped | Fixed: Q2 gives a recommendation; HW-021 (3) fate in annex C table below. |
| Safety 15: regulatory check | Fixed: step P2b below. |
| Testability 1 (**confirmed in the repo**): GPIO1 is reserved for HW-011 | Fixed: CC2 moves to GPIO3 (ADC1_CH3); A7 rewritten. |
| Testability 2: TC-219 row numbers wrong | Fixed: rows are mapped by content at S1. |
| Testability 3 and 4: bench criterion looser than the analysis; wrong test points | Fixed: row 6 criterion is the budget (12.2 mV plus DMM uncertainty); points 0.61, 0.655, 0.70 V; LED ring and radio on; sample size limit stated. |
| Testability 5, integration: R24, R25, R28, TP9, VBUS_IC | Fixed (**confirmed in the repo**: R24 and R25 are the 100 ohm CC series resistors, R28 sits beside R1, `VBUS_IC` feeds U7); H1 list corrected; `VBUS_IC` stays. |
| Testability 6: requirement text consistency | Closed 2026-12-21 in annex D (gate G5): the clause-fate table is there, with four owner points. Rows already known: HW-021 (1) kept; (2) PORT pin dropped; (3) hold-off dropped; (4) rows with U1, U2, U5, R26, R27 dropped, others kept; (5) input rating at every power-on order kept, with the 3V3-absent row; (6) slow ramp changed to bench row 8; (7) six equal reads kept; (8) unplug kept; D72 rows (U16 short, open) kept. The same method is applied to SW-005, SW-007 and SW-009 at S1. The rationale "An unpowered IC reads as 1.5 A or more" is replaced. |
| Testability 9: sampler not tested | Fixed: row 8b. |
| Testability 13, integration: counts and Extended claims | Fixed: counts now 18 removed (U1, U2, U5, R1, R6, R21, R23, R24, R25, R26, R27, R28, R29, C1, C33, C34, DZ1, R_SU1) and 6 added; the Extended-line count comes from a BOM diff (G4). |
| Testability 14: IDs | Fixed: RISK-067, TC-112 to TC-114 and TC-335 to TC-338 reserved here and used by plans 32 and 33 (section 8). SYS-020 (5) and SW-005 (4) figures change with the hold-off; the figures are re-derived at S1. |
| Integration: C14663 vs C1525, no AVL records | Fixed: 0402 C1525; AVL records for the two new resistor values at H2, order numbers at P1b. |
| Integration: radio not in `prj.conf` | Fixed in row 6: test firmware enables the radio. |
| Integration: combined power budget | Fixed: P3 combined. |
| Testability 18: NFR figures and spoofing | Open: the CPU duty is computed at S1; a note in the threat model says a hostile source can choose any CC level, bounded by HW-020 and the cap. |

**P2b (added):** run the `regulatory-check` skill on the removal of a Safety-category requirement text (HW-021), update the compliance matrix row for USB-C sink behaviour, and add the technical-file entry; not run.


## Annex D -- gates G4 and G5 (assistant, 2026-12-21)

Method: G4 counts the Extended lines from the dated fee snapshot and the H1 list of section 5, not from this text alone; a generated BOM diff (`fab.sh`, `sourcing_check.py`) is still to be run before approval. G5 goes through the exact clause text of HW-021, SW-005, SW-007 and SW-009, with the approved amendments folded in, under option 2.

### D.1 G4a: Extended-line count

Base: 16 Extended lines after swap D6 (`docs/journal/2026-12-21-handoff-fee-free-redesign.md`; list in `sourcing/snapshots/jlcpcb-fees-2026-12-20.md`): R_ILIM1, R22, C1, U11, U2, R21, R26, SW1, U9, U8, U16, U7, U5, U1, J1, LED.

| Step | Extended lines | Fee (USD, 3.07 each) |
|---|---|---|
| Now (after D6) | 16 | 49.12 |
| Plan 31 H1 removes U1, U2, U5, R21, R26, C1 (the only Extended lines in its removal list; R29 and TVS1 were already swapped in D5) | minus 6 | |
| Plan 31 H1 adds R_RD1 and R_RD2 (5.1 k, one line), R_CS1 and R_CS2 (2.2 k, one line), C_CF1 and C_CF2 (100 nF 0402, C1525, a Basic line already in the BOM) | 0 to plus 2 (the two resistor lines; shop class not read, P1b) | |
| **Plan 31 result** | **10 to 12** | **30.70 to 36.84** |

Plans 32 and 33 are not decided. If plan 32 option B is chosen, U11 goes (minus 1). If plan 33 option C is chosen, U16 goes to SRV05-4, which the plan records as Promotional (minus 1, no fee). Combined: **8 to 10** Extended lines.

The plan's claim that the six added parts are Basic (section 4.3) is not yet read from the shop. It stays open until P1b.

### D.2 G4b: independence of plan 33

- Plan 31 does not depend on plan 33: U16 stays, and plan 31 stands alone (plan 33, C6 and item 10).
- Plan 33 depends on plan 31 only for its pin-protection statement. Its P2 must analyse both cases (with plan 31, and with the existing TUSB321). That analysis is not run.
- Both plans change the nets CC1 and CC2 (plan 31 places Rd and Rs; plan 33 places the array ahead of them). They are one revision and one hand-routing pass (section 7, row "One revision for three plans").

### D.3 G5: clause-fate table

Key: **Kept** = the same requirement under option 2; **Changed** = the text changes (the reason is given); **Dropped** = the clause is removed with its part or signal; **New** = a clause added.

**HW-021 (Safety; Statement, rationale, criteria 1 to 8)**

| Clause | Fate | Reason |
|---|---|---|
| Statement: level from the CC IC, and a supply-valid readback | Changed | Level from the ADC on GPIO0 and GPIO3; the supply-valid readback is dropped with U5. |
| Rationale: IC as the only sensor; unpowered IC reads 1.5 A | Changed | The unpowered-IC fault class goes with U1; the rationale is rewritten (A2). |
| (1) 0.55 V default, 0.75 V 1.5 A; no value between 0.61 and 0.70 V | Changed | Thresholds are ADC values: 655 mV split, undecided band 610 to 700 mV (section 4.2). |
| (2) PORT pin not connected | Dropped | U1 is removed. |
| (3) hold-off of 200 to 600 ms on the supply-valid level | Dropped | Replaced by the cc_sense debounce of 150 ms, which needs the owner's decision (section 7, Q2). |
| (4) IC unpowered; OUT1 stuck low or high; R1 and R28 open; U5 stuck; C1 open or short; IC supply 4.0 to 4.5 V; R26 or R27 open; U10 stuck high; R6 or R8 open with U5 missing | Dropped | Each row names a part that is removed. |
| (4) FAULT_N low (supply-valid falls) | Changed | FAULT_N stays on GPIO10; the cap goes to DEFAULT (SW-009 (3)). |
| (4) VBUS dip with 3V3 up (supply-valid falls) | Dropped | Gap G2: no sag detection under option 2; RISK-049 becomes an accepted residual. |
| (4) 3V3 absent with VBUS present | Changed | Replaced by the clamp-current check of section 4.1 and row 8 of section 6. |
| (4) R8 open | Kept | R8 stays as the FAULT_N pull-up. |
| (5) both levels at or below the processor input rating at every power-on order | Changed | The rating is not in the datasheet (Table 5-1); row 8 with the owner's proposed [0.3] V. |
| (6) slow ramp 3.5 to 5 V; sag to 4.2 and 4.4 V; supply-valid stays low | Changed | Replaced by row 8: DEFAULT or NONE, `valid = false` until settled. |
| (7) change of advertisement and cable wobble; no raise before six equal reads | Kept | Six reads (SW-005) count the cc_sense output. |
| (8) unplug: decay of VBUS_IC, +5V, 3V3 and FAULT_N recorded | Changed | Record only; VBUS_IC stays. |

**SW-005 (Safety; statement, criteria 1 to 4, rationale, amendments)**

| Clause | Fate | Reason |
|---|---|---|
| Statement: start at DEFAULT | Kept | |
| Statement: read every [100] ms | Changed | Source is cc_sense, not the CC input. |
| Statement: count only while GATE_OK_RB is high; restart when it goes low | Changed | The readback changes (open point 1). |
| Statement: [6] consecutive equal counted reads; no higher than the table | Kept | |
| (1) step within [700] ms of the rising edge of HOLD_OK_RB | Changed | The reference edge is the first valid cc_sense reading; the bound is re-derived at S1. |
| (2) falling edge of HOLD_OK_RB: select outputs low, new count | Changed | No select outputs; a fall of GATE_OK_RB sets DEFAULT (2026-12-05 amendment). |
| (3) table: default or HOLD_OK low gives step 1; 1.5 A and 3 A give step 2 until TC-213 | Changed | The CC_OK_1A5 input is replaced by the cc_sense level; 3 A is not distinguished from 1.5 A (the ADC saturates above it). |
| (4) unknown state: HOLD_OK low; EN2 or EN3 readbacks | Changed | The HOLD_OK term goes. The EN readbacks were already removed by the 2026-12-05 amendment. Under plan 31 an invalid cc_sense or an ADC error gives DEFAULT. |
| (4) read period change: count stays, [700] ms recomputed | Kept | `read_period_ms` stays a configuration field. |
| Rationale: hardware gate (ADR-0016) independent of firmware faults | Changed | The gate was removed by ADR-0030; under option 2 the only hardware input is FAULT_N (A2). |
| 2026-11-05 to 2026-12-16 amendments (folded text) | Kept | Where they do not name HOLD_OK, GATE_OK, CC_OK_1A5, EN2, EN3 or GPIO6; otherwise changed as above. |
| Verified by TC-105 | Changed | Re-scoped to the cc_sense path. |

**SW-007 (Reliability; statement, criteria 1 to 7, amendments)**

| Clause | Fate | Reason |
|---|---|---|
| Statement: events are brown-out, watchdog, store not valid, fall of GATE_OK_RB above DEFAULT | Changed | The fall is that of FAULT_N, or the CC leaving the level (open point 2). |
| Statement: DEFAULT for [60] s; lock after [3] events in [10] min | Kept | |
| Statement: not counted: GATE_OK_RB low at first read; retained flag | Changed | The readback changes (open point 1). |
| Statement: retained flag cleared when GATE_OK_RB reads high | Changed | As above. |
| Statement: elapsed time survives a reset; `power_cap_locked` and a log line | Kept | |
| (1) forced brown-out: DEFAULT for [60] s | Kept | |
| (2) after [3] events, DEFAULT until a power-on reset | Kept | |
| (3) counted: brown-out, watchdog, fall of GATE_OK_RB above DEFAULT (three edges), store not valid | Changed | The sag event is dropped with U5 (gap G2). |
| (4) not counted: GATE_OK_RB low at first read; retained flag; fall at DEFAULT; CC edge; power-on reset | Changed | Conflicts with section 4.2 (open point 2). |
| (5) elapsed time on a fake clock restart (TC-107 h) | Kept | |
| (6) lock indication visible at DEFAULT; log | Kept | Not verified by this requirement, as before. |
| (7) prototype: retained store survives a forced brown-out | Kept | Not measured before the prototype exists (G3 waived). |
| 2026-12-05 items (2) and (3) | Changed | Fall of GATE_OK_RB becomes the FAULT_N fall or the CC leaving the level. |
| 2026-12-05 items (7) and (9) | Kept | |

**SW-009 (Safety; statement, criteria 1 to 9, amendments)**

| Clause | Fate | Reason |
|---|---|---|
| Statement: read GATE_OK_RB and CC_OK_1A5 | Changed | CC_OK_1A5 is replaced by cc_sense; GATE_OK_RB is FAULT_N alone (open point 1). |
| Statement: DEFAULT within [100] ms of a fall of GATE_OK_RB | Changed | Signal changes; the [100] ms bound is kept. |
| Statement: reset with GATE_OK_RB low or retained flag not counted | Changed | Signal changes. |
| Statement: CC_OK valid only while GATE_OK_RB high | Changed | Replaced by the cc_sense validity rule (sampler run for one debounce period; no ADC error). |
| Statement: DEFAULT while inputs are not valid | Kept | |
| Statement: GPIO0 and GPIO6 inputs, GPIO0 no pull; GPIO3, GPIO10, GPIO20, GPIO21 inputs with pull-down | Changed | GPIO0 and GPIO3 are ADC inputs with no pull (section 4.2, test 4); GPIO6 is free; GPIO10 pull-down conflict is open (annex C, safety 12). |
| Statement: console on USB-Serial-JTAG; uart0 not enabled; processor reset after gate closure expected | Kept | |
| (1) DEFAULT within [100] ms of a fall of GATE_OK_RB (latch 1 ms and loop 50 ms) | Changed | Signal changes; bound kept. |
| (2) GATE_OK_RB low with CC_OK_1A5 high gives DEFAULT | Changed | CC_OK_1A5 removed; GATE_OK_RB low gives DEFAULT. |
| (3) gate open, forced FAULT_N low: DEFAULT within [100] ms, one event | Kept | FAULT_N unchanged. |
| (4) reset with GATE_OK_RB low at first read, or retained flag, not counted | Changed | Signal changes. |
| (5) inputs not valid until GPIO0 and GPIO6 are configured (`GPIO_INPUT` only) | Changed | GPIO0 and GPIO3 are configured as ADC; GPIO6 is not configured. |
| (6) build configuration (console, uart0, Kconfig) | Kept | |
| (7) prototype: IO_MUX of GPIO0 and GPIO6 | Changed | GPIO0 and GPIO3. |
| (8) four unused pins read back as inputs with pull-down | Changed | GPIO3 is an ADC pin; the set is re-derived at S3. |
| (9) bench record: rail fall after a VBUS dip | Changed | VBUS dip detection is dropped (gap G2); the rail record stays as a record only. |
| 2026-12-05 items (1) to (14) | Changed or Kept | Items that name HOLD_OK, EN2, EN3 or GPIO6 change; item (12), GPIO0 as input without pull, is kept. |
| 2026-12-16 ADR-0036: GATE_OK_RB = HOLD_OK AND FAULT_N; GPIO0, GPIO6, GPIO10 inputs | Changed | HOLD_OK is gone, so GATE_OK_RB = FAULT_N; GPIO6 is free; GPIO10 is kept. Needs ADR-0041. |

### D.4 Open points for the owner (found in G5)

**Owner, 2026-12-21: "accept all consequences" of option 2.** This accepts point 1 below (GATE_OK_RB = FAULT_N alone) and the residual RISK-049 (gap G2). Point 2 is a choice, not a consequence. **Owner choice 2026-12-21, option C:** a fall of the cable message counts toward the SW-007 lock only when the board had raised its power cap above DEFAULT before the fall. The wording of SW-007 (criterion 4 and the statement) must be drafted as an amendment and approved by the owner. Points 3 to 5 are assistant work, not decisions.


1. **GATE_OK_RB under option 2.** U5 is removed, so the gate readback is FAULT_N alone. ADR-0036 defined it as HOLD_OK AND FAULT_N. The owner must accept the new definition in ADR-0041.
2. **CC leaving the level.** SW-007 says a CC edge is not counted toward the lock. Section 4.2 names the CC leaving the level as a path to DEFAULT. The owner decides whether it counts.
3. **GPIO10 pull.** SW-009 says pull-down; the overlay says no pull (annex C, safety 12). S3 resolves it.
4. **HW-021 is Safety.** The regulatory check (P2b) is still to run.
5. **Timing bounds** of SW-005 (1) and SW-009 (1) are re-derived at S1. This annex does not claim them.
