# RV-024 raw report: comprehension pass (stateless)

- **Subject:** `docs/plans/13-no-hardware-current-gate.md` Draft 1 (and the owner journal note of 2026-12-03).
- **Source:** report of subagent `a27653b118a13e596`, delivered 2026-12-03T23:16:31.971Z, stored unedited below the rule. Model output of an AI reviewer; no human has read it. Not a statement of the owner.
- **Resolution:** see `docs/reviews/RV-024-plan-13-no-hardware-current-gate-goldfish.md` (the table names each finding and what was done).

---

## Comprehension report on plan 13 (no review done, nothing edited, created or deleted)

**What I read:** `/home/user/busy-light/docs/plans/13-no-hardware-current-gate.md` and its owner-decision journal note. I also read `docs/process/README.md`, `planning-egm.md`, `hw.md`, `sw.md`, `system.md`, plans 07, 11 and 12 (relevant parts), ADR-0009, 0010, 0016, 0018 and 0021, the headers of ADR-0023 to 0025, `cc-ic-datasheet-evidence.md`, `spike-7-5-power-budget-paper.md`, the risk register entries (RISK-003, 025, 027, 029, 042), `sw/app/src/gate.h`, `main.c` and `CMakeLists.txt`, and `hw/kicad/spike-gate/src/layout_full.py` plus the stored `tests/data/full-r58.net`. I did not read ADR-0023 to 0025 in full, plan 08, the RV-022 raw reports, or the hwq policy beyond a grep.

### Intent
The owner has decided the product will not measure or hardware-limit its input current. The hardware current gate (HW-010) is dropped. Instead the firmware caps maximum LED brightness from the source level the TUSB321 reports (default, or 1.5 A and more). The plan is the Elephant's design doc. It replaces the gate items of plan 11 and drafts the new requirement texts for the owner to approve. A hung or reset processor leaving the LEDs on their last frame is an accepted, recorded risk (A-6).

### Architecture as I understand it
- **Hardware (netlist change only).**
  - Remove the whole gate: the select ANDs U3 and U4, the supervisor U5 with its divider R26 and R27, the readback AND U10, the TMUX step switches U14 and U15, their zeners, series resistors, pull-downs and readback resistors, and the extra ILIM resistors. The ILIM steps, HOLD_OK, SUP_SENSE and the select and readback nets disappear. Roughly 30 parts and 10 nets go.
  - Keep J1, the TVS parts, U6, the R22 shunt with its test points (as bench aids only), U1 TUSB321, and U2, the inverter that turns OUT1 into CC_OK_1A5.
  - U7 TPS2553 stays as a plain soft-start, reverse-blocking switch. One ILIM resistor, about 15 kohm, gives a fixed limit of 1610 to 1800 mA. That is above the 1350 mA budget of a 1.5 A source, so it guards only against a short or thermal fault.
  - CC_OK_1A5 and FAULT_N go to processor inputs. GPIO20 and GPIO21 become free.
- **Firmware.** One pure-C module `power_cap` replaces `gate`. It starts at the DEFAULT cap. It raises to the HIGH cap only after 6 consecutive equal "high" reads, 100 ms apart, and at least 500 ms after power-up. It drops to DEFAULT on any non-high read within 100 ms. After 3 brown-out resets in 600 s it locks DEFAULT until the next power-up. Its output is `cap_pct`, and the LED driver applies `led_scale(v, cap_pct)` with floor rounding.
- **Failure behaviour.**
  - Unreadable level or silent IC gives the default cap.
  - A hung processor leaves the LEDs on the last frame until the watchdog restarts it (10 s at most). The first frame after a restart is all dark.
  - A wrong level from the IC can overdraw a default source up to the high cap. Only the brown-out lock and the source's own protection limit that.
- **Brightness arithmetic.** It uses 36 LEDs at 12 mA per channel, so about 1296 mA at full white. Rescaling the 16-LED paper budget (LDO, TX peak) gives a default cap of about 3.5 % of full white and a 1.5 A cap of about 69 %. The plan marks this as not rerun, and S1 reruns it.

### Scope and work order
- **In scope:** records (SYS-020 amendment, HW-010 withdrawn and replaced by HW-020, SW-011 replacing SW-005 and SW-006, SW-009 withdrawn, SW-007, SW-010, HW-003 and HW-013 amended, SW-012 new, TC-111, TC-112 and TC-219 new, ADR-0030 partially superseding ADR-0010, 0016, 0023, 0024 and 0025). Also the power analysis, the firmware module with host tests, and the netlist and generator change.
- **Out of scope:** the LED driver itself, housing, antenna, ordering, the other plan 11 items (K1 test points, B3U switch, stackup), and any 3.3 V change.
- **Steps:**
  - S0: drafts, regulatory-check, goldfish review (RV-024) and owner approval. It is the gate for everything else.
  - S1: `hw/sim/power_budget.py` for 36 LEDs, plus an inrush note.
  - S2: firmware and tests on `native_sim`, then delete `gate`.
  - S3: generator and netlist edits, with no board change.
  - S4: redraft plan 11 and update the plan 12 policy in a separate owner-read change.
- **Not run, stated by the plan:** KiCad ERC and DRC, all bench tests, the USB inrush and source-tolerance figures, and the LED datasheet re-read.
- The plan asks the owner 10 questions and recommends keeping the owner's decision. It records option E, a hardware-only two-level limit from OUT1 for about 3 parts, as a challenge raised once.

### Things I could not understand or could not reconcile

**Unclear in the text**
1. **Reference point of "within 100 ms".** I cannot tell whether it runs from the source's level drop or from the read that shows it. Reads are 100 ms apart, and the TUSB321 debounce is 133 ms typical. SW-006 once had to clarify exactly this point.
2. **"Unreadable / IC silent gives default cap."** The input is one logic level. I cannot see how the firmware detects "unreadable". HW-010 says CC_OK_1A5 reads high when VBUS is gone and 3V3 is up, and the HOLD_OK guard that handled this is removed.
3. **"At least 500 ms after power-up."** I cannot tell whether this means VBUS attach or MCU reset. After a watchdog or brown-out reset with VBUS steady it looks redundant with the six reads.
4. **What survives of SW-007.** The plan says only "lowest step becomes default cap; count and lock stay". The existing text also has a 60 s back-off, HOLD_OK_RB and retained-flag rules, and an LED indication. The plan does not say what happens to these.
5. **SW-010 after the select outputs go.** The existing text says the watchdog is fed only from the loop that drives the select outputs. The plan does not say which loop feeds it now.
6. **How much of SYS-020 is replaced.** The draft replaces sentences 2 and 3 and an "Acceptance" sentence. I cannot tell whether the 2 s raise time, the gate-closure and reset wording, and the step-2-as-thermal-cap criterion are also dropped. Nothing says what replaces step 2's purpose if TC-213 fails at the high cap.
7. **Module interface.** No signatures, structs or hardware-access abstraction are given for `power_cap`; `gate` had `gate_ops`. The existing `gate_ops` would not carry over unchanged because its select writes and budget request are gone. `power_cap_tick` is named but has no signature. I do not know which module owns `led_scale`, or how `cap_pct` combines with the user brightness setting. The persistence method of the brown-out store is not stated.
8. **FAULT_N.** It is wired to an input, but the firmware rules in section 4 and the draft SW-011 do not use it. Only question 5 mentions logging and a drop to the default cap.
9. **Cap numbers.** The default and high cap values are produced in S1, after S0 approval. The plan does not say where they become normative or who approves them. HW-020 has an `[A9 value]` placeholder.
10. **Why plan 11 C1 (R28, the redundant R1 pull-up) goes "with the gate".** R1 now feeds the only level signal. RV-021 G2 said an open R1 leaves CC_OK_1A5 undefined.
11. **S3 and the stored netlist.** S3 says "regenerate `tests/data/full-r58.net`" and also "the stored board is untouched". The stored-board tests read that file. Plan 11 used a separate `r58r8` profile so those tests stay green until its S6. I cannot tell which mechanism plan 13 intends, or how CI stays green between S3 and plan 11's S6.
12. **The S3 file list.** The pattern `test_gate_*.py` does not cover `test_ilim_steps.py`, `test_holdoff_cap.py`, `test_readback_margin.py`, `test_sw005_holdoff_timing.py` or `test_supervisor_options.py`. These test the matching scripts in `hw/kicad/spike-gate/sim/`. About 30 test files mention gate parts. The plan says the exact list comes from the generator, so I cannot tell whether the list is exhaustive. The "no `gate_` reference remains" repo test has no file path in S2.
13. **Minor pointers.**
    - "Replaces in plan 11: the gate items (section 7)" seems to mean plan 13's own section 7, not plan 11's.
    - "A-1" is cited for "owner said no hardware backstop". In the journal, A-1 is the "measure in software" answer, and the no-backstop wording is the opening message plus A-2.
    - The new requirements have no stated parent.

**Plan statements I could not reconcile with the files they reference**
14. **A10** says the stored schematic gives the processor no gate signals except the GPIO20 and GPIO21 readbacks. The generator (`layout_full.py` lines 677-693) and `full-r58.net` connect GPIO3 (SEL_STEP2_GPIO), GPIO10 (SEL_STEP3_GPIO) and GPIO6 (GATE_OK_RB). They also connect GPIO0 to CC_OK_1A5 through R23 (10 kohm). Plan 07's pin map agrees with the generator. So "connect CC_OK_1A5 to one processor input" is already true on GPIO0. The plan does not say what happens to R23 or to GPIO0, GPIO3, GPIO6 and GPIO10.
15. **R_SU1 and DZ1** are on the removal list while U1 (TUSB321) stays. In the generator they are the series resistor and 5.1 V zener on U1's VDD pin (6 V absolute maximum), which the 2026-11-07 HW-010 amendment calls for. U5, R6 and C33 hang on the same node. C26, C24, C25, R23, R8 and TP7 are in neither the keep nor the remove list. I cannot tell whether removing the TUSB321 supply protection is intended.
16. **LED current basis.** SYS-001 still says 36 LEDs at full white are [540] mA (15 mA per LED). The plan's A7 uses 1296 mA from the stored 12 mA-per-channel record, which is supported by `hw/evidence/parts/ws2812b-2020-v6.yaml`. The plan does not say whether SYS-001 is amended.
17. **`technical-file/03-risk-and-safety`** is empty (only `.gitkeep`). I cannot identify which rows S0 means to update there. The compliance-matrix rows that name HW-010 do exist.
18. **S2 "edit `sw/app/CMakeLists.txt` and `main.c`".** Today `CMakeLists.txt` compiles only `main.c`, and `main.c` only logs. `gate.c` is built only by its test. So the wiring is new, not an edit.
