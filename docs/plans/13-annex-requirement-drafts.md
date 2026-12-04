# 13 annex -- Draft requirement texts, clause fates, test cases and impact list

- **Status:** Draft 3 (assistant, 2026-12-04). **Not approved.** Nothing in this file edits an Approved text. Bracketed values are open until S1 or a measurement fixes them. Draft 3 follows the owner answers of 2026-12-04 (plan section 7): the content-aware limiter changes A.2 and A.13, the rest changes wording only. Plan: `docs/plans/13-no-hardware-current-gate.md`.
- **Reading rule.** "Fate" is one of Kept (same meaning), Changed (new wording, reason given), Dropped (reason given). Names: GATE_OK_RB is the supply-valid readback that SW-005 to SW-009 call HOLD_OK_RB; a "cap" is the LED current budget of a power level (DEFAULT, HIGH_LOCKED, HIGH).
- **Owner words** cited as O-0 and A-1 to A-7 are in `docs/journal/2026-12-03-owner-decisions-no-hardware-current-gate.md`.

## A. Draft texts and fates

### A.1 SYS-020 Power (Approved; Safety, Must; Parent NEED-003) -- replacement of statement and criteria
**Statement (Draft).** "The device shall operate from a USB-C 5 V supply and shall limit its total current by limiting LED brightness: to the default limit of [500] mA until the source advertises 1.5 A or more and the advertised value has been read stably, and then to the advertised current (at most [1500] mA) minus a margin of [10] %. Until the thermal test TC-213 allows it, the limit after a stable 1.5 A reading is the lower value HIGH_LOCKED of SW-011."
**Acceptance (Draft).** (1) With all LEDs commanded to full white the supply current stays at or below the limit that applies (bench, inline meter, development). (2) Default source, including a USB-C to USB-A cable: [500] mA. (3) Source that advertises 1.5 A: the advertised value minus the margin, after TC-213; until then HIGH_LOCKED. (4) Advertised value not readable or not valid: [500] mA. (5) The cap is raised no later than [2] s after VBUS is applied (derived worst case 1222 ms: hold-off up to 600 ms, window 500 ms, read phase). (6) On a default source a plug-in, a cable wobble and a VBUS dip of any length do not damage the board, and with the **firmware running** the current stays within the limit that applies; with the **firmware stopped** the current is bounded only by the HW-020 limit (this case is **dropped** as a 500 mA criterion). (7) A processor reset after GATE_OK_RB has fallen is allowed. (8) After every reset the firmware starts at DEFAULT. (9) At a constant advertised value and a constant load the device does not reset.
| Old clause | Fate | Reason |
|------------|------|--------|
| three input current limits, steps 1 to 3, 623 mA, 850 to 1150 mA, 1366 to 1577 mA | Dropped | no limit steps in hardware (O-0, A-2) |
| 500 mA default; advertised value minus 10 % | Kept | |
| full white stays within the limit that applies | Changed | guaranteed by firmware, measured on the bench |
| not readable gives 500 mA | Changed | "not readable" becomes "not valid" (GATE_OK_RB low), testable |
| raise within [2] s of connection | Kept | worst case unchanged because U5 stays |
| default source, firmware running or stopped, limit that applies | Changed | "stopped" is bounded by HW-020 only; the owner accepted the loss of the bound on 2026-12-04 (plan answer 1); this text still needs the owner's approval (plan Q10) |
| reset after the gate has closed is allowed | Changed | after GATE_OK_RB falls |
| after every reset the lowest step | Changed | DEFAULT cap |
| constant value and load, no reset | Kept | |
| HW-013 sets maximum below step 3: step 2, measured in TC-210 | Changed | HIGH_LOCKED until TC-213; TC-210 is withdrawn |
| amendments A, B and C | Dropped as text | their facts stay in git history and in `analysis-sw005-holdoff-timing.md` |

### A.2 SYS-001 Status indicator ring (Approved) -- rationale sentence and basis
Replace "on a source that advertises 1.5 A the limiter does not dim" by "the limiter reduces a frame only when its estimated current exceeds the budget of the power level (SYS-020, SW-011): then all channels of the frame are scaled by the same factor; a frame that fits is shown unchanged". Replace the basis "36 LEDs at full white are [540] mA, working value from 15 mA per LED" by the S1 value (12 mA per channel typical, about 1296 mA for full white and about 432 mA for one colour, unverified). Add: if the S1 budget at the default level is at or below the dark current of the ring, the ring shows no status on a default source and the owner decides what the product does then (the tripwire, plan section 7). Fate: the 256 levels per channel stay. **The luminous-intensity figure (working value 1600 mcd for the ring) and the 2 m colour criterion are checked with the status frames of the product (single-colour arcs), not only with white.** At the DEFAULT level a solid single-colour ring is about 2.4 to 10.7 % of full and the figure cannot be met: SYS-001 gets one value per power level from S1, or the owner gives an explicit exception for the default source, decided with the S1 numbers (the owner chose the limiter on 2026-12-04, not an exception).

### A.3 HW-010 Hardware current limit on the USB input (Approved; Safety, Must) -- Withdrawn, replaced by HW-020 and HW-021
| Old clause | Fate | Carried to |
|------------|------|------------|
| limit [500] mA at power-up, raised by the firmware in steps | Dropped | owner decision (A-2) |
| 623 mA bound with firmware held in reset, also with a short on the LED supply | **Dropped** | HW-020 states the new bound; owner answer 1 of 2026-12-04 |
| steps 2 and 3 limits (850 to 1150 mA; 1366 to 1577 mA), firmware value 1350 mA | Dropped | HW-020 single limit; the 1350 mA budget lives in SW-011 |
| raise only while the IC reports 1.5 A and the hold-off has expired | Changed | firmware raises only on GATE_OK_RB and the stable level (SW-005) |
| hold-off 200 to 600 ms after the IC supply is valid, restarts after loss of supply | Kept | HW-021 |
| fault injection table: IC unpowered, IC output shorted high and low, gate input open | Changed | HW-021 and TC-219 rows (select MOSFET and stuck AND output vanish with the parts) |
| readback inputs of the hold-off state and of each enable, at levels the processor accepts | Changed | HW-021: one readback (GATE_OK_RB); EN2 and EN3 readbacks dropped with the parts |
| over-temperature and short-circuit behaviour of the limit part in `hw/datasheets/`; added voltage drop and cost within SYS-021 | Kept | HW-020 |
| not covered: IC fault (RISK-042), stuck gate output and shorted select MOSFET (RISK-029), non-compliant cable, hung firmware | Changed | RISK-029 closes by removal; the others are now uncovered by any hardware; plan risks 1 and 3 |

### A.4 HW-020 Load switch with soft-start and one fixed limit (new, Draft)
- **Statement:** "The board shall take VBUS through a load switch with soft-start and reverse-current blocking whose single overcurrent limit is at least [1.47] A and at most [1.70] A over the full temperature range, including the tolerance of the set resistor."
- **Rationale:** O-0, A-2. The minimum is above the 1350 mA budget of a 1.5 A source (margin 9 %); the maximum is the fault current a firmware fault can draw, 13 % above 1.5 A and inside the owner's tolerance of 20 % above 1.5 A (1.8 A; plan answer 3, reading (ii)). The independent 623 mA bound of HW-010 is dropped on purpose (owner answer 1 of 2026-12-04, plan section 7). This switch bounds the source against a short and a thermal fault only; it is not a safeguard against a firmware fault on a default source.
- **Parent:** SYS-020. **Category:** Safety. **Regulatory:** EN 62368-1 *(verify)*. **Priority:** Must. **Verification method:** Test, Analysis. **Verified by:** TC-219 (bench) and the S1 report `power-budget-no-gate.md` (analysis, criterion 1). **Status:** Draft.
- **Acceptance criteria (Draft):** (1) Analysis (S1 report): the limit computed from the ADR-0010 E3 equations with a **0.1 % set resistor of at most 50 ppm/K** (R_ILIM1 16.2 kohm: 1482 to 1684 mA) is inside the bracket over -40 to 105 degC; a 1 % resistor with 100 ppm/K (1463 to 1705 mA) is not. (2) Bench: three boards at 25 degC measure a limit inside the bracket. (3) Soft-start: the rise time measured on the board is recorded (the datasheet range of 1.1 to 1.5 ms is for VIN 6.5 V, 1 uF and 100 ohm and is not a board criterion); the attach inrush is the one of HW-014 and TC-215 (at most 10 uF at the device end, evidence F7 and F8). (4) Reverse current: with +5V at 5.0 V and VBUS_IC at 0 V the reverse current is at most [value from the TPS2553 datasheet; S0 reads it, it was not read for this plan]. (5) Short on the LED supply: the input current stays at or below the bracket maximum, the switch thermal-cycles and recovers when the short is removed, for [10] cycles without damage. (6) Documented, not a pass criterion: with the firmware stopped the current is bounded only by this limit.

### A.5 HW-021 Advertised-current level and supply-valid readback (new, Draft)
- **Statement:** "The board shall give the processor the advertised-current level of the source (default, or 1.5 A and more) as one logic level, and a second logic level that is high only while the CC detection IC supply has been valid for the hold-off time and the load switch reports no fault."
- **Rationale:** the CC IC is the only sensor (A-3, A-4). An unpowered IC reads as "1.5 A or more" through the inverting stage, so the level is valid only while the second signal is high (RISK-042, RISK-044, RISK-049). The owner kept U5 and U10 on 2026-12-04 (plan answer 2, option B); without them the second part of the statement and criteria (3) to (5) would go and the variant would be "unreadable gives default" with no test (option B', not chosen).
- **Parent:** SYS-020. **Category:** Safety. **Regulatory:** EN 62368-1 *(verify)*. **Priority:** Must. **Verification method:** Test. **Verified by:** TC-219. **Status:** Draft.
- **Acceptance criteria (Draft):** (1) With the CC voltage held at 0.55 V the level reads default; at 0.75 V it reads "1.5 A or more"; between 0.61 V and 0.70 V no value is required (band edges from `cc-ic-datasheet-evidence.md`, item 4). (2) PORT pin not connected (an assembly fault; the board ties PORT to GND): the behaviour of item 7 of that file is recorded; it can be tested only on a reworked board. (3) Hold-off: after the IC supply is valid the supply-valid level stays low for at least [200] ms and at most [600] ms, also when OUT1 is forced low in that time, and restarts after every loss of the IC supply (kept from HW-010). (4) Fault injection, each with the expected firmware result: IC unpowered with 3V3 up (level reads high, supply-valid low, so DEFAULT); OUT1 stuck low (reads "1.5 A", **not detectable**, RISK-042); OUT1 stuck high (default, safe); R1 open with R28 present (OUT1 stays high); R1 and R28 open (recorded, no pass value); VBUS dip with 3V3 up (supply-valid falls); FAULT_N low (supply-valid falls). (5) Both levels stay at or below the processor input rating at every power-on order (kept from HW-010).

### A.6 HW-003, HW-013 (Approved), HW-014, HW-015 (Draft), and notes in HW-006, HW-012, HW-017
| Text | Fate | Detail |
|------|------|--------|
| HW-003 "IC outputs to the processor and to the gate of HW-010" | Changed | "to the processor" |
| HW-003 rated for at least [1500] mA | Changed | rated for at least the HW-020 maximum ([1.70] A); `pcb_power_check.py` `RING_CURRENT_A` (1.577) and the track and connector check re-run at that value (S1, S4) |
| HW-013 run at the maximum limit "1577 mA, hung firmware" | Changed | run at the HW-020 maximum; closed-housing test also at HIGH_LOCKED and HIGH; the result of TC-213 unlocks HIGH |
| HW-014 bound on the 100 uF bulk capacitance derived at the 504 mA step-1 limit | Changed | re-derived at the HW-020 minimum limit (S1, `bulk_cap_bounds.py`) |
| HW-015 references to the TMUX supplies C24, C25 and "step" limits | Changed | C24, C25 removed; step wording replaced |
| HW-006 ties GPIO20 and GPIO21 to the readbacks | Changed | the pins are unconnected; the console rule stays (SW-009) |
| HW-012 and HW-017 name TC-210 or the gate parts (HW-017: "TC-210 results are unchanged") | Changed | links to TC-210 move to TC-219; no link to a Withdrawn test case remains |

### A.7 SW-005 (Approved; Safety, Must) -- raise the cap only after a stable level
**Statement (Draft):** "The firmware shall start at the DEFAULT cap. It shall read the advertised-current input every [100] ms, shall count a read only while GATE_OK_RB is high, and shall restart the count on any change of a read or when GATE_OK_RB goes low. It shall select a higher cap only after at least [6] consecutive equal reads, and shall select the cap of the value table, no higher."
| Old clause | Fate | Reason |
|------------|------|--------|
| start at the lowest step | Changed | DEFAULT cap |
| read every [100] ms; count only while HOLD_OK_RB high; restart on change or when it goes low | Kept | |
| at least [6] consecutive equal reads ([500] ms derived) | Kept | the count is normative |
| (1) selected within [700] ms of the rising edge of HOLD_OK_RB | Kept | derived sum 612 ms |
| (2) after every falling edge the select outputs go low and a new count starts | Changed | "the cap goes to DEFAULT"; no select outputs |
| (3) table: default or HOLD_OK_RB low gives step 1; 1.5 A and 3 A give step 2 until TC-213, then step 3 by a documented table change | Changed | DEFAULT; HIGH_LOCKED until TC-213; HIGH by a documented change |
| (4) unknown state: HOLD_OK_RB low; EN2 or EN3 high with its select low; EN2 and EN3 both high | Changed | only "GATE_OK_RB low" remains; EN readbacks and selects are removed |
| "Draft 1 clause: at least [500] ms after power-up" | not in the Approved text | not added (plan section 4) |
Verified by TC-105 (wording changed).

### A.8 SW-006 (Approved; Safety, Must) -- lower the cap on a fall
**Statement (Draft):** "The firmware shall lower the cap to DEFAULT within [100] ms of an edge away from 'advertised 1.5 A or more' on CC_OK_1A5 or of a falling edge on GATE_OK_RB, measured from the edge at the processor pin to the cap in force at the LED output, and shall read the advertised-current input at least every [100] ms during operation."
| Old clause | Fate | Reason |
|------------|------|--------|
| read at least every [100] ms | Kept | |
| reduce the LED current within [50] ms of the stable value falling or of an EN readback falling | Changed | [100] ms (owner A-5), from the edge at the pin with an edge-triggered latch (as SW-009); the EN readbacks are removed; [50] ms had no derivation; the end-to-end time from the source step adds the IC debounce (133 ms typical, no maximum) and is reported, not a pass value |
| set the select output low after that | Dropped | no select output |
| 5 V rail stays above [4.5] V during the change | Kept | bench criterion (HW-004) |
| "+20 %" (A-5) | Dropped in the text | plan A3, reading (ii) (answer 3): the 20 % is the limit tolerance of HW-020 (at most 1.8 A), the 100 ms is the firmware reaction |
Verified by TC-106.

### A.9 SW-007 (Approved; Reliability, Should) -- back-off after a brown-out reset
| Old clause | Fate | Reason |
|------------|------|--------|
| after a brown-out reset start at the lowest step | Changed | DEFAULT cap |
| no raise for [60] s | Kept | (Draft 1 dropped it by mistake) |
| after [3] brown-out resets in [10] min stay at the lowest step until the next power-up and show it on the LEDs | Changed | DEFAULT cap; window [10] min = [600] s; **the lock does not catch a source that shuts off cleanly** (a power-on reset clears it); the indication pattern must be visible at the DEFAULT cap, defined with the user documentation |
| a reset with GATE_OK_RB low at the first read, or with the retained flag set, is not counted; flag cleared when GATE_OK_RB is high and the hold-off has ended | Kept | U5 stays |
| elapsed time or stamp survives a reset | Kept | |
| a watchdog reset counts like a brown-out reset | Kept | |
| retention of the flag checked on the prototype | Kept; added to the "not run" list | not verified for brown-out or power-on reset; reset-cause API on the ESP32-C3 not shown |
Verified by TC-107.

### A.10 SW-008 (Draft) -- tolerance of CC traffic
"Step" becomes "cap": "shall not raise the cap while the input changes more often than [once] per [500] ms, and shall give DEFAULT when it does not settle within [5] s." Criteria: "the cap never exceeds the one that the true advertised value allows". Verified by TC-108 (wording changed).

### A.11 SW-009 (Approved; Safety, Must) -- follow the supply-valid state, shed load, pin and console rules
| Old clause | Fate | Reason |
|------------|------|--------|
| read the hold-off and gate-enable state back | Changed | GATE_OK_RB only; EN2 and EN3 readbacks removed |
| shed to the lowest-step budget within [X] ms of a falling edge of HOLD_OK_RB, EN2 or EN3 (edge-triggered, latency at most [1] ms, edge latched) | Changed | to the DEFAULT budget within [X] ms of a falling edge of GATE_OK_RB; [X] from TC-109 |
| do not count a brown-out during a hold-off toward SW-007 | Kept | |
| treat CC_OK as valid only while HOLD_OK_RB is high | Kept | |
| GATE_OK_RB is gate ok AND no limiter fault | Changed | supply valid AND no limiter fault (U10 stays) |
| never drive both select outputs | Dropped | no select outputs |
| GPIO20 and GPIO21 inputs without pull before reading the EN readbacks | Dropped | no readbacks; replaced below |
| **GPIO0 and GPIO6 are inputs, GPIO0 without any pull, never outputs** (ADR-0024 proposed change 2, criterion (e)) | Kept as an amendment folded in | GPIO0 is now the only level input |
| console and logs over USB-Serial-JTAG, uart0 not enabled; criteria (a) devicetree and Kconfig, (c) no UART activity on GPIO21 | Kept | HW-006 test pads were dropped, so this rule must stay |
| criterion (b) IO_MUX reads of GPIO20 and GPIO21; (d) unit test for GPIO_INPUT on the readbacks | Changed | applied to GPIO0 and GPIO6 (criterion (e)) |
| unused pins GPIO3, GPIO10, GPIO20, GPIO21 | New | configured as inputs with the internal pull-down so that they do not float, never as outputs (design choice; they are unconnected) |
Verified by TC-109.

### A.12 SW-010 (Approved; Safety) -- restart of a hung firmware returns the cap to DEFAULT
**Statement (Draft):** "The firmware shall service the hardware watchdog only from the main loop that runs the cap logic and writes the LED frames, so that a hang of that loop restarts the processor within [10] s (SYS-027) and the cap is then DEFAULT. The watchdog timeout is [8] s. A watchdog reset counts toward the back-off of SW-007."
Fate: "the loop that also drives the select outputs" Changed to the loop above; "select outputs are then low" Changed to "cap is DEFAULT"; criterion "input limit at most 623 mA until then" Dropped; ISR and timer rule Kept; the criterion "repeated forced hang (3 times in 10 min)" Kept (the lock of SW-007 applies). **The [10] s bound holds only if the LED frame loop is the loop that feeds the watchdog; until the LED driver exists it is the loop of `main.c` that runs `power_cap_step`.** During the hang the LEDs hold the last frame (ADR-0004 item 5, RISK-002). Verified by TC-110.

### A.13 SW-011 Cap table and single output point (new, Draft; Parent SYS-020; Category Safety; Priority Must; Verification Test and Analysis; Verified by TC-111)
**Statement:** "The firmware shall pass every LED frame through one output function that, when the estimated LED current of the frame exceeds the budget of the cap in force, scales all channels of the frame by the same factor so that the estimate does not exceed the budget, that sends a frame that fits unchanged, and that keeps the last requested frame and sends it again when the cap changes."
**Rationale:** ADR-0004 item 3 (the limiter is the last step before the driver); a cap that is never re-sent does nothing; owner answer 5 of 2026-12-04: a total budget, so that one LED can be bright and more LEDs reduce the total level. The estimate is a model from per-channel currents and a margin (S1); a wrong model is a failure row of the plan, and a pattern whose lit count changes changes in brightness (no smoothing).
**Acceptance (Draft):** (1) Budgets (bracketed until S1 and the owner's approval of S1): DEFAULT [S1] mA, HIGH_LOCKED [S1] mA, HIGH [S1] mA; the 10 % margin of SYS-020, the S1 spread margin and the dark current of all LEDs are included. (2) For every single-channel value 0 to 255 at every LED position with a stepped range of budgets, for the edge frames and for at least 100 000 random frames with a fixed seed, the estimated current of the sent frame is at most the available budget (budget minus the dark current of all LEDs; floor rounding). (3) A frame whose estimate fits is sent unchanged, and sending a sent frame again changes nothing. (4) A cap change sends the held request again, limited to the new budget, within [50] ms. (5) The first frame after every reset is the all-dark frame of ADR-0004 item 5 (SYS-011 defines what follows). (6) If the available budget is zero or negative every frame is all dark and the cap callback reports it. (7) Scale granularity is 1/256. (8) **Integration with the real LED driver is not verified until the driver exists; the criteria above are verified with a recording driver stub.**

## B. Test cases (Drafts; the procedures are written in S0 and S2)
- **TC-111 (new, host and `native_sim`)** verifies SW-011 only: `led_out` limiter checks (single-channel exhaustive, edge and random frames, unchanged if it fits, second pass changes nothing, dark-current case), cap change re-sends, first frame dark, the budget interface of `power_cap`, GPIO0 and GPIO6 configured as inputs only (glue suite), the time chain of SW-006 with a fake clock. **The ported gate cases below and the new `power_cap` cases (reaction within [100] ms of an edge, HIGH_LOCKED until unlock, GATE_OK_RB low with CC high gives DEFAULT, reset loop reaches the lock, torn store) are added to the procedures of TC-105 to TC-110, which are amended, not duplicated.**
- **TC-219 (new, bench)**: HW-020 criteria (1) to (6) and HW-021 criteria (1) to (5), one row per fault of A.5 item 4, with the expected firmware result, and an inline USB meter for the level currents. Not run (no hardware).
- **TC-210** (hardware limit steps): Withdrawn with HW-010; its fault rows move to TC-219. **TC-020** (system current): bench with the inline meter, both levels. **TC-105 to TC-110**: wording "step" to "cap" and the removed clauses. **TC-213** (closed-housing thermal) unchanged; it unlocks HIGH. **TC-214, TC-215**: bounds re-derived (A.6). **TC-217** (surge record) unchanged.

**Port map of `sw/app/tests/gate` (20 cases):**
| Gate case | Fate |
|-----------|------|
| `test_tc105_a_step_at_sixth_equal_read`, `_b_change_restarts_count`, `_c_gate_low_restarts_count`, `_d_edge_lowers_and_recounts`, `_e_default_never_raises` | Ported (cap instead of step) |
| `test_tc105_g_unknown_states` | Changed (only GATE_OK_RB low remains) |
| `test_tc105_h_table_step3_when_configured` | Changed (HIGH only after the unlock flag) |
| `test_tc109_readbacks_invalid_until_configured` | Changed (GATE_OK_RB invalid until GPIO6 is configured) |
| `test_tc106_budget_before_select_low`, `test_tc106_late_budget_forces_low` | **Dropped** (no select output); replaced by the reaction case |
| `test_tc107_a_backoff_blocks_raise`, `_b_three_resets_lock`, `_b_window_expires`, `_c_gate_low_not_counted`, `_d_flag_not_counted_and_cleared`, `_g_stale_flag_cleared`, `_h_elapsed_time_survives_clock_restart`, `_i_watchdog_reset_counts` | Ported |
| `test_tc109_edge_sheds_and_does_not_feed`, `test_tc110_only_service_feeds_watchdog` | Ported |
The old suite's evidence (20 of 20, mutation check 8 of 20 failing, static analysis) stays in `docs/verification/reports/sw-gate-unit-tests.md`; the successor report says what was re-run and what was not.

## C. Impact list (generated 2026-12-03; S0 and S4 regenerate it)
**Command (hardware, scripts, software):** `grep -rlE "ILIM_STEP|SEL_STEP|R_ILIM[23]|TMUX1101|R_SU14|R_SU15|DZ14|DZ15|EN2_RB|EN3_RB|gate\.c|gate_ops" hw scripts sw .github` gives **51 files**. S4 widens the pattern with `VDD_U14|VDD_U15|HOLD_OK|GATE_OK|SUP_|CC_OK` (the policy file `scripts/hwq/policy/busy-light-p1.json` is found only by that). Files that end in `.kicad_*` or `.net` change only through the generators at plan 11 S6 (CLAUDE.md rule 12).
- **Generator and tools (`hw/kicad/spike-gate/src/`):** `gen_gate.py`, `layout_full.py`, `layout_sch.py`, `pcb_full.py`, `pcb_rename.py`, `pcb_rules.py`, `route_grid.py`, `sourcing.py`.
- **Sims:** `hw/kicad/spike-gate/sim/{ilim_steps,readback_margin,gate_rework_levels,sw005_holdoff_timing}.py`; `hw/sim/scripts/{amendment2_numbers,dc_bias_caps,bulk_cap_bounds,surge_supply_pin,test_surge_supply_pin,test_dc_bias_caps,test_bulk_cap_bounds}.py` (keep the surge script and its test for U1; `bulk_cap_bounds.py` pins `R_ILIM1 = 47.0`, `dc_bias_caps.py` counts C24, C25 and C26); `hw/sim/analysis-ilim-switch-leakage.md`.
- **Tests (`hw/kicad/spike-gate/tests/`):** `test_gate_logic.py`, `test_gate_logic_full.py`, `test_ilim_steps.py`, `test_layout_full.py`, `test_lib_tables.py`, `test_pcb_finish.py`, `test_pcb_full.py`, `test_pcb_rename.py`, `test_readback_margin.py`, `test_sourcing.py`; fixtures `data/gate.net`, `data/full-r58.net`, `data/drc_*.json`, `data/board-p1-r46.kicad_pcb`. Not matched by the pattern but named by reviewers, to be checked by the wider pattern: `test_holdoff_cap.py`, `test_supervisor_options.py`, `test_sw005_holdoff_timing.py`, `test_pcb_quality.py`, `test_pcb_rules.py`, `test_pcb_sourcing.py`, `test_gate_rework_levels.py`, `test_pcb_quality.py` (line 109), `pcb_power_check.py`, `pcb_check.py`.
- **Stored boards and symbols (generator output only):** `board-p1/busy_light_spike.kicad_{sch,pcb}`, `board/busy_light_spike.kicad_{sch,pcb}`, `board*/busylight_gate.kicad_sym`, `board/README.md`.
- **Evidence and scripts:** `hw/evidence/parts/{bzx84c5v1,ilim-resistors,pesd5v0s1ba,resistors,tmux1101}.yaml` (`used_in`, at S6; the readiness pass adds `sn74lvc1g11.yaml` (U3, U4) and `sn74lvc1g125.yaml`; `tps3808g01`, `sn74lvc1g08` and `capacitors` are to be checked), `scripts/fab_check.py` (`ILIM_REFS`, `ILIM_VALUES`, `MUST_PLACE`), `scripts/tests/test_fab_check.py`, `scripts/test_check_part_evidence.py`, `scripts/tests/test_hwq_sch.py`, `scripts/hwq/policy/busy-light-p1.json`.
- **Software:** `sw/app/src/gate.c`, `gate.h`, `sw/app/tests/gate/{CMakeLists.txt,src/main.c}`, `sw/app/tests/README.md`; `scripts/ci_sw.sh` must still build `native_sim`.
- **Documents that name the gate (non-history; 35 files):** `docs/requirements/{system,hw,sw}.md`; ADR-0004, 0009, 0010, 0012, 0016, 0017, 0018, 0019, 0020, 0021, 0022, 0023, 0024, 0025; plans 04, 05, 06, 07, 08, 10, 11; `docs/process/hw-generated-design-guardrails.md`; `docs/regulatory/compliance-matrix.md`, `technical-file/INDEX.md`; `docs/risk/risk-register.md`; `docs/standards/{deviations,hw-quality-rules}.md`; `docs/verification/{p1-bring-up-procedure,test-cases-hw-mech,test-cases-sw}.md`; `README.md`, `CHANGELOG.md`. Also named by the readiness pass: HW-006, HW-012 and HW-017 inside `hw.md`, RISK-027, RISK-045, RISK-048 and RISK-051 inside the register, DEV-008 and the plan 11 deviations. Each gets a note or an amendment in S0 or S4; historical reports, reviews and journal notes are dated records and are **not** rewritten (a dated pointer is added where it prevents a wrong reading).
