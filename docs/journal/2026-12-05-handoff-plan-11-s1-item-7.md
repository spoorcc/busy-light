# Hand-off 2026-12-05 (4): plan 11 S1, items 1 to 6 done, item 7 next

Branch `ccr-fff92b31-b7kqlu`. Supersedes `2026-12-05-handoff-plan-11-s1-items-3-4.md` for "next". **Nothing from S1 is committed** (the owner has not asked). New since the last hand-off: `hw/kicad/spike-gate/src/rev8_room.py`, `tests/test_rev8_room.py`, `docs/verification/reports/p1-rev8-implementation.md` (log rows for every item, room table, item 5 reads), `hw/evidence/parts/sw-b3u-1000p.yaml` (English catalogue document, reflow, twice-only, no-wash claims), journal `2026-12-05-plan-11-s1-room.md`. The datasheets folder gained `sw-b3u-omron-en-a162-e1-03.pdf` (outside the repo).

## Results to remember
- Room (r58r8 keep-outs, grid 1.0, one part alone): U8 13.4 mm2 / 14 centres, C6 13.3 / 15, C55 6.4 / 6, U6 11.5 / 9; joint 488 (reviewer 639, U8 15). Test not red-first.
- B3U land vs library: no difference above 0.1 mm (three at exactly 0.1). Second reader was an agent, not the owner; no claim set `verified`.
- B3U reflow 260 degC max (2006 English catalogue); no mm figure exists for the 3V3 limits; stackup recommendation `JLC04161H-7628` for ADR-0028 (owner decides).

## Next
7. Container suite once (both profiles, recipe in the earlier hand-off and `2026-11-29-order-readiness.md`), ruff and strict mypy on changed `src/` and `scripts/` (not installed on the host: use the container or a throw-away env), including `rev8_room.py`. Investigate the one known failure `test_kikit_reads_the_outline...`. Add the CHANGELOG entry if wanted. Commit only if the owner asks.
Then owner gate G-K1 (coupon preview), then S2 = plan 13 S4.

## Not run
Container suite after items 3, 4 and 6; ruff, mypy; CI workflows; `footprint_filters_mismatch` and library parity (need the S2 symbol).

## Notes for tools
Host: no pytest, ruff or mypy. Run tests with `PYTHONPATH=src python3 -m unittest tests.<name>` from `hw/kicad/spike-gate`. Throw-away pylib for the evidence checker: `pip install --target <dir> pint pyyaml jsonschema`; it reports 71 pre-existing errors (missing PDFs).

## Owner items open
G-K1; the two regulatory questions; HW-018 limits still bracketed; whether to commit per step.
