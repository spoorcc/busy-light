# Quality gate baseline on the stored P1 board (plan 12)

- **Date:** 2026-11-30, rerun 2026-12-02 after RV-023. **Author:** assistant. **Status:** Draft result for the owner. The gate, the standard and the plan are Draft.
- **Asked by:** HW-019 (Draft), TC-218, plan 12 (Draft 2), ADR-0029 (Proposed), `docs/standards/hw-quality-rules.md`. Trigger: an external design review of the P1 board (2026-11-30; reviewer not named at the owner's request).
- **What was run:** `scripts/hwq/gate.py` once on the stored files of `hw/kicad/spike-gate/board-p1/` (repository commit `8174d64`, working tree with the new `scripts/hwq/`; the numbers below are from the run of 2026-12-02 on the same stored files, with `drc_pass3.json` and the stored test netlist `full-r58.net`). No file under `hw/` was changed.
- **Not claimed:** the stored board is correct or wrong in any sense beyond the rules below. The thresholds are project choices (`scripts/hwq/thresholds.py`), not manufacturer limits. Nothing here states that the product complies with a regulation.

## 1. Result
`gate: 21 rule(s) fail, 0 not run, 2 pass` (23 rules). Exit code 1.

| Rule | Status | Count | Review finding |
|---|---|---|---|
| SQ-00 net model equals the KiCad netlist | PASS | 0 | 78 of 78 node sets equal `tests/data/full-r58.net` |
| SQ-01 every part has a `Function` field | FAIL | 144 | overarching: parts without a stated reason; F3 |
| SQ-02 power symbol names are visible | FAIL | 83 | F7 |
| SQ-03 rail source typed `power_out`, no `PWR_FLAG` on it | FAIL | 2 | F1 (U7.6 +5V, U8.5 +3V3 typed passive, a PWR_FLAG hides it) |
| SQ-04 every net of 3 or more pins is named | FAIL | 3 | overarching |
| SQ-05 function blocks with frame, title and `Function:` note | FAIL | 144 | F3 (no part is inside a block frame) |
| SQ-06 readable text and symbols | FAIL | 16 | F3 |
| SQ-07 one pull resistor per node and rail | FAIL | 2 | F8 (R18 and R2 on `ILIM_STEP2_EN`, R19 and R3 on `ILIM_STEP3_EN`) |
| SQ-08 one multi-channel ESD array per connector | FAIL | 1 | F2 (TVS3 and TVS4 on CC1 and CC2) |
| SQ-09 every ESD or TVS part reaches a listed connector or exposed net | FAIL | 1 | F4 (TVS2 on BUTTON) |
| SQ-10 debug and reserved pins | FAIL | 2 | F5 (GPIO20, GPIO21 debug pins on ILIM step nets; GPIO1, GPIO4 unconnected) |
| RQ-01 one width per run | FAIL | 13 | F6 |
| RQ-02 segments on the 45 degree grid | FAIL | 64 | F6 |
| RQ-03 no hairpin corner (at least 90 degrees) | FAIL | 38 | F6 |
| RQ-04 a straight run is one segment | FAIL | 15 | F6 |
| RQ-05 detour ratio of a two-pad signal net | FAIL | 1 | F6 (GPIO20 net 37.0 mm for 24.2 mm, ratio 1.53) |
| RQ-06 differential pair matched | FAIL | 3 | F6 (USB pair, whole path of both legs: skew 4.71 mm, vias 3 against 5, layers) |
| RQ-07 ESD or TVS part close to its connector pad | PASS | 0 | none |
| DQ-01 every DRC and ERC severity is `error` | FAIL | 33 | overarching |
| DQ-02 project design-rule minima not below the floors | FAIL | 6 | overarching |
| DQ-03 board rule file at least as strict as the floors | FAIL | 3 | overarching |
| DQ-05 waiver ceiling not above the observed count | FAIL | 3 | overarching |
| DQ-06 layer count and stored two-layer trial of the same profile | FAIL | 1 | F9 (no stored two-layer trial) |

DQ-04 (strict DRC with the strict rule file) is run by `drc_strict.py`, not by the gate: not run (section 5). Per-rule examples are in the gate output. The JSON report is not stored (build output); regenerate it with the command in `scripts/ci_hw.sh`.

## 2. Inputs (sha256, first 12 characters)
Schematic `72500cd41ff3`, board `4049502070de`, project `d7f87fb89069`, rule file `b8043f20ce26`, netlist `7bf766c78063` (test data `full-r58.net`, not a live export), policy `105ff317c9b8` (full sha256 in the gate output and JSON), thresholds file `scripts/hwq/thresholds.py` `d885fe979993`, strict rule file `scripts/hwq/rules/strict.kicad_dru` `fbf06645fd58`, deviation register `838a6c8456e8`, `known-open-violations.json` `7c86ff0a291e`, `drc_pass3.json` `410c4d3a0d53`.

## 3. Verification of the checker itself
- 239 tests in `scripts/tests/test_hwq_*.py` pass (2026-12-02) and 10 in `test_ci_hw_script.py` (6 of them new); each rule has a passing and a failing input. A mutation run on the first version of the modules was reported in the session of 2026-11-30; no record of it is stored, so it is not evidence here.
- Net model against KiCad: 78 of 78 node sets equal the stored netlist (SQ-00 passes). The board model finds 0 dangling track ends on the stored board (a validation of the pad and track model, not a rule).
- The checks do not import the generators (`test_hwq_independence.py`; an AST scan, a floor and not a proof). The loaders refuse unknown file versions, net-joining elements outside their lists, mirrored and rotated symbols and arc tracks (NOT RUN, never a pass). The policy has no waiver and the policy file has not been approved by the owner.

## 4. What follows from this
1. `scripts/ci_hw.sh` runs the gate and the strict DRC for `board-p1` as **report-only**: the exit codes are printed and kept, the job stays green. `HWQ_BLOCKING=1` makes the job fail after every step ran. Owner question 1 of plan 12: blocking now, report-only until plan 11 step S6 stores the revised board, or a ratchet on per-rule counts?
2. Plan 11 adds R28 as a second pull-up in parallel with R1 (not on the stored board). SQ-07 would fail it. It needs an Approved DEV record that names SQ-07 and a waiver in the policy, or plan 11 drops R28. HW-010 (Approved) already states two such pairs (R2 with R18, R3 with R19), so SQ-07 conflicts with approved text as well. The policy holds no waiver.
3. The `Function` field is not populated on any part. It needs the owner's design intent per part; the assistant does not invent it.
4. The thresholds in `scripts/hwq/thresholds.py`, the policy `scripts/hwq/policy/busy-light-p1.json` (sha256 prefix `105ff317c9b8e2be`) and the strict rule file are project choices written by the assistant. They need the owner's approval with the standard; until then a pass of the gate is not independent evidence. Several floors equal the fab limit (0 % margin) and the hole clearance floor 0.25 mm is below the fab value 0.28 mm (standard section 3).
5. Five findings touch existing text and need an owner decision each (plan 12 question 2): F2 (ADR-0024 Accepted), F4 (HW-007 Draft, plan 09), F5 (HW-010 Approved, ADR-0018 Accepted), F8 (HW-010 Approved), F9 (ADR-0020 Proposed, owner choice recorded).

## 5. Not run
- KiCad ERC and DRC (no `kicad-cli` in the container); DQ-04, the strict DRC by `drc_strict.py` with `scripts/hwq/rules/strict.kicad_dru`: not proven to load in KiCad (plan 12 step S6 needs a KiCad canary), and a clean run of `drc_strict.py` exits 2 until then. Rules that DQ-04 would add on the stored board are predicted only from the files: ten visible F.SilkS designators at 0.8 mm text height and 0.12 mm thickness, the B.SilkS identification text at 0.8 mm height (thickness 0.15 mm meets the floor), and the J1 hole gap of 0.45 mm. Nothing here was run in KiCad.
- A live `kicad-cli sch export netlist` cross-check (the stored test data netlist was used).
- A visual read of the rendered schematic and layers (the gate checks proxies).
- JLCPCB DFM.
