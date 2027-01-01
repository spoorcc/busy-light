# Software test cases

- **Status:** Draft stubs; the procedures of TC-105, TC-106, TC-107, TC-109 and TC-110 are approved as the working procedures by the owner (2026-11-07, after RV-011); bracketed values stay open; nothing has been run

### TC-101 Input limits of the extractor and mapper

- **Verifies:** SW-001
- **Level:** Unit / integration
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SW-001
- **Automated:** TBD
- **Evidence:** TBD

### TC-102 Limit on concurrent network sessions

- **Verifies:** SW-002
- **Level:** Unit / integration
- **Procedure:** plan 36, section 6, row N10, shows only that no session blocks the frames. The frame rate and the lowest free heap need a board: `docs/verification/wifi-board-procedure.md`. `sw/app/tests/measure/` tests the code that measures.
- **Expected result / pass criteria:** see acceptance criteria of SW-002
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, simulation, where code takes no time. The frame rate is not measured)

### TC-103 Fuzz tests of external inputs

- **Verifies:** SW-003
- **Level:** Unit / integration
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SW-003
- **Automated:** TBD
- **Evidence:** TBD

### TC-104 Image confirmation and forced restart

- **Verifies:** SW-004
- **Level:** Unit / integration
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-004
- **Automated:** in part: `sw/app/tests/update_confirm` (the times of the rule), `sw/app/tests/update_job` (the main loop, the current and the restart), `sw/app/tests/net_server` and `sw/app/tests/supervision` (what the rule sees). On a board: `scripts/board_update.py --expect back`. Open: a start without Wi-Fi coverage on a board
- **Evidence:** `docs/verification/reports/update-board.md` (2027-01-01, development kit): 9 of 9 bad firmware files went back, after at most 46 s


### TC-105 Raise the current limit only after a stable reading

- **Verifies:** SW-005
- **Level:** Unit / integration, then bench with TC-203
- **Procedure:** see the procedure below
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; values in brackets are the open values of the requirement; not run):** Unit level: the injected-clock and fake-GPIO cases (a) to (g) of the proposed outline below, written as ztest cases in `sw/app/tests/` with the module under test linked on the host (native_sim). Each case lists the read sequence as a table and the expected select output at each tick. Add: (h) the value table of SW-005 criterion 3 with one CC input: CC_OK_1A5 low gives step 1, CC_OK_1A5 high gives step 2 until TC-213 allows step 3 (the middle step is the Kconfig constant `BL_ADVERT_STEP`, Proposed amendment of SW-005); (i) a changed read period of [50] ms keeps the count at [6]; (j) HOLD_OK_RB low for one read inside the count restarts it. Bench: as the outline below, with a scope on HOLD_OK_RB and the select GPIO. Pass: all unit cases green in CI; at the bench the step is selected within [700] ms of the HOLD_OK_RB rise. Not run; no firmware or test harness exists.
- **Expected result / pass criteria:** see acceptance criteria of SW-005
- **Automated:** TBD
- **Evidence:** TBD
- **Proposed procedure outline (Draft, 2026-11-05, owner decision; proposal P6 of `docs/verification/reports/analysis-sw005-holdoff-timing.md`; it belongs to the Proposed amendment of SW-005 and is not Approved; "Procedure: TBD" above stays until the owner approves the amendment):** Unit level with an injected clock and a fake GPIO: (a) 6 equal reads at 100 ms give the step at read 6; (b) a change at read 5 restarts the count; (c) HOLD_OK_RB low during the count restarts it; (d) a falling edge of HOLD_OK_RB sets the select outputs low and the next raise needs a new count; (e) a default reading never sets a select output; (f) the step arrives within 700 ms of the rising edge of HOLD_OK_RB with 5 ms of clock jitter; (g) [changed by the Proposed single-input amendment of SW-005] each unknown state gives step 1 and a logged count: EN2 high with select 2 low; EN3 high with select 3 low; EN2 and EN3 both high; HOLD_OK_RB low. Bench level, with TC-203: a scope on HOLD_OK_RB and on the select GPIO, a 1.5 A source, the limit step read from the input current; the time from VBUS applied to the raised step is recorded against the [2] s of SYS-020 (TC-020). Not run: no firmware exists.
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** cases (a) to (e) advance a fake clock by [100] ms per counted read and add a case with samples at every pass; (c) and (j) use GATE_OK_RB; (d) the edge sets the latch, the budget getter returns DEFAULT at once, the level is DEFAULT at the next step and the count restarts (no select output); (g) unknown states: GATE_OK_RB low and inputs not valid give DEFAULT (EN states removed); (h) CC_OK_1A5 high gives HIGH_LOCKED, HIGH only with `high_unlocked`; (i) a read period of [50] ms keeps the count at [6]; (k) worst case: the loop-pass spacing pattern that the S1 search finds (a repeated spacing of 49, 50 and 50 ms gives 794 ms) and constant spacings at every phase offset from 0 to 49 ms: the level is HIGH_LOCKED within [850] ms of the rising edge of GATE_OK_RB (A.7 (1)). Bench: scope on GATE_OK_RB and a GPIO that toggles when the cap changes

### TC-106 Reduce load before lowering the current step

- **Verifies:** SW-006
- **Level:** Unit / integration, then bench with TC-203
- **Procedure:** see the procedure below
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; not run):** Unit level on native_sim with an injected clock and a fake LED layer that records the requested budget: (a) the stable advertised value falls (SW-005 read period [100] ms): the LED layer is asked for the lower budget within [50] ms measured from the read that shows the fall, and the select output goes low after the budget is reached, not before; (b) the select output is never lowered while the old budget is still requested; (c) a falling edge of HOLD_OK_RB is covered by TC-109 and not repeated here; (d) the time base is the injected clock, and the case fails if the read period constant is changed without the [50] ms being recomputed. Bench, with TC-203: scope on the CC input read and the LED current, a source that changes its advertisement from 1.5 A to default. Pass: unit cases green; at the bench the LED current is lowered within [50] ms of the read that shows the fall. Not run; no firmware exists.
- **Expected result / pass criteria:** see acceptance criteria of SW-006
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** (a) the cap in force is DEFAULT at the next frame after the edge latch on a fake clock, chain latch [1] + loop bound [50] at most [100] ms; (b) the select-output order is dropped; (c) unchanged; (d) `power_cap_init` fails when `latch_ms + frame_ms` exceeds `reaction_ms`. Bench: scope on the CC pin and logic analyser on the LED data line: time from the CC edge to the first frame at the lower cap

### TC-107 Back-off after a brown-out reset

- **Verifies:** SW-007
- **Level:** Unit / integration, then bench with TC-203
- **Procedure:** see the procedure below
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; not run):** Unit level in `sw/app/tests/gate/` on native_sim with a fake retained store, a fake reset-cause source, an injected clock and a fake HOLD_OK_RB. Cases: (a) a forced brown-out with both HOLD_OK_RB high and the flag clear counts once and holds the lowest step for [60] s on the injected clock; the step is not raised at [60] s minus one tick and is raised at [60] s (the window edge is inclusive); (b) [3] counted resets within [10] min keep the lowest step after a further reset until a power-up, and the LED state shows it; the third reset at [10] min plus one tick does not trigger it; (c) a forced reset with HOLD_OK_RB low at the first read does not change the counter; (d) a forced reset with the retained flag set does not change the counter, and the flag is read before the readback configuration of SW-009 and cleared only after use; (e) the counter and the reset cause survive the reset hook; (g) a stale flag: the gate closed without a reset, the flag was set, HOLD_OK_RB is high again and the hold-off has ended; the flag is cleared at that point, and a later real brown-out is counted (proposed rule, needs the owner's decision); (i) a watchdog reset counts like a brown-out: [3] watchdog resets in [10] min keep the lowest step until the next power-up (Proposed amendment of SW-007); (h) the clock for the [60] s and the [10] min window is a stored elapsed time or an RTC stamp, not an absolute tick count that restarts at 0; the case resets the injected clock to 0 and the back-off still ends at the right time; (f) with the retention switched off by the test (fallback option (b) of SW-007) only HOLD_OK_RB at the first read decides, and a reset longer than the remaining hold-off is counted (documented cost). Bench, with TC-203: force a brown-out by a VBUS dip with a hold-off active and one with it finished; read the counter over the debug port; check that the RTC memory keeps the flag over this reset cause (the open check of SW-007). Pass: all unit cases green in CI. Bench: if the flag survives the reset, the result passes; if it does not, SW-007 option (b) is used, case (f) is rerun as the governing case and the cost is recorded. Not run; no firmware exists.
- **Expected result / pass criteria:** see acceptance criteria of SW-007
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** add: a fall edge of GATE_OK_RB above DEFAULT counts as an event (back-off after one, lock after three, with no reset between); an edge above DEFAULT then a reset with no step in between (one event at boot, the reset not counted again); an edge at DEFAULT then a reset (no event); a torn store; a mismatched store counts one event and never locks. Bench step: the store survives a forced brown-out and clears on a power cycle

### TC-108 Tolerance of Power Delivery traffic and source changes

- **Verifies:** SW-008
- **Level:** Unit / integration, then bench with TC-203
- **Procedure (written in plan 13 S2, 2026-12-05, by the assistant; not approved as a working procedure by the owner yet; values in brackets are the open values of SW-005 and SW-008):** Host level, `sw/app/tests/power_cap/` (ztest, native_sim), the module linked unchanged, an explicit millisecond clock passed to every `power_cap_step` call, a fake store hook, CC_OK_1A5 and GATE_OK_RB set per call, the loop-pass spacing [20] ms unless a case says otherwise. (a) CC_OK_1A5 changes level every [400] ms for [10] s with GATE_OK_RB high: the level is DEFAULT after every step. (b) It changes level every [600] ms for [10] s: the level never exceeds HIGH_LOCKED, and it is DEFAULT after the step that sees each falling edge (a falling edge latches through `power_cap_on_edge`; the budget getter returns DEFAULT at once). (c) A burst of [10] changes at [50] ms spacing, then CC_OK_1A5 stable high: the level is DEFAULT until the sixth equal counted read ([100] ms apart) and HIGH_LOCKED at it, not before. (d) The input does not settle for [5] s or more (CC_OK_1A5 changes at every pass, [50] ms apart, for [6] s, so no run of [6] equal counted reads forms): the level is DEFAULT after every step. Fault cases (not repeated here): a falling edge during a step is TC-106; the count restart on a changed read is TC-105 (b). Bench (set-up to define with TC-203, not run): a Power Delivery charger, a charger that toggles its advertisement and a cable with a wrong pull-up, a scope on the CC pin and a logic analyser on the LED data line: the cap in force at the LED output never exceeds the one that the true advertised value allows.
- **Expected result / pass criteria:** see acceptance criteria of SW-008
- **Automated:** host cases `test_tc108_a_toggle_every_400_ms_stays_default`, `test_tc108_b_toggle_every_600_ms`, `test_tc108_c_burst_then_stable` and `test_tc108_d_unsettled_input_stays_default` in `sw/app/tests/power_cap/src/main.c`, run by `scripts/ci_sw.sh` (Twister, `native_sim/native/64`). The bench part is manual.
- **Evidence:** host run recorded in `docs/verification/reports/sw-power-cap-unit-tests.md` (plan 13 S2). Bench part: not run.
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** "step" becomes "cap"; procedure (host, fake clock, `power_cap` suite): (a) CC_OK_1A5 toggles every [400] ms for [10] s with GATE_OK_RB high: the level is DEFAULT at every step; (b) it toggles every [600] ms: the level never exceeds HIGH_LOCKED and returns to DEFAULT at each falling edge; (c) a burst of [10] toggles at [50] ms spacing, then stable high: HIGH_LOCKED only after six equal counted reads; (d) the input does not settle for [5] s or more: the level is DEFAULT at every step. Bench (set-up to define in S2): a Power Delivery charger, a charger that toggles its advertisement and a cable with a wrong pull-up: the cap in force at the LED output never exceeds the one that the true advertised value allows

### TC-109 Follow the hardware gate state and shed load

- **Verifies:** SW-009
- **Level:** Unit / integration, then bench with TC-210
- **Procedure:** see the procedure below
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; values in brackets are the open values of the requirement; not run):** Unit level: cases (a) to (g) of the proposed outline below, with a fake GPIO that can raise an edge and an injected clock, in `sw/app/tests/`. The time [X] is a parameter of the test; the test fails if [X] is left unset. Inspection: the build-configuration items of the outline below are checked by a script that reads `.config` and the devicetree output and fails on any difference. Bench, with TC-210: dips of 10 us, 10 ms and 100 ms on VBUS; record the time from the HOLD_OK_RB fall to the lower LED current, whether the processor resets, and the 5 V and 3V3 fall times (this gives the hold-up time that sets [X]); read the pad configuration registers of GPIO20 and GPIO21 over the debug port at the first read of the readbacks. Pass (unit): all cases green, and the test fails while [X] is unset. Pass (bench, after [X] is set by the owner from the record of this test): the measured shed time is at most [X]. SW-009 gives [X] in the statement and [50] ms in the acceptance criterion; until the owner resolves which governs, [X] is the parameter and [50] ms is its proposed value. Not run; no firmware exists.
- **Expected result / pass criteria:** see acceptance criteria of SW-009
- **Automated:** TBD
- **Evidence:** TBD
- **Proposed procedure outline (Draft, 2026-11-05, owner decision; proposal P6 of `docs/verification/reports/analysis-sw005-holdoff-timing.md`; it belongs to the Proposed amendment of SW-009 and is not Approved; "Procedure: TBD" above stays until the owner approves the amendment):** Unit level: (a) edge interrupt to load shed within [X] ms of the falling edge of HOLD_OK_RB, EN2 or EN3, with [X] open until a rail hold-up is measured; (b) a falling edge shorter than the poll period is latched and not missed; (c) HOLD_OK_RB low with CC_OK inputs high gives the lowest step; (d) [changed by the Proposed amendment of SW-009, ADR-0018 option E] with the gate open, a fall of GATE_OK_RB caused by a limiter fault sheds the load within [X] ms and lowers the selects; (e) the readback code calls gpio_pin_configure with GPIO_INPUT only, and a readback before configuration is reported as invalid; (f) no test or run drives both select outputs; (g) a forced reset with HOLD_OK_RB low, and one with the retained flag set, do not increase the brown-out counter (SW-007). Inspection: the build configuration lists usb_serial as zephyr,console, uart0 disabled, CONFIG_SERIAL_ESP32_USB=y, CONFIG_UART_ESP32 not set, CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y (zephyr.dts and .config stored in docs/verification/). Bench, with TC-210: a forced VBUS dip of 10 us, 10 ms and 100 ms; record the time from the HOLD_OK_RB fall to the LED current and whether the MCU resets (recorded, not a pass criterion until [X] is set); read IO_MUX_GPIO20_REG and IO_MUX_GPIO21_REG after start-up (FUN_WPU and FUN_WPD 0, MCU_SEL 1); the log is visible on USB-C alone and no UART activity is seen on GPIO21 after the application starts; unplug the cable with 3V3 up and show that the firmware uses the lowest step. Not run: no firmware exists.
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** (a) the edge-to-shed time is checked against [100] ms (the chain), not [X] from hold-up; (d) a U7 limiter fault; (e) GPIO_INPUT only for GPIO0 and GPIO6, a read before configuration is invalid, and the four unused pins GPIO3, GPIO10, GPIO20 and GPIO21 read back as inputs with pull-down on the `native_sim` GPIO emulator (annex A.11); (f) dropped. Bench: dips of 10 us, 10 ms and 100 ms: time from the GATE_OK_RB fall to the first frame at DEFAULT, reset or not, 5 V and 3V3 fall times (a record); pad registers of GPIO0 and GPIO6; **the longest main-loop pass during a Wi-Fi scan, a TLS handshake and a flash write of an update, at most [50] ms**

### TC-110 Restart of a hung firmware returns the current limit to the lowest step

- **Verifies:** SW-010
- **Level:** Unit / integration, then bench with TC-210
- **Procedure:** see the procedure below
- **Procedure (2026-11-07, approved by the owner as the working procedure after RV-011; values in brackets are the open values of the requirement; not run):** Unit level: a test build with a hook that stops the select loop but leaves a timer and an interrupt running; the watchdog fake must show no service from the timer or the interrupt, and a timeout within [10] s. Bench, with TC-210: with a select output high and a 1.5 A source, trigger the hook; record the time to reset with a scope on the 3V3 rail and the select GPIO, the select GPIO state through the reset (pull-downs at reset, ADR-0010), and the input current after the restart (at most [623] mA until SW-005 raises a step again). Pass: reset within [10] s, select outputs low after the reset, current at most [623] mA. Repeated hang: three forced hangs in [10] min leave the step lowest until the next power-up (Proposed amendment of SW-010). Repeat 10 times; pass is 10 of 10, with the current meter accuracy stated and added to the [623] mA limit check. The watchdog fake records the calling context (loop, timer, interrupt). Not run; no firmware exists.
- **Expected result / pass criteria:** see acceptance criteria of SW-010
- **Automated:** TBD
- **Evidence:** in part: `docs/verification/reports/stack-guard-board.md` (2026-12-31), one hang on a development board, reset after 8.1 s

### TC-111 Output limiter and single output point of the LED frames

- **Verifies:** SW-011
- **Level:** Unit, property and boundary tests on the host and `native_sim`
- **Procedure:** checks (a) to (k) of plan 13 section 6 and the structural checks of annex B: the `led_out` limiter checks of plan section 6 (a) to (k): one-LED exhaustive grid, coarse multi-LED grid, edge and random frames, unchanged if it fits, second pass changes nothing, no-budget cases, reference frame (growing arc and pulse), hue-error report, cap-change re-send, first frame dark, the budget interface of `power_cap`, and the structural checks (driver symbol only in `led_out.c`, budgets equal the approved table). The old suite's "20 of 20" does not carry over for time-based reads. The full procedure is written in S2 (`docs/plans/13-no-hardware-current-gate.md`).
- **Expected result / pass criteria:** see acceptance criteria of SW-011
- **Automated:** planned in S2 (twister suite `sw/app/tests/led_out`, `scripts/check_led_choke_point.py`, `scripts/check_power_budgets.py`)
- **Evidence:** none; no code exists yet

### TC-325 Firmware builds and unit tests after the rename

- **Verifies:** SYS-048 (3)
- **Level:** Test (needs `west`, twister and the Zephyr toolchain, not available in the cloud container)
- **Procedure:** `west build -b esp32c3_devkitm sw/app` with `-Werror`; twister on native_sim for `sw/app/tests`; the node test that `DT_NODE_EXISTS(DT_NODELABEL(lumnal_pins))` and the pin count is above 0; `scripts/tests/test_sw_config_names.py` on the generated `.config`.
- **Expected result / pass criteria:** clean build; the same pass counts as the baseline of `docs/verification/reports/plan-25-baseline.md`; `CONFIG_LUMNAL_*` present and `CONFIG_BUSY_LIGHT_*` absent; no log parser depends on the old start message.
- **Automated:** yes (S2; the baseline could not be observed here)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-352 Flow validation, limits and error codes

- **Verifies:** SW-012
- **Level:** Unit on the host
- **Procedure:** Plan 30 T1, T23, T25: every limit one over and at the limit; one corpus file per `FLOW_ERR_*` code; parameter ranges; the annex example as golden vector; schema script and corpus script.
- **Expected result / pass criteria:** each reject file gives its code; nothing stored on error; scripts exit 0.
- **Automated:** yes (`sw/app/tests/flow_parse`, `flow_validate`, `scripts/check_flow_corpus.py`; step 1)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, host run)

### TC-353 Fuzz of flow input

- **Verifies:** SW-013
- **Level:** Fuzz (seeded mutation loop in a ztest suite)
- **Procedure:** Plan 30 T2 over `flow_parse`, `flow_validate`, `flow_import_compact`.
- **Expected result / pass criteria:** as SW-013.
- **Automated:** yes (step 1)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, 10000 mutants; the one-hour run is not run)

### TC-358 Credential slot and host rules

- **Verifies:** SW-014
- **Level:** Unit (pure cases), Integration (network cases, 1b)
- **Procedure:** Plan 30 T10; plan 38, section 6, rows M2, M6d, M7c, M10 and M13.
- **Expected result / pass criteria:** the credential is never matched wrongly; network cases in plan 31.
- **Automated:** yes
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, pure cases); `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board)

### TC-361 Engine resource and time budgets

- **Verifies:** SW-015
- **Level:** Unit (property) and Bench
- **Procedure:** Plan 30 T4 and T13 (spike): heap wrap check, cost clock, RAM, tick time, 36-LED send time.
- **Expected result / pass criteria:** within the budgets; the bench part is not run until the spike.
- **Automated:** the property test yes; the bench no
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, property test and size on the host; the bench part is not run)

### TC-362 Flow audit log

- **Verifies:** SW-016
- **Level:** Unit
- **Procedure:** Each logged event; a storm of faults; search for secrets.
- **Expected result / pass criteria:** as SW-016.
- **Automated:** yes (1b)
- **Evidence:** not run

### TC-364 Flow storage

- **Verifies:** SW-017
- **Level:** Unit and integration
- **Procedure:** Plan 30 T12, T19 and the byte golden vector of T11.
- **Expected result / pass criteria:** as SW-017.
- **Automated:** yes (compact form in step 1; store in 1b)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, compact form only)

### TC-365 Authentication, CSRF and encoding

- **Verifies:** SW-018
- **Level:** Integration (1b)
- **Procedure:** Plan 30 T17.
- **Expected result / pass criteria:** as SW-018.
- **Automated:** yes
- **Evidence:** not run

### TC-366 Unknown until the first value

- **Verifies:** SW-019
- **Level:** Unit
- **Procedure:** Plan 30 T20.
- **Expected result / pass criteria:** as SW-019.
- **Automated:** yes (step 2)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, engine level, host run)

### TC-367 Event queue

- **Verifies:** SW-020
- **Level:** Unit
- **Procedure:** Plan 30 T15, T18.
- **Expected result / pass criteria:** as SW-020; the clock near 2^32 behaves as without wrap.
- **Automated:** yes (step 2)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, host run)

### TC-368 Level arc of a flow

- **Verifies:** SW-021
- **Level:** Unit
- **Procedure:** Plan 30 T5 level cases, with several start values.
- **Expected result / pass criteria:** as SW-021.
- **Automated:** yes (step 3)
- **Evidence:** suite `flow_fx`, case `test_level`, passed on `native_sim` (2026-12-24). Not run: the current limiter in the path (T16)

### TC-369 HTTPS polls of a flow

- **Verifies:** SW-022
- **Level:** Integration (1b)
- **Procedure:** Poll an untrusted server, poll before time, never get time.
- **Expected result / pass criteria:** as SW-022.
- **Automated:** yes (plan 31)
- **Evidence:** not run

### TC-371 Power cut during a save

- **Verifies:** SW-023
- **Level:** Unit
- **Procedure:** Plan 33, section 6: a cut at each byte and at random points, flash errors, damaged slots, golden bytes.
- **Expected result / pass criteria:** as SW-023.
- **Automated:** yes (plan 33)
- **Evidence:** `docs/verification/reports/sw-settings-unit-tests.md` (2026-12-24, host run and a start in QEMU. The cuts of SYS-019 on a board, TC-019, are not run)

### TC-372 No erase during operation

- **Verifies:** SW-024
- **Level:** Unit and integration (native_sim)
- **Procedure:** Record each erase and write of the settings area during start, saves, a full area and a wipe. The part on the board (loop period and interrupt time during a write) needs the board.
- **Expected result / pass criteria:** as SW-024.
- **Automated:** yes (plan 33). The slot of a new firmware: `sw/app/tests/update_job` looks at the ring and the current at each erase and write; the stop of the processor was measured on a board in step 1 of plan 40: at most 43 ms
- **Evidence:** `docs/verification/reports/sw-settings-unit-tests.md` (2026-12-24, `native_sim`. The part on the board is not run for the settings area); `docs/verification/reports/update-trials.md` (A1, the slot of a new firmware)

### TC-373 Wipe of the settings

- **Verifies:** SW-025
- **Level:** Unit
- **Procedure:** Wipe with a cut at each step of the save and of the next start, and with an erase that fails. Then start again and search the area for the old bytes.
- **Expected result / pass criteria:** as SW-025.
- **Automated:** yes (plan 33)
- **Evidence:** `docs/verification/reports/sw-settings-unit-tests.md` (2026-12-24, host run)

### TC-381 Time limit of a connection to the push receiver

- **Verifies:** SW-026
- **Level:** Integration
- **Procedure:** plan 36, section 6, rows N2 and N7 to N9, with the limits of plan 39 (one connection at a time, ADR-0047), and `sw/app/tests/net_server/` with sockets that fail.
- **Expected result / pass criteria:** see acceptance criteria of SW-026
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, two connections at a time); `docs/verification/reports/sw-wifi-and-web-tests.md` (2026-12-26, one connection at a time). Host and simulation, not run on a board; locks of the TLS library: `docs/verification/reports/sw-poll-unit-and-simulation-tests.md`

### TC-382 Storage of the device identity

- **Verifies:** SW-027
- **Level:** Unit / integration
- **Procedure:** plan 36, section 6, rows N3, N3b, N4 and N11.
- **Expected result / pass criteria:** see acceptance criteria of SW-027
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, host and simulation. Real power cuts and real random numbers are not tested)

### TC-387 Limits of a poll

- **Verifies:** SW-028
- **Level:** Unit / integration
- **Procedure:** plan 38, section 6, rows M4, M5, M6, M6c, M9, M10, M11 and M12.
- **Expected result / pass criteria:** see acceptance criteria of SW-028
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`; row M17 in `scripts/sim_target.sh`
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board)

### TC-388 Storage of a connection

- **Verifies:** SW-029
- **Level:** Unit / integration
- **Procedure:** plan 38, section 6, rows M1, M2, M7, M7b, M13, M14 and M16.
- **Expected result / pass criteria:** see acceptance criteria of SW-029
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board)

### TC-389 Wi-Fi states and stored network

- **Verifies:** SW-030
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows N1 to N3, N14, N15 and P1 to P4. Now: `sw/app/tests/wifi_plan/`, `wifi_record/`, `wifi_thread/`, `wifi_port/`, `captive_dns/`, `web_setup/`, `web_json/`, `cfg_service/`, `poll_thread/`, and `sw/app/sim_tests/test_wifi.py`, `test_setup.py` and `test_web.py` with a simulated radio. `scripts/sim_target.sh` builds the image with the real Wi-Fi libraries.
- **Expected result / pass criteria:** see acceptance criteria of SW-030
- **Automated:** partial: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`. A change of the address while the link stays is tested in `wifi_thread/` and not in the complete firmware. The real radio needs a board
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 2 to 4 and 7 (PC, no real radio)

### TC-390 Sessions of the web interface

- **Verifies:** SW-031
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows N5 to N7, P5, P6 and P10: `sw/app/tests/web_login/`, `web_hash/`, `web_api/`, `sw/app/sim_tests/test_web.py`, `test_web_page.py` and `test_button.py`.
- **Expected result / pass criteria:** see acceptance criteria of SW-031
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 4 to 6 (2026-12-26, PC)

### TC-391 Button and resets

- **Verifies:** SYS-017, SYS-041
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows N8, N9 and P9: `sw/app/tests/button/`, `reset/`, `cfg_store/`, `restart_hw/`, `app_start/`, `wifi_thread/` and `sw/app/sim_tests/test_button.py`.
- **Expected result / pass criteria:** see acceptance criteria of SYS-017, SYS-041
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`. That the RAM of the chip keeps the request over a restart needs a board
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` step 6 (2026-12-26, PC)

### TC-392 Limits of a web request

- **Verifies:** SW-032
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows N4, N7, N12 and P7. N12: `sw/app/tests/setup_net/` (two interfaces of the Zephyr IP stack) and `net_server/`. N7: `web_api/`. P7: `sw/app/sim_tests/test_push.py` and `test_web.py`.
- **Expected result / pass criteria:** see acceptance criteria of SW-032
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`. The time of the hash is not part of the simulation and needs a board
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` (2026-12-26, PC, not the speed)

### TC-393 Setup passphrase

- **Verifies:** SW-033
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows N10, N9, P9 and P10: `sw/app/tests/identity/`, `reset/`, `app_start/`, `sw/app/sim_tests/test_wifi.py` and `test_button.py`.
- **Expected result / pass criteria:** see acceptance criteria of SW-033
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`. The quality of the random numbers needs a board
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 2 and 6 (PC, no real radio)

### TC-394 Content of the web pages

- **Verifies:** SW-034
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows P5 and P11: `sw/app/sim_tests/test_setup.py`, `test_web_page.py`, `sw/app/tests/text_out/`, `web_json/`, `web_setup/` and `scripts/tests/test_web_page.py`.
- **Expected result / pass criteria:** see acceptance criteria of SW-034
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`. A person looks at the pictures
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 3 and 5 (2026-12-26, PC, Chromium)

### TC-395 Supervision of the network threads

- **Verifies:** SW-035
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, row N13: `sw/app/tests/supervision/` and `restart_hw/`. The test does not stop a thread of the complete firmware: that is a step on the board.
- **Expected result / pass criteria:** see acceptance criteria of SW-035
- **Automated:** partly: `scripts/ci_sw.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` step 6 (2026-12-26, PC)

### TC-396 List of events

- **Verifies:** SW-036
- **Level:** Unit / integration
- **Procedure:** plan 39, section 6, rows N13 and P5: `sw/app/tests/event_log/`, `wifi_thread/`, `web_api/`, `app_start/`, `sw/app/sim_tests/test_web.py` and `test_web_page.py`.
- **Expected result / pass criteria:** see acceptance criteria of SW-036
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 4 to 6 (2026-12-26, PC)

### TC-397 A person follows the user documents

- **Verifies:** SYS-012, SYS-017, SYS-041
- **Level:** System, usability
- **Procedure:** a person who did not write the text does each procedure of `docs/user/installation.md` `docs/user/user-guide.md` and `docs/site/how-to/update-the-firmware.md` on a device, without help. An observer writes each stop, question and wrong step.
- **Expected result / pass criteria:** the person completes each procedure without help. Each wrong step gives a change of the text.
- **Automated:** no
- **Evidence:** none, not run: it needs a device and a person

### TC-399 Stack overflow

- **Verifies:** SW-037
- **Level:** Unit / board
- **Procedure:** (1) `sw/app/tests/stack_guard/` with false registers. (2) On a board: `sw/app/board_tests/stack_guard`, six cases. (3) On a board: a complete image with the module `sw/app/board_tests/overflow`. (4) On a board: the complete image under load. The steps are in `sw/app/board_tests/README.md`.
- **Expected result / pass criteria:** see acceptance criteria of SW-037
- **Automated:** step 1: `scripts/ci_sw.sh`. `scripts/sim_target.sh` also checks that each device image has the options, and that the guard starts in QEMU
- **Evidence:** `docs/verification/reports/stack-guard-board.md` (2026-12-31)

### TC-400 Encryption mechanisms

- **Verifies:** SW-038
- **Level:** Unit / simulation / board
- **Procedure:** (1) Connect to the device with TLS 1.3, with only TLS 1.2, without Extended Master Secret, and with TLS 1.1. (2) Let the device poll false Jenkins servers with the same four settings, and with RSA keys of 1024, 2048 and 3072 bits. (3) Repeat step 2 with the permission on. (4) Change the Jenkins address and read the permission and the event list. (5) On a board: polls and messages at the same time, with the lowest free memory.
- **Expected result / pass criteria:** see acceptance criteria of SW-038
- **Automated:** steps 1 to 4: `sw/app/sim_tests/test_push.py`, `test_poll.py` and `test_web_page.py`, and the unit suites `connection`, `poll_client`, `poll_cert`, `poll_thread` and `web_api`. `scripts/check_firmware_options.py` checks the options of the device images
- **Evidence:** `docs/verification/reports/tls-mechanisms-board.md` (2026-12-31)

### TC-401 Permission for an update

- **Verifies:** SW-039
- **Level:** Unit / integration / board
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-039
- **Automated:** in part: `sw/app/tests/update_rx`, `sw/app/tests/update_job`, `sw/app/tests/web_login`, `sw/app/tests/web_api` (the password, and each end of a session), `sw/app/sim_tests/test_update.py` (two sessions, wrong requests). Open: two sessions on a board
- **Evidence:** `docs/verification/reports/update-board.md` (2027-01-01, development kit): wrong password, and uploads with the password. The rest: PC only

### TC-402 Check before the first start

- **Verifies:** SW-040
- **Level:** Unit / integration / board
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-040
- **Automated:** in part: `sw/app/tests/image_check`, `sw/app/tests/image_sign` (the check of a file), `sw/app/tests/update_job`, `sw/app/tests/update_flash` (the mark only after all checks), `sw/app/sim_tests/test_update.py` (another key, other hardware, 200 files with one changed byte). On a board: `scripts/board_update.py` with the name of the error
- **Evidence:** `docs/verification/reports/update-board.md` (2027-01-01, development kit): 9 of 9 bad files refused

### TC-403 Stored data before the confirmation

- **Verifies:** SW-041
- **Level:** Unit / integration / board
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-041
- **Automated:** in part: `sw/app/tests/update_job` (one setting that is saved on trial, read after the way back). On a board: `scripts/board_update.py --change` (name, brightness, flow). Open: the other settings
- **Evidence:** `docs/verification/reports/update-board.md` (2027-01-01, development kit): three settings changed on trial, in 3 of 3 files. The Jenkins settings are not run

### TC-404 No reset before the confirmation

- **Verifies:** SW-042
- **Level:** Unit / integration / board
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-042
- **Automated:** in part: `sw/app/tests/update_job` (no update during a reset, no button during an update or before the confirmation), `sw/app/tests/web_api` and `sw/app/sim_tests/test_update.py` (the page gets 409). Open: the board
- **Evidence:** none on a board. The PC tests run in CI

### TC-405 Result of an update

- **Verifies:** SW-043
- **Level:** Unit / integration / board
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-043
- **Automated:** in part: `sw/app/tests/update_record` (each row of section 4.5), `sw/app/tests/update_job` (the stored record and the events), `sw/app/sim_tests/test_update.py`, `sw/app/sim_tests/test_web_page.py` (the page). On a board: the client, and the page once by hand with a script
- **Evidence:** `docs/verification/reports/update-board.md` (2027-01-01, development kit): "ok", "back" and the reasons, also on the page

### TC-406 No published key in a release

- **Verifies:** SW-044
- **Level:** Unit / integration / board
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SW-044
- **Automated:** TBD
- **Evidence:** TBD

### TC-407 Transmitter limit on a weak source

- **Verifies:** SW-045
- **Level:** Unit / integration / board
- **Procedure:** plan 41, section 6.1, rows U1 to U5, U8, U12 and U13 on the PC. On a board: section 6.5, steps 6 and 7.
- **Expected result / pass criteria:** see acceptance criteria of SW-045
- **Automated:** the rows on the PC: `sw/app/tests/radio_limit/`, `power_cap/`, `power_cap_zephyr/`, `restart_hw/`, `app_start/`, `wifi_port/` and `wifi_thread/`, and `sw/app/sim_tests/test_radio_mode.py`. No: the steps on a board
- **Evidence:** the rows on the PC passed (`docs/verification/reports/radio-mode-tests.md`, 2027-01-01). None on an ESP32-C6. The calls of the driver were tried on the ESP32-C3 (`docs/verification/reports/trial-radio-limit.md`, 2027-01-01)
