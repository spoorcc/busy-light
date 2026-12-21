# Handoff: fee-free redesign and order cost (2026-12-21)

Written so a new session can continue without the old conversation. Branch `claude/quirky-babbage-moz57s`, last commit `4633c91` when written. Nothing here is an approval; only the owner approves.

## State

| Item | State |
|---|---|
| Swaps D1 to D5 (100 nF, 1 nF, DZ1, R29, TVS1) | Done, committed, tested (`2026-12-20-extended-part-swaps.md`) |
| D6: TVS2 to H3V3SD3B (C20615802) | Done and committed. **Owner selected the part of TVS1 (H5VHD3BC); H3V3SD3B was used instead** because it has a stated 1 A clamp. Needs the owner's confirmation. |
| D7: R22 as Basic 0 ohm (C17888) | **Not done.** Rated 2 A against the [3] A of HW-017, and 101.9 mV at its maximum resistance against the 100 mV budget (`hw/sim/scripts/link_drop.py`, `docs/verification/reports/analysis-tvs2-and-link-2026-12-21.md`). Needs an owner amendment of HW-017, or skip. |
| Plans 31, 32, 33 (options A, B, C) | Draft, goldfish round 1 done, readiness NO-GO for all (`docs/reviews/RV-042-plans-31-33-goldfish.md`). Gates are in plan 31 section 9, plan 32 annex B, plan 33 annex B. |
| Order | Not placed. Quantity 4 boards, B2C to the Netherlands. The owner waits for the coupon result (plan 09). |

Reports: `docs/verification/reports/first-principles-fee-free-redesign-2026-12-21.md`, `order-cost-and-coupon-gate-2026-12-20.md`. Fee snapshots: `sourcing/snapshots/jlcpcb-fees-2026-12-20.md`, `jlcpcb-eu-import-2026-12-21.md`.

## Open questions for the owner (ask again, in this order)

1. ~~Confirm D6~~ **Answered by owner 2026-12-21: keep H3V3SD3B (C20615802) for TVS2.**
2. ~~E: amend HW-017 or keep the RLM12~~ **Answered by owner 2026-12-21: keep RLM12 (R22 unchanged; D7 not done).** HW-017 is not amended. Open for the owner: the HW-017 acceptance text still says "at most [10] mohm at 1.5 A" next to the amended 100 mV budget at 1.72 A; RLM12 meets both. The consequences that led to this answer are in `analysis-tvs2-and-link-2026-12-21.md` section 2. Keep RLM12: R22 unchanged, +75.3 mV margin, USD 3.07 more fees for 4 boards. Basic C17888 as written fails HW-017 (2 A rating, -1.9 mV at maximum resistance). Amend HW-017: saves about USD 3.7 for 4 boards, but the 20 mohm budget is an assumed typical value, not measured.
3. **Answered by owner 2026-12-21: the EUR 100 limit is for the whole order, excluding shipping.**
4. ~~Plan 31 G1~~ **Accepted by owner 2026-12-21 as written: the ADC is the only CC sensor; a misread is bounded only by the 1.45 to 1.72 A limit (3.4 times a 500 mA source).** Not yet done: the re-score of RISK-003 and RISK-025 (both still severity 4, likelihood 2, initial 8) is an owner action; the owner has not given new scores. Plan 31 stays Draft; gates G2 to G5 are open, and G3 (bench row 6) still comes before any copper.
5. ~~Plan 31 G2~~ **Answered by owner 2026-12-21: option 2, remove U5 (lose the VBUS-dip detection, saves USD 18.42; RISK-049 accepted as residual).** Plan 31 text is not yet updated to match; it stays Draft.
7. **Plan 31 G4 and G5 done 2026-12-21 (annex D).** Extended lines after plan 31: 10 to 12 (USD 30.70 to 36.84), derived from the fee snapshot; the shop class of the 5.1 k and 2.2 k resistors is still to be read (P1b). Owner accepted all consequences of option 2; point 2 (does a CC leaving the level count toward the SW-007 lock?) is answered: owner chose option C, counted only when the cap was above DEFAULT before the fall; the SW-007 wording is still to be drafted.
6. ~~Plan 31 G3~~ **Waived by owner 2026-12-21: no bench check of row 6 before copper; the prototype is the test.** Consequence, to be stated in the plan and the release record: row 6 (the ADC at 0.55 to 0.75 V, 25 and 70 degC, LED ring and radio on) is **not run**; the ADC error, drift and Wi-Fi noise stay unverified (A3, A4); if the prototype fails, the fallback is option 0 (keep the IC) in a new revision (plan 31, section 6 and 7). This waiver does not approve plan 31: it stays Draft until the owner sets it Approved, and gates G4 and G5 remain open.
7. Plan 32: accept the line-high window with 3V3 down; 2N7002 or 2N7002K; who delivers the real LED driver (only the stub exists); owner decision HW-026 and HW-028 for removing U11.
8. Plan 33: do the two cheap stops first (a Basic or Promotional array without a VP pin; the back-feed analysis on paper). The plan will probably stop there. Owner decision HW-026 and HW-028 for U16.

## Facts learned this session that are easy to lose

- Fee is USD 3.07 per Extended part type; Basic and Promotional Extended are free. 17 Extended lines remained after D5; 16 after D6.
- The fitted LED WS2812B-2020-V6 has VIH 0.55 x VDD (not 0.7); the processor guarantees VOH 2.64 V at 3.3 V.
- R24 and R25 are the 100 ohm CC series resistors. `VBUS_IC` is the node after R22 and feeds U7; it must stay under plan 31.
- GPIO1 and GPIO4 are reserved for HW-011; plan 31 uses GPIO0 and GPIO3 (ADC1).
- ADR-0009 option A (ADC on CC) was replaced by the IC in ADR-0016 for a thin ADC margin and for the hardware gate, which ADR-0030 removed. Plan 27 D1 says "ADC on CC not recommended".
- Reserved IDs: ADR-0041 to 0043, RISK-067 to 069, TC-112 to TC-114 (software), TC-335 to TC-338 (hardware). None exists yet.
- Unread datasheets: SRV05-4 (C7420376), the maker datasheet of 2N7002 C8545, the Zephyr gain-to-ATTEN mapping.
- Pre-existing failing test, not mine: `hw/kicad/tests/test_stored_board.py::StoredBoard::test_panel_tabs_keep_3_mm_from_every_capacitor`.
- Not run: the order package (`scripts/fab.sh`), every bench measurement, ESD and surge tests, ngspice and FreeCAD (not installed), the PCB price and DHL rate (need the JLCPCB quote page).

## How to resume

1. Read this file, then `docs/plans/31-cc-sink-on-the-adc.md` section 9 and annex C.
2. Ask the owner the questions above. Do not start copper or firmware work for plans 31 to 33 before approval (CLAUDE.md rule 1).
3. Board regeneration needs the KiCad container: start `dockerd`, then `KC_PYTHONPATH=<py dir> KC_MOUNT=<scratch> sh hw/kicad/gen/run_in_kicad.sh ...`. Order: `layout_full.py` (inside the container, symbols are at `/usr/share/kicad/symbols`), copy the schematic to `hw/kicad/board/lumnal.kicad_sch`, run `pcb_sourcing.py` on the board, export the netlist with `kicad-cli`, copy it to `hw/kicad/tests/data/board.net` and `board-generated.net`. Stop only the daemon you started.
4. Checks: `python3 -I scripts/check_traceability.py`, `check_docs_style.py`, `scripts/check_sourcing.py`, `pytest scripts hw/sim mech/analysis`, and the KiCad container suite. `scripts/tests/test_docs_registers.py` pins the number of evidence claims (518).
