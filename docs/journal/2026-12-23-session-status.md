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

1. **TVS2 (button ESD diode):** "H5VHD3BC (aanbevolen)". The board still carries H3V3SD3B. Both parts are Promotional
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
- TVS2 board change (decision 1): needs KiCad (pcbnew, kicad-cli) to regenerate board and netlists; not available here.
- R6 / R29 choice (decision 3): 100 k / 165 k changes R29 only; the BOM class and the requirement check come first.
- Rail for the TUSB321 OUT1 pull-ups (decision 8).
- LED 85 degC reference (ambient or junction) from the vendor.
- ADR-0036: its revisit rule (less than 0.1 V at either limit) is hit at 150 k / 100 k (+15 mV). It is Accepted and not edited.
- Git history of the vendor files and the presigned links (decision 2).
- Plan 31 Q2 (hold-off), plan 31 and plan 32/33 status lines (decisions 4, 7).

## Not run

No measurement. No KiCad: schematic, board, netlist regeneration and the hardware CI job (`scripts/ci_hw.sh`) were not run.
The fab release test and the mechanical, software and site jobs were not run. The USB Type-C specification could not be read
(usb.org not reachable).
