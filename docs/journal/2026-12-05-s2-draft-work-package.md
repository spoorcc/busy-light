# Draft work package: plan 11 S2 = plan 13 S4 (netlist and schematic under `r58r8`)

Status: **Draft** (assistant, 2026-12-05). Not approved, not started. Adds no requirement; it orders the work that plan 11 (Approved, Draft 5) and plan 13 (Approved) already define. If this text and those plans differ, the plans win.

## Gate before any edit
- **G-K1 is open.** Plan 11 puts it before any netlist change. A K3 outcome changes TP11, TP12 and the counts below. The owner has to run `python3 scripts/kelvin_coupon.py <outdir>` in the KiCad container and answer.
- Docker daemon is running here (`docker ps` works). `kicad-cli` in the container is not checked yet.

## Targets (from plan 11 S2, recount from the generator; the generator wins)
133 parts, 70 named nets, 118 assembled references, 21 rules, strict ERC 0 findings. Stored `r58` stays 144 / 78 / 91 / 22.

## Order of work (tests first, one revert per sub-step)
1. **Counts test, red.** New `test_rev8_counts.py` (118 = netlist parts minus `TP*`, `FID*`, J1, DNP C4 and C32). Fails today because `full-r58r8.net` is a copy of `full-r58.net`.
2. **Profile data.** `layout_full.py`, `pcb_rules.py`, `pcb_full.py`: remove the 20 gate parts and their 10 nets from the `r58r8` tables (`PIN_TIES`, `BLOCKS`, `TWINS`, `STAR`, `NET_WEIGHT`, `SILK_WAIVER_REFS`, 8 gate `LAYOUT_RULES`). Replace the "copy until S2" tests (`test_profile_rules.py:52`, `test_rev8_profile.py:64`) with the real expectations. `r58` tables do not change.
3. **Additions.** R28, C55, C56, C59, TP8 to TP12 (TP9 on CC_OK_1A5), R22 with four pins and nets `/VBUS_KS`, `/VBUS_IC_KS` (symbol from `R22_KELVIN_PINS`, tested against the drawn symbol), SW1 footprint, R_ILIM1 16.2 kohm. Seven new rules; U6 limit changes.
4. **Generate `full-r58r8.net`** through `run_in_kicad.sh` (never by hand). Strict ERC at `SPIKE_ALLOW_KNOWN_OPEN=0`. GPIO3, GPIO10, GPIO20, GPIO21 each get a net or a no-connect flag (test).
5. **Plan 13 S4 documents and tables:** `fab_check.py` per-profile `ILIM_REFS`, `ILIM_VALUES`, `MUST_PLACE` and `test_fab_check.py`; `sourcing.py` entry for R_ILIM1 and its evidence; annex C disposition of each gate file (freeze or rewrite for `r58`, delete only at S6). `used_in` lines in `hw/evidence/parts/*.yaml` stay on `r58` until S6, except the new test case that copies `hw/evidence` to a temp folder.
6. **Separate owner-read change:** `scripts/hwq/policy/busy-light-p1.json`, with a test that every name in the policy exists in its netlist.
7. **Log and records:** one row in `docs/verification/reports/p1-rev8-implementation.md`, CHANGELOG only if user-visible, user docs and glossary after SYS-020 and SW-011 are approved, `check_traceability.py`, `readme-refresh` only after a stored board changes (S6).

## Risks and open points
- Plan 13 S2 (firmware) is done, but plan 13 S4 lists U5 and U10 as kept. Step 4 checks that chain by test.
- Counts 58 movable parts and 70 named nets are provisional. Whether a one-pin net stays named is decided in step 2, and the test records the choice.
- Library parity and `footprint_filters_mismatch` for the new footprint need the S2 symbol; they run at step 3 and are reported, not assumed.
- Plan 13 readiness passes 8 and 9 are NO-GO in RV-024 and no fifth pass ran. The owner approved the plan on 2026-12-05 anyway. S2 follows the approved text.
- Regulatory R1 and R2 (EN 62368-1 and USB Type-C text not read) stay open owner items. S2 changes no claim in the technical file.
- mypy and ruff do not cover `hw/kicad/spike-gate/src`. New code there is checked by the tests only. Say so in the log.

## Needs from the owner
1. Run G-K1 and record the answer.
2. Confirm that S2 may start, and whether to commit per step (plan 11 question 9).
3. Say whether one-pin nets stay named (plan 13 section 3 leaves it to S4).

## Not run
No code, no netlist, no test run in this draft. The counts above are copied from plan 11 Draft 5.
