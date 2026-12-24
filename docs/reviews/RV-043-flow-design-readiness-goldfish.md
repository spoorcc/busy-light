# Review Record RV-043

- **Subject:** `docs/architecture/flow-engine-detailed-design.md` revision 3, `docs/schema/lumnal-flow-1-nodes.md` revision 4 (Draft), `docs/plans/30-flow-programming.md`, for steps 1 and 2 and the pure part of step 5
- **Type:** Design (readiness, third goldfish round)
- **Date:** 2026-12-24  **Reviewer(s):** one stateless subagent. No owner review. Not an approval.
- **Independent?** no for the author. The reviewer had no conversation context. The original report is not stored; this table is the record.

## Findings
| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | `commit` has no data to build from (same as RV-041 R1) | Design 2.2 D1, owner answer of 2026-12-19 | Text revised |
| 2 | High | The gate "annex revision 4 approved" is not met | Only the owner can close it | **Open** |
| 3 | High | `fx.off` is applied after all commands of a run | D5, annex 6 rule 11 | Text revised |
| 4 | High | The step 2 interface is incomplete | D5, D7; headers come with step 2 | Text revised |
| 5 | High | The engine calls render against its dependency rule | D4 | Text revised |
| 6 | High | Fault attribution is impossible with a pass over several flows | D6, annex 6 rule 8 | Text revised |
| 7 | High | The validator needs a step 5 file that the CLI must not link | D11 | Text revised |
| 8 | High | Causes without an error code | Annex 12 cause table | Text revised |
| 9 | High | Empty `wires` conflict | Annex 1: allowed | Text revised |
| 10 | High | Canonical form of empty values | Annex 2: written as absent | Text revised |
| 11 | High | Preset content is not specified | D24: the files are drafted and pass the validator and an engine test. The owner approved the content on 2026-12-24. The golden frames (step 3) are missing | **Open** |
| 12 | Medium | RAM assert cannot compile in steps 1 and 2 | D12 | Text revised |
| 13 | Medium | Parser stack is not budgeted | D9 | Text revised |
| 14 | Medium | Parser and validator duties overlap | D10, annex 12 precedence | Text revised |
| 15 | Medium | Some codes cannot come from a corpus file | D15, and `_SLOT` redefined | Text revised |
| 16 | Medium | Timed nodes underdefined | Annex 6 rule 10 | Text revised |
| 17 | Medium | Credential API conflict | D16 | Text revised |
| 18 | Medium | Refused hosts omit 0.0.0.0 and broadcast | D16 | Text revised |
| 19 | Medium | `src.poll` has no `state` output (same as RV-041 R5) | D3, owner answer | Text revised |
| 20 | Medium | `fx.level` field use | Annex 9 | Text revised |
| 21 | Low | Arithmetic and stale text | D17 for the record size; other text partly | **Open in part** |

## Outcome
- **Readiness: NO-GO** on the reviewed revisions.
- **Order of work, stated plainly:** drafts of `flow_desc`, `flow_validate`, `flow_hosts` and `flow_credentials` were written while this review ran, before its verdict. They are changed to the revised text.
- **Not claimed:** any GO, or any approval by the owner.
