# Owner approval of the plan 11 S0 records, 2026-12-05 (recorded by the assistant)

The journal is not a controlled document. The owner's words are quoted; the reading is the assistant's.

## What the owner said (verbatim)
- Message of 2026-12-05, after the assistant listed the S0 drafts and asked whether to approve them as drafted: "Approve an prepare to clear".

## What the assistant reads this to cover
Approved as drafted, in `docs/requirements/hw.md`, `docs/decisions/`, `docs/verification/` (changes in the working tree, not committed):
1. **HW-018** (new): Approved. The bracketed limits stay working values.
2. **HW-006** and **HW-009**: status Draft to Approved, each with its amendment (test points TP8 to TP12; copper checks in the design-check gate).
3. **HW-017** amendment (Kelvin footprint K1, fallback K3) and **HW-001** amendment (centre radius pinned at [6.4] mm): Approved amendments.
4. **ADR-0028**: Accepted (option B in two steps); **ADR-0020**: Superseded by ADR-0028.
5. **TC-206** procedure and the bring-up procedure section 7: text approved (nothing run; the procedure file stays Draft as a whole).
6. The regulatory check of plan 11 (compliance matrix, F23 to F26) is read as accepted as a record; the owner has not answered its two open questions (pre-compliance scan before the range test; probe access to the bottom test points). They stay open.

## What this does not do
- It does not pass gate G-K1 (Kelvin coupon preview at JLCPCB): open, answered after S1.
- It does not make any readiness pass GO (RV-022 pass on Draft 5 is NO-GO; S0 was its main reason and is now done by this approval, a new pass has not run).
- It does not commit anything (CLAUDE.md rule 14); the owner has not asked to commit.
- It does not produce evidence: no build, no measurement, no KiCad run on the revision 8 design.
