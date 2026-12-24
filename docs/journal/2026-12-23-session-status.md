# Status: analyses, paper and review attempt (2026-12-23)

Written so a new session can continue without the old conversation. Branch `claude/quirky-babbage-moz57s`, last commit
`f4252a6` when written. Nothing here is an approval; only the owner approves. Nothing in this entry is committed.

## What was done

| Item | State | Where |
|---|---|---|
| Layout parasitics (copper R and L, ESD and decoupling loops) | Analysis, committed | `analysis-layout-parasitics-2026-12-22.md` |
| DC drop with padne, KiTherm thermal run | Analysis, committed | `analysis-dc-drop-padne-2026-12-22.md`, `analysis-thermal-board-kitherm-2026-12-23.md` |
| Pin and part limits of every fitted pin and passive | Analysis, committed; report now states that the paper was read | `analysis-pin-limits-2026-12-23.md`, `pin_limits.py` |
| arXiv 2612.27211 (PCBUnit), full text read | Read on 2026-12-23; the idea is applied in the pin-limit report and the bench plan below | PDF text not committed |
| Bench plan for the stored board | Draft, not committed, no test yet | `hw/sim/bench_steps.yaml`, `hw/sim/scripts/bench_plan.py` |
| Datasheet check with the downloaded documents | Run; see below | `hw/evidence/` (unchanged) |

## Bench plan (draft)

- 41 steps in 7 safety phases (unpowered, power-up, DC, dynamic, RF, thermal, stress); the generator checks the order and
  the rules and found no problem (exit 0).
- 27 changes of set-up; about 176 person-minutes at 1 minute per step and 5 per change, without soak times.
- Steps that wait for firmware that does not exist yet: Y3, Y4, Y5, Y6, F1, T1, T2, S5, S7, S8.
- The generator checks that every open item (rows of `worst_case.py`, parts of `pin_limits.py`, rows of TC-219) is
  settled by a step, and that no step settles an item that is not open. TC-219 row 18 is listed as not applicable
  (ADR-0036).
- Corrected later on 2026-12-23: Y2 (debounce) limit was 203 ms, which leaves no margin to the 200 ms hold-off. It is now
  180 ms (HW-021 criterion 3). T1, T2 and S7 bands were not taken from the KiTherm report; they now give the full range
  of its section 4 for all four mounting cases (DEFAULT 61 to 106 degC, HIGH_LOCKED 80 to 154, HIGH 106 to 220).
  The S7 band is too low for the cap-not-applied run, which draws up to 1.72 A; the step says so.
- Tests: `hw/sim/scripts/test_bench_plan.py`, 12 tests, pass. They cover the debounce margin, the step order, the
  current limit of the first power-up, the stress confirmation and the risk function, and check that the generator
  reports a missing settle or a missing rail check.
- Not reviewed: the other expected bands (for example C10 and C5, which depend on the supply and on the pad choice).
- Not done: an entry in CHANGELOG; a decision whether the plan replaces `p1-bring-up-procedure.md` (which stays as
  history); the page `docs/verification/bench-plan.md` is not written (`--write` does that).

## Datasheet check

The evidence checker was run against the datasheets that could be downloaded (25 of 45 documents; the other 20 are owner
uploads or come from hosts that were not reachable). The downloads were kept outside the repository.

- SHA-256 equal for 19 documents; different for 6: `sn74lvc1g04`, `sn74lvc1g08`, `sn74lvc1g11`, `tlv75733p`, `tps2553`,
  `tps3840dl40`. For five of them the revision string on the first page matches the record, so the bytes probably differ
  from a re-download. Not verified.
- `SN74LVC1G11`: the file is revision J (the record says revision I). The 18 quotes of this part are not on the cited pages.
  The record is not changed; this needs an owner or assistant decision under HW-012.
- Quote checks: 383 quotes checked; 18 fail, all of them `SN74LVC1G11`.

## Review attempt that did not finish

- 22 reviewers were started on a frozen copy at `f4252a6` (areas: board and netlist, code, part records, evidence,
  analyses, plans, cost, process, cross-document consistency, tests, security, CI).
- All 22 stopped with the weekly limit of the model before they reported. There are no review results.
- The scratch folders hold script output only, not reviews.
- The review has not been redone. The reviewers would need the same brief (frozen copy, read only, one area each).

## Open, not decided by the assistant

- USB Type-C suspend rule (2.5 mA with 36 LEDs at the default cap): not checked; `www.usb.org` is not reachable from this
  session.
- Owner decisions from earlier notes still stand: CC1 routing (ESD array bypassed), extra vias on +5V near U7, gap pad and
  TC-213, TUSB321 OUT1 pull-ups, the evidence gaps of TVS1, TVS2 and DZ1.
- The four temporary git worktrees under the scratch folder are still registered with the repository.

## Owner decisions, 2026-12-23 (chat answers)

The owner answered eight questions in chat on 2026-12-23. These are the owner's decisions as recorded here. They are not
document approvals: nothing below sets `Approved` or `Accepted`. Written approvals are listed under "Waiting for the owner".

1. **TVS2 (button ESD diode):** "H5VHD3BC (aanbevolen)". The board carried H3V3SD3B until the change in the section "Applied after the owner's choices" below. Both parts are Promotional
   Extended (USD 0 feeder fee in the fee snapshot), so the choice changes no fee. Change needed: `sourcing/avl/esd-diode.yaml`,
   the TVS2 value in `hw/kicad/gen/layout_full.py`, schematic, board (needs pcbnew, not available here), netlists, and three
   tests (`hw/kicad/tests/test_sourcing.py`, `test_rename_geometry.py`, `scripts/tests/test_order_cost_swaps.py`). Journal D6
   stays as the record of the earlier choice.
2. **Vendor PDFs and shop pages:** "Verwijderen, hash en link bewaren". Done in the working tree: 21 files removed; hashes and
   the citing records kept in `sourcing/snapshots/evidence/VENDOR-FILES-REMOVED-2026-12-23.md`. The files stay in the git
   history on origin. Removing them from history needs a rewritten branch: a separate owner decision. The two HTML shop pages
   contained presigned storage links with tokens; they are in history too.
3. **HOLD_OK divider (R6, R29):** "R6 opnieuw doorrekenen". Done: `hw/sim/scripts/hold_ok_pairs.py`, 6 tests. Results (model
   of `hold_ok_divider.py`, margins at both limits, 0.1 V minimum): stored 100 k / 150 k: low +15 mV, high +235 mV. 100 k / 165 k:
   +113 mV and +113 mV. 100 k / 180 k: low +201 mV, high +5 mV. 47.5 k / 76.8 k: +129 mV and +139 mV. The 100 k / 165 k option
   changes R29 only. Not on the board. Still to check: JLCPCB class of 165 k (sourcing rule 15), the RESET sink current of U5
   at R6 (not checked against the TPS3808 record), and whether ADR-0036 needs a new amendment (it is Accepted; not edited here).
4. **Hold-off (HW-021 criterion 3):** "Schrappen en risico schriftelijk accepteren". Recorded as RISK-070 (draft). The HW-021
   amendment text is not drafted yet; the owner approves it. Correction: the earlier question said the owner had accepted the
   removal before. That was wrong: plan 31 is Draft.
5. **CC reading with cable return (plan 31):** "Accepteren zoals het is". Recorded as RISK-067 (the number plan 31 reserves for
   the CC reading error). The functional effect: with a real 1.5 A source the sink can stay at 500 mA.
6. **LED temperature at HIGH_LOCKED:** "HIGH_LOCKED toestaan". Against the assistant's recommendation. Recorded as RISK-071
   (draft). The model gives 129 to 154 degC; the 85 degC reference is not defined in the evidence. Not measured.
7. **Plans 32 and 33:** "Plan 33 stoppen, plan 32 stoppen tenzij bewezen". The status line of each plan is for the owner to set;
   the assistant did not change it.
8. **TUSB321 OUT1 pull-ups (R1, R28):** "Pull-ups naar een rail onder VDD + 0,3 V". Open: the rail is not chosen yet; the change
   needs an analysis, a requirement check and a board change. Nothing done.

## Corrections to answers given in chat on 2026-12-23

The questions in chat contained figures and claims that were not checked when they were asked. Corrected here:

- Question 1: the 8 V clamp of the old TVS2 part at 1 A was not calculated. The 14 V and 19 V at 20 A come from review 02 and
  were not re-read from the datasheets by the assistant.
- Question 3: the claim that no R29 with R6 = 100 k meets both limits was wrong (165 k does, see decision 3). The claim "-57 mV at
  5.5 V and 105 degC" was not reproduced: the script has no temperature term. The 180 k high-side margin at the flat 5.4 V bound
  is +5 mV, not negative at 5.5 V.
- Question 4: "USD 18.42 per board" and "test row 8" were not found in any source. "RISK-067" was not checked against plan 31
  (it is reserved there; the new risks use 070 and 071).
- Question 5: "0.1 to 0.3 ohm in the plan" and "step S1" were not checked. The plan does not count the cable drop (review 13).
- Question 6: "TUSB321 (0 to 70 degC) exceeded in 2 of 4 cases" was not confirmed and is withdrawn. "Not reachable without a flag"
  was not checked.
- Question 8: the statement that the report uses a "low zener" as its reason was not checked. The 0.06 to 0.59 V range comes from
  review 07 and was not re-calculated.

Corrections made to the reports (the wrong figures are replaced, the text says what was wrong):

- `analysis-dc-drop-padne-2026-12-22.md`: current density of 47 and 67 A/mm2 belongs to 1.21 A (1.72 A case); at 0.95 A it is
  37 and 53 A/mm2. The IPC-2221 temperature rises are not re-derived; the current they assume is not stated.
- `first-principles-fee-free-redesign-2026-12-21.md`: 16 Extended lines = USD 49.12 after D6 (TVS2 is Promotional, USD 0).
  The earlier count of 17 predates D6. A to E save 9 lines (USD 27.63), not 10.
- `second-sources-2026-12-21.md`: USB VBUS 5.5 V (project worst case), not 5.25 V; headroom 0.5 V, not 0.75 V; the TVS2 status
  says what the owner chose on 2026-12-23.
- `analysis-layout-parasitics-2026-12-22.md`: the 60 V is for a 24 A peak (8 kV / 330 ohm); the IEC first peak of 30 A gives
  about 76 V. The 100 ohm of R24 lies behind the array and does not limit the peak. The HW-025 claim for the USB stretch is
  withdrawn: an approximate check puts about 0.7 and 1.2 mm outside the exemption; `gnd_coverage.py` not run. A limit of the path
  model (copper touching a track side is not joined) is stated.
- `analysis-worst-case-2026-12-22.md`: the voltages are at the board, cable drop not counted (the table said "on the connector").

Open in the code, not changed here: `hw/sim/scripts/parasitics.py` line 323 takes min(30 A, 8 kV / (330 ohm + R)). At R = 0 that
is 24 A, while the comment says 30 A. The right peak model is an analysis decision.

## Bench plan corrections (not a board change)

- S4 reverse current: limit 1 uA per HW-020 (4), was 1 mA. The datasheet row is not read; the value is the requirement's
  working value.
- C9 R22 voltage band: high end 5.1 mV, was 5.2 mV (4.91 to 5.09 mV from 5 mohm, 1 %, 0.8 %).

Open in `bench_steps.yaml` (review 23): C4 band and limit do not follow the TC-219 row (owner restates the row); N6 limit is a
placeholder (HW-020 (2) asks for the computed band); S7 band is for 1.35 A, the cap-not-applied run is 1.72 A; TC-219 rows 2, 4,
20 and 21 have no measuring step but are listed as settled; P1 low bound (0.5 mA) depends on whether unlit LEDs count at 1 uA.
C10 cites 4.79 V; the worst-case script gives 4.78 V; the difference is within rounding and was left.

## Review results (23 areas, frozen copy f4252a6, Haiku)

All 23 reviews returned a report. Areas 01, 02, 06 and 23 were read in full and checked where stated above. The other areas
are listed in the review notes; their findings are not all verified. The main open items are the same as in the decisions.

## Waiting for the owner

- Written approval of the HW-021 criterion 3 removal (decision 4); the owner's word is in chat only.
- Written acceptance of RISK-067, RISK-070 and RISK-071 (decisions 4, 5, 6).
- (Done, see the section below) TVS2 board change (decision 1).
- R6 / R29 choice (decision 3): 100 k / 165 k changes R29 only; the BOM class and the requirement check come first.
- Rail for the TUSB321 OUT1 pull-ups (decision 8).
- LED 85 degC reference (ambient or junction) from the vendor.
- ADR-0036: its revisit rule (less than 0.1 V at either limit) is hit at 150 k / 100 k (+15 mV). It is Accepted and not edited.
- Git history of the vendor files and the presigned links (decision 2).
- Plan 31 Q2 (hold-off), plan 31 and plan 32/33 status lines (decisions 4, 7).

## Not run

No measurement. The hardware CI job (`scripts/ci_hw.sh`) was run on the stored board before and after the TVS2 change, with KiCad 10.0.9 (see below); its regeneration check was NOT RUN (`hw/kicad/src/generate.py` does not exist). The mechanical, software and site jobs were not run.
The fab release test and the mechanical, software and site jobs were not run. The USB Type-C specification could not be read
(usb.org not reachable).

## Applied after the owner's choices (later on 2026-12-23)

Scope: the owner's chat answer on decision 1 (TVS2 = H5VHD3BC, the part of TVS1) and the tools needed to check it.
No other board change. The owner had not approved any requirement; this is a part choice the owner made in chat.

- **Tools:** KiCad 10.0.9 installed from the PPA (`kicad`, `kicad-libraries`, Ubuntu noble archive refreshed with `apt-get update`).
  `pcbnew` and `kicad-cli` work. A venv with `scipy`, `kiutils`, `kikit` and the project's test dependencies was made in the scratchpad.
- **Schematic:** `hw/kicad/gen/layout_full.py` regenerated; the stored schematic was byte-identical to the generator output before the change.
  The change is the TVS2 symbol key `ESD diode` -> `TVS` (the TVS1 record). Schematic diff: value, MPN and LCSC of TVS2 only.
- **Board:** `pcb_sourcing.py` applied the same three fields (`TVS2`: value, MPN, LCSC). Board diff: 6 lines, all TVS2.
  The copper comparison with the committed board (`test_the_copper_of_the_board_is_unchanged`, pcbnew) passed.
- **Records:** `sourcing/avl/esd-diode.yaml` removed (`git rm`); `sourcing/avl/tvs.yaml` provenance says that TVS2 uses this part.
  The used-key count is 33, not 34 (`scripts/tests/test_avl.py`, `test_check_sourcing.py`).
- **Test data:** `hw/kicad/tests/data/board.net` and `board-generated.net`: the three TVS2 values replaced (6 lines in each).
  The regenerated netlist equals the stored one except for these lines (checked with the test's own builder and `strip_design`).
- **Analysis:** `hw/sim/scripts/pin_limits.py` note for TVS2 now names H5VHD3BC. The TVS2 clamp analysis is `analysis-tvs2-and-link-2026-12-21.md`.
  The datasheet has no clamp value at 1 A for H5VHD3BC (14 V at 20 A, 16 V at 25 A): the low-current clamp on the BUTTON pin is an open risk.
- **Rename test:** the back-mapping for the old names now applies only inside the TVS2 block (`hw/kicad/tests/test_rename_geometry.py`),
  because TVS1 and TVS2 now carry the same strings.
- **Version names:** two strings in `hw/sim/scripts/bench_plan.py` used the step label `P1` and a file name with `p1-`; the rule VN-02
  flagged them. Reworded; the bench plan page was not written (`--write` not used; the page is not in the repository).
- **CHANGELOG:** the `[Unreleased]` TVS2 entry now states the owner's choice and the open clamp risk.

### Test results (after the change, KiCad 10.0.9, scratchpad venv)

| Check | Before the change | After the change |
|---|---|---|
| `scripts/ci_hw.sh` (ERC, DRC, fab check, power check, quality gate) | ran, all gate lines PASS, 0 findings in the gate | ran, identical output except the TVS2 line in the BOM |
| `hw/kicad` tests (`pytest tests`) | 1058 passed, 2 failed, 4 skipped | 1061 passed, 0 failed, 3 skipped |
| `hw/sim/scripts` tests | 199 passed | 199 passed |
| `scripts/tests` | 1071 passed, 3 failed (avl count, VN-02 x2) | 1074 passed, 1 skipped |
| `scripts/check_traceability.py` | 0 errors, 1 warning (RISK-070 has no mitigation) | 0 errors, 1 warning (same) |

The two `hw/kicad` failures before the change were: the netlist regeneration test (TVS2 value in the data file) and the panel tab
test, which needed `kikit`; `kikit` is now installed in the scratchpad venv and is not a project dependency in `pyproject.toml`.
The `scripts/tests` failures before the change were the record count and two version-name findings in `bench_plan.py`.

### Not run

- `hw/kicad/src/generate.py` (regeneration check in `ci_hw.sh`): the file does not exist; the check printed NOT RUN.
- The 3 skipped `hw/kicad` tests were not identified.
- IEC 61000-4-2 test, measurement of the BUTTON pin clamp, measurement of the R22 jumper.
- Gerber, drill and fab release (`scripts/fab.sh`) with KiKit: not run in this change.
- `scripts/check_part_evidence.py` (needs `LUMNAL_DATASHEETS`): not run.

### Open after this change

- The low-current clamp of H5VHD3BC on the BUTTON pin (above). The owner chose the part in chat; the requirement check for it is not done.
- Decision 7 and the other waiting items in the section "Waiting for the owner" are unchanged.

### Ground coverage check run (for HW-025), later on 2026-12-23

`hw/kicad/gen/gnd_coverage.py hw/kicad/board/lumnal.kicad_pcb` with KiCad 10.0.9, stored board (after the TVS2 change):
`fraction 0.000 (limit 0.80), islands 0, usb_pair_over_gnd True (0 points not over GND, 32 pair tracks found)`, exit 1.

- HW-025 acceptance criterion 1 (a pair track is found and `usb_pair_over_gnd` is True): met by this run.
  The pair has its GND on the adjacent layer In1.Cu (filled GND pour, `is_filled` True).
- The exit code 1 comes from the script's own default limit of 0.80 for filled GND on B.Cu (`MIN_FRACTION`, called "criterion 5 of the
  S4 trial" in the script). That limit is not written in HW-025. B.Cu has no filled GND: its zones are keep-outs only (hook, post,
  antenna strip). Whether a B.Cu pour is wanted is an owner decision, not a check result.
- HW-025 criterion 2 (a GND via within the stated distance at each layer change of the pair) is not written: NOT RUN.
- The rough estimate in `analysis-layout-parasitics-2026-12-22.md` (about 0.7 mm of D+ and 1.2 mm of D- outside the exemption) disagrees
  with this run. The cause is not known; that report must not be used for HW-025 until it is checked.
- The earlier statement in this journal that the HW-025 check was not run is superseded by this section.

## Deferred to firmware (owner's request, 2026-12-24)

Request: decide later the things that can be changed in software. Rule applied here: a choice may wait for firmware only if the
hardware is safe without that firmware choice, including when the firmware hangs. SW-011 keeps the last requested frame when the
frame loop stops, so a hung firmware keeps the LEDs at their last level. A software limit is therefore not a hardware protection;
HW-013 is written for the top step with hung firmware for this reason. Nothing below is approved; no status was set.

| Item | Can wait for firmware? | What the hardware must settle now | Where |
|---|---|---|---|
| Level used in normal operation and the budget per level (DEFAULT, HIGH_LOCKED, HIGH) | Yes. The budgets are Kconfig values (`LUMNAL_BUDGET_*_UA`), `power_cap.c` applies them | Housing evidence at each level for the hung case | SW-011, HW-013, RISK-071 |
| Whether HIGH is unlocked (`LUMNAL_HIGH_UNLOCKED`, locked by default) | Yes | HIGH fails the PETG estimate in all four cases (shell mean 74 to 109 degC) | `analysis-thermal-housing-2026-12-22.md` |
| HIGH_LOCKED (850 mA) as the interim level | Yes, as a config value | Shell mean 60 to 85 degC; PETG limit met in 1 of 4 cases; RV-027 A3 asks for an interim cap from the analysis | same report |
| CC detection thresholds, debounce, cable-return reading | Yes, in firmware (ADC on CC) | Pull-ups, dividers and series resistors are fixed in hardware now | RISK-067 |
| LED animation and brightness defaults | Yes | Nothing new | SW-011 |
| Hold-off time (HW-021 criterion 3) and the HOLD_OK divider R6/R29 | No: CT capacitor and resistor divider | Decide now (decision 3, 4) | HW-021, ADR-0036 |
| TUSB321 OUT1 pull-up rail | No: hardware | Decide now (decision 8) | journal 2026-12-23 |
| H5VHD3BC clamp at low current on the BUTTON pin | No: part | Accept in writing, or change the part | `analysis-tvs2-and-link-2026-12-21.md` |
| GND pour on B.Cu (script limit 0.80) | No: copper | Owner decides whether a B.Cu pour is wanted | HW-025 |
| 1.45 to 1.72 A current limit, reverse current | No: TPS2553 | Keep | HW-020 |

What this means for the open LED question:
- The level policy can be moved to firmware. The hardware evidence cannot: at the top step with hung firmware, the housing
  estimate does not pass HIGH with PETG, and HIGH_LOCKED fails the PETG limit in most cases. Options that are hardware
  decisions: housing material (the ASA limit of 88 degC is met at HIGH only in the best case with both faces) or a lower cap that
  the hardware evidence supports.
- The 85 degC design target (Q7) is still open. The LED model gives 90 to 106 degC at DEFAULT and 129 to 154 degC at HIGH_LOCKED
  (decision 6). A lower firmware cap can meet 85 degC, but no cap value that does so is computed yet.

Owner decisions needed:
1. Accept the rule above: firmware may choose the normal level, the hardware floor is HW-013 with hung firmware.
2. Which hardware floor to design to: housing material, a lower cap, or both (housing change is allowed by Q10).

### Owner answer, 2026-12-24 (chat)

- Principle accepted (section "Deferred to firmware" above): software may decide the normal LED level. The cap value is set later in firmware.
  This answer sets no value. The budgets (`LUMNAL_BUDGET_*_UA`) and `LUMNAL_HIGH_UNLOCKED` stay as they are until then.
- Still open: the hardware floor for hung firmware at the top step (HW-013). The principle puts this on the hardware. The housing
  estimate does not pass HIGH with PETG, and HIGH_LOCKED fails the PETG limit in most cases. No housing material and no cap
  ceiling is chosen, so HW-013 has no passing evidence at HIGH yet.
- Owner decision needed: accept the hung-firmware case as an open risk for now (written as RISK-072, Draft; the owner has not accepted it in writing), or
  choose the housing material or a hardware cap ceiling before release.
