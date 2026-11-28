# Hand-off 2026-11-28: plan 08 S1 is done, continue at S2

Branch `ccr-fff92b31-b7kqlu` (draft PR #16). Last S1 commits: 6d6ec2d (item 1), 20364f0 (item 2), c76ba50 (closing).
Read first: `docs/plans/08-p1-one-sided-board.md` section S, paragraph "S1 result" (test values, pinned API, differences), then
items 3 to 6 under "Code" and the steps S2 to S6c. Readiness: RV-020 pass 3e gave GO for S1 and S2.

## State
- Goal: fix CI and make P1 orderable. The only honest fix is a new board (round 58.5 mm, 36 LEDs, ADR-0027) placed and routed by script; no gate is loosened and no waiver is added.
- Done (S1): light-edge gate (0.9007, no margin), `mech_outline.py` r58 profile, `led_cells.py`, `tests/data/full-r58.net` (144 parts, 78 nets, strict ERC 0), evidence checker tidy and reverse check, per-profile netlist loader, `dc_bias_caps` per profile.
- Container suite (spike-gate): 646 passed, 1 skipped, 3 xfailed (baseline 540, 1, 3). Host root pytest: 305 passed, 1 failed (`scripts/tests/test_fab_check.py::test_must_place_parts_are_on_board_p1`, baseline). GitHub CI is still red (python-tools on that test, fab-release); it stays red until S6a stores the new board.
- Default profile is still `r46`; nothing in `pcb_full.py`, `pcb_fix.py`, `pcb_stitch.py`, `pcb_ring.py`, `pcb_dsn.py`, `pcb_quality.py`, `pcb_power_check.py`, `panel_tabs.py` or the CI files is changed yet.

## Next: S2 (plan items 3 to 6), tests first, red run in each commit message
1. `pcb_full.py` and friends under `P1_PROFILE=r58`: no tab, no slot, circle pour, `inside_pcb` masks (`Fixer.inside_mask`, `pcb_stitch` `inside_pcb` calls), `cell_refs` instead of `led_ring_refs`, J1 by its Fab front at R 31.65, U9 by the F.Fab body on `module_rect`, SW1 at the centre, `place_led_cap_top` from `led_cap_candidates`/`cap_assignment`, `R_MOVE_P1` replaced by `movable_region_ok`, profile stamp in `busy_light_spike.placement.json` and `placement_profile()` in `pcb_rules.py`, `r58` without `P1=1` raises.
2. `pcb_power_check.py` ring cases `+5V:D1`, `D16`, `D17`, `D32`, `D33..D36` only for the active profile.
3. `panel_tabs.py` r58 features, `scripts/pcb_edge_bbox.py` helper, pad-to-tab-cut check.
4. Housing tie test (`housing_params.PROFILE_R58`), markers `r46`/`r58` in the root `pyproject.toml`, two CI steps (`pytest -m "not r58"`, `P1_PROFILE=r58 pytest -m "not r46"`), `test_ci_workflow.py` pinning both workflows, a CI step for ruff and mypy on `led_cells.py`. Tests that now fail under `P1_PROFILE=r58` (for example `test_default_profile_is_r46...` in `test_mech_outline.py`) get the marker `r46`.
Then S3 (R2a placement, `P1_PROFILE=r58`, penalties 40, 300, 3000; report `docs/verification/reports/p1-placement-r58.md`), S4 routing, S5 package, S6a to S6c store and records.

## How to run (cloud session)
- Start Docker if needed. Scratch wrapper (not in the repo; recreate from `hw/kicad/spike-gate/run_in_kicad.sh`): `KC_PYTHONPATH=<pylib with kiutils, pytest, pyyaml> KC_MOUNT=<scratch> P1_PROFILE=r58 sh run_in_kicad.sh <command>` (needs the Java 25 path of the script; `P1_PROFILE` is passed on now).
- Suite: `cd hw/kicad/spike-gate && GATE_NET=tests/data/gate.net python3 -m pytest -q -rsx -p no:cacheprovider tests` inside the container (about 4 minutes; without `GATE_NET` 15 tests error, that is not a regression).
- r58 netlist: `P1_PROFILE=r58 SPIKE_ALLOW_KNOWN_OPEN=0 sh run_in_kicad.sh sh run_full.sh python3 <scratch>/fullR58`, then `kicad.net` is `tests/data/full-r58.net`.
- Lint of the new code: `ruff check`, `ruff format --check` on `scripts hw/sim/scripts mech/analysis hw/kicad/spike-gate/src/led_cells.py`; `MYPYPATH=hw/kicad/spike-gate/src mypy --strict --follow-imports=silent hw/kicad/spike-gate/src/led_cells.py hw/sim/scripts/dc_bias_caps.py`; `mypy scripts`.
- Do not run a backgrounded command inside a background shell: the run is cut off. Commit only when asked (the Stop hook asks).

## Watch
- Stop rule: a failing geometry test whose fix needs an ADR or Approved-requirement value, or a third failed fix, stops the work and the owner decides. The light-edge gate has no margin (0.0007): any change of the wall face (8.360) needs a re-run; below 0.90 stop.
- Thin spots: TVS4 has 9.5 mm2 of legal room near J1 (S3 report states the J1-side figures first); cap-to-cap copper room is not pre-tested (S4); LED stand-in footprint not compared with the vendor drawing (S3 gate).
- Owner items still open: HW-001 and HW-005 amendment texts, SYS-001/028/032 texts, LED current basis (gate d), housing hook and post azimuths (plan 05 revision), antenna range test (SYS-038), ADR-0026, plan 09 gate O0 to O8, plan 08 approval. The board is not an order candidate before those. Owner working style: one question at a time, with the situation, the consequences and a recommendation.
