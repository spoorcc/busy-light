# ADR-0037: Sourcing information in a top-level folder, with part records keyed by manufacturer and MPN

- **Status:** Accepted (owner, Ben Spoor, 2026-12-18, chat answer "Yes approve" to the S0b list (ADR-0037, HW-026 to HW-029, DEV-013, RISK-061); recorded by the assistant, `docs/journal/2026-12-18-plan-26-s0b-approval.md`)
- **Date:** 2026-12-18
- **Deciders / reviewers:** Ben Spoor (owner)
- **Related:** plan 26, HW-008, SYS-021, SYS-022, HW-026 to HW-029, DEV-013, RISK-061, ADR-0017, ADR-0020, ADR-0025

## Context and problem

Sourcing facts for the board are spread over Python data in `hw/kicad/gen/sourcing.py` (53 keys), two comment-only lists in `scripts/`, dated reports in `docs/verification/reports/`, and journal entries. The data assumes one shop: each part has one LCSC number. Facts the owner must decide (lifecycle, which shop) are not recorded as data at all. The 2026-12-16 and 2026-12-18 second-source reports show that the number of alternates and their sources will grow, and that a single-shop layout cannot hold them.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| All sourcing facts in one place a reader can find | 5 | plan 26 goal 1 |
| Part identity does not depend on a shop | 5 | plan 26 goal 2 |
| A check can tie records to the stored schematic without network access | 4 | plan 26 goal 3 |
| Migration cost and risk to the order package | 4 | HW-008, CLAUDE.md rule 12 |
| The stored schematic and board stay byte-identical | 5 | plan 26 A1 |

## Alternatives considered

### A. Top-level `sourcing/`, shop-neutral part records, one record per shop, one offline check
Records in YAML, one file per part and one per shop, dated snapshots and waivers in the same folder. The generator reads the part records.
- Scores (0 to 5, the assistant's judgement): one place 5, shop-neutral 5, checkable 4, migration cost 3, schematic unchanged 5. Weighted total **103**.

### B. `hw/sourcing/` (same records, inside the hardware folder)
- Scores: one place 3, shop-neutral 4, checkable 4, migration cost 4, schematic unchanged 5. Weighted total **92**.
- Mechanical purchases and supplier declarations do not fit well under `hw/`.

### C. Add a lifecycle field to `sourcing.py` and one small check
- Scores: one place 1, shop-neutral 1, checkable 3, migration cost 5, schematic unchanged 5. Weighted total **67**.
- Data stays in code. The facts stay LCSC-centred.

### D. Do nothing (keep the current layout and the reports)
- Scores: one place 1, shop-neutral 1, checkable 0, migration cost 5, schematic unchanged 5. Weighted total **55**.
- The reports are not read by any check, so findings stay unchecked.

## Comparison

| Option | Total |
|--------|-------|
| A | 103 |
| B | 92 |
| C | 67 |
| D | 55 |

## Decision

**Option A** is recommended. Records are keyed by manufacturer and MPN. The shop order number is a per-shop attribute, so no shop is part of the record format. The folder layout is in plan 26, section 4.1.

Choices inside A that the owner should see:
- Unused symbol values are not migrated; git history keeps them.
- The lifecycle state defaults to `unknown`. A state other than `unknown` needs a date and a source.
- No alternates field is added. Where the board has no second source, the deviation DEV-013 and risk RISK-061 record it.
- The check warns on stale data and never blocks an order package. The order check (`fab_check.py`) keeps its JLCPCB rule.

## Consequences

- **Positive:** one place for sourcing facts; shops can be added or dropped without changing the record format; the check catches a hand edit of the schematic fields.
- **Negative / trade-offs accepted:** a migration of 34 used keys; the order package gains a PyYAML dependency (plan 26 A4); an alternates field is still missing (DEV-013).
- **Follow-up:** S1 and S2 of plan 26; ADR-0036 stays unused (reserved by plan 22).

## Verification and revisit

- Verified by HW-026 to HW-029 and TC-330 to TC-334 (plan 26, section 6). No record of the decision is verified until S3 runs the check.
- Revisit when a shop is chosen by ADR after a real quote, or when the owner accepts an alternates field.

## Critical review notes

- Scores are the assistant's judgement and are not measured. The owner may weigh them differently; option A stays first unless the migration weight is raised above 5.
- Option A moves the schematic generator's data source. The golden comparison (plan 26 S2.0) is the check against an unintended change.
- The licence of the data files is the repository default (plan 26, section 3); this ADR does not change it.
- Dated note 2026-12-25 (assistant): the part records still have no alternates field. Candidates are in a separate file, `sourcing/alternates.yaml`, as leads without an approval state. The owner decides if this answers the revisit point above and DEV-013.
