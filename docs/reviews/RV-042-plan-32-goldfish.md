# Review Record RV-042

- **Subject:** `docs/plans/32-pc-simulation.md` revision 2, resolved in revision 3
- **Type:** Design
- **Date:** 2026-12-24  **Reviewer(s):** stateless subagents: comprehension, failure modes and layout, integration and testability, readiness
- **Independent?** no for the author. The reviewers had no conversation context. The original reports are not stored; this table is the record. Not an approval.

## Findings
Comprehension: the intent and the architecture were explained back correctly. Its 14 open points are answered in revision 3.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | LED body is 2.2 x 2.0 mm with a chamfer in the board file, not a 2.0 mm square | Checked on the board; the outline comes from `F.Fab` of each LED | Closed |
| 2 | High | KiCad and SVG turn in opposite directions; a square and an angle test hide the error | Points in board coordinates, pad 1 mark, test on corners in mm | Closed |
| 3 | High | Zephyr HTTP server retries for ever on a used port | Port check before the start, exit code 1, test | Closed |
| 4 | High | The GPIO emulator refuses a level before the pin is configured | The hook sets the start levels; limit of the boot read recorded | Closed |
| 5 | High | Back-off and lock (SW-007) make tests depend on order | Status in the panel; new process for each test | Closed |
| 6 | High | Frame hook changes the target image; the rollback text was wrong | Text corrected; hook test; target size recorded | Closed |
| 7 | High | Tests had no CI job, no browser, no target build | Job `simulation` with pinned downloads | Closed |
| 8 | Medium | A quick second test frame is lost; `n` does not identify a frame | `seq` in the answer and in `GET /frame`; replacing is intended | Closed |
| 9 | Medium | Split bodies, aborts, 409 | Body rules in section 5; tests | Closed |
| 10 | Medium | Other web pages can reach a loopback port | `Host` and content type rules | Closed |
| 11 | Medium | Incremental build could keep an old layout | CMake dependency, SHA-256 of the board file in the layout | Closed |
| 12 | Medium | `docs_led_layout.py` gives reference order, not chain order | Removed from section 4 | Closed |
| 13 | Medium | Coverage gate does not see the simulation code | Own thresholds; gcov from the simulation run | Closed |
| 14 | Medium | Only a part of SYS-037 is met | Table in section 6; TC-037 stays open | Closed |
| 15 | Medium | Owner has not confirmed revision 2 and the layout clause of SYS-037 | Stated in the plan and to the owner | Open, owner |
| 16 | Low | GPIO callbacks ran in the HTTP thread | Requests are applied in the main loop | Closed |

## Readiness (revision 3)
Verdict **GO** for increments 1 and 2, no blocker. Additions taken into the plan or the code: `SO_REUSEADDR` in the port check; the header verdict is
stored at the first part of a request; workspace rule for the scripts; `{}` in `POST /inputs` is an error; the lock test runs with faster simulated time.

## Outcome
Approved with actions for the implementation by the reviewers' findings. The owner approval of revision 3 is open (row 15).
