# Review Record RV-031

- **Subject:** `docs/plans/22-blocking-hardware-gate.md`, Drafts 1 to 3 (plan 22, blocking hardware quality gate)
- **Type:** Design (EGM goldfish protocol, `docs/process/planning-egm.md`)
- **Date:** 2026-12-08  **Reviewer(s):** stateless AI subagents (goldfish), given only the document path; author: the
  assistant  **Independent?** no (AI reviewers of an AI author; not independent of the model)

## Passes
| Pass | Draft | Lens | Result |
|------|-------|------|--------|
| 1 | 1 | Comprehension | Intent, order and scope explained back correctly; 13 unclear points |
| 2a | 1 | Antagonistic A: failure modes, integration, manufacturability | 1 Critical, 8 High, 11 Medium, 5 Low |
| 2b | 1 | Antagonistic B: testability, auditability, process | 1 Critical, 6 High, 10 Medium, 7 Low |
| 3 | 2 | Implementation readiness | NO-GO: 2 blocking, 17 non-blocking |
| 4 | 3 | Implementation readiness | NO-GO: 3 blocking, 14 non-blocking (resolved in Draft 4) |
| 5 | 4 | Implementation readiness | NO-GO: 2 blocking, 9 non-blocking (resolved in Draft 5) |
| 6 | 5 | Implementation readiness | NO-GO: 1 blocking, 12 non-blocking (resolved in Draft 6) |
| 7 | 6 | Implementation readiness | **GO**: 0 blocking, 12 non-blocking (added in Draft 7, plan section 5.1) |

Passes 2a and 2b stopped once on the API usage limit and were resumed after the reset.

## Findings
The findings and their resolutions are listed per finding in section 9 of the plan (tables "Review resolutions
(RV-031, Draft 1)" and "Readiness on Draft 2"). Main findings:

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | No step runs the plan 12 S6 canary; `drc_strict.py` exits 2 on a clean board, so the gate can never pass | Step S1b, owner gate G1 sets `LOAD_PROVEN` | Resolved in Draft 2 |
| 2 | High | `pcb_finish.py` moves references to the silkscreen and writes the bottom map (owner answer 13), against DQ-07 and D49 | S3 item 7; owner question Q4 | Resolved in Draft 2; Q4 open for the owner |
| 3 | High | Silk clipping in the board gives `lib_footprint_mismatch` | Clipped copies in `CUSTOM.pretty` | Resolved in Draft 2 |
| 4 | High | No two-layer waiver profiles or tool modes; trial would fail on the tools | S3 item 8; NOT RUN = inconclusive | Resolved in Draft 2 and 3 |
| 5 | High | HW-018 (Approved) missing; its +5V via rule cannot hold on two layers | Header, S4 criterion 4, ADR-0036 amendment | Resolved in Draft 2 |
| 6 | High | Policy edits approved before their content exists; weak hash chain | Owner gates G0 to G5; `approved-hashes.json` and test | Resolved in Draft 2 and 3 |
| 7 | High | Policy JSON shape (`exposed_nets` list, waiver `reason`); `diff_pairs` after renames | Exact JSON with load test; G2 diff; RQ-06 fails on a missing net | Resolved in Draft 2 |
| 8 | High | USB pair on one layer impossible at J1 | Symmetric B.Cu ties through the through-hole pads; geometry check first | Resolved in Draft 2 |
| 9 | High | Criterion 5 tool written after the freeze | `gnd_coverage.py` in S3 with definitions; frozen at G3 | Resolved in Draft 2 |
| 10 | High | New ESD part may not be classed as protection by the gate | Box symbol `ESD_<part>`; test | Resolved in Draft 2 and 3 |
| 11 | Blocking (readiness) | No approved starting hashes for three controlled files | S0 item 9 | Resolved in Draft 3 |
| 12 | Blocking (readiness) | Tests compare with the git-ignored `build/` | Committed fixtures (S0 item 10) | Resolved in Draft 3 |

## Outcome
Readiness GO on Draft 6; Draft 7 adds the non-blocking points. The owner approves the plan; this record does not.
