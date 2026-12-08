# Board traceability (HW-024)

- **Status:** Draft (evidence pointer; no compliance claim)
- **Requirement:** HW-024 Board marking (Approved); decision ADR-0034 (Accepted); plan 21.

What exists as evidence (2026-12-08):
- The stored design files carry no revision: the board text `busy-light ${HW_REV}`, both title blocks `${HW_REV}`, the
  project variable `HW_REV = unreleased`; checked by the hardware quality rules ID-01 and ID-02
  (`docs/standards/hw-quality-rules.md` section 3a).
- `scripts/fab.sh` writes the revision into the ordered copy and records it in the package `manifest.json`
  (`hw_revision`, `commit`, `orderable`, `not_orderable_reasons`, `tag_signature`, the stamped board and its hash). A
  package that is not an orderable release carries `NOT-FOR-ORDER.txt` and `gerbers-NOT-FOR-ORDER.zip`.
- Release rehearsal and tests: `docs/verification/reports/plan-21-identity.md` (S3), TC-221.

Not yet evidence: no board is ordered, so TC-220 (inspection of the marking on a bare board) has not run. The product
label (type, batch or serial, manufacturer; `applicability.md` row 12) is separate and open.
