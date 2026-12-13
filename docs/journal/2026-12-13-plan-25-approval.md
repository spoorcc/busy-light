# Plan 25 approval and what it covers (2026-12-13)

Source: owner chat message of 2026-12-13, "Fix commit message accept plan and perform rename". The assistant records it here; the journal is not itself an approval.

## What the owner said
1. Fix the commit message of the plan 25 draft: done (amended and pushed with `--force-with-lease`; the earlier commit had literal `\n` characters).
2. "accept plan": the owner approves `docs/plans/25-lumnal-rebrand.md` (Draft 5) as the plan, with its stated defaults for the open questions O1, O3, O5, O6, O7 and the S0a default for plan 24.
3. "perform rename": the owner wants the rename carried out.

## What this approval does **not** cover (still open, asked separately)
- The texts that do not exist yet: NEED-023, SYS-048, RISK-060, the HW-024 amendment, the concept wording and the deviation of O9. The owner approves them when the drafts exist (S0b). Rule 1: no `sw/`, `hw/` or `mech/` change before that.
- O2b: the exact new hashes of the two gate files, approved only after the diff exists (S3 item 7).
- O4 (trademark and domain search) and O3 (repository rename) are actions of the owner.
- The fourth readiness pass was recommended and has not run.

## Consequence for the order of work
Only S0a, S1 and the document parts that touch no controlled requirement can go ahead before S0b. S3 also waits for plan 24 and needs KiCad, which this container lacks (see `docs/verification/reports/plan-25-baseline.md`).
