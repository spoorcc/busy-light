# 2026-12-18 Plan 26 S0b approval (partial)

Owner (Ben Spoor), chat answer "Yes approve" to the list of the assistant's S0a drafts:

| Item | Record | Status now |
|------|--------|------------|
| ADR-0037 sourcing folder and part records (option A) | `docs/decisions/ADR-0037-sourcing-folder-and-part-records.md` | Accepted |
| HW-026 to HW-029 | `docs/requirements/hw.md` | Approved |
| DEV-013 prototype parts without second source or alternates field | `docs/standards/deviations.md` | Approved (prototype only; review at first product-build order and before `hw-1.0.0`) |
| RISK-061 single-source or withdrawn part | `docs/risk/risk-register.md` | Accepted |

Not yet approved: the two CLAUDE.md edits of plan 26 S0b (layout line; rule "every BOM line has an approved-parts record"). Their wording is open (plan 26, section 7, question 2). Next: S1 starts only after this.

## CLAUDE.md draft (plan 26 S0a, not applied; owner approves the wording)
Layout line, replace `scripts/`:
> `scripts/`, `sourcing/` (part records, shop records, dated snapshots, waivers; see `docs/contributing/sourcing.md`), `.claude/skills/`.

New rule 15, after rule 14:
> 15. **Every BOM line has an approved-parts record.** Each part of a populated schematic symbol has one record in `sourcing/avl/` (manufacturer, MPN, order number per shop, lifecycle state with date and source). A part change changes its record in the same change. A part replaced for sourcing reasons needs an owner decision (HW-028, HW-026).

## Applied
Owner answer "Yes go" (2026-12-18). CLAUDE.md layout line and rule 15 applied as drafted above. S0b is complete; S1 starts next.
