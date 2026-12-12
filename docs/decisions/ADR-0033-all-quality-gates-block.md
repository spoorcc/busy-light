# ADR-0033: All quality gates block

- **Status:** Accepted (owner, Ben Spoor, 2026-12-08, plan 22 gate G0, decision D66 in `docs/journal/2026-12-08-plan-22-hardware-gate.md`; recorded by the assistant)
- **Date:** 2026-12-08
- **Deciders / reviewers:** Ben Spoor (owner, decides); assistant (author); RV-028 (plan 18) and RV-031 (plan 22) reviewed
  the plans that carry this choice (AI reviewers, not independent of the author)
- **Related:** HW-019, HW-009, HW-008; ADR-0029 (Proposed: hardware quality gate by file checks); plan 18 section 3 (owner
  choice D1 of 2026-12-07); plan 22 (`docs/plans/22-blocking-hardware-gate.md`); process `docs/process/README.md` s.8
  (Definition of Done: no new warnings); RV-027 B3

## Context and problem
RV-027 found that the hardware quality gate failed 19 of its rules while CI reported success: `scripts/ci_hw.sh` runs the
gate report-only (`HWQ_BLOCKING` default 0, the report-only clause of ADR-0029). A defect then passes CI without anyone
seeing it. The same question applies to every later check (document lints, software static analysis): does a failing
check fail CI, and what happens to the findings that exist on the day it is switched on?

Not known: how long each known finding takes to fix. Plan 22 fixes the hardware findings before it switches the hardware
gate to blocking; the document and software checks of plan 18 part 2 come later.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| A defect cannot pass CI unseen | 5 | RV-027 B3; process s.8 |
| The CI status tells the truth | 4 | HW-019; auditability (process s.5) |
| A red check does not hide or stop another check | 4 | plan 18 section 3 |
| `main` can be kept mergeable | 3 | process s.9 (single mainline) |
| Low governance overhead | 2 | - |

## Alternatives considered

### A. Fully blocking
Every quality check fails its CI job when it finds something; no baseline. Pros: no defect passes silently; the CI status
is the truth. Cons: a check with known findings is red until they are fixed; a red step can stop or hide a later step in
the same job.

### B. Ratchet (baseline file; fail only on an increase)
A committed baseline holds today's counts; CI fails only when a count rises. Pros: `main` stays green; no new defects.
Cons: old defects stay invisible in the CI status; the baseline itself must be governed (who may raise it).

### C. Do nothing (report-only, today)
Pros: no disruption. Cons: this is how RV-027 B3 happened.

## Comparison
| Criterion | A | B | C |
|-----------|---|---|---|
| Defect unseen | no | old ones yes | yes |
| CI status truthful | yes | partly | no |
| Red check hides another | prevented by the isolation rule | no | no |
| `main` mergeable | by the merge rule | yes | yes |
| Overhead | low | baseline governance | none |

## Decision
We choose **A, fully blocking** (owner choice D1 of 2026-12-07, plan 18), with three rules that are part of this decision:
1. **Isolation rule.** A check that is red runs in its own CI job; no job mixes a red check with a green one. CI scripts
   run every step and return the worst exit code, so a failing step never stops a later one.
2. **Merge rule.** Branch protection requires exactly the jobs that are green. A job joins the required set when it first
   turns green (owner action, recorded in the journal), so a red job never blocks the PR that fixes it.
3. **New rules.** A new rule of a gate is merged to `main` only together with a stored design that passes it (for
   example the rules of plans 14 and 16, HW-022, HW-023). A branch may carry a new rule before its fix, but it merges
   only when both are in.

When accepted, the report-only clause of ADR-0029 no longer applies; the rest of ADR-0029 is not changed by this ADR.

## Consequences
- Positive: CI fails on any gate finding; the CI status of `main` is evidence.
- **Negative / trade-offs accepted:** a check with known findings stays red until fixed (its own job); a new rule costs a
  design fix before it can merge.
- New risks: a long-red job is ignored (mitigation: each red job has an owner and a closing item, listed in the README).
- Requirements created or changed: HW-019 (priority Must, stored board on `main`; plan 22 S0).

## Verification and revisit
`scripts/tests/test_ci_workflow.py` asserts the jobs, the absence of `continue-on-error` and the worst-exit-code pattern
(plan 22 S6). Revisit if a red job stays red for more than one plan without an owner decision.

## Critical review notes
Strongest objection: fully blocking makes `main` red the day it is switched on. Answer: plan 22 switches the hardware
gate on only after the stored board passes it, and the isolation and merge rules keep any later red check from blocking
unrelated work.
