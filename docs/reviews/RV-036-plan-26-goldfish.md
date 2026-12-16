# Review Record RV-036

- **Subject:** `docs/plans/26-sourcing-discipline.md`, draft 1 reviewed (comprehension), draft 2 reviewed (antagonistic), draft 3 reviewed (readiness); draft 4 is the result
- **Type:** Design (a new discipline folder, records, a check and a migration)
- **Date:** 2026-12-12 **Reviewer(s):** five stateless subagents: comprehension; antagonistic (failure modes and migration; testability and process; integration and scope); readiness
  **Independent?** no for the author (the assistant wrote the plan); the reviewers had no conversation context

## Comprehension check (draft 1)
The read-back matched the intent (a top-level `sourcing/`, records as the single source, a check, a migration, the owner's four decisions). It listed 12 unclear points. The most important:
the acceptance step named `hw/kicad/src/generate.py`, which does not exist (verified: the real equality tests are in `scripts/tests/test_hw_set_identity.py`; the `ci_hw.sh` regeneration step is NOT RUN, now R10);
the file-name rule, "BOM line" against "key", 19 unused keys, the schema of the optional fields, the "14 generic lines" that no report states, and missing hits in the S5 list. All answered in draft 2.

## Antagonistic reviews (draft 2): 64 raw findings (25 failure modes, 24 testability, 15 integration), merged by theme
"Verified" means the assistant checked the claim in the repository before accepting it.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | `fab.sh --strict` would turn CI and `fab-release` red (`failed+=` gives exit 1) and staleness is a time bomb (verified `fab.sh` lines 70-80, `reasons` array at 223) | No `--strict`; `--order` only with a release tag; result is a not-orderable reason, never `failed`; staleness a warning (4.4) | Resolved |
| 2 | High | Wrong premise on dependencies: `jsonschema` is not hash-pinned, PyYAML only in the test requirements, the package job installs neither (verified) | A4: plain-Python validation, generator-side loader needs PyYAML only, hashed line in `requirements-fab.txt`, exit 2 = NOT RUN | Resolved |
| 3 | High | The JLCPCB BOM comes from the board, not the schematic | Stated out of scope; control stays `pcb_sourcing.py` and `fab_check.py`; board tests run in S2 (4.3) | Resolved (scope) |
| 4 | High | S5 would edit hash-controlled `pcb_power_check.py` (verified line 159) | Not edited; listed; S5 made optional | Resolved |
| 5 | High | SC-06 (evidence MPN equals record MPN) fails on the stored repo (verified: U10 evidence `SN74LVC1G08DBVR` against BOM `SN74LVC1G08DCKR`, `TUSB321`, `TPS2553`, `ESP32-C3-MINI-1`) | Now a warning SC-08 with a matching rule; the U10 case is reported; "errors 0" claim rewritten | Resolved; U10 evidence package is an owner finding |
| 6 | High | Key resolution precedence, "populated symbol" and retired records undefined; 8 values in both forms; 14 symbols without record (verified) | A2, A3, SRC-001 to SRC-003, TC-330 fixtures; `RETIRED` kept out of the dictionaries | Resolved |
| 7 | High | Golden test unbuildable (tuple keys) and immortal | Row format, one-time, deleted at S3.0 | Resolved |
| 8 | High | Loader fails open on missing data; YAML types (`100`, `330`, dates) | Fail-closed contract; quoted strings; fixtures (4.1) | Resolved |
| 9 | High | Lifecycle migration invents facts; strict makes every package NOT-FOR-ORDER | Default `unknown`; `active` only with a source; not from stock (R12) | Resolved |
| 10 | High | Requirements below the project bar (several shalls, no rationale or acceptance, parent weak, an unverifiable sentence); self-approval through a journal note | Nine atomic requirements, Parent includes HW-008, SRC-008 decision grammar | Resolved |
| 11 | High | S0 circular (drafting and approving in one step) | S0a drafts, S0b owner approval | Resolved |
| 12 | Medium | `fab-release` path filter, license map, `ref_closure.py`, `readme_facts.py`, invented `sourcing_check.py` default (verified) | Listed in S1 to S3 with tests | Resolved |
| 13 | Medium | Over-engineering for one person: generic records, alternates, declarations, shop records, waiver move have no consumer now | Kept because the owner chose them (2026-12-12), but moved to optional S4 and S5 after a green core, each with its own owner go; nothing of them in the core data or check | Accepted in part |
| 14 | Medium | Waiver and "no LCSC" stated twice; both files hold only comments | S5 rule: every listed ref resolves to a record with `lcsc: null`; S5 optional | Resolved |
| 15 | Medium | Rollback only valid right after S2; HW-008 edit needs owner approval; the path map enforces nothing | R11; S0b list; A6 says a human reviews references | Resolved |
| 16 | Low | SC-02 duplicates the identity tests | Kept as a stated second line of defence that reads the record fields independently of the resolver (4.3) | Rejected with reason |
| 17 | Low | Wording errors (A8, A10, R1, a non-existent path for `vdd_u1_clamp.py`) | Corrected | Resolved |

## Readiness review (draft 3)
Verdict: **NO-GO for the whole plan as written; GO for S0a** (docs and the `SRC` prefix scripts only). The reviewer verified the counts (53 keys, 8 overlaps, 34 used and 19 unused), the numbers and paths (ADR-0037,
RV-036, TC-330 to TC-336 unused), the schematic loader fields, the CI jobs and the `fab.sh` arrays. Blockers it named, and what was done:
1. The plan and the requirements are not approved (S0b): expected; only the owner approves. Open.
2. No U9 decision exists (needed before S3): owner item. Open.
3. `part_evidence` mapping and the "concrete MPN" rule were not specified: specified in 4.1a (mapping rule, no-space test). Resolved.
4. The stale limit was a placeholder: default 90 days unless the owner changes it. Resolved as a default.
5. Tests naming retired keys: rule added (integrity tests over active and retired; specific values move to `RETIRED`; none deleted). Resolved.
6. Minor: license map prefix rule, the "Accepted" parse rule, the second hashed pin: added to S2, 4.2 and S3.0. Resolved.
No second readiness pass was run on draft 4; the changes are specifications of the points the reviewer named.

## Outcome
**Approved with actions** is not claimed: this is a review record, not an approval. The plan is ready for the owner's decision. Actions for the owner: approve or change plan 26, ADR-0037 (to be drafted at S0a),
SRC-001 to SRC-009, the HW-008 pointer and the CLAUDE.md edits; decide U9 (before S3); decide at the S3 gate whether S4 and S5 go. Outstanding observations, not part of the plan: the U10 evidence file names the DBV package
while the BOM part is the DCK package; the `ci_hw.sh` regeneration check is NOT RUN.

## Draft 5 review (2026-12-16)
Draft 5 narrows and regroups the plan on the owner's request of 2026-12-16. One stateless subagent did a combined antagonistic and readiness review of the text
before these fixes. It ran no tests or builds. The finding numbers in the sections above that name `SRC-`, `S4`, `S5` or `--order` refer to Drafts 2 to 4.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | S2 breaks the order package: `fab.sh` reaches `sourcing` through `pcb_layout_check.py`, and the build job has no PyYAML | A4 and S2: pinned line, test follows `scripts/` modules | Resolved in the plan |
| 2 | High | S1 adds `.yaml` files that the license map check rejects | Rule moved to S1 | Resolved |
| 3 | High | TC-334 without `Verifies` fails the traceability check | `Verifies: HW-026, HW-027` | Resolved |
| 4 | High | The plan does not meet `design-hw.md` section 5 (two sources, alternates, not NRND) | New 4.6: DEV-013 and RISK-061 drafted at S0a | Open: owner |
| 5 | High | Sourcing information left outside `sourcing/` and not linked | Stock checks move; index extended and link-tested | Resolved |
| 6 | Medium | LCSC was mandatory in the record format | Reason required only when no shop has a number | Resolved |
| 7 | Medium | "No LCSC number" stated twice with no tie | SC-07; headers updated | Resolved |
| 8 | Medium | Test boards from `gate.net` use unused keys | Listed in S2.0; `pcb_full` tests are acceptance | Resolved |
| 9 | Medium | R2 was wrong: `fab-release` runs on pull requests | R2 corrected | Resolved |
| 10 | Low | `part_evidence`, its mapping and `quote` are unnecessary | Removed | Resolved |

No second review was run on the fixed text.
