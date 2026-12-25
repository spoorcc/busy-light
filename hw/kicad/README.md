# hw/kicad

KiCad design files of the proof of concept and the scripts that generate and check them (ADR-0012). Plan 18 moved this
folder out of the spike layout: S1 deleted the obsolete material, S2 moved the board and the generators.

| Path | Contents |
|------|----------|
| `board/` | The stored board: `lumnal.kicad_{pro,sch,pcb,dru}`, its placement record, libraries, `run_meta.json` and the waiver list `known-open-violations.json` (DEV-004). Round 58.5 mm, 36 LEDs, hand-routed (plan 22 S5, stored 2026-12-12; [README](board/README.md)). |
| `gen/` | Generators (schematic, placement, routing preparation, finishing, checks), the board-identity writer `identity.py` (plan 21) and the shell drivers (`run_*.sh`, `store_board.sh`, `render_board_readme_images.sh`). |
| `tests/` | Tests of the generators and of the stored board; `tests/data/` holds frozen fixtures (netlists, DRC reports, the 46 mm board of the plan 09 button analysis). |
| `sim/` | Board-level models next to the generators that they import (U5 hold-off, supervisor options, power-up SPICE). The models of U7 and of the supply of U1 are in `hw/sim/scripts/load_switch.py`. |
| `path-map.tsv` | Old path → new path, or `deleted@<commit>`. Old paths in controlled texts (requirements, ADRs, risk register) are not edited; they resolve through this map. |

The DRC reports of the finishing passes of the stored board are in `docs/verification/reports/hw-drc/` (HW-009).
The tools hold one board and no profile (plan 20 S1b and S2): the old `r58` profile, the `P1_PROFILE` switch and the `P1` switch are gone, and a set `P1_PROFILE` stops the tools with exit 2. The board has no version in its file names: its version is the git tag of a release (owner rule of 2026-12-07, single mainline).
Nor in its content (plan 21, HW-024, ADR-0034): the board text is `lumnal ${HW_REV}`, both title blocks carry `${HW_REV}`
and the project sets `HW_REV` to `unreleased`; `gen/identity.py` writes these values, the hardware quality rules ID-01 and
ID-02 check them, and `scripts/fab_identity.py` writes the revision (`hw-x.y.z` or the commit) into the copy that is ordered.
The symbol library of the generated box symbols is `board/lumnal.kicad_sym` (nickname `lumnal`).

## Moved in plan 18 S2

The same day the board folder and file names lost their version (`v0`), by the owner rule "no version naming in the files" (decision D8); the table shows the final names.

| Old | New |
|-----|-----|
| `spike-gate/board-p1/busy_light_spike.*` | `board/lumnal.*` (the `.kicad_pro` file names fixed by `scripts/hw_rename_project.py`, DEV-010) |
| `spike-gate/board-p1/drc_pass{1,2,3}.json` | `docs/verification/reports/hw-drc/` |
| `spike-gate/known-open-violations.json` | `board/known-open-violations.json` |
| `spike-gate/src/`, `spike-gate/*.sh` | `gen/` (`store_p1.sh` is now `gen/store_board.sh`) |
| `spike-gate/tests/`, `spike-gate/sim/` | `tests/`, `sim/` |

## Deleted in plan 18 S1

Owner decision D3 of 2026-12-07 (`docs/journal/2026-12-07-plan-18-gates-and-v0.md`): obsolete material is deleted from the tree,
and git history keeps it. The last commit that has every file below is **46b16a2**. Restore one with
`git show 46b16a2:<path>`.

| Deleted (old paths) | Why |
|---------|-----|
| `spike-gate/board/` | The 46 mm spike board of 2026-11-18, replaced by the round 58.5 mm board (ADR-0027). |
| `spike-gate/src/gen_gate.py`, `src/check_gate.py`, `run_gate.sh`, `run_layout.sh`, `run_writer.sh` | Generator, checker and drivers of the hardware current-gate fragment (ADR-0030: no hardware current gate). `tests/data/gate.net` stays as a fixture of `test_holdoff_cap.py` and `test_lib_tables.py`. |
| `spike-gate/tests/test_gate_logic.py`, `test_gate_logic_full.py`, `test_frozen_gate_files.py` | Tests of the gate fragment and of the freeze rule of plan 13 annex C. |
| `spike-gate/sim/readback_margin.py`, `gate_rework_levels.py`, `sw005_holdoff_timing.py` and their tests | Gate-only models, frozen by plan 13 annex C until "the owner's word" (D3). |
| `hw/sim/scripts/amendment2_numbers.py`, `ilim_switch_leakage.py` and their tests | Gate-only models of the superseded HW-010 (same freeze). The write-up `hw/sim/analysis-ilim-switch-leakage.md` stays as a record. |
| `spike-gate/render_readme_images.sh` and four `docs/verification/reports/images/spike-*.png` | They rendered and showed only the 46 mm board. |

**Kept, against the first plan text:** `gen/button_zone.py`, `tests/test_button_zone.py` and `tests/data/board-46mm.kicad_pcb`.
Plan 18 listed them as a side-button analysis; they are the plan 09 zone search of the centre-button concepts, the analysis
behind ADR-0026 (Accepted). The owner kept them as that evidence (decision D17, journal of 2026-12-07).
