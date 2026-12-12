# Hand-off 2026-12-05 (3): plan 11 S1, items 1 to 4 done

Branch `ccr-fff92b31-b7kqlu`. Supersedes `2026-12-05-handoff-plan-11-s1-started.md` for "next". Details are in `2026-12-05-plan-11-s1-ci-markers.md`. **Nothing from items 1 to 4 is committed** (14 modified files plus new: `tests/test_profile_rules.py`, `tests/test_custom_fp_kelvin.py`, `scripts/kelvin_coupon.py`, `scripts/tests/test_kelvin_coupon.py`, the journal files). The owner has not asked for a commit this time.

## Done (HW-008, HW-017)
1. Markers `r58`, `r58r8` and two CI steps (host: 14 workflow tests OK).
2. Per-profile rule lists, markers on tests (container: 691 and 678 passed, 1 failure in each, `test_kikit_reads_the_outline...`, cause not confirmed).
3. `R_1206_Kelvin` (`custom_fp.kelvin_mod`, `R22_KELVIN_PINS`), `test_custom_fp_kelvin.py`, G-K1 coupon script; coupon DRC 0 violations, 0 unconnected (host).
4. `SOURCING["B3U-1000P"]` (red first), `test_b3u_courtyard_and_pads` (host library, not red-first).

## Not run
Container suite after items 3 and 4; ruff and mypy on changed `src/` and `scripts/`; `footprint_filters_mismatch` and library parity (need the S2 symbol); the CI workflows; no CHANGELOG entry.

## Next
5. Evidence reads: B3U vs vendor drawing (second reader), B3U reflow rating (add to `sw-b3u-1000p.yaml`, `used_in` stays empty until S6), TUSB321 sink and `Rp_ODext`, module and regulator layout text, JLCPCB stackup page (ADR-0028).
6. `tests/test_rev8_room.py` (plan 11 "S1 test and S4 report": placer rectangle, `PLACE_MARGIN`, `PLACE_GRID`; pin values +-1 mm2; floors of at least 1 legal centre per U8, C6, C55, U6 and 1 joint combination); create `docs/verification/reports/p1-rev8-implementation.md` with log rows.
7. Container suite once, ruff and mypy, then commit if the owner asks.
Then owner gate G-K1 (JLCPCB preview of the coupon from `python3 scripts/kelvin_coupon.py <outdir>` in the KiCad container), then S2 = plan 13 S4.

## How to run tests here
Host pylib for kiutils and pytest: `pip install --target <dir> kiutils==1.4.8 pytest pyyaml`, run with `PYTHONPATH=<dir>`. Container run: see the previous hand-off.

## Owner items open
G-K1; the two regulatory questions; HW-018 limits still bracketed.
