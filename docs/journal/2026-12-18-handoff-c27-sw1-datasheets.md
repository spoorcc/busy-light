# 2026-12-18 Hand-off: C27 removed, SW1 = B3U-1000P, Murata sheets filed

## Committed (branch docs-led-data-bits, not pushed)
- `0301cb6` docs(evidence): Murata records for C1 (68 nF, GRM3195C1H683JA05D, used_in C1), the 150 nF and 470 nF candidates (used_in empty); capacitors.yaml notes; WS2812B `vil` quote fixed (same value); SW1 records: `sw-b3u-1000p` chosen, `sw-tl3342` candidate.
- `04276a7` refactor(hw): retire the gate-fragment writer (`layout_sch.py` PLACE/build/write), its fixture `tests/data/gate.net` (generator gone since plan 18), and `test_layout_sch.py`; `Gate` class removed from `test_lib_tables.py`; `test_write_sch.py` reads `board.net`; `test_holdoff_cap.py` checks one 68 nF on C1 and the TPS3808 window 221.8 to 572.7 ms; `GATE_NET` removed from `ci.yml`, `fab-release.yml`, `golden_hw.py`, `test_ci_workflow.py`; CHANGELOG entry.

## Decisions taken (owner, 2026-12-18)
- C27 stays removed (ADR-0025 option B). Owner chose option A (retire the spike-gate fixture).
- SW1 = Omron B3U-1000P (ADR-0026). TL3342 and KSC221 kept as alternatives.
- Commit in two steps; files that were already modified or untracked before this session are not committed.

## Results
- KiCad suite: 1053 passed, 4 skipped, 1 failed locally. The failure is `test_stored_board` (panel tabs), which needs KiKit; with KiKit installed (unpinned, local only) the file passes 15/15.
- Scripts suite: 935 passed, 1 skipped.
- `check_part_evidence.py`: 40 files, 634 ids, 0 errors. `check_traceability.py`: 362 items, 0 errors.
- Test environments (outside the repo): `/tmp/claude-1000/s/309630559537/scratchpad/venvsys` (system Python 3.14 with pcbnew 10.0.8, pinned test packages, KiKit unpinned). Pinned CI packages do not match this interpreter's wheels (hashes are for CPython 3.13).

## Not done / open
- Supplier stock for U5 (TPS3808G01, LCSC 0, JLCPCB ~30) and for the 68 nF part: re-check before any order.
- CI workflows themselves not run (only their tests).
- No ERC/DRC on the stored board after the C27 change (no board output changed).
- Nothing pushed. PR #22 / the branch may need a push and a PR-description sync per the owner's rule.
- Working tree still has pre-existing changes not ours to commit: `hw/evidence/parts/tlv75733p.yaml`, `scripts/tests/test_docs_requirements.py`, untracked `hw/evidence/parts/74ahct1g125-diodes.yaml`, `74ahct1g125gw.yaml`, `74lvc1g04gw.yaml`, `74lvc1g125gw.yaml`, `tps25221.yaml`, and journals `2026-12-18-datasheet-check-u7-u8.md`, `2026-12-18-datasheets-footprints-resistors-led.md` (holds the C27 history), `2026-12-18-fix-site-copy-counts.md`, `2026-12-18-handoff-datasheets-u2-u8-u11.md`.

## Datasheet folder (outside the repo): `/home/ben/Programming/busy-light-datasheets/`
- Added today: `murata-grm3195c1h683ja05d.pdf`, `murata-grm31c5c1h154je02.pdf`, `murata-grm31c5c1e474je01.pdf`, `sw-tl3342f160qg.pdf`, `sw-ksc221.pdf`. README updated.
