# hw/kicad

KiCad design files and the scripts that generate and check them (ADR-0012). Plan 18 reorganises this folder for the v0 proof of
concept: S1 deleted the obsolete material (below), and S2 moves the board and the generators to the v0 layout.

| Path | Contents |
|------|----------|
| `spike-gate/board-p1/` | The stored P1 board, revision 8 (round 58.5 mm, 36 LEDs). Moves to `v0/` in plan 18 S2. |
| `spike-gate/src/`, `spike-gate/tests/`, `spike-gate/sim/`, `spike-gate/*.sh` | Generators, tests, board-level models and drivers. Move to `gen/`, `tests/`, `sim/` in plan 18 S2. |
| `path-map.tsv` | Old path → new path, or `deleted@<commit>`. Old paths in controlled texts (requirements, ADRs, risk register) are not edited; they resolve through this map. |

## Deleted in plan 18 S1

Owner decision D3 of 2026-12-07 (`docs/journal/2026-12-07-plan-18-gates-and-v0.md`): obsolete material is deleted from the tree,
and git history keeps it. The last commit that has every file below is **46b16a2**. Restore one with
`git show 46b16a2:<path>`.

| Deleted | Why |
|---------|-----|
| `spike-gate/board/` | The 46 mm spike board of 2026-11-18, replaced by the round 58.5 mm board (ADR-0027). |
| `spike-gate/src/gen_gate.py`, `src/check_gate.py`, `run_gate.sh`, `run_layout.sh`, `run_writer.sh` | Generator, checker and drivers of the hardware current-gate fragment (ADR-0030: no hardware current gate). `tests/data/gate.net` stays as a fixture of `test_holdoff_cap.py` and `test_lib_tables.py`. |
| `spike-gate/tests/test_gate_logic.py`, `test_gate_logic_full.py`, `test_frozen_gate_files.py` | Tests of the gate fragment and of the freeze rule of plan 13 annex C. |
| `spike-gate/sim/readback_margin.py`, `gate_rework_levels.py`, `sw005_holdoff_timing.py` and their tests | Gate-only models, frozen by plan 13 annex C until "the owner's word" (D3). |
| `hw/sim/scripts/amendment2_numbers.py`, `ilim_switch_leakage.py` and their tests | Gate-only models of the superseded HW-010 (same freeze). The write-up `hw/sim/analysis-ilim-switch-leakage.md` stays as a record. |

**Kept, against the first plan text:** `spike-gate/src/button_zone.py`, its test and `tests/data/board-p1-r46.kicad_pcb`. Plan 18
listed them as a side-button analysis; they are the plan 09 zone search of the centre-button concepts, the analysis behind ADR-0026
(Accepted). The owner decides their fate (journal of 2026-12-07).
