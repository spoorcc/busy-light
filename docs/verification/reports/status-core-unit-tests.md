# Status core (plan 31 step 1): unit tests on native_sim

- **Date:** 2026-12-19
- **Plan:** `docs/plans/31-jenkins-status-flow.md`, step 1 (host only)
- **Requirements:** SYS-006 (poll interval, extraction), SYS-007 (Jenkins preset and states), SYS-032 (level scale),
  test cases TC-006 and TC-007. Decision: ADR-0005 (Accepted).
- **Code:** `sw/app/src/core/` (status_state, status_json, status_mapper, status_poll); suite `sw/app/tests/status_core/`
- **Toolchain:** Zephyr v4.5.0, `native_sim/native/64`, host GNU toolchain, the workspace of spike 32 (outside the repo).

## Results

| Run | Result |
|-----|--------|
| `west twister -T sw/sw/app/tests/status_core` | 1 of 1 configuration passed; 22 of 22 test cases passed |
| `west twister -T sw/sw/app/tests` (all software suites) | 5 of 5 configurations passed; 131 of 131 test cases passed (109 earlier + 22) |
| Mutation check (host shim): depth limit 32 to 33 | caught by `test_depth_limit_counts_skipped_parts` |
| Mutation check (host shim): level upper clamp removed | caught by `test_level_scales_and_clamps` |
| `scripts/check_port_boundary.py` | 18 core files include no Zephyr or adapter header (7 added: the status core) |
| `scripts/tests/test_check_port_boundary.py` | 16 passed |

## Not in this step

- The failed-poll counter (SYS-010) and the unknown state (SYS-008): Draft requirements, not coded (CLAUDE.md rule 1).
- Push and poll adapters (plan 31 steps 2 and 3); the core is not yet in the application build (`sw/app/CMakeLists.txt`).
- Coverage and sanitizers for the new files (CI step 3 covers `sw/app/tests` with gcov thresholds that apply to
  `led_out.c` and `power_cap.c` only for now).
