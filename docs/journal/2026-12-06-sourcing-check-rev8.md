# Journal 2026-12-06: live sourcing check of the revision 8 BOM

Continued from `2026-12-06-handoff-s6-board-stored.md`.

- Downloaded the `p1-fab` artifact of `fab-release` run 47650672315 (commit `233e9ff`) and ran `scripts/sourcing_check.py --boards 2` against its `bom_full.csv`.
- Result: 1 blocker, U5 C19653 with stock 0 (JLCPCB and LCSC). SW1 and R_ILIM1 pass. Record: `docs/verification/reports/sourcing-check-2026-12-06.md`.
- Open for the owner: the U5 route. The 2026-11-29 reason against the Q1 variant (HW-010 window) may no longer apply since HW-010 is Superseded; not assessed.
- Still not done: refresh of `p1-placement-r58-rev8.md`, `p1-routing-r58-rev8.md`, compliance matrix rows, README images (`readme-refresh`), image re-render, price and fee reading.
