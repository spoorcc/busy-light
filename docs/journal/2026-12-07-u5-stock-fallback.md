# 2026-12-07: U5 stock fallback (TPS3808EG01DBVR) and CI push

Uncontrolled work log (assistant, owner absent: "Don't ask me any questions for sometime, find work to do").

## Done
- Pushed `680254c` (hand-off next item 3). CI `ci` run 47720286149 and `fab-release` run 47720286206 started; result in the hand-off of this session.
- Live stock of the U5 candidates (`scripts/sourcing_check.py`, 2 boards): TPS3808G01DBVR C19653 0/0, Q1 variant C130062 0/0, **TPS3808EG01DBVR C33144197 209/209**.
- Read TI SNVSCE0B (TPS3808E, sha256 `0ccb3a03...ee66`, stored in the datasheets folder) into `hw/evidence/parts/tps3808e.yaml` (19 claims, unverified; checker 0 findings for the file).
- Analysis with tests (tests first, failed, then passed): `tps3808e_window` in `sim/holdoff_cap.py`, new `sim/vdd_u1_clamp.py`.
- Report `docs/verification/reports/u5-tps3808e-assessment.md`.

## Observed
`pytest tests/test_holdoff_cap.py tests/test_vdd_u1_clamp.py` (spike-gate, scratch venv): 16 passed. `check_part_evidence.py`: 71 errors, all in other files (datasheets missing from the local folder, the same set as before the new file); 0 for `tps3808e.yaml`. Traceability 306 items 0 errors; docs style clean. Not run: ruff on the new files (`hw/kicad/spike-gate` is excluded in `pyproject.toml`), the container suite, CI on these changes (not committed).

## Open owner decision (recommendation first)
**U5 route:**
1. **Swap U5 to the TPS3808EG01DBVR** (recommended): same footprint and values, in stock; amendment of ADR-0025; margin at a 14 V clamp 0.39 V, checked at bring-up with the ADR-0021 measurement.
2. Keep the TPS3808G01DBVR and hand-fit it under a waiver line (owner only).
3. Wait for stock of the TPS3808G01DBVR.

The Q1 variant is not an option: stock 0, and HW-021 criterion 3 keeps the window it breaks.
