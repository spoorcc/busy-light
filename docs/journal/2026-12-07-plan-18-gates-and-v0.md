# 2026-12-07: plan 18, blocking gates and the v0 layout

Owner request: "Can you first improve as much as possible gates, linters and other checks in the process, so future issues can be found earlier. Also move everything out of the spike into the main product, we are working towards a first proof of concept v0. This will never be the end product, but a physical test of a lot of concepts."

## Owner decisions (answers to the planning questions)
| # | Question | Answer |
|---|----------|--------|
| D1 | Gate strictness | Fully blocking now (not the recommended ratchet; not report-only) |
| D2 | v0 layout | `hw/kicad/v0` + `hw/kicad/gen` (+ `tests`, `sim`); title "busy-light v0 proof of concept", revision v0.8 |
| D3 | Obsolete material (46 mm board, r58/r46 profiles, current-gate fragment) | Delete from the tree; record the last commit |
| D4 | Plan review | Goldfish review with 3 reviewers before implementation |

## Done (not committed)
- Baseline counts for the plan (ruff, mypy, shellcheck, actionlint, zizmor, codespell, evidence checker), recorded in plan 18 section 2.
- `docs/plans/18-blocking-gates-and-v0-layout.md` Draft 1; goldfish review RV-028 started (comprehension and antagonistic in parallel, readiness after the resolutions).

## Not done
- No implementation. It waits for the owner's approval of plan 18 (process rule 0).

## Goldfish review (RV-028)
- Comprehension pass on Draft 1: understood; 8 unclear points resolved in Draft 2.
- Antagonistic pass on Draft 1: 24 findings (3 Critical: ilim_steps.py is live evidence for HW-020; red checks would stop green ones; requiring all checks blocks every merge). Resolved in Draft 2.
- Readiness pass on Draft 2: NO-GO (SQ-18 reserved for plan 14; link check versus unchanged Approved texts; closure gate could not pass; plus procedural: no approval, no record). Resolved in Draft 3; readiness not repeated on Draft 3.

## Open for the owner (recommendation first)
- Approve plan 18 Draft 3, or ask for a repeat readiness pass first (recommended: repeat it, it is cheap).
- Q1 controlled-language lint as its own red job / drop it. Q2 erratum line in ADR-0016 and ADR-0027 / path map only. Q3 branch protection per the merge rule. Q4 rename the `.kicad_pro` by a JSON script under a DEV entry / keep the old file stem. Q5 revision `v0.8` / another string.

## Owner decisions on Draft 3 (2026-12-07)
| # | Question | Answer |
|---|----------|--------|
| D5 | How to proceed | Re-check readiness on Draft 3; if GO, the plan counts as approved and S0/S1 start |
| Q1 | Controlled-language lint | Keep, blocking, in its own (red) job |
| Q4 | `.kicad_pro` rename by a JSON script | Yes, with a DEV entry (exception to rule 12) |
| Q5 | Revision string | `v0.8` |
Not asked: Q2 (erratum line in ADR-0016 and ADR-0027; the recommendation is applied, the owner can change it) and Q3 (branch protection: an owner action in the GitHub settings).

## Readiness re-check on Draft 3: NO-GO (2026-12-07)
- B1: removing the r58 profile and `P1_PROFILE` touches about 65 kept files (generators, tests, mech analysis, fab scripts, workflows) that Draft 3 did not list. Resolved in Draft 4: own last step S8, scope by search pattern, rules per hit, golden outputs incl. the mechanical model.
- B2: the S1 edit set contradicted "controlled texts are not edited". Resolved in Draft 4: requirements, ADRs and the risk register are excluded; leftovers asserted by a test.
- Q2 changed from "erratum line" to "path map only": an erratum line would edit an Accepted ADR, and the path map already resolves the old paths. The owner can still ask for erratum lines.
- Nothing built (D5: build only on GO). Next: a readiness pass on Draft 4.

## Readiness pass on Draft 4: NO-GO; Draft 5 (2026-12-07)
- Blocking: the move and the deletion contradicted each other (fixed by swapping: S1 deletes, S2 moves); the link check could not be green (placeholder skip rule and `scripts/links-allow.txt`); the S8 golden set versus the S5 identity step (re-record after S5 item 4).
- 15 non-blocking gaps fixed in the text (relative joins, second identity writer in `pcb_finish.py`, SDK by hash-checked tarball, compliance-matrix row for HW-024, and others).
- Nothing built: D5 says build only on GO. Three passes found 5, 2 and 3 blockers; each was new detail, none a flaw in the approach. Decision for the owner.

## Owner decisions on Draft 5 (2026-12-07)
| # | Question | Answer |
|---|----------|--------|
| D6 | Three NO-GO passes; how to go on | **Split the plan**: approve only S0 to S2 (golden outputs, delete, move) now; plan the gates (S3 to S8) again later |
| D7 | Commits | Yes, one commit per step (plus the pending FreeCAD warning fix and the day's documents); no push |
