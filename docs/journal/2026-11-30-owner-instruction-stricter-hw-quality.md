# Owner instruction of 2026-11-30: stricter hardware quality rules after an external design review (recorded by the assistant)

Context: the owner attached a design review of the stored P1 board (a PDF of screenshots with remarks in Dutch, not stored in the
repository) and asked in the working session: make the DRC and quality rules much stricter, do not name the company or any name,
the overarching problems are a sloppy schematic and sloppy routing, and add a function to the schematic where a professional would,
because not every component says why it is there. The reviewer is not named anywhere in the repository, at the owner's request.

This note is **not** an approval. It records an instruction and what the assistant did with it. The owner approves plans,
requirements, ADRs and rules; nothing here is approved.

## What the assistant understood
1. Stricter written rules: `docs/standards/hw-quality-rules.md` (Draft 2), guardrails section 8, `docs/standards/design-hw.md` sections 7 and 8, the two skills.
2. Independent checks that fail on those rules: `scripts/hwq/` (schematic SQ-00 to SQ-10, routing RQ-01 to RQ-07, settings and DRC DQ-01 to DQ-06).
3. A per-part `Function` field in the schematic (rule SQ-01). The 144 fields are **not** written: they need design intent that only the owner can confirm.
4. The stored board, schematic, generators, project file and rule file under `hw/` are **not** changed. Fixing the findings is a board revision with its own plan and the owner's approval.

## What was found (2026-12-02 run, stored P1 files, `docs/verification/reports/hw-quality-gate-baseline-2026-11-30.md`)
21 of 23 gate rules fail and 2 pass. The rules are project choices (not manufacturer limits) written by the assistant. KiCad ERC and DRC,
the strict rule file load, a live netlist cross-check, a visual read of the renders and a fabricator check were **not run** (no KiCad in the session).

## Reviews
RV-023: a comprehension goldfish and three antagonistic goldfish passes. The first skeptic round of 2026-11-30 produced no report (a usage limit
stopped it); the three passes of 2026-12-02 are the antagonistic review. All four are AI reviewers and are not independent of the author.

## Conflicts the owner has to decide (plan 12 section 7)
- F2 (one array for CC1 and CC2) against ADR-0024 (Accepted). F4 (TVS on the button) against HW-007 (Draft) and plan 09. F5 (free UART0 pins) against HW-010 (Approved) and ADR-0018 (Accepted). F8 (one pull-down per node) against HW-010 (Approved). F9 (two layers) against ADR-0020 (Proposed; owner choice of 2026-11-17 recorded, not an acceptance).
- Plan 11 change C1 (R28 in parallel with R1) would fail SQ-07.
- CI: report-only now (`HWQ_BLOCKING=1` makes it fail); blocking now, later, or a per-rule ratchet.
- Thresholds, the floors (several at the fab limit), the policy file, the `Function` field name and content, ADR-0029, and the approval of the plan, the standard, HW-019 and the policy hash.

## Not done
No commit. No requirement, ADR or deviation was set to Approved or Accepted. No `hw/`, `sw/` or `mech/` file changed. The code was written before the owner approved the plan (the owner said "go"; that is not an approval of the documents); it is additive and report-only in CI.
