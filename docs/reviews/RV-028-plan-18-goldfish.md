# Review Record RV-028

- **Subject:** `docs/plans/18-blocking-gates-and-v0-layout.md`, Draft 1 and Draft 2 (resolutions in Draft 3)
- **Type:** Design (plan; EGM goldfish protocol)
- **Date:** 2026-12-07  **Reviewer(s):** three stateless AI reviewers (comprehension, antagonistic, implementation readiness), each given only the plan path and the repository  **Independent?** no: AI reviewers of an AI-written plan; the owner has not reviewed it

## Passes

| Pass | On | Result |
|------|----|--------|
| Comprehension | Draft 1 | Architecture, intent and scope explained back correctly. 8 unclear points (r46 remnants, profile rename, identity order, library rename, test file names, controlled-language count, Draft parent, revision string). |
| Antagonistic (failure modes, NFRs, integration) | Draft 1 | 24 findings: 3 Critical, 10 High, 10 Medium, 1 Low. |
| Implementation readiness | Draft 2 | **NO-GO**: 5 blocking gaps (2 procedural: no approval, no record), 15 non-blocking. |
| Implementation readiness (repeat) | Draft 3 | **NO-GO**: 2 blocking gaps (r58 profile removal touches about 65 unlisted files; S1 edit set versus unchanged controlled texts), 10 non-blocking. Resolved in Draft 4 (plan section 9). |
| Implementation readiness (third) | Draft 4 | **NO-GO**: 3 blocking gaps (the move and the deletion contradicted each other; the link check could not be green; the S8 golden set versus the S5 identity step), 15 non-blocking. Resolved in Draft 5 (plan section 9). |

## Findings

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | The delete list removed `ilim_steps.py`, the U7 model behind HW-020 | Kept; the delete list comes from the plan 13 annex C freeze list plus the reference-closure check | Resolved in Draft 2 |
| 2 | Critical | Expected-red steps in shared jobs stop or hide green checks (`set -e` scripts) | Isolation rule; worst-exit-code scripts; `.github/ci-jobs.json` and a test | Resolved in Drafts 2/3 |
| 3 | Critical | Requiring all checks while reds are expected blocks every merge | Merge rule: only green jobs are required; pre-commit only green checks | Resolved in Draft 2 |
| 4 | High | A1 false: the `.kicad_pro` names its own files | `hw_rename_project.py`; project-load verification; owner Q4 | Resolved in Draft 2 (Q4 open) |
| 5 | High | The path rewrite would touch KiCad files and test data; incomplete grep | Exclusions; exact list committed; `board-p1` and the relative joins added | Resolved in Drafts 2/3 |
| 6 | High | Renaming the profile `r58r8` breaks placement.json, fab, policy, mech tests, HW-009 | The profile key stays `r58r8` | Resolved in Draft 2 |
| 7 | High | Deletions break kept code (fixtures, drivers, frozen files) | Exact delete and keep lists; closure classes (a) to (d) | Resolved in Drafts 2/3 |
| 8 | High | Deleting the DRC pass reports conflicts with HW-009 | Moved to `docs/verification/reports/hw-v0-drc/` | Resolved in Draft 2 |
| 9 | High | `store_p1.sh` would wipe the new v0 files | `store_v0.sh` keep list with a test | Resolved in Draft 2 |
| 10 | High | `fab-release.yml` missing; it passes silently without a board | In S1/S2; a missing board fails | Resolved in Draft 2 |
| 11 | High | Expected-red list incomplete | Complete list in plan section 7 | Resolved in Draft 2 |
| 12 | High | HW-024 failed the plan's own lint | One "shall", all fields, TC-220 | Resolved in Draft 2 |
| 13 | High | ADR-0031 and SQ-11 to SQ-17 already reserved | ADR-0033; `docs/id-reservations.md` | Resolved in Draft 2 |
| 14 | High | SQ-18 reserved for plan 14 (readiness B3) | MPN rule is SQ-19 | Resolved in Draft 3 |
| 15 | High | The link check cannot pass while Approved texts keep old paths (readiness B4) | `hw/kicad/path-map.tsv`, read by the link check and the closure | Resolved in Draft 3 |
| 16 | High | The S2 closure gate could not pass (readiness B5) | Closure classes with the listed files | Resolved in Draft 3 |
| 17 | Medium | Draft plans not in the live set | Path-note line in plans 12, 14, 16, 17 | Resolved in Draft 2 |
| 18 | Medium | Behaviour checks covered the schematic only | `golden_hw.sh` covers schematic, netlist, placement, DRU, finish/stitch | Resolved in Drafts 2/3 |
| 19 | Medium | The mypy override would not match top-level modules | Module names listed, with a completeness test | Resolved in Draft 2 |
| 20 | Medium | The S6 details were wrong (host variant, `-Werror` on Zephyr, compile db, MISRA tool, SDK hash) | Separate target job; cppcheck `--project`; MISRA addon left to ADR-0001; SDK hash | Resolved in Draft 2 |
| 21 | Medium | The requirements lint contradicts the approved bracket convention; the word limit cannot be met | Bracket rule follows the convention; the word limit applies to the Statement only | Partly accepted (Draft 2) |
| 22 | Medium | NOT RUN rule contradiction; the dead regeneration check | One rule with `--allow-not-run`; dead check deleted | Resolved in Draft 2 |
| 23 | Medium | The link-check token rules were undefined | Rules for placeholders, globs and relative paths | Resolved in Draft 2 |
| 24 | Medium | REUSE and license-map gaps | In S1 and S4 | Resolved in Draft 2 |
| 25 | Medium | The spike becomes product without a status change; `hw/kicad/sim` versus `hw/sim` | ADR-0033 states the promotion; the simulation files stay in `hw/kicad/sim` (D2; imports and fixtures) | Resolved in Draft 3 |
| 26 | Medium | S1/S2 order of the 46 mm board | Deleted in S2; the count change stated | Resolved in Draft 2 |
| 27 | Low | Pins without hashes, two title-block writers, CHANGELOG shortening, dirty tree | Hashed pins; `gen/identity.py` as the one writer; entries split, not shortened; pending change committed first | Resolved in Drafts 2/3 |
| 28 | Low | Readiness non-blocking gaps (tests for new deliverables, stale `pyproject.toml` entries, policy consumers, ADR-0029 wording, `.kicad_prl`) | Each addressed; list in plan section 9 | Resolved in Draft 3 |

## Outcome
**Approved with actions — not by this record.** Draft 3 resolves every finding. Two items remain:
- Three readiness passes answered NO-GO, with 5, 2 and 3 blocking gaps. Each found new detail in a large plan; none found a flaw in the approach. Draft 5 resolves all of them. No readiness pass has run on Draft 5.
- The owner's rule (D5) is to build only on GO, so the owner decides: a fourth pass, or approval of Draft 5 with the step verifications (golden outputs, counts, leftover test) as the safety net.
- The owner must approve the plan and answer Q1 to Q5 (plan section 7) before implementation starts.

Only the owner approves.
