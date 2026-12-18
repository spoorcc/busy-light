# Review Record RV-039 (plan 30, orientation sensor, goldfish)

- **Subject:** `docs/plans/30-orientation-sensor.md`, draft v2 at commit `2e7eab5` (v1 at `8194b3c`)
- **Type:** Design (EGM planning review, CLAUDE.md rule 0)
- **Date:** 2026-12-18  **Reviewer(s):** stateless goldfish subagents (fresh, plan path only): one comprehension pass, three antagonistic passes (failure modes and safety; testability and NFRs; integration, firmware and manufacturability), one implementation-readiness pass. The Elephant (assistant) resolved the findings.
- **Independent?** yes for the goldfish passes (no shared context); the resolutions were made by the drafting assistant and are open to the owner's review.

## Findings
| # | Pass | Severity | Finding | Resolution | Status |
|---|------|----------|---------|------------|--------|
| 1 | Antagonistic (integration) | Critical | GPIO3 is configured by firmware as input with pull-down (`sw/app/src/power_cap_zephyr.h:17`, `.c:114`); plan called it free | Verified. Plan v2 gate G3 (SW requirement) before any `sw/` change | Resolved in plan; gate open |
| 2 | Antagonistic (failure, testability) | High | 10 kohm pull-up fails the 300 ns fast-mode limit at 50 pF (about 424 ns); plan offered it as an option | Verified by calculation. Option removed; 4.7 kohm with limits 75 pF and 35 pF | Resolved |
| 3 | Antagonistic (failure, testability) | High | Schematic before AVL record breaks CLAUDE.md rule 15 | Steps 1 and 2 merged into one change; test added | Resolved |
| 4 | All three | High | Cost bracket has no figure; "owner-approved quote" does not exist | Phrase removed; owner names figure or dated snapshot first (G4) | Resolved in plan; owner decision open |
| 5 | Antagonistic (failure, testability) | High | No failure-mode requirement, held-low SDA current (0.70 mA) not analysed | Failure rows F; P3 with the held-low case; SW requirement G3 | Resolved in plan; G3 open |
| 6 | Antagonistic (integration) | High | Hand-routed board not reproducible (359 vs 405 tracks, `hw/kicad/hand/README.md`); rollback by regeneration unsafe | Verified. Rollback by git with hashes (section 8) | Resolved |
| 7 | Antagonistic (testability) | High | Pin table not in evidence file; journal says not extracted | Step 0 extraction and second reader added as gate | Open (step 0 not done) |
| 8 | Antagonistic (testability) | High | No dated LIS2DW12 snapshot; stock conflict 0 to 6,850 | Dated snapshot before AVL record (4.7) | Open |
| 9 | Antagonistic (integration) | High | Top or bottom side undefined | Top proposed; gate G6 | Open (owner) |
| 10 | Antagonistic (failure) | Medium | Regulator TLV75733P not chosen (HW-013) | Gate G5, not an assumption | Open |
| 11 | Antagonistic (integration) | Medium | Single source not named; HW-011 acceptance needs one | Gate G7 on BOM release | Open (owner) |
| 12 | Antagonistic (testability) | Medium | TC-211 procedure is TBD; bracketed pass values | Procedure before layout release (row T) | Open |
| 13 | Antagonistic (failure, integration) | Medium | GPIO4 is JTAG MTMS (ADR-0009 E10) | Accepted as a cost (2.5); USB-JTAG on GPIO18/19 remains | Accepted |
| 14 | Antagonistic (integration) | Medium | Back-drive and power-off not analysed | P2 added | Resolved in plan; analysis open |
| 15 | Antagonistic (testability) | Medium | SYS-047 Draft; trace through HW-011 | Stated (R8); flat-case criteria for owner | Open (owner) |
| 16 | Antagonistic (testability) | Low | Angle algorithm and axis mapping undefined | Defined before placement (4.6) | Open (G2) |
| 17 | Readiness | NO-GO reason | Plan Draft; owner approval (G1) not given; gates G2 to G7 open; step 0 not done; no SW requirement; no snapshot; TC-211 TBD | Recorded in plan section 9 | Open |

Comprehension pass: the explain-back matched the intended design; nine ambiguity points were answered in plan v2 (section 10).

## Outcome
**Readiness: NO-GO** (implementation not allowed). The plan stays Draft. The owner must answer O1 to O6 in the plan (position and axes; 4.7 kohm; second source; cost bracket figure; top side; SW requirement text), approve G1, and step 0 (pin facts with page and quote, second reader) must be done before the readiness check is run again.
