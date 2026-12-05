# RV-024 raw report: implementation-readiness pass on Draft 2 (stateless)

- **Subject:** `docs/plans/13-no-hardware-current-gate.md` and `docs/plans/13-annex-requirement-drafts.md` (Draft 2, before the corrections that this report caused).
- **Source:** report of subagent `ad3c4f45bb35b65bd`, delivered 2026-12-03T23:54:02.572Z, stored unedited below the rule. Model output of an AI reviewer; no human has read it. Not a statement of the owner. The reviewer's remark that it assumed `CHANGELOG.md` was the user's edit is wrong: the assistant made it.
- **Resolution:** see `docs/reviews/RV-024-plan-13-no-hardware-current-gate-goldfish.md`, section "Pass 3".

---

## Readiness pass on plan 13 (Draft 2) and its annex: NO-GO

I cannot implement this "exactly, without asking questions". Five blocking gaps stop it. The first two are process gates, so most of what remains is not mine to resolve. Every part reference, net, test name and most numbers I checked are correct (see "What checked out").

### What I ran and what I did not run
- **Ran, read-only.** `check_traceability.py` gave 291 items, 0 errors, 0 warnings. `check_docs_style.py` gave no findings, but it only scans `docs/user/**`, so it says nothing about the plan, annex or requirement texts.
- **Ran, read-only, outputs in the scratchpad only.**
  - `check_part_evidence.py --netlist` on the stored netlist (0 errors) and on a scratch copy of it with the 20 parts removed.
  - `scripts/hwq/gate.py --only sch` on the same two netlists.
  - A scratch parse of `tests/data/full-r58.net`.
  - A recompute in Python of the U7 limit table, the brightness table and the TCR case.
  - `gcc -Wall -Wextra -Werror -c gate.c` (compiles clean, no Zephyr include).
  - Greps, including the annex C impact grep (it reproduces 51 files).
- **Not run.** `west twister` (`import ply` fails, as plan A11 says), any firmware build, KiCad, the generator, bench.
- **Repo state.** I changed nothing in the repository. `CHANGELOG.md` became modified at 23:39:42 while I was working. It carries a plan 13 entry that mentions "one readiness goldfish", so I assume it is your edit.
- **Scratch files.** Everything is under `/tmp/claude-0/-home-user-busy-light/f7655ba1-1ee1-5f78-a7b0-842a23e55d13/scratchpad/`. The main ones are `parse_net.py`, `strip_net.py`, `stripped.net`, `hwq_stripped.json` and `impact.txt`.

### Blocking gaps

**B1. There is no approval, so S1 to S4 cannot start, and S0 can only draft.**
- Evidence: plan:3 "**Not approved.** … No human has read it." plan:5 "No file under `sw/`, `hw/` or `mech/` changes before the owner approves this plan and its annex." plan:119 "Nothing in S1 to S4 starts before the owner approves S0". Annex:3 "Not approved". HW-020, HW-021 and SW-011 are Draft texts; SYS-020, HW-010 and SW-005..010 are Approved. ADR-0030 does not exist (grep finds it only in the plan and in RV-024-reports).
- CLAUDE.md rule 1 forbids `sw/`, `hw/` and `mech/` changes without an Approved requirement.
- Recommendation: the owner approves plan and annex, by file and SHA-256, as plan:123 says. Do not hash until RV-024 is written and this report's findings are folded in.

**B2. Ten owner questions change the design, so "no questions" is impossible.**
- Evidence: plan:166-176 "Open questions for the owner (each with a recommendation; none is decided)". They include Q1 (waive ADR-0004 item 4 and the 623 mA bound), Q2 (keep U5 and U10), Q3 (the "+20 %" reading), Q4 (the 16.2 kohm limit), Q5 (a nearly dark default ring). S1 budgets also need the owner's approval (plan:124).
- Recommendation: get the answers first. Q1 and Q5 decide whether the design is acceptable at all.

**B3. The recommended U7 limit fails the plan's own HW-020 criterion.**
- Evidence: annex:43 "at least [1.47] A and at most [1.70] A over the full temperature range, including the tolerance of the set resistor". Annex:46 criterion (1) uses "a 1 % set resistor and a TCR of [100] ppm/K … over -40 to 105 degC". Plan:170 recommends "16.2 kohm … (E96, 1 %, TCR to be added in S1)".
- My recompute from the ADR-0010 E3 equations:
  - The plan's table reproduces exactly: 1475 / 1576 / 1692 mA at 16.2 kohm, 1 %, TCR not included.
  - At 16.2 kohm, 1 %, 100 ppm/K over 80 K, the limit is 1463 to 1705 mA. That is outside the bracket, on both sides.
  - At 0.1 % with 25 to 50 ppm/K it is 1482 to 1685 mA, which is inside. This is the class `hw/evidence/parts/ilim-resistors.yaml` already holds.
- No MPN, LCSC number or evidence entry exists for a 16.2 kohm part. `scripts/fab_check.py:63` pins `ILIM_VALUES = {"R_ILIM1": "47.0k 0.1%", …}`. `sourcing.py` has no 16.2k entry. `tps2553.yaml` claims are `status: unverified`.
- Recommendation: fix the resistor class (0.1 %, 25 to 50 ppm/K) or widen the bracket before approval. Add the sourcing, fab_check and evidence work to the S3 file list.

**B4. S3 depends on an unapproved plan 11 profile, and its pass counts are on the wrong base.**
- Evidence: plan:126 "Generator under the profile `r58r8` (plan 11 S1 and S2 name it once)". Plan:144 "124 parts, 10 nets gone".
- `grep r58r8` finds no code anywhere, only docs and one hwq test. Plan 11:3-4 says Draft 4, not approved, with its NO-GO items not re-checked.
- Plan 11:60 sets the `r58r8` base at "144 -> **155** … 78 -> **80** … 134 -> **140** … 22 -> **31**". Applying plan 13 to that base (my arithmetic; plan 13's C3 also skips C57 and C58 for U3 and U4) gives about 133 parts, 70 named nets and 118 assembled references. 124 is only right against the stored `r58` base.
- The order of plan 13 S3 against plan 11 S2 is unstated, and both edit `layout_full.py`.
- Recommendation: state the dependency (plan 11 S0 and S1 first). Pin the counts per profile. Say which plan's S2 goes first.

**B5. S2 is not specified well enough to implement without questions.**
- Evidence:
  - The sketch at plan:79-80 gives `struct power_cap_ops { store_save; cap_changed; }`. The existing `struct gate_ops` (`gate.h:56-61`) has `write_selects`, `request_budget`, `store_save`, `wdt_feed` and `void *user`. The annex port map (annex:142) marks `test_tc109_edge_sheds_and_does_not_feed` and `test_tc110_only_service_feeds_watchdog` "Ported". Those tests need a `wdt_feed` op, and `power_cap_service` is meant to feed the watchdog (plan:85, 91). The sketch has neither.
  - The sketch uses undefined types: `power_cap_ctx`, `power_cap_store`, `enum reset_cause`, `enum power_edge`. It has no init function.
  - The S2 file list (plan:125) has no Zephyr glue file for the GPIO0/GPIO6 interrupt feeding `power_cap_on_edge`, the retained store, the reset cause, the watchdog feed or the `led_out` driver hookup. It also has no tests for that glue.
  - Plan:92 promises "Kconfig symbols for each bracketed value" and a devicetree overlay, with no path, board name, alias names or symbol names. `sw/app/` has no `Kconfig`, and `sw/app/boards/` holds only `.gitkeep`.
  - The TC-111 case "GPIO0 and GPIO6 configured as inputs only" (annex:129) has no suite or code location.
  - Plan:125 requires "coverage (statement >= 90 %, branch >= 80 %)" and static analysis. `scripts/ci_sw.sh:20,24` only runs twister and a build, and the plan does not list `ci_sw.sh` as a changed file.
  - Plan:142 lists a "power-fail case (reset during store write)". `gate_store` (`gate.h:41-46`) has no validity or CRC field, so there is nothing to test.
  - The SW-006 chain of "[100] ms from the edge at the pin to the cap in force at the LED output" (annex:78) has no loop-period or ISR budget. The only test is a host stub, and the end-to-end bench is not run.
- Recommendation: write the real header and ops struct. Name the glue module, `sw/app/Kconfig` symbols, overlay file and aliases. Add `ci_sw.sh` and the coverage and clang-tidy steps. Add a store validity rule. Give the SW-006 time budget a split. Note that gcc, gcov and clang-tidy exist here, so a host harness can run the pure-C suites even though twister cannot.

### Non-blocking gaps

1. **HW-014 and HW-015 are mislabelled as Approved.** Annex:54 titles A.6 "(Approved)", but `hw.md:241` and `hw.md:255` are `Status: Draft`. Fix the label. Also plan:7 reads ambiguously.
2. **Impact lists are incomplete.**
   - Requirements: HW-006 (`hw.md:83` ties GPIO20 and GPIO21 to the readbacks, which are now free), HW-012 (`hw.md:206`) and HW-017 (`hw.md:277` "TC-210 results are unchanged", `hw.md:285`). HW-017 would keep a link to a Withdrawn TC.
   - Evidence and code files: `hw/evidence/parts/sn74lvc1g11.yaml:15-16` (U3, U4), `sn74lvc1g125.yaml`, `sim/gate_rework_levels.py`, `sim/sw005_holdoff_timing.py`, `tests/test_gate_rework_levels.py`, `tests/test_pcb_quality.py:109`.
   - Risks missing from plan:133: RISK-027, 045, 048 and 051.
   - Other records: DEV-008, plan 11's Yageo DEV and the "independent gate review stays an order condition" decision (`hw.md:188`).
   - Recommendation: add these to the S0 list, because the checker cannot see stale links.
3. **Two stated numbers do not reproduce.** Plan:126 says "20 check_part_evidence errors and 28 hwq net differences". My scratch removal of the same 20 parts gives 14 errors (ilim-resistors 2, resistors 8, sn74lvc1g11 2, tmux1101 2) and 22 SQ-00 findings. The direction is right, since an early edit breaks CI. Correct the counts.
4. **Brightness table.**
   - It omits HIGH_LOCKED, the level a 1.5 A source gets until TC-213: 850 − 453.6 = 396 mA, 30.6 % of full white, channel 77.
   - Its "max channel value" column uses exact division. With the plan's own `scale_q8 = floor(256 × budget / 1296)` the default rows are 8, 4 and 1, not 9, 5 and 2.
   - Percentages and the 453.6 / 46.4 mA arithmetic check out.
5. **SYS-001 acceptance fails by construction at the default level.** Annex:27 says the luminous-intensity and 2 m criteria "are checked at both levels", but `system.md:27`'s 1600 mcd figure cannot be met at 0.8 to 3.6 % of full white. State per-level values or an explicit owner exception (Q5).
6. **HW-020 and HW-021 acceptance is weak.**
   - Annex:46 (3) uses the datasheet rise time 1.1 to 1.5 ms, which is for VIN 6.5 V, 1 uF, 100 ohm (ADR-0010 E6), not on-board conditions.
   - Criterion (4) has no reverse-current number ("not read").
   - The analysis criterion (1) has no TC, yet it sits inside "TC-219 (bench)".
   - HW-021 (2) "PORT open (tied to GND)" contradicts itself and cannot be run: U1 pin 4 is hard on GND (netlist `PORT_4`).
7. **S1 file list misses existing tests.** `bulk_cap_bounds.py:29` has `R_ILIM1 = 47.0`. `dc_bias_caps.py:62` has `N_VBUS_BEHIND_R = 3  # C24, C25, C26`. Their tests (`test_bulk_cap_bounds.py`, `test_dc_bias_caps.py`) will change but are not listed. `dc_bias_caps.py` depends on the C24/C25 count, not on R_ILIM1.
8. **S3 tests are thin.** Only counts are specified. Add tests for the R_ILIM1 value, the CC_OK_1A5 → R23 → GPIO0 path, the U5/U10 chain, and GPIO3, GPIO10, GPIO20 and GPIO21 being unconnected. Stored-netlist check: on the stored netlist, after removal, SEL_STEP2_GPIO, SEL_STEP3_GPIO and the GPIO20 and GPIO21 readback nets each keep only an MCU pin, so they become `unconnected-*` nets.
9. **TC-111 duplicates TC-105 to TC-110.** Annex:129 says TC-111 covers "SW-005 to SW-011". Define its `Verifies` link, which `check_traceability.py` requires.
10. **The RV-024 record file is missing.** `docs/reviews/RV-024-plan-13-no-hardware-current-gate-goldfish.md` does not exist, although plan:3 says a readiness pass "is recorded in RV-024" and the raw reports link to it. Expected, since it is written after this pass.
11. **Smaller inconsistencies.**
    - Plan:33 cites `layout_full.py` lines 677-693, but the GPIO20/21 readbacks are at 704-709.
    - ADR-0009 is cited for "no ADC reading", but it is Superseded by ADR-0016 for sensing.
    - Plan:164 says the new test point is CC_OK_1A5 and plan:64 says "or CC_OUT1_N". The dropped ILIM test point (TP9) leaves TP numbering unspecified.
    - A11 says "no Zephyr workspace", but `.west/config` and a `zephyr/` tree exist and only `ply` is missing.
12. **Other minor gaps.**
    - The annex A.12 fate table omits the SW-010 criterion "repeated forced hang (3 times in 10 min)".
    - Unused pins are "inputs, never outputs" with no pull stated.
    - ASan/UBSan are not mentioned (`verification-strategy.md:13`).
    - The LED evidence rests on the replacement part for the `stop_product` C965555, claims unverified. `tps2553.yaml` is also unverified.

### What checked out
- All 20 removal refs and 144 → 124 parts.
- The 10 named nets (6 vanish, 4 keep only an MCU pin).
- The keep list: R_SU1, DZ1, C26, U2, R1, R23, U5, R6, R26, R27, C1 (68n), C33, C34, U10, R8, U7, R22, J1, U6.
- GPIO mapping: GPIO0 via R23, GPIO6, GPIO3, GPIO10, GPIO20 via R14, GPIO21 via R15; GPIO1 and GPIO4 unconnected.
- R28 is absent from the stored netlist, as expected (a plan 11 part).
- U7 EN is tied to VBUS_IC.
- The 20 `gate` test names and the port map arithmetic (5 + 1 + 1 + 1 + 2 + 8 + 2 = 20).
- The ADR, RISK, TC, HW and SW quotes in the annex fate tables.
- Compliance-matrix lines 38, 47-49, 98 and 103, and INDEX line 31.
- The 36 LEDs, the LDO and 453.6 mA.
- IDs HW-020, HW-021, SW-011, TC-111, TC-219 and ADR-0030 are free.
- `hw/sim/scripts` is in `pytest` testpaths; `power_budget.py` does not exist yet.
