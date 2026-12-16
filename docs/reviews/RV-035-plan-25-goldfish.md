# Review Record RV-035

- **Subject:** `docs/plans/25-lumnal-rebrand.md` (Draft 1 to Draft 3)
- **Type:** Design (EGM goldfish protocol, `docs/process/planning-egm.md`)
- **Date:** 2026-12-12  **Reviewer(s):** five stateless goldfish subagents (comprehension, three antagonistic lenses, readiness)  **Independent?** yes for the goldfish; the resolutions are the Elephant's (the assistant's) and the owner has not approved the plan

## Passes
| Pass | Lens | Result |
|---|---|---|
| 1 Comprehension | none | Intent, scope and architecture explained back correctly. 17 ambiguities listed (counts, a non-existent mech file, exclusion set vs allow list, CI mode, fixtures, reserve text, nickname change, approval pointer, rename script lifecycle, A5 missing). All resolved in Draft 2. |
| 2a Antagonistic | failure modes, safety, regulatory | 6 High, 7 Medium, 5 Low |
| 2b Antagonistic | testability, traceability, process | 6 High, 9 Medium, 5 Low |
| 2c Antagonistic | hidden dependencies | 2 Critical, 7 High, 8 Medium, 5 Low |
| 3 Readiness (Draft 2) | implementation | **NO-GO**, 7 blocking items |
| 3b Readiness (Draft 3) | implementation | **NO-GO**: frozen-legacy list contradicted S3/S4; `RESERVE_TEXT` users incomplete (`fab_identity.py`); unmapped name forms; TC ids of extra tests; plan state. Fixed in Draft 4. KiCad and west are not available in the cloud container (observed). |
| 3c Readiness (Draft 4) | implementation | **NO-GO**: S3/S4 commit boundary; checker had no path option; file-level allow for prose "busy light"; S1 deliverables incomplete; allow entries not enumerated; TC-322 criterion partly tautological. All fixed in Draft 5. |
| 3d Readiness (Draft 5) | implementation | not run; recommended before S1 starts |

## Findings and resolutions (grouped; severity is the highest in the group)
| # | Severity | Finding | Resolution | Status |
|---|---|---|---|---|
| 1 | Critical | Checker cannot tell the product name from the use case "busy light" | Section 4.2: case-sensitive pattern spec, marker `use case`, per-file allow, negative tests | Fixed in doc |
| 2 | Critical | New TCs trace to no requirement and would fail `check_traceability.py` | NEED-023, SYS-048, RISK-060 drafted in S1; every TC names SYS-048; traceability run on the new layout in S1 | Fixed in doc |
| 3 | High | Rule 1: no Approved requirement behind the sw/hw/mech edits | New NEED and SYS (Draft); S2 to S5 wait for the owner's approval (S0b) | Fixed in doc; **owner approval open** |
| 4 | High | HW-024 amended after the code that enforces it; "Draft (amendment...)" is not a defined status | Amend and re-approve before S3; status `In Review`; version bump and revision note | Fixed in doc; owner approval open |
| 5 | High | Hash approval before the bytes exist (circular) | S3 item 7 orders: bytes, diff, owner approves exact hashes, then update the hash file; O2b moved out of S0b | Fixed in doc |
| 6 | High | TC-322 before-board unpinned; comparison under-specified; re-save would reformat | Pinned by sha256 in S0a; closed-pattern text substitution; byte-identical criterion; deviation O9 for rule 12 | Fixed in doc; owner approval of DEV open |
| 7 | High | Reserve strip is sized from the name | `RESERVE_TEXT` renamed to `RESERVE_STRIP_TEXT`, value kept; users listed; fit test | Fixed in doc |
| 8 | High | Fixtures are not exports of the stored board (scratch paths, author paths); refresh would fabricate evidence | Fixtures excluded from the checker and not refreshed; claim withdrawn (verified in the repo) | Fixed in doc |
| 9 | High | Frozen legacy tooling and history inside live files (`version_names.toml`, `golden_hw.py`, `hw_set_identity.py`, DEV-010/011, CHANGELOG history, `path-map.tsv`) | Allow-listed with reasons; CHANGELOG excluded below `[Unreleased]` | Fixed in doc |
| 10 | High | Existing `hw_rename_project.py` ignored; board hash chain (`run_meta.json`, gate inputs) not updated | Reused; S3 item 6a records or re-records the hashes | Fixed in doc |
| 11 | High | Checker in `ci_hw.sh` (KiCad container), red CI by design | Checker in the `docs` job, blocking from S5, local before; `test_ci_workflow.py` updated | Fixed in doc |
| 12 | High | LICENSE wording "descriptive and not registered" before clearance | Neutral wording only; O4 is a release-checklist item | Fixed in doc |
| 13 | High | Over-promising "incident/intervention"; risk deferred | Draft RISK-060 now; wording test (TC-326); owner may drop the words | Fixed in doc; O5 open |
| 14 | Medium | Missing files and variables (`BUSY_LIGHT_DATASHEETS`, schema `$id`, `.conf`, overlay label `busy_light_pins`, `DT_NODELABEL`) | Added to S2/S3; alias kept for the variable | Fixed in doc |
| 15 | Medium | Baselines unsourced; plan 24 in flight; remote tags unchecked; rollback incomplete | S0a records observed baselines with hashes, plan 24 precondition, `gh` tag/release check, atomic S3 and withdrawal record | Fixed in doc |
| 16 | Medium | `rename_product.py` deleted in S6, so not reproducible | Kept, with tests | Fixed in doc |
| 17 | Low | Misc.: SVG read as binary, name-map collisions, lint/reuse checks, silkscreen anchor | TC-328, TC-329, UTF-8 reading, anchor test | Fixed in doc |

Goldfish claims were checked against the repository before use. One claim of the Elephant's own was wrong and was withdrawn (fixtures as exports).

## Outcome
**Not ready: three readiness passes returned NO-GO (Drafts 2, 3, 4); Draft 5 fixes the last findings and has not been re-reviewed.** Not approved by the owner. Open owner decisions: O1 to O9 of the plan.
