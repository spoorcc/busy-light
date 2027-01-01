# Software Requirements

- **Status:** Draft
- **Version:** 0.1
- **Owner:**

Entries use IDs `SW-nnn` and follow `docs/templates/requirement.md`.
Process rules: `docs/process/README.md`.

### SW-001 Input limits of the extractor and mapper

- **Statement:** The extractor and mapper shall accept at most [8] KiB of input text per message, a path depth of at most [8], a path length of at most [64] characters, a document nesting of at most [32] levels (also in parts that are skipped), numbers as 32-bit integers or decimals with at most [6] fractional digits (numbers with an exponent are not accepted as a target), and at most [16] table rows per source, and shall reject anything larger with an error, without crashing or waiting.
- **Rationale:** Bounded input keeps memory and time bounded (ADR-0005 item 3). Oversize input from a source that the user or a network peer controls must not stop the device.
- **Parent:** SYS-005, SYS-008
- **Acceptance criteria:** For every limit, an input one unit over the limit is rejected with a named error and an input at the limit is accepted. The run time on the maximum input is at most [50] ms on the target (measured in spike 7.1). No allocation from the heap happens during extraction.
- **Verification method:** Test
- **Verified by:** TC-101
- **Category:** Robustness
- **Regulatory:** none
- **Priority:** Must
- **Status:** Draft

### SW-002 Limit on concurrent network sessions

- **Statement:** The device shall serve at most [2] TLS sessions at the same time, shall refuse further connections within [1] s with a busy answer, and shall keep the LED output and the watchdog running while sessions are open or refused.
- **Rationale:** RAM is small and a TLS handshake is expensive. A flood of connection attempts on a shared LAN must not exhaust the heap or stop the display (RISK-010, RISK-018).
- **Parent:** SYS-027, SYS-005
- **Acceptance criteria:** With [10] simultaneous connection attempts: [2] sessions work, the others get the busy answer, the free heap stays above the SYS-026 limit, no reset happens in [10] min, and the LED frame rate does not drop by more than [10] %.
- **Verification method:** Test
- **Verified by:** TC-102
- **Category:** Robustness
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-25, in the working session; recorded by the assistant, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`; values in square brackets stay open until measured)
- **Approved amendment (owner, 2026-12-25, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`; plan 36; the text above stays and the amendment governs where it differs):** Replace "shall refuse further connections within [1] s with a busy answer" by "shall let further connections wait". Reason: in the trial ten requests at the same time all succeeded, and a busy answer needs a TLS handshake, which costs more than the request. Acceptance: with [10] requests at the same time, each gets its answer within [5] s on the PC; the other criteria stay. The part for heap and restarts needs a board.
- **Approved amendment (owner, 2026-12-26, D123, `docs/journal/2026-12-26-owner-approval-plan-39.md`):** Replace "at most [2] TLS sessions" by "at most [1] TLS session that a client opened" (owner decision D120). The poll can have one more session. Acceptance: with [10] requests at the same time, each gets its answer within [5] s on the PC; the criteria for heap, restarts and frame rate stay.
- **Approved amendment (owner, 2026-12-30, D124, `docs/journal/2026-12-30-owner-approval-sw-002.md`):** With [10] requests at the same time, the device may refuse or drop connections. Acceptance on a board: at least [2] of them get an answer, no restart happens, the device answers a new request within [5] s after the last of them, and a poll that fails in that time is good again at the next interval. The criteria for heap and frame rate stay. Reason: one request takes 0.5 s on the ESP32-C3, so ten cannot end in 5 s; 3 of 10 and 26 of 90 got an answer (`docs/verification/reports/wifi-board-2026-12-30.md`). Consequence: a sender must try again after a refused connection, and the user guide must say so.

### SW-003 Fuzz tests of external inputs

- **Statement:** Each parser of external input (JSON extractor, push body, HTTP request, PEM and X.509 loader, update stream header) shall have a fuzz test that runs on the PC.
- **Rationale:** External input on a shared LAN is untrusted (A3). Fuzzing finds crashes that example tests do not (SYS-005, SYS-025).
- **Parent:** SYS-005, SYS-025
- **Acceptance criteria:** Each fuzz target runs at least [10000] mutated inputs per test run, and a longer run of at least [1] hour before each release, with no crash, hang or sanitizer finding. Found inputs become regression tests.
- **Verification method:** Test
- **Verified by:** TC-103
- **Category:** Robustness
- **Regulatory:** CRA Annex I Part I (2)(h)-(j) *(verify)*
- **Priority:** Must
- **Status:** Draft

### SW-004 Image confirmation and forced restart

- **Statement:** A new image shall confirm itself only after the main loop, the watchdog, the web server and a local health check have run without fault for [20] s, and shall restart itself if it has not confirmed within [25] s of its first start.
- **Rationale:** ADR-0007 item 3 and RV-001 items 7 and 8: the rule must have a trigger, and a confirmed image must be able to receive the next update. Wi-Fi is not part of the rule, so a changed network does not cause a revert loop.
- **Parent:** SYS-029, SYS-027
- **Acceptance criteria:** A test image that hangs before confirming is replaced by the previous image within [60] s of its first start (SYS-029). A test image whose web server does not start does not confirm. A test image on a network without Wi-Fi coverage confirms, and so does one that joins the network late. A firmware from USB, which has no way back, does not restart because of this rule. The current cap stays DEFAULT until the confirmation. The "local health check" is the list of plan 40, section 4.4.
- **Verification method:** Test
- **Verified by:** TC-104
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)


### SW-005 Raise the current limit only after a stable advertised-current reading

- **Statement:** The firmware shall start at the DEFAULT cap. It shall read the advertised-current input at least every [100] ms, shall count a read only while GATE_OK_RB is high and only when at least [100] ms have passed since the previous counted read, and shall restart the count on any change of a read or when GATE_OK_RB goes low. It shall select a higher cap only after at least [6] consecutive equal counted reads, and shall select the cap of the value table, no higher.
- **Rationale:** A higher step on a source that advertises only the default overloads the source (RISK-003, RISK-025, RV-006 S1). The hardware gate (ADR-0016) is independent of firmware faults only. This rule is the first of two checks, not a replacement for it.
- **Parent:** SYS-020
- **Acceptance criteria:** After power-up, the step is the lowest until the stable reading exists. A reading that changes inside the window restarts the count. With a stable default reading, the high select outputs stay off. With an unreadable or unknown value, the step is the lowest. (1) The step is selected within [700] ms of the rising edge of HOLD_OK_RB (100 ms read phase, 500 ms window, GPIO and settling time, with margin; the derived sum is 612 ms). (2) After every falling edge of HOLD_OK_RB the firmware sets the select outputs low and starts a new count, also after a cable wobble. (3) Value table (one input, CC_OK_1A5): default, or HOLD_OK_RB low, gives step 1; a 1.5 A or a 3 A advertisement gives step 2 until the thermal test TC-213 shows that step 3 is safe in the housing; step 3 is then unlocked by a documented change of this table. (4) An unknown state gives step 1: HOLD_OK_RB low; a gate-enable readback (EN2 or EN3) high while its select output is low; EN2 and EN3 both high. These states cannot occur when the hardware works and are counted and logged. If the read period changes, the count stays and the [700] ms is recomputed.
- **Verification method:** Test
- **Verified by:** TC-105
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, 2026-11-07: both amendments below, folded into the text above; values in square brackets stay open until measured)
- **Approved amendment, folded into the text above (2026-11-05, owner decision: owner approved 2026-11-07):** Replace the statement by: "The firmware shall start with the lowest current step. It shall read the advertised-current inputs every [100] ms, shall count a read only while HOLD_OK_RB is high, and shall restart the count on any change of a read or when HOLD_OK_RB goes low. It shall select a higher step only after at least [6] consecutive equal reads (at least [500] ms), and shall select the step of the value table below, no higher." Acceptance criteria to add or replace: (1) the step is selected within [700] ms of the rising edge of HOLD_OK_RB (100 ms read phase, 500 ms window, GPIO and settling time, with margin; the derived sum is 612 ms); this replaces "within [1] s of a stable reading"; (2) after every falling edge of HOLD_OK_RB the firmware sets the select outputs low and starts a new count, also after a cable wobble and not only after power-up; (3) value table: default, or HOLD_OK_RB low, gives step 1; 1.5 A and 3 A give the highest step that the SYS-020 maximum allows (table to be agreed with ADR-0010 open point 3); (4) an unknown value is HOLD_OK_RB low or any input combination that the CC IC cannot output, and gives step 1. Rationale to add: the read period of [100] ms is the one of SW-006; with 6 reads at 100 ms the count and the time agree, so the owner may keep either the count or the time; [500] ms is about 3.75 times the typical CC debounce of 133 ms (the maximum debounce is not found). With SYS-020 at [2] s (proposal) the worst case of 1222 ms leaves 778 ms of margin. Findings closed by this text: C1, C2, G1 to G5 of `analysis-sw005-holdoff-timing.md`. Tests: TC-105 outline (Draft). Not run: no firmware exists; the boot time and the select latency are assumptions.
- **Approved amendment, folded into the text above (2026-11-06, goldfish review RV-010 finding 26; status Proposed: owner approved 2026-11-07):** The count is the normative criterion: "at least [6] consecutive equal reads". The time of [500] ms is derived (6 reads at [100] ms span 5 intervals) and is not a separate criterion. If the read period changes, the count stays and criterion (1) of the earlier proposal (the [700] ms within the rising edge of HOLD_OK_RB) is recomputed from the new period. Not run: no firmware.
- **Approved amendment, folded into the text above (owner decisions of 2026-11-07; text approved by the owner 2026-11-07):** Criterion 3, value table: default, or HOLD_OK_RB low, gives step 1; a 1.5 A and a 3 A advertisement both give step 2 until the thermal test TC-213 shows that step 3 is safe in the housing; step 3 is then unlocked by a documented change of this table. ADR-0010 open point 3 is updated to match. **Single input (RV-011 findings 8 and 9, approved 2026-11-07):** after the deletion of CC_OK_3A the firmware reads one advertised-current bit, CC_OK_1A5 (high: the source advertises 1.5 A or more; low: default), so 1.5 A and 3 A cannot be told apart by design, and step 3 is not reached until the table is changed. Criterion 4 is replaced by: "An unknown state gives step 1: HOLD_OK_RB low; a gate-enable readback (EN2 or EN3) high while its select output is low; EN2 and EN3 both high. These states cannot occur when the hardware works and are counted and logged." The wording "an input combination that the CC IC cannot output" is removed. SW-009: FAULT_N is no longer read (GPIO4 is reserved for the orientation sensor); the sentence "It shall ignore FAULT_N while HOLD_OK_RB is low" is removed when HW-010 is amended. Not run: no firmware.
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement replaced (annex text). Clause fates, the amendment governs where it differs from the criteria above: (1) start at the lowest step: Changed (DEFAULT cap). (2) read every [100] ms; count only while HOLD_OK_RB high; restart on change or when it goes low: Changed (samples are taken at every loop pass (at least every [100] ms), counted reads are at least [100] ms apart (the old code counted one read per call and never used the period); a sample that differs restarts the count). (3) at least [6] consecutive equal reads ([500] ms derived): Kept (the count is normative). (4) (1) selected within [700] ms of the rising edge of HOLD_OK_RB: Changed ([850] ms (RV-024 12-TD-12, 12-TD-2): counted reads are at least [100] ms apart and loop passes at most [50] ms apart, so a counted read follows the previous one after at most `read_period_ms + frame_ms - 1` = 149 ms, and the worst case from the rising edge is `(frame_ms - 1) + (stable_reads - 1) x (read_period_ms + frame_ms - 1)` = 49 + 5 x 149 = 794 ms as a bound candidate (assistant arithmetic; a reviewer's search over pass spacings of at most [50] ms found 795 ms, so S1 derives the bound by an exhaustive search over the fake-clock model and sets the bracket from it, [850] ms until then); the 612 ms of the Approved text assumed one read per 100 ms and no loop bound. With the hold-off of up to [600] ms (HW-021 (3)) the raise stays inside the [2] s of SYS-020 (about 1.4 s)). (5) (2) after every falling edge the select outputs go low and a new count starts: Changed ("the cap goes to DEFAULT"; no select outputs). (6) (3) table: default or HOLD_OK_RB low gives step 1; 1.5 A and 3 A give step 2 until TC-213, then step 3 by a documented table change: Changed (DEFAULT; HIGH_LOCKED until TC-213; HIGH by a documented change). (7) (4) unknown state: HOLD_OK_RB low; EN2 or EN3 high with its select low; EN2 and EN3 both high: Changed (only "GATE_OK_RB low" and "inputs not yet valid" remain; EN readbacks and selects are removed). (8) "an unreadable or unknown value gives the lowest step": Changed (gives DEFAULT (GATE_OK_RB low, inputs not valid)). (9) "if the read period changes the count stays and the [700] ms is recomputed": Kept (`read_period_ms` is a configuration field). (10) "Draft 1 clause: at least [500] ms after power-up": not in the Approved text (not added (plan section 4)).
- **Approved exception (owner, 2026-12-24, `docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`; plan 33, Q1):** At a start that erases the settings area (SW-024), the [850] ms of clause (4) count from the end of the erase. The cap stays DEFAULT until then.
- **Approved amendment (owner, 2026-12-24, `docs/journal/2026-12-24-board-plan-approval.md`; plan 34 and ADR-0043; the text above stays and the amendment governs where it differs):** "CC_OK_1A5 high" becomes "CC_OK_1A5 active". Active is a low level at the processor pin (GPIO0).
- **Approved amendment (owner, Ben Spoor, 2027-01-01, D145, `docs/journal/2027-01-01-owner-approval-plan-41.md`; plan 41; recorded by the assistant; the text above stays and the amendment governs where it differs; values in square brackets stay open until a board shows that they work):** (1) New clause: "The count goes on while the firmware holds the cap at DEFAULT for a start or an update. The cap is raised only after the hold." (2) New criterion: "When the count is complete at the end of the hold, the cap is raised within [50] ms. The [850] ms of criterion (1) count from the later of the two: the rising edge of GATE_OK_RB or the end of the hold." Rationale: the mode of the radio needs the reading before the first scan (SW-045). The code follows in step 5 of plan 41.

### SW-006 Reduce load before lowering the current step

- **Statement:** The firmware shall lower the cap to DEFAULT within [100] ms of an edge away from 'advertised 1.5 A or more' on CC_OK_1A5 or of a falling edge on GATE_OK_RB, measured from the edge at the processor pin to the cap in force at the LED output, and shall read the advertised-current input at least every [100] ms during operation. The cap in force follows the interrupt latch, and the LED output is limited to it at the next frame send, which the main loop bounds (SW-011).
- **Rationale:** Lowering the limit under load can cause the brown-out that the limit is meant to prevent (RV-006 S4). Lowering the load first keeps the 5 V rail up.
- **Parent:** SYS-020
- **Acceptance criteria:** A change from the 1.5 A value to the default value at full white: the LED current is at or below the new allowed level within [50] ms, and the select output is low after the LED current is at or below the new level. The same applies when an enable readback falls. At a constant advertised value and a constant load the device does not reset (SYS-020). The 5 V rail stays above [4.5] V during the change (to be confirmed against HW-004).
- **Verification method:** Test
- **Verified by:** TC-106
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, 2026-11-07: both amendments below, folded into the text above; values in square brackets stay open until measured)
- **Approved amendment, folded into the text above (2026-11-05, owner decision: owner approved 2026-11-07):** Replace the statement of order by: "The firmware shall reduce the LED current to the new allowed level within [50] ms of the stable advertised value falling, or of an enable readback (EN2, EN3) falling, whichever is first, and shall set the select output low after that." Rationale: for a change from 1.5 A to the default value the CC IC output goes high and the hardware gate lowers the limit by itself, before the next read of the firmware (up to 100 ms later); the order "load first, step after" cannot be kept by the firmware in that case (finding C4 of `analysis-sw005-holdoff-timing.md`). The hardware gate is then the first action and the firmware sheds the load as fast as it can. The [50] ms has no derivation yet; see the SW-009 proposal. Acceptance criteria to change: the check "the step is lowered after that" becomes "the select output is low after the LED current is at or below the new level", and the case of a falling readback is added. Not run: no firmware, no bench.
- **Approved amendment, folded into the text above (2026-11-06, goldfish review RV-010 finding 15; status Proposed: owner approved 2026-11-07):** The [50] ms of the statement is measured from the read that shows the stable advertised value falling, not from the fall itself (the read period is [100] ms, so no shorter time can be met from the fall). The case of a gate closing is covered by the [X] ms of SW-009. [50] ms stays open: it is a firmware path (read, LED current write, select low) and is set from a measured latency. Not run: no firmware.
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement replaced (annex text). Clause fates, the amendment governs where it differs from the criteria above: (1) read at least every [100] ms: Kept. (2) reduce the LED current within [50] ms of the stable value falling or of an EN readback falling: Changed ([100] ms (owner A-5), from the edge at the pin with an edge-triggered latch (as SW-009); the budget getter follows the latch, so no loop step is in the chain: latch [1] + main-loop bound [50] = [51] ms; the EN readbacks are removed; [50] ms had no derivation; the end-to-end time from the source step adds the IC debounce (133 ms typical, no maximum) and is reported, not a pass value). (3) set the select output low after that: Dropped (no select output). (4) 5 V rail stays above [4.5] V during the change: Kept (bench criterion (HW-004)). (5) "+20 %" (A-5): Dropped in the text (plan A3, reading (ii) (answer 3): the 20 % is the limit tolerance of HW-020 (at most 1.8 A), the 100 ms is the firmware reaction).

### SW-007 Back-off after a brown-out reset

- **Statement:** After a brown-out reset, a watchdog reset, a reset with a store that is not valid (not a power-on reset), or a fall edge of GATE_OK_RB that arrives while the cap in force is above DEFAULT, the firmware shall hold the DEFAULT cap and shall not raise it for [60] s; after [3] such events in [10] min it shall hold DEFAULT until the next power-up (the lock). A reset with GATE_OK_RB low at the first read, or with the retained supply flag set, is not counted. The retained flag is cleared when GATE_OK_RB reads high again. The back-off and the window use an elapsed time that survives a reset, not an absolute tick count. The firmware shall report the lock through `power_cap_locked` and write a log line when it sets it.
- **Rationale:** Without a rule, the device reads the 1.5 A value after each reset and raises the limit again, which gives a reset loop (RV-006 S5).
- **Parent:** SYS-020, SYS-029
- **Acceptance criteria:** (1) After a forced brown-out the cap stays DEFAULT for [60] s on a fake clock. (2) After [3] events in [10] min the cap stays DEFAULT after a further reset, until a power-on reset clears the store. (3) Counted: brown-out reset, watchdog reset, a fall edge of GATE_OK_RB above DEFAULT (three such edges with no reset between lock), a store that is not valid (one event, never a lock). (4) Not counted: a reset with GATE_OK_RB low at the first read; a reset with the retained flag set; a fall edge at DEFAULT; a CC edge; a power-on reset (it clears the store). (5) The elapsed time survives a reset on a fake clock restart (TC-107 (h)). (6) `power_cap_locked` is true after the lock and a log line exists; **a visible form of the lock on the ring at the DEFAULT cap, or a non-LED indication, is defined with the user documentation and the animation plan (hand-off item 1; the Approved text says "The LED indication is defined with the user documentation") and is not verified by this requirement; TC-107 (b) checks the status and the log, not the LEDs.** (7) Bench (prototype): the retained store survives a forced brown-out and clears on a power cycle; SW-007 is relied on only after that result.
- **Verification method:** Test
- **Verified by:** TC-107
- **Category:** Reliability
- **Regulatory:** TBD
- **Priority:** Should
- **Status:** Approved (owner, 2026-11-07: both amendments below, folded into the text above; values in square brackets stay open until measured; retention of the flag is checked on the prototype)
- **Approved amendment, folded into the text above (2026-11-05, owner decision: owner approved 2026-11-07):** Add the definition: "A brown-out reset happens during a hold-off when HOLD_OK_RB is low at the first read after the reset, or when a retained flag, set by the readback interrupt of SW-009, is set at that reset." Rationale: SW-009 says that a brown-out during a hold-off is not counted, but the reset cause alone does not say that; the rule has no observable test without this definition (finding G6 of `analysis-sw005-holdoff-timing.md`). Acceptance criteria to add: a forced reset with HOLD_OK_RB low, and a forced reset with the retained flag set, do not increase the brown-out counter; a forced reset with both clear does. Not run: the method to keep the flag over a reset is a design decision, not made here.
- **Approved amendment, folded into the text above (2026-11-06, goldfish review RV-010 finding 26; status Proposed: owner approved 2026-11-07):** This paragraph adds to the earlier proposed amendment above. The method to keep the flag over a reset is a design decision with a cost, so the owner or a design note decides it before this requirement is Approved. Two options. (a) A retained flag in memory that survives the reset (for the ESP32-C3 the RTC memory is the candidate; whether it survives this reset cause is not verified). Cost: a platform dependence and a test hook. (b) No flag: use only HOLD_OK_RB at the first read after the reset. Cost: a reset that lasts longer than the remaining hold-off (up to 600 ms) is counted as a real brown-out, so a cable wobble can start the back-off of [60] s. Owner choice 2026-11-07: (a); if the retention is not shown on the prototype, (b) is used with the cost stated. Acceptance criteria to add: the test uses a hook that forces the reset and the flag state; a read of the flag before the readback configuration of SW-009 is allowed and the flag is cleared only after it has been used. Not run: the retention of the chosen memory is not measured.
- **Approved amendment, folded into the text above (owner decisions of 2026-11-07, RV-011 findings 4 and 14; text approved by the owner 2026-11-07):** (1) The retained flag is cleared when HOLD_OK_RB is high again and the hold-off has ended, also if no reset happened, so a stale flag cannot hide a later real brown-out. (2) The back-off of [60] s and the window of [10] min use a stored elapsed time or a stamp that survives a reset, not an absolute tick count that restarts at 0. (3) A watchdog reset (SW-010) counts like a brown-out reset: after [3] such resets in [10] min the step stays lowest until the next power-up. Whether a power-on reset keeps the memory is not verified (prototype check). Acceptance criteria to add: TC-107 cases (g), (h) and the watchdog case. Not run: no firmware.
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement replaced (annex text). Clause fates, the amendment governs where it differs from the criteria above: (1) after a brown-out reset start at the lowest step: Changed (DEFAULT cap). (2) no raise for [60] s: Kept ((Draft 1 dropped it by mistake); **also after a fall edge of GATE_OK_RB above DEFAULT** (new)). (3) after [3] brown-out resets in [10] min stay at the lowest step until the next power-up and show it on the LEDs: Changed (DEFAULT cap; window [10] min = [600] s; **the events are brown-out resets, watchdog resets and fall edges of GATE_OK_RB that arrive while the level is above DEFAULT** (new: without it a repeating limiter fault or dip with no reset raises the cap again every 0.6 s and never locks); **the lock does not catch** a power-on reset (a source that shuts off cleanly clears it), a panic or software reset, or a retention error; the indication must be visible at the DEFAULT cap and, if the ring cannot show it, by a non-LED indication (hand-off item 1)). (4) a reset with GATE_OK_RB low at the first read, or with the retained flag set, is not counted; flag cleared when GATE_OK_RB is high and the hold-off has ended: Kept (U5 stays; the flag is written from the interrupt through `store_save` (as `gate_on_edge` did), so a reset within [1] ms of the edge is not counted a second time; the edge itself is counted once from the retained `shed_seq` (boot counts `shed_seq - shed_counted`, the step counts the same difference)). (5) elapsed time or stamp survives a reset: Kept. (6) a watchdog reset counts like a brown-out reset: Kept. (7) a store that is not valid (new): New (a store whose magic does not match, read after a reset that is not a power-on reset, counts as one event and never as a lock (an image swap looks the same)). (8) retention of the flag checked on the prototype: Kept; added to the "not run" list (not verified for brown-out or power-on reset; a bench step of TC-107; the reset cause was read in `hwinfo_esp32.c`; SW-007 is relied on only after the bench result). (9) Approved fallback (b): if the retention is not shown on the prototype, only GATE_OK_RB at the first read is used: Kept (`supply_flag` is then dropped and the cost of the Approved text applies (a reset longer than the remaining hold-off is counted); TC-107 is rerun without the flag; the owner decides after the bench result).

### SW-008 Tolerance of Power Delivery traffic and source changes on the CC line

- **Statement:** The firmware shall not raise the cap while the advertised-current input changes more often than [once] per [500] ms, and shall hold DEFAULT when the input does not settle within [5] s.
- **Rationale:** Power Delivery sources and cables put traffic on the CC line, and some sources change the advertised current (RV-006 S3, S6). A filter that never settles must fail to the safe step.
- **Parent:** SYS-020
- **Acceptance criteria:** (1) the cap never exceeds the one that the true advertised value allows (TC-108 (a) to (c)); (2) an input that does not settle for [5] s or more leaves the level at DEFAULT at every step (TC-108 (d)).
- **Verification method:** Test
- **Verified by:** TC-108
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, 2026-12-05: plan 13 and annex approved, `docs/journal/2026-12-05-owner-approval-plan-13.md`; the earlier status was Draft; values in square brackets stay open until measured)
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement and criteria replaced (annex A.10). Design: SW-005 raises the cap only after [6] equal counted reads at least [100] ms apart (at least [500] ms of equal reads), and any change of a read, or a CC edge, restarts the count; so no raise can happen while the input changes more often than once per [500] ms. The level is DEFAULT whenever the count is not complete, so an input that does not settle gives DEFAULT at every step; no [5] s timer exists and `power_cap_config` gets no field for it.

### SW-009 Follow the hardware gate state and shed load when the gate closes

- **Statement:** The firmware shall read GATE_OK_RB (supply valid and no limiter fault) and CC_OK_1A5 as inputs; shall make the cap in force DEFAULT within [100] ms of a falling edge of GATE_OK_RB (edge-triggered interrupt, latency at most [1] ms, the edge latched and not missed); shall not count a reset that happens while GATE_OK_RB is low, or with the retained flag set, toward SW-007; shall treat CC_OK_1A5 as valid only while GATE_OK_RB is high; and shall hold DEFAULT while the inputs are not valid. It shall configure GPIO0 and GPIO6 as inputs only, GPIO0 without any pull, and never as outputs, and GPIO3, GPIO10, GPIO20 and GPIO21 as inputs with the internal pull-down. It shall send its console and logs over the USB-Serial-JTAG interface and shall not enable the uart0 device. A processor reset after a gate closure is expected and is not prevented (SYS-020).
- **Rationale:** The gate (ADR-0016) closes by itself after a dip of VBUS for [200] to [600] ms and drops the limit to the first step while the MCU stays up with its select line high (goldfish review of the gate, finding H2). Without readback the firmware keeps a full load on a limit that is already lower and causes a brown-out and the 60 s back-off after a cable wobble. Needs a readback line from the gate to the MCU, which HW-010 does not yet have (owner decision).
- **Parent:** SYS-020
- **Acceptance criteria:** (1) The cap in force is DEFAULT within [100] ms of a GATE_OK_RB fall (chain: latch [1] + loop bound [50] ms; fake clock, TC-109 (a)). (2) GATE_OK_RB low with CC_OK_1A5 high gives DEFAULT. (3) With the gate open, a forced FAULT_N low makes GATE_OK_RB fall, the cap is DEFAULT within [100] ms and one event is counted (TC-109 (d)). (4) A reset with GATE_OK_RB low at the first read, or with the retained flag set, does not increase the event count. (5) The inputs are not valid until GPIO0 and GPIO6 are configured: DEFAULT; the configuration calls `gpio_pin_configure` with GPIO_INPUT only (unit test). (6) Build: usb_serial is `zephyr,console`, uart0 is disabled in the final devicetree, `CONFIG_SERIAL_ESP32_USB=y`, `CONFIG_UART_ESP32` is not set, `CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y` (inspection of `zephyr.dts` and `.config`, recorded in `docs/verification/`). (7) Prototype: IO_MUX of GPIO0 and GPIO6 after start-up (FUN_WPU and FUN_WPD both 0 for GPIO0, MCU_SEL as the processor datasheet requires); the log is visible on the USB-C connector alone and a scope or logic analyser shows no UART activity on GPIO21. (8) The four unused pins read back as inputs with pull-down on the `native_sim` GPIO emulator (TC-109 (e)). (9) Bench record, not a pass value: the fall of the 5 V and 3V3 rails after a VBUS dip at full white and at the DEFAULT load.
- **Verification method:** Test
- **Verified by:** TC-109
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, 2026-11-07: all three amendments below, folded into the text above; [X] and the other bracketed values stay open until the rail hold-up and latency are measured; the Kconfig symbols are not verified by a build)
- **Proposed change (ADR-0024, owner decisions 1 and 2 of 2026-11-22, for the owner to confirm):** (1) The last sentence of the ADR-0023 paragraph below ("A limiter fault also closes the hardware gate") is withdrawn: the gate takes HOLD_OK only, a limiter fault clears GATE_OK_RB (U10) and the firmware sheds as this text says. (2) Add: the firmware shall configure GPIO0 and GPIO6 as inputs, GPIO0 without any pull, and shall never configure either as an output; acceptance criterion (e): a unit test shows that the start-up code calls gpio_pin_configure with GPIO_INPUT only for both pins, and a bench test reads IO_MUX_GPIO0_REG and IO_MUX_GPIO6_REG after start-up (FUN_WPU and FUN_WPD both 0 for GPIO0, MCU_SEL as required by the processor datasheet; the reset state of both pins is not in the evidence). With R23 (10 kohm) between CC_OK_1A5 and GPIO0 the hardware also tolerates a GPIO0 output (0.36 mA), but the readback would then be wrong. (3) SW-007: the ADR-0023 reset-loop finding (RV-017 row 3) does not apply to this hardware; a persistent overload no longer closes the gate by itself.
- **Proposed change (ADR-0023, owner decision 1 of 2026-11-18, for the owner to confirm):** step 3 is both select outputs high (both ILIM switches on); "never drive both select outputs" becomes "drive both select outputs only for step 3", and SW-005's unknown state "EN2 and EN3 both high" becomes a legal step-3 state. While the SW-005 table keeps step 3 locked (until TC-213), the firmware never drives both outputs, so `sw/app/src/gate.c` is unchanged now. A limiter fault also closes the hardware gate (GATE_OK_RB falls, as before), so the shed of this requirement ends a possible gate cycling.
- **Approved amendment, folded into the text above (2026-11-05, owner-confirmed proposal: owner approved 2026-11-07):** Add to the statement: "The firmware shall treat the CC_OK inputs as valid only while HOLD_OK_RB is high, and otherwise shall assume the lowest step. The firmware shall ignore FAULT_N while HOLD_OK_RB is low. The firmware shall disable the internal pull-ups on GPIO20 and GPIO21 before it uses the gate-enable readbacks. The firmware shall never drive both select outputs at the same time." Rationale: CC_OK_1A5 reads high with VBUS gone and 3V3 up (M2; the CC_OK_3A input of the earlier text is deleted by the owner decision of 2026-11-07); the D+ back-feed can raise FAULT_N while the gate is closed (M1); with the 100 kohm readback resistor an enabled 45 kohm pull-up gives about 2.1 V for a low gate, which is an invalid level (analysis-n1-n2-readback-backfeed.md); the select outputs must stay exclusive (HW-010 proposal). Acceptance criteria to add: a test with HOLD_OK_RB low and CC_OK inputs high gives the lowest step; a test with FAULT_N low and HOLD_OK_RB low gives no fault action; a test reads the pull-up state of GPIO20 and GPIO21 after start-up; no test or run drives both select outputs. Not checked: whether gpio_pin_configure with GPIO_INPUT clears the pull-up on this SoC.
- **Approved amendment, folded into the text above (2026-11-05, owner decision: owner approved 2026-11-07):** This paragraph adds to the earlier proposed amendment above and does not replace it. (1) Rationale, replace "closes by itself after a dip of VBUS for [200] to [600] ms" by: "closes within about 10 us of a VBUS dip and stays closed for [200] to [600] ms after VBUS returns (a short dip can give a shorter time, TC-210)"; replace the claim that the shed avoids the brown-out by: "The shed limits the time of the overload and the time in which the MCU can reset; the 5 V rail falls in under 1 ms at the assumed capacitance, so the reset is not prevented" (finding C3 of `analysis-sw005-holdoff-timing.md`). (2) Statement, replace "within [50] ms of the hold-off or the gate closing" by "within [X] ms of the falling edge of HOLD_OK_RB or of EN2 or EN3, with edge-triggered interrupts and an interrupt latency of at most [1] ms"; [X] is set from a measured rail hold-up (open, finding G10; the ADR-0010 assumption of 100 uF gives a rail hold-up of about 0.07 ms, not 50 ms). Add: "A falling edge that is shorter than the poll period shall not be missed; the firmware latches the edge." (3) Statement addition: "The firmware shall configure GPIO20 and GPIO21 as inputs without any pull (no GPIO_PULL_UP, no GPIO_PULL_DOWN) before it reads the gate-enable readbacks, and shall treat the readbacks as invalid until that configuration has completed. The firmware shall send its console and logs over the USB-Serial-JTAG interface and shall not enable the uart0 device, so that the firmware does not configure GPIO20 or GPIO21 for the UART." (4) Rationale addition: after reset GPIO20 has its pull-up enabled and GPIO21 has its output and pull-up enabled (ESP32-C3 TRM v1.4, Table 5.12-1); in Zephyr v4.5.0 gpio_pin_configure with GPIO_INPUT clears both pull bits and disables the output, and the UART driver would apply its pinctrl (GPIO21 output high, GPIO20 pull-up) if uart0 were enabled (`zephyr-usb-console-and-gpio-pull-facts.md`; source reading, no build, no hardware run). This answers the "Not checked" sentence of the earlier proposed amendment for the source level only. (5) Acceptance criteria to add: (a) the build configuration shows usb_serial as zephyr,console, uart0 disabled in the final devicetree, CONFIG_SERIAL_ESP32_USB=y, CONFIG_UART_ESP32 not set and CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y (inspection of zephyr.dts and .config, recorded in docs/verification/); (b) on the prototype, a test reads IO_MUX_GPIO20_REG and IO_MUX_GPIO21_REG after the start-up configuration and shows FUN_WPU (bit 8) and FUN_WPD (bit 7) both 0 and MCU_SEL equal to 1; (c) on the prototype the log is visible on the USB-C connector alone, and a scope or logic analyser shows no UART activity on GPIO21 after the application has started (the ROM boot print before that is tolerated by the 100 kohm readback resistor); (d) a unit test on the native or simulated build shows that the readback code calls gpio_pin_configure with GPIO_INPUT only and reports a readback taken before configuration as invalid. Open for the owner: whether the readbacks need GPIO_ACTIVE_LOW in the devicetree; whether the window between reset and the configuration call needs a hardware answer; whether a hardware measure for the rail hold-up is wanted (not recommended without a measured hold-up). The exact Kconfig symbols are not verified by a build. Tests: TC-109 outline (Draft).
- **Approved amendment, folded into the text above (2026-11-06, goldfish review RV-010 finding 15; status Proposed: owner approved 2026-11-07):** This paragraph adds to the earlier proposed amendments above. (1) Decision recommended to the owner: the requirement is "shed the load in [X] ms", not "avoid the reset". A reset after a gate closure is expected and tolerated, because the gate closes within about 10 us and the 5 V rail falls in under 1 ms (hold-up about 0.07 ms at the assumed 100 uF), which the firmware cannot beat. (2) In the acceptance criteria, replace "and no brown-out back-off starts" by: "and a processor reset that happens while HOLD_OK_RB is low, or with the retained flag of SW-007 set, does not increase the brown-out counter of SW-007". (3) Statement: remove any wording that says the shed prevents the reset; the shed shortens the time of the overload and gives the processor a lower load for the restart. (4) [X] stays a bracketed placeholder. Bench item to add (TC-109): measure the fall of the 5 V and 3V3 rails after a VBUS dip at full white and at the lowest-step load, and record the hold-up time and the 3V3 value at which the processor resets; [X] is set from that record. Open for the owner: whether bulk capacitance to ride through a dip is wanted (cost, inrush and SYS-021; not recommended without the measured hold-up). Not run: no bench, no firmware.
- **Approved amendment, folded into the text above (owner decision of 2026-11-07, ADR-0018 option E; text approved by the owner 2026-11-07):** The hold-off readback becomes GATE_OK_RB = gate ok AND no limiter fault (an AND gate on the former HOLD_OK_RB pin). Everywhere SW-009, SW-005, SW-006 and SW-007 say HOLD_OK_RB they mean this signal. The sentence "It shall ignore FAULT_N while HOLD_OK_RB is low" is removed. The acceptance criterion "FAULT_N low and HOLD_OK_RB low gives no fault action" is replaced by: "with the gate open, a forced FAULT_N low makes GATE_OK_RB fall, the LED load is within the lowest-step budget within [X] ms, and the select outputs go low." Not run: no firmware.
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement replaced (annex text). Clause fates, the amendment governs where it differs from the criteria above: (1) read the hold-off and gate-enable state back: Changed (GATE_OK_RB only; EN2 and EN3 readbacks removed). (2) shed to the lowest-step budget within [X] ms of a falling edge of HOLD_OK_RB, EN2 or EN3 (edge-triggered, latency at most [1] ms, edge latched): Changed (to the DEFAULT budget within [X] ms of a falling edge of GATE_OK_RB; **the meaning of [X] changes**: it is the SW-006 bound of [100] ms, the chain being latch [1] + main-loop bound [50] = [51] ms (the cap in force follows the latch); the rail hold-up derivation of [X] (about 0.07 ms at 100 uF) is dropped as the source of [X]; TC-109 measures the chain and the loop). (3) do not count a brown-out during a hold-off toward SW-007: Kept. (4) treat CC_OK as valid only while HOLD_OK_RB is high: Kept. (5) when the gate state input is not readable the firmware assumes the gate closed and uses the lowest step: Changed (inputs not valid (before GPIO0 and GPIO6 are configured as inputs) give DEFAULT). (6) closing sentence: a processor reset after a gate closure is expected and is not prevented (SYS-020): Kept (SYS-020 criterion (7)). (7) TC-109 bench item: measure the fall of the 5 V and 3V3 rails after a VBUS dip at full white and at the lowest-step load, and set [X] from the hold-up: Changed (the measurement stays as a record (it shows whether a reset can come before the shed); it no longer sets [X]). (8) a fall of GATE_OK_RB while above DEFAULT counts as an event for SW-007: New (A.9). (9) GATE_OK_RB is gate ok AND no limiter fault: Changed (supply valid AND no limiter fault (U10 stays)). (10) never drive both select outputs: Dropped (no select outputs). (11) GPIO20 and GPIO21 inputs without pull before reading the EN readbacks: Dropped (no readbacks; replaced below). (12) **GPIO0 and GPIO6 are inputs, GPIO0 without any pull, never outputs** (ADR-0024 proposed change 2, criterion (e)): Kept as an amendment folded in (GPIO0 is now the only level input). (13) console and logs over USB-Serial-JTAG, uart0 not enabled; criteria (a) devicetree and Kconfig, (c) no UART activity on GPIO21: Kept (HW-006 test pads were dropped, so this rule must stay). (14) criterion (b) IO_MUX reads of GPIO20 and GPIO21; (d) unit test for GPIO_INPUT on the readbacks: Changed (applied to GPIO0 and GPIO6 (criterion (e))). (15) unused pins GPIO3, GPIO10, GPIO20, GPIO21: New (configured as inputs with the internal pull-down so that they do not float, never as outputs (design choice; they are unconnected); verified by TC-109 (e)).
- **Approved amendment (owner, 2026-12-16, "Accept them", decision D90 in `docs/journal/2026-12-16-design-review-decisions.md`; ADR-0036 Accepted; recorded by the assistant; the text above stays and the amendment governs where it differs):** GATE_OK_RB is no longer one input. Wherever SW-005 to SW-009 say GATE_OK_RB they mean: HOLD_OK (GPIO6) high AND FAULT_N (GPIO10) high; a falling edge of GATE_OK_RB is a falling edge of either line. The pin clause becomes: "It shall configure GPIO0, GPIO6 and GPIO10 as inputs only, GPIO0 without any pull, and never as outputs, and GPIO3, GPIO20 and GPIO21 as inputs with the internal pull-down."
- **Approved amendment (owner, 2026-12-24, `docs/journal/2026-12-24-board-plan-approval.md`; plan 34 and ADR-0043; the text above stays and the amendment governs where it differs):** "CC_OK_1A5 high" becomes "CC_OK_1A5 active". Active is a low level at the processor pin (GPIO0). "GPIO0 without any pull" stays: the pull-ups are on the board.
- **Approved amendment (owner, Ben Spoor, 2027-01-01, D145, `docs/journal/2027-01-01-owner-approval-plan-41.md`; plan 41; recorded by the assistant; the text above stays and the amendment governs where it differs; values in square brackets stay open until a board shows that they work):** For the board with the ESP32-C6: (1) HOLD_OK is GPIO19 and FAULT_N is GPIO7. (2) The pin clause becomes: "On the ESP32-C6 it shall configure GPIO0, GPIO7 and GPIO19 as inputs only, GPIO0 without any pull, and never as outputs; and GPIO2, GPIO3, GPIO4, GPIO5, GPIO15, GPIO16, GPIO17, GPIO20, GPIO21, GPIO22 and GPIO23 as inputs with the internal pull-down. GPIO3 can lose its pull-down when the firmware reads the orientation sensor." (3) Criteria (5) and (7) name GPIO0, GPIO7 and GPIO19; criterion (7) shows no UART activity on GPIO16; criterion (8) names the eleven pins with pull-down. Rationale: other pin functions of the module (plan 41, section 4.1; pin states at reset in `docs/verification/reports/esp32-c6-facts.md`). The text for the ESP32-C3 stays for the development kit.

### SW-010 Restart of a hung firmware returns the current limit to the lowest step

- **Statement:** The firmware shall service the hardware watchdog only from the main loop that runs the cap logic and writes the LED frames, so that a hang of that loop restarts the processor within [10] s (SYS-027) and the cap is then DEFAULT. The watchdog timeout is [8] s. A watchdog reset counts toward the back-off of SW-007.
- **Rationale:** Owner decision of 2026-11-07 (RV-010 finding 14): a hung firmware with a select output high keeps the top step, and the hardware gate cannot lower it while the CC IC reports 1.5 A (ADR-0016 item 5). A restart that returns the select outputs to low (pull-downs, ADR-0010) is the only recovery that does not need a new part. It does not replace HW-013.
- **Parent:** SYS-020
- **Acceptance criteria:** In a test build, a forced hang of the select loop with a select output high restarts the processor within [10] s. After the restart both select outputs are low until SW-005 raises a step again, and the input limit is at most [623] mA until then. The watchdog is not serviced from an interrupt or a timer callback that keeps running while the loop is hung.
- **Verification method:** Test
- **Verified by:** TC-110
- **Category:** Safety
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, 2026-11-07; [10] s stays open; the select pin state at reset is checked on the prototype)
- **Approved amendment, folded into the text above (owner decision of 2026-11-07, RV-011 finding 14; text approved by the owner 2026-11-07):** The watchdog timeout is [8] s so that the restart and the boot time fit inside the [10] s of the statement. A watchdog reset counts toward the brown-out back-off of SW-007. Acceptance criterion to add: a repeated forced hang (3 times in 10 min) leaves the step lowest until the next power-up (TC-110). Not run: no firmware.
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement replaced (annex A.12). Fate: "the loop that also drives the select outputs" Changed to the loop above; "select outputs are then low" Changed to "cap is DEFAULT"; criterion "input limit at most 623 mA until then" Dropped; ISR and timer rule Kept (the loop is a `k_msleep` loop, not a timer, and runs at least every [50] ms, SW-011 criterion 11); the criterion "repeated forced hang (3 times in 10 min)" Kept (the lock of SW-007 applies). **The [10] s bound holds only if the LED frame loop is the loop that feeds the watchdog; until the LED driver exists it is the loop of `main.c` that runs `power_cap_step`.** During the hang the LEDs hold the last frame (ADR-0004 item 5, RISK-002). Verified by TC-110.

### SW-011 Cap table and single output point for the LED frames

- **Statement:** The firmware shall pass every LED frame through one output function that, when the estimated LED current of the frame (or of the reference frame of the animation, when one is set) exceeds the budget of the cap in force, scales all channels of the frame by the same factor so that the estimate of the sent frame does not exceed the budget, that sends a frame that fits unchanged, and that keeps the last requested frame and sends it again when the cap changes. The loop that sends frames and runs the cap logic shall run at least every [50] ms.
- **Rationale:** ADR-0004 item 3 (the limiter is the last step before the driver); a cap that is never re-sent does nothing; owner answer 5 of 2026-12-04: a total budget, so that one LED can be bright and more LEDs reduce the total level. The reference frame is the prototype's proposal for level mode (`spike-adr0004-limiter-prototype.md` section 7.3). The loop bound is part of the SW-006 chain. The estimate is a model from per-channel currents and a margin (S1); a wrong model is a failure row of the plan; without a reference frame a pattern whose lit count changes changes in brightness. **Form:** two clauses, the output function and the loop bound that it needs; the loop bound is the precondition of the re-send and criteria (4) and (11) test them apart, so one requirement keeps the SW-006 chain in one place.
- **Parent:** SYS-020
- **Acceptance criteria:** (1) Budgets in microamps (bracketed until S1 and the owner's approval of S1): DEFAULT [S1], HIGH_LOCKED [S1], HIGH [S1], each an LED budget = total limit minus the non-LED load of [453.6] mA (SYS-020 states total current, SW-011 LED current); the 10 % margin of SYS-020, the S1 spread margin and the dark current of all LEDs, with the same margin, are included; HIGH_LOCKED is assumed, not evidenced, until TC-213. (2) For every value of every channel of one LED, for a coarse multi-LED grid, for the edge frames and for at least [10 million] random frames with a fixed seed, at a stepped range of budgets, the estimated current of the sent frame is at most the available budget (budget minus the dark current of all LEDs; floor rounding; also with a reference frame). (3) When no reference frame is set, a frame whose estimate fits is sent unchanged (with a reference set, criterion (10) applies), and sending a sent frame again changes nothing. (4) A cap change sends the held request again, limited to the new budget, at the next pass of the loop of criterion 11. (5) The first frame after every reset is the all-dark frame of ADR-0004 item 5 (SYS-011 defines what follows). (6) A request with a lit channel that is sent with every channel dark (no budget left, or a scale that floors every channel to 0) is reported to the caller as "no budget" (the symbol is in the plan). (7) Scale granularity is 1/256. (8) **Integration with the real LED driver is not verified until the driver exists; the criteria above are verified with a recording driver stub, and a driver integration test case is a release condition for this requirement.** (9) The budgets and the unlock flag are compile-time values of the signed image; no network input, web page, API, update parameter or stored setting changes them; a CI check fails if the build values differ from the owner-approved table. (10) With a reference frame set, the scale does not change while the lit count or the level changes (a growing arc, a pulse), the bound of (2) still holds, and removing the reference returns to the per-frame scale. (11) The loop that sends frames and runs the cap logic runs at least every [50] ms, also during a Wi-Fi scan, a TLS handshake and a flash write of an update (measured, TC-109). (12) No source file under `sw/app/src` except `led_out.c`, `led_driver.h` and the driver's own files includes the driver header or names `led_driver_send` (CI check `check_led_choke_point.py`; tests define the symbol as a stub and are not scanned). (13) Until TC-213 allows HIGH, the HIGH budget has host evidence only.
- **Verification method:** Test, Analysis
- **Verified by:** TC-111
- **Category:** Safety
- **Regulatory:** EN 62368-1 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, 2026-12-05: plan 13 and its annex approved, `docs/journal/2026-12-05-owner-approval-plan-13.md`; values in square brackets stay open until S1 and the bench; integration with the real LED driver is not verified until the driver exists (criterion 8))
- **Dated note (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-s1.md`; table `docs/verification/power-budgets.json`, report `docs/verification/reports/power-budget-no-gate.md`):** the bracketed budgets of criterion (1) are fixed as follows. LED budget DEFAULT 46 400 uA, HIGH_LOCKED 396 400 uA, HIGH 896 400 uA (total limit 500, 850 and 1350 mA minus the non-LED load of 453.6 mA); channel current 14 400 uA (12 mA typical with a 20 % margin, an assumed margin), dark current 1200 uA per LED (1 mA from ADR-0004 with the same margin, not measured), scale step 1/256, hue limit 5 degrees. HIGH_LOCKED stays assumed until TC-213; the dark current and the channel maximum stay open until TC-219. The CI check of criterion (9) compares the build values with this table (S2).
- **Approved amendment (owner, Ben Spoor, 2027-01-01, D145, `docs/journal/2027-01-01-owner-approval-plan-41.md`; plan 41; recorded by the assistant; the text above stays and the amendment governs where it differs; values in square brackets stay open until a board shows that they work):** Criterion (1) for the ESP32-C6: "DEFAULT 75 200 uA; HIGH_LOCKED 346 000 uA; HIGH 846 000 uA. The budget is 0 at DEFAULT while the radio is in the full mode and the source does not advertise at least 1.5 A, and at each cap while a limit of the radio could not be set and the radio could not be stopped." Rationale: other currents of the module (D138, D140). The values are in `docs/verification/power-budgets.json`. The rule for the budget 0 follows in step 5 of plan 41; until then the firmware for the ESP32-C6 is not for a board.

### SW-012 Flow validation and limits

- **Statement:** The flow validator shall reject a flow that breaks a limit, a type rule, the one-wire-per-input rule, an unwired input without default, a parameter range or the acyclic rule, and shall return a named error code (annex section 12) with the node and the offset, and shall store nothing.
- **Rationale:** Imported flows are untrusted (SYS-005); bounded validation gives bounded run time.
- **Parent:** SYS-056, SYS-005
- **Acceptance criteria:** Each limit is rejected one over and accepted at the limit; every `FLOW_ERR_*` code of the annex has a corpus file that gives exactly that code; the parameter table of the annex is checked at both ends of every range; the flow of the annex example is accepted.
- **Verification method:** Test
- **Verified by:** TC-352
- **Category:** Robustness
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-013 Fuzz tests of flow input

- **Statement:** The flow parser, validator and compact-form loader shall each have a fuzz test that runs on the PC.
- **Rationale:** SW-003 extended to the new parsers.
- **Parent:** SW-003, SYS-005
- **Acceptance criteria:** [10000] mutated inputs per run and a run of at least [1] hour before each release, with no crash, hang or sanitizer finding; found inputs become regression files in the corpus.
- **Verification method:** Test
- **Verified by:** TC-353
- **Category:** Robustness
- **Regulatory:** CRA Annex I Part I (2)(h)-(j) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-014 Credential slot binding

- **Statement:** The device shall send the credential of a slot only to the exact scheme `https`, host and port stored in the slot, shall refuse loopback, link-local, multicast and own addresses and hosts not on the approved list, and shall follow no redirect when a credential is attached.
- **Rationale:** An imported flow must not move a token to another host (plan 30 section 4.4; main attack of the feature).
- **Parent:** SYS-041, SYS-007, SYS-016
- **Acceptance criteria:** Host normalisation and match cases: other host, other port, scheme `http`, userinfo, upper case, trailing dot, IPv6 literal, non-canonical IPv4, refused addresses each give no match. Network cases (redirect, rebinding at connect, `http` with credential, no time) are tested in increment 1b.
- **Verification method:** Test
- **Verified by:** TC-358
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2)(d)-(f) *(verify)*; RED Art. 3(3)(d), (e) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)
- **Approved amendment (owner, 2026-12-25, D117, `docs/journal/2026-12-25-owner-approval-plan-38.md`):** The PC simulation may contact the loopback address. The image of the device never has this option; the build check looks for it.

### SW-015 Engine resource and time budgets

- **Statement:** The flow engine shall run one event in at most [2] ms and one tick in at most [5] ms, shall use no heap after initialisation, shall stay within [24] KiB RAM for [4] enabled flows, and shall not block the watchdog.
- **Rationale:** SYS-026 margins and SW-011 criterion 11 (loop period). Figures are placeholders until the spike of plan 30.
- **Parent:** SYS-026, SW-011
- **Acceptance criteria:** A property test with random valid graphs at the limits shows no heap call after init and no budget overrun on the PC; the bench figures (RAM, event cost, tick time, 36-LED send time, settings area) are within the budgets on the target. Not run on the target.
- **Verification method:** Test, Analysis
- **Verified by:** TC-361
- **Category:** Performance
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-016 Flow audit log

- **Statement:** The device shall log flow enable, disable, import, delete, fault, rate clamp and safety hold with the flow id, a name limited to `[A-Za-z0-9 _.-]` and the first [8] hex digits of the SHA-256 of the canonical text, at most [1] fault or hold line per [10] s per flow, with no values, credentials or URL query strings.
- **Rationale:** Auditability (process section 5); no secret in logs; bounded log volume.
- **Parent:** SYS-042, NEED-025
- **Acceptance criteria:** Each event writes one line with the stated fields; a storm of faults writes at most one line per window; a search of the log for the slot secret finds nothing.
- **Verification method:** Test
- **Verified by:** TC-362
- **Category:** Auditability
- **Regulatory:** CRA Annex I Part I (2)(l) *(verify)*
- **Priority:** Should
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-017 Flow storage durability

- **Statement:** The device shall store flows in the compact form with a CRC-32 and schema number, shall survive a power cut at any write step without running a partial flow, shall disable flows of a newer schema after a rollback without rewriting them, and shall limit saves to [6] per hour.
- **Rationale:** SYS-019 and SYS-029; flash wear.
- **Parent:** SYS-019, SYS-029
- **Acceptance criteria:** Fake-store power cut at each step: the old set stays valid or the fault indication shows; a corrupt checksum disables the flow; the byte golden vector of the annex example matches; migration old to new and rollback new to old behave as stated. (Increment 1b for the store; the compact form in 1a.)
- **Verification method:** Test
- **Verified by:** TC-364
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-018 Authentication, CSRF and encoding of flow management

- **Statement:** The device shall allow import, enable, disable, delete, restore of presets and credential slot changes only in a logged-in session with a valid CSRF token, shall encode every imported string on the page and shall escape it in logs.
- **Rationale:** A flow changes what the device contacts and shows (SYS-016, ADR-0006, ADR-0039). Stored XSS and log injection come from imported text.
- **Parent:** SYS-016, SYS-039, SYS-060
- **Acceptance criteria:** Requests without a session or token are refused; strings with markup and control characters are shown encoded and logged escaped; a long name does not hide a summary line. (Increment 1b.)
- **Verification method:** Test
- **Verified by:** TC-365
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2)(d) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-019 Unknown until the first value

- **Statement:** At load every source node shall output the state `unknown`, the engine shall run an initial pass, and a node shall compute only when all its wired non-event inputs are valid.
- **Rationale:** SYS-011: unknown until the first valid update. The initial pass lets the preset show it.
- **Parent:** SYS-011, SYS-056
- **Acceptance criteria:** After load the first frame of each preset is the `unknown` appearance; `latch`, `hyst` and `stale` have the stated initial outputs; an event input never blocks a node.
- **Verification method:** Test
- **Verified by:** TC-366
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-020 Event queue without silent loss

- **Statement:** Each source output port shall keep the latest pending value, event outputs shall share an ordered queue of [16] entries, an overflow of that queue shall raise the flow fault, and posts above the rate limit shall be coalesced, counted and logged.
- **Rationale:** A silent drop could leave an old state (stale green).
- **Parent:** SYS-005, SYS-010, SYS-056
- **Acceptance criteria:** A storm of pushes leaves the latest value shown; a full event queue raises the flow fault; a post on another port does not overwrite a pending value; memory stays bounded.
- **Verification method:** Test
- **Verified by:** TC-367
- **Category:** Robustness
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-021 Level arc of a flow

- **Statement:** The `fx.level` node shall light `floor(level x 32 / 1000)` ring LEDs in the fill order of SYS-047 from its start input, shall light a partial LED in proportion to the remainder only when the remainder is above 0 and fewer than 32 LEDs are lit, and shall not use the centre LEDs.
- **Rationale:** SYS-032 and SYS-047 as a node; the 100 % case must not overwrite the start LED.
- **Parent:** SYS-032, SYS-047
- **Acceptance criteria:** Levels 0, 250, 500, 516, 750 and 1000 permille give 0, 8, 16 (+ the 17th at 512/1000), 24 and 32 lit LEDs; several start values and a failed sensor (start 0) are tested; the limiter may dim lit LEDs as SYS-032 states.
- **Verification method:** Test
- **Verified by:** TC-368
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-022 HTTPS polls of a flow

- **Statement:** A poll node on `https` shall verify the server certificate against the trust store of SYS-030, shall wait for valid time (SYS-031) and shall show the connection-error indication if time is not available.
- **Rationale:** Polls name any host; plain trust of unknown servers would defeat the credential rules.
- **Parent:** SYS-030, SYS-031, SYS-007
- **Acceptance criteria:** A poll to a server with an untrusted certificate fails; a poll before time is valid waits; the connection-error indication shows when time never arrives. (Increment 1b.)
- **Verification method:** Test
- **Verified by:** TC-369
- **Category:** Security
- **Regulatory:** RED Art. 3(3)(d) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SW-023 Atomic change of settings

- **Statement:** The firmware shall store all settings together as one image with a sequence number and a CRC-32, shall never write to or erase the last good image before a newer good image exists, and shall start with the newest good image or with the defaults.
- **Rationale:** SYS-019 asks for the old or the new settings after a power cut, never a mixture (ADR-0042).
- **Parent:** SYS-019
- **Acceptance criteria:** A power cut at each byte of a save and at 64 points of each erase, and 100 000 random cuts, always give the complete old or the complete new settings at the next start. A save that fails leaves the old image valid, and the firmware reports the settings as not saved.
- **Verification method:** Test
- **Verified by:** TC-371
- **Category:** Reliability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Yes to all, approve the plan and requirements, go"; recorded by the assistant, `docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`)

### SW-024 No flash erase during operation

- **Statement:** The firmware shall erase the settings area only at start, before it raises the cap above DEFAULT and while the LEDs are dark, and shall write at most [64] bytes to the settings area in one pass of the main loop.
- **Rationale:** The processor stops during an erase. It then cannot react to a weaker USB source (SW-006) and cannot run the main loop in time (SW-011).
- **Parent:** SW-006, SW-011, SYS-019
- **Acceptance criteria:** A test records each erase and write with the state of the device: no erase after the first pass of the operating loop, no write above [64] bytes, and at most one write in a pass. On the board, one write keeps the loop period of SW-011 and the interrupt time of SW-009.
- **Verification method:** Test
- **Verified by:** TC-372
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Yes to all, approve the plan and requirements, go"; recorded by the assistant, `docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`)
- **Approved amendment (owner, 2026-12-25, D117, `docs/journal/2026-12-25-owner-approval-plan-38.md`):** "The settings area" means all areas with settings, logins and certificates together: at most [64] bytes and one write in a pass for all of them.
- **Approved amendment (owner, 2026-12-31, D135, `docs/journal/2026-12-31-owner-approval-plan-40.md`):** During a firmware update, the firmware can erase the slot of the new image, only while the cap is DEFAULT and the ring shows the steady update picture. The criterion becomes: no erase after the first pass of the operating loop, except in the slot of the new image during an update; such an erase stops the processor for at most [500] ms.

### SW-025 Complete erase of old settings

- **Statement:** After the firmware reports that a wipe is in force, the next start that no power cut interrupts and that has no flash error shall leave no byte of an earlier setting in the settings area. Until then, the firmware shall use the defaults and refuse changes. A power cut before that report shall leave the complete old settings or a wipe in force.
- **Rationale:** Old images stay in the other sectors. They can hold a Wi-Fi password (SYS-041).
- **Parent:** SYS-041
- **Acceptance criteria:** After a wipe in force, a cut at each step of the start and one more start, the settings area holds no byte of the earlier images. A cut at each byte before the report gives one of the two states and never a mixture.
- **Verification method:** Test
- **Verified by:** TC-373
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Yes to all, approve the plan and requirements, go"; recorded by the assistant, `docs/journal/2026-12-24-settings-plan-and-requirements-approval.md`)
- **Approved amendment (owner, 2026-12-25, D117, `docs/journal/2026-12-25-owner-approval-plan-38.md`):** The rule applies to each area that is wiped. Removing a connection is a wipe of its area.
- **Approved amendment (owner, 2026-12-26, D123, `docs/journal/2026-12-26-owner-approval-plan-39.md`):** Add: "The firmware shall have an operation that replaces the content of an area and erases all older content (purge)." Acceptance: after a purge with a power cut at each write and each erase, and a new start, the area has the old or the new content, and after the complete reset no byte of the removed records is in the flash.

### SW-026 Time limit of a connection

- **Statement:** The push receiver shall end each connection at most [5] s after it accepted it, whatever the client sends or does not send, and shall serve a correct request while one other client keeps its connection open without a complete request.
- **Rationale:** In the trial of 2026-12-25 one client with half a request blocked the HTTP server of Zephyr for all others (ADR-0044).
- **Parent:** SYS-005, SW-002
- **Acceptance criteria:** One client that sends half a request does not delay a correct request by more than [1] s. One client that stops in the TLS handshake delays it by at most [3] s. These clients, and one that does not read its answer, lose their connection within [5] s.
- **Verification method:** Test
- **Verified by:** TC-381
- **Category:** Robustness
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-25, in the working session; recorded by the assistant, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`; values in square brackets stay open until measured)
- **Approved amendment (owner, 2026-12-26, D123, `docs/journal/2026-12-26-owner-approval-plan-39.md`):** The requirement applies to all connections that the device accepts. Replace "and shall serve a correct request while one other client keeps its connection open without a complete request" by "and shall end a connection that sends no byte of a request within [1] s after the handshake" (owner decision D120). Acceptance: one client that sends half a request, or stops in the handshake, delays a correct request by at most [5] s.

### SW-027 Storage of the device identity

- **Statement:** The firmware shall make the device key, its certificate and the push token at the first start, shall store them together in an area separate from the settings, shall use them again at each later start, and shall not start the push receiver when they are not available.
- **Rationale:** A new key at each start breaks the pin of the sender. A separate area can get encryption later (ADR-0007 item 6). A receiver without a stored identity would accept nobody or, worse, a guessable token.
- **Parent:** SYS-034, SYS-004
- **Acceptance criteria:** Two starts give the same certificate and the same token. A power cut during the first start gives a complete identity at the next start. With a damaged area, the device makes a new identity and logs that it did. With flash errors, the light works and no port is open. No log line has the token or the private key.
- **Verification method:** Test
- **Verified by:** TC-382
- **Category:** Security
- **Regulatory:** RED cybersecurity, CRA *(guidance)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-25, in the working session; recorded by the assistant, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`; values in square brackets stay open until measured)
- **Approved amendment (owner, 2026-12-26, D123, `docs/journal/2026-12-26-owner-approval-plan-39.md`):** (1) The setup passphrase (SW-033) is a part of the identity. (2) A push token that the user makes later is stored in the settings and has precedence over the first one. (3) The firmware makes an identity only while the radio runs (ADR-0008 item 2); without a radio there is no identity.

### SW-028 Limits of a poll

- **Statement:** The firmware shall do one poll at a time, shall end each poll at most [20] s after its start, whatever the server sends or does not send, shall accept at most [8] KiB of headers and [1024] bytes of body, shall follow no redirect, and shall keep the reason of the last failed poll for the user interface.
- **Rationale:** The server is untrusted input. TLS code can read for ever from a server that never stops (RV-050 finding 1). Without the reason, a user cannot tell a wrong certificate from a server that is down.
- **Parent:** SYS-005, SYS-006
- **Acceptance criteria:** Servers that are silent at each step, that send slowly, and that send without end, each lose the poll within the limit. At the same time a correct push is shown within [1] s. A redirect causes no second connection. For a wrong authority, a wrong name, an expired certificate, a refused login and a job that does not exist, the interface shows a different reason.
- **Verification method:** Test
- **Verified by:** TC-387
- **Category:** Robustness
- **Regulatory:** CRA Annex I Part I (2)(h)-(j) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, 2026-12-25, D117, `docs/journal/2026-12-25-owner-approval-plan-38.md`)

### SW-029 Storage of a connection

- **Statement:** The firmware shall store the address, the login and the certificate of a server as one record that changes completely or not at all, shall give the token to no interface and no log, and shall refuse a user without a token when the host, the port, the user or the certificate is new.
- **Rationale:** A mixture of an old token and a new address sends the token to a wrong server (SW-014). A person who can use the interface must not be able to read the token, or to send it to their own server.
- **Parent:** SYS-007, SYS-019, SW-014
- **Acceptance criteria:** A power cut at each write gives the complete old or the complete new connection. A change of the host, the port, the user or the certificate with a user and an empty token field is refused. An empty user and token remove the login. A search of the log and of all answers of the interface does not find the token. After the connection is removed, no poll starts, and after the next start the flash does not have the token.
- **Verification method:** Test
- **Verified by:** TC-388
- **Category:** Security
- **Regulatory:** RED Art. 3(3)(d), (e), CRA Annex I Part I (2)(d)-(f) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, 2026-12-25, D117, `docs/journal/2026-12-25-owner-approval-plan-38.md`)

### SW-030 Wi-Fi states and stored network

- **Statement:** The firmware shall join only a network that the user stored or tries in the setup or the web interface, shall try again without end after a loss with waits of at most [60] s, shall store a new network only after the device got an address in it, and shall go back to the old network when a change fails.
- **Rationale:** A device must come back by itself after a router restart. A wrong password must not cut the device off. A false router must not open the setup network.
- **Parent:** SYS-012, SYS-019
- **Acceptance criteria:** For each state and event of plan 39 section 4.2 the next state is as in the table. After a loss of [5] min the device joins within [95] s after the network is back (a wait of 60 s and a try of 30 s). A change to a network with a wrong password ends in the old network. Only the button, or a factory reset with the password, takes a device with settings to the setup network. A fault of the flash does not. A power cut during a save gives a device with all settings or without.
- **Verification method:** Test
- **Verified by:** TC-389
- **Category:** Robustness
- **Regulatory:** RED Art. 3(3)(d), (e), CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)

### SW-031 Sessions of the web interface

- **Statement:** On the network of the user, the web interface shall accept a change only with a session cookie that the device made at a login, a CSRF token of that session and an origin that equals the address of the page, shall keep at most [2] sessions, and shall end a session after [15] min without a request of the user, after [8] h, at logout, at a change of the password and at a restart.
- **Rationale:** SW-018 needs a session but gives no rules for it (ADR-0048).
- **Parent:** SYS-016, SW-018
- **Acceptance criteria:** For each request of the interface that changes something: without a session 401; with a session and a wrong token or origin 403; nothing changed. Each end of a session is tested. An automatic request of the page does not extend a session. In setup mode a change needs the origin `http://192.168.4.1`, and a client of another interface gets no answer. Random values have 128 bits.
- **Verification method:** Test
- **Verified by:** TC-390
- **Category:** Security
- **Regulatory:** RED Art. 3(3)(d), (e), CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)

### SW-032 Limits of a web request

- **Statement:** The firmware shall read each request with fixed limits for the headers [2048 bytes], the body ([1024] bytes for a push, [4096] bytes for the web interface) and the time, shall check the right to a path before it reads the body, and shall not use a header that is too long or occurs two times.
- **Rationale:** The reader is the first code that gets data from the network (RISK-018).
- **Parent:** SYS-005, SW-026
- **Acceptance criteria:** Each limit is tested at its value and one over. A request without a right gets its answer before the device reads the body. Each cut of a request into parts gives the same answer. Random input gives no memory error.
- **Verification method:** Test
- **Verified by:** TC-392
- **Category:** Security
- **Regulatory:** RED Art. 3(3)(d), (e), CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)

### SW-033 Setup passphrase

- **Statement:** The firmware shall make a setup passphrase of 16 characters from 32 different characters with the random generator of the chip while the radio runs, shall keep it through each reset and update, and shall write it only to the USB console: one time when it makes it, and again only when the button is pressed for [3] s within [10] s after a start.
- **Rationale:** ADR-0006 items 2, 4 and 7.
- **Parent:** SYS-013, SYS-041
- **Acceptance criteria:** 1000 passphrases of the test are different and have only permitted characters. After both resets, and after damage of one flash area, the passphrase is the same. No other log line, and no answer of the network, has it. A power cut during a factory reset does not change it. The quality of the random numbers needs a board.
- **Verification method:** Test
- **Verified by:** TC-393
- **Category:** Security
- **Regulatory:** RED Art. 3(3)(d), (e), CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)

### SW-034 Content of the web pages

- **Statement:** The firmware shall serve pages that load nothing from another server, that have a content security policy without `unsafe-inline`, and that show each text from the network or the user as text.
- **Rationale:** A network name or a job name can have markup in it.
- **Parent:** SYS-014, SW-018
- **Acceptance criteria:** A page in a browser with the Internet blocked works and has no error. A network name and a job name with markup are shown as text, and no script in them runs. The policy blocks a script that a test adds to the page.
- **Verification method:** Test
- **Verified by:** TC-394
- **Category:** Security
- **Regulatory:** RED Art. 3(3)(d), (e), CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)

### SW-035 Supervision of the network threads

- **Statement:** The firmware shall restart when the server worker or the Wi-Fi thread does not run for [60] s, at most one time in [1] h.
- **Rationale:** The watchdog of the light does not see a network thread that hangs.
- **Parent:** SYS-027
- **Acceptance criteria:** A test stops each thread: the device restarts one time and works again. A second stop in the same hour gives no restart. The light goes on until the restart.
- **Verification method:** Test
- **Verified by:** TC-395
- **Category:** Robustness
- **Regulatory:** CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)

### SW-036 List of events

- **Statement:** The firmware shall keep the last [32] events of logins, changes of credentials and settings, resets, and joins and losses of the network, with the time since the start, and shall show them to a user with a session.
- **Rationale:** The owner can see that someone tried to log in or changed something.
- **Parent:** SYS-016
- **Acceptance criteria:** Each kind of event is in the list after its cause. The list has no password, token, network name or other text from outside.
- **Verification method:** Test
- **Verified by:** TC-396
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-26, D123, with plan 39; recorded by the assistant, `docs/journal/2026-12-26-owner-approval-plan-39.md`; values in square brackets stay open until measured)
- **Approved amendment (owner, 2026-12-31, D135, `docs/journal/2026-12-31-owner-approval-plan-40.md`):** The list also has the events of firmware updates: started, installed, went back, refused, cancelled.
- **Approved amendment (owner, Ben Spoor, 2027-01-01, D145, `docs/journal/2027-01-01-owner-approval-plan-41.md`; plan 41; recorded by the assistant; the text above stays and the amendment governs where it differs; values in square brackets stay open until a board shows that they work):** The list also has the event of a limit of the radio that could not be set (SW-045 (4)). The code follows in step 5 of plan 41.

### SW-037 Stack overflow

- **Statement:** The firmware shall detect when a thread or an interrupt goes past the end of its stack, or writes past the end of a protected local buffer. It shall then stop and restart within [10] s.
- **Rationale:** Without a check, the device continues with damaged memory. On a board one of two overflows gave no sign (2026-12-31). An attacker can use such an error to run code.
- **Parent:** SYS-027
- **Acceptance criteria:** On a board each case of TC-399 is detected: deep calls, with interrupts on, off and in an interrupt; a jump over the end; a write past a buffer. A complete image restarts after an overflow within [10] s. Under load there is no false detection.
- **Verification method:** Test
- **Verified by:** TC-399
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Note:** A protected buffer is one that the compiler gives a mark: 8 bytes or more, in code that we compile. The closed Wi-Fi library of the chip vendor has no marks; its threads have the stack limit.
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D125, criteria D126; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-sw-037.md`; values in square brackets stay open until measured)

### SW-038 Encryption mechanisms

- **Statement:** The firmware shall offer the recommended mechanisms of the ECCG list first. It shall use an admissible mechanism only when the other side or the TLS library has no recommended one. It shall refuse all others. For one Jenkins connection, a user with a session can permit RSA keys from 2048 bits and TLS 1.2 without Extended Master Secret. This is off by default, and the web page shows when it is on.
- **Rationale:** The list names the mechanisms that experts of the EU member states accept. An old Jenkins server must not make the default weaker for each user.
- **Parent:** SYS-034
- **Acceptance criteria:** A peer with TLS 1.3 gets `TLS_AES_256_GCM_SHA384`. A peer with only TLS 1.2 gets an ECDHE suite with AES-GCM and Extended Master Secret. By default the poll refuses, before the login goes out: TLS 1.1, TLS 1.2 without Extended Master Secret, and an RSA key below 3000 bits in the chain. With the permission it accepts RSA from 2048 bits and TLS 1.2 without Extended Master Secret, and still refuses RSA below 2048 bits and TLS 1.1. The permission is off after a change of the Jenkins address. The event list records each change. The server of the device has no such permission.
- **Verification method:** Test
- **Verified by:** TC-400
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2)(e) *(verify)*
- **Priority:** Must
- **Note:** The list is "ECCG Agreed Cryptographic Mechanisms", version 3.0, the successor of the SOG-IS list. "Jenkins address" means the host and the port.
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D127, criteria D128; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-sw-038.md`)

### SW-039 Permission for an update

- **Statement:** The firmware shall accept the parts of a firmware image only from the session in which the user entered the web password for this update.
- **Rationale:** Until a private key exists, this is the main protection against foreign firmware (D131, D132).
- **Parent:** SYS-029, SYS-016
- **Acceptance criteria:** Without a session, with a wrong origin, token or password, or from another session, no byte is written and the running upload goes on. The end of the session ends the upload.
- **Verification method:** Test
- **Verified by:** TC-401
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)

### SW-040 Check before the first start

- **Statement:** The firmware shall mark a new image for its first start only if its hash, its signature, its product, its hardware and its stored-data format are correct.
- **Rationale:** The user sees the reason at once. A foreign program or a version that would erase the settings does not start.
- **Parent:** SYS-029, SW-033
- **Acceptance criteria:** Each wrong property alone gives a refusal with its own reason, and the running firmware goes on. A data format that is lower than the present one is wrong.
- **Verification method:** Test
- **Verified by:** TC-402
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)

### SW-041 Stored data before the confirmation

- **Statement:** An image that is not confirmed shall write stored data only in the format of the previous image.
- **Rationale:** The previous image must read all settings after the way back.
- **Parent:** SYS-029, SYS-019
- **Acceptance criteria:** Each setting is changed in an image that is not confirmed. After the way back, the previous image reads all of them.
- **Verification method:** Test
- **Verified by:** TC-403
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)

### SW-042 No reset before the confirmation

- **Statement:** An image that is not confirmed shall refuse a factory reset and a setup reset.
- **Rationale:** A way back in the middle of a reset has no defined result.
- **Parent:** SYS-029, SYS-041
- **Acceptance criteria:** The web page gets a refusal, and the button has no effect, until the confirmation. An update does not start while a reset is not complete.
- **Verification method:** Test
- **Verified by:** TC-404
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)

### SW-043 Result of an update

- **Statement:** The device shall show a user with a session the result of the last update, also after a restart and a power loss.
- **Rationale:** Without this, a way back looks like a successful update.
- **Parent:** SYS-029, SYS-016
- **Acceptance criteria:** After an installed update and after each kind of way back, the page shows the right result and the hash of the running image. A later restart gives no new event.
- **Verification method:** Test
- **Verified by:** TC-405
- **Category:** Auditability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)

### SW-044 No published key in a release

- **Statement:** The build with the option for a release shall fail if the update key is a key that MCUboot publishes.
- **Rationale:** With such a key everyone can sign firmware (D132 is only for tests).
- **Parent:** SYS-029, SYS-043
- **Acceptance criteria:** The check fails for each published key, and passes for a new key. CI runs both. The option is `LUMNAL_RELEASE`; the release process comes later.
- **Verification method:** Test
- **Verified by:** TC-406
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-31, D135, with plan 40; recorded by the assistant, `docs/journal/2026-12-31-owner-approval-plan-40.md`; values in square brackets stay open until measured)

### SW-045 Transmitter limit on a weak source

- **Statement:** The firmware shall operate the radio in the limited mode, unless a stable reading at the start of the firmware showed a source of at least 1.5 A.
- **Definitions:** Limited mode: without the 802.11b rates on the station and the access point, and with a transmit power of at most [18] dBm. Full mode: without these limits.
- **Scope:** the board with the ESP32-C6. The development kit with the ESP32-C3 keeps its behaviour (plan 41, section 4.4).
- **Rationale:** In the full mode the calculated load without the LEDs is 504 mA, above the 500 mA of a weak source. 18 dBm is the highest power for which the datasheet gives a current that fits (316 mA at 19 dBm, 295 mA at 18 dBm).
- **Parent:** SYS-020
- **Acceptance criteria:** (1) The mode is chosen before the first scan. Each of these gives the limited mode: 500 mA, a reading that is not stable within [1.5] s, no good supply, a lock or back-off of SW-007, an earlier restart by criterion (2) since the power-up. (2) When the source does not advertise at least 1.5 A for [1] s in the full mode, the device restarts within [1.5] s of the fall and starts in the limited mode. A shorter fall gives no restart. An erase at the start of the firmware moves these times to its end; the radio does not send then. (3) There is at most one such restart between two power-ups. (4) When a limit cannot be set, the radio stops and the firmware tries again after [30] s. At a start without an identity, it can first try three times, [1] s apart. When the radio cannot be stopped, the LED budget is 0. (5) On a board, the peak current of the module in the limited mode is at most [354] mA at 3.3 V (radio [316] mA and processor [38] mA).
- **Verification method:** Test
- **Verified by:** TC-407
- **Category:** Safety
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2027-01-01, D145, with plan 41; recorded by the assistant, `docs/journal/2027-01-01-owner-approval-plan-41.md`; values in square brackets stay open until measured)
