# Hand-off 2026-12-07: strict review RV-027, plan 18 S0 to S2 done, version-free names

Supersedes `2026-12-07-handoff-autonomous-session.md` for "next". Details of the day: `2026-12-07-plan-18-gates-and-v0.md`
(owner decisions D1 to D9) and `2026-12-07-tps3808e-second-reading.md`.

## Done (commits on `ccr-fff92b31-b7kqlu`, not pushed: the owner approved commits with "no push")
- `19325e3` RV-027 strict whole-repository review (Rejected; 4 Critical, 14 High), plan 18 Draft 5 with goldfish review RV-028, TPS3808E second reading, FreeCAD AppImage variable.
- `46b16a2` S0: `scripts/golden_hw.py` (record/compare the outputs of the hardware flow).
- `fa33203` S1: deleted the 46 mm board, the current-gate fragment, the frozen gate-only models (last commit with them: 46b16a2); `scripts/ref_closure.py`.
- `27d95d2` S2: moved `hw/kicad/spike-gate` to the product layout (`gen/`, `tests/`, `sim/`, board folder); `scripts/hw_rename_project.py` (DEV-010).
- `3a3454a` owner rule "no version naming in files, rely on git tags, one mainline" (D8): the board is `hw/kicad/board/busy_light.*`, `gen/store_board.sh`, DRC reports in `docs/verification/reports/hw-drc/`. `hw/kicad/path-map.tsv` maps all old paths.
- Plus the commit of this hand-off: the fab-flow check note in the plan 18 journal.

## Observed (this host)
After every step the golden outputs were equal (stored board files, regenerated schematic, placement, DRU, finish pass, ERC/DRC/gate lines, hardware test counts); netlist identical; project loads; root pytest 861 passed; `ci_mech.sh` PASS; `fab_p1.sh` on the moved board: all gates passed, panel 58.50 x 72.46 mm, 118 parts, 34 JLCPCB BOM lines. Not run: firmware (no `west`), CI (nothing pushed).

## Open owner decisions (recommendation first)
1. **Plan 18 part 2** (D6, D9): replan S3 to S8 (blocking gates; ruff/mypy over hw/kicad; requirements, records, link, language, changelog, hygiene lints; hwq identity/MPN/silk rules with the revision from the git tag; software static and target builds) together with renaming the remaining version-named files (`p1`, `rev8`, `r58`/`r58r8`: `fab_p1.sh`, `panel_p1.json`, `busy-light-p1.json`, `render_p1_images.sh`, `test_board_p1.py`, `test_rev8_*.py`, `rev8_room.py`, the r58 profile, `test_housing_r58.py`, `p1-bring-up-procedure.md`, `p1-*.png`). Start with the EGM interview.
2. **`button_zone.py`** with its test and `tests/data/board-p1-r46.kicad_pcb`: keep as the evidence of ADR-0026 (recommended) or delete.
3. **Push** the five commits (CI then shows the moved layout).
4. **RV-027** findings: accept, reject or prioritise.
5. From the earlier hand-off: U5 route (TPS3808E swap recommended), plan 17 and MECH-010 to MECH-013, HW-019, evidence verification rule (human reader), datasheet store in CI.

## Known, not fixed
- `pcb_finish.py` output order and uuids vary between runs (golden uses an order-free digest).
- mypy on this host reports 3 pcbnew import errors in `scripts/panel_tabs.py` and `scripts/kelvin_coupon.py` (not in CI).
- The fab requirement hashes are for CPython 3.13; local runs on 3.14 need an unpinned scratch venv.
