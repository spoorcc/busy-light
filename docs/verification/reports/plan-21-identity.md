# Plan 21 board identity: step records

- **Plan:** `docs/plans/21-board-identity.md` (Approved 2026-12-08, owner decisions D32 to D39)
- **Requirement and decision:** HW-024 (Approved, D34), ADR-0034 (Accepted, D34)
- **Purpose:** evidence for each step of plan 21 (section 5.3). Golden records are build output in
  `build/golden-21-<step>` (not committed); the scope search and the test-id maps are committed in
  `docs/verification/reports/plan-21/`.

## S0 Documents and baseline (2026-12-08)

Tree: `502b1c0` plus the S0 documents (no code in `hw/` or `scripts/`).

Documents: HW-024 in `docs/requirements/hw.md` (plan section 4.6 text, Approved under D34); TC-220 and TC-221 in
`docs/verification/test-cases-hw-mech.md`; `docs/decisions/ADR-0034-board-revision-at-fab-time.md` (Accepted under
D34; records the reading of CLAUDE.md rule 12 for `.kicad_pro`); the plan 21 section and HW-024 row in
`docs/regulatory/compliance-matrix.md` (regulatory check: no applicability change, findings F31 to F33); the plan 18
header note (S5 identity items replaced).

### Scope search
The command of plan section 5.1, output in `plan-21/S0-scope.txt`: 88 hits in 22 files. Every file is a row of plan
table 5.1, a named out-of-scope item, or a frozen file; no unclassified hit, so S0 does not stop.

| File | Hits | Class |
|------|------|-------|
| `hw/kicad/board/busy_light.kicad_pcb`, `.kicad_sch`, `sym-lib-table` | 1, 16, 1 | row: changed by `hw_set_identity.py` (S2) |
| `hw/kicad/board/README.md`, `README.md` | 2, 2 | row: S4 (allow rows 25, 26) |
| `hw/kicad/gen/layout_full.py` | 2 | row: title block via `identity` (S2) |
| `hw/kicad/gen/layout_sch.py` | 2 | row: nickname only (`NS_LIB`, line 24); its own `spike, version 3b` title block is out of scope (plan section 1) |
| `hw/kicad/gen/lib_tables.py` | 1 | row (S2) |
| `hw/kicad/gen/pcb_finish.py` | 7 | row (S2) |
| `hw/kicad/gen/pcb_layout_check.py` | 4 | line 249: row (S2); lines 259, 276, 280 `board_identity`: out of scope (function name) |
| `hw/kicad/gen/run_finish.sh`, `store_board.sh`, `run_in_kicad.sh` | 4, 4, 1 | rows (S2, S3) |
| `hw/kicad/tests/data/board.net` | 18 | row: regenerated in S2 |
| `hw/kicad/tests/test_lib_tables.py`, `test_pcb_finish.py`, `test_stored_board.py` | 5, 3, 1 | rows (S2) |
| `hw/kicad/tests/test_pcb_full.py` | 1 | out of scope: docstring on the PCB generator's history |
| `hw/kicad/tests/test_pcb_layout_check.py` | 1 | out of scope: `board_identity` |
| `scripts/golden_hw.py` | 2 | frozen tool: line 387 `BOARD_ID="golden"` (ignored after S2), line 527 its own `identity.json` record |
| `scripts/tests/test_finish_scripts.py` | 4 | row (S2) |
| `scripts/version-names-allow.txt` | 6 | row: rows 9 to 12 in S2, 25 and 26 in S4 |

### Measurements (pcbnew 10.0.8 on the host, stored board)
- Identity text today: 1.0 mm high, 0.15 mm stroke, mirrored.
- Seven glyphs between `busy-light ` and `-dirty`: digits `0` to `9` 20.25 mm; `a`, `b`, `d` 19.92 mm; `c`, `e`
  19.58 mm; `f` 17.58 mm; height 1.6965 mm for all. Widest glyph: `0` (any digit). `RESERVE_TEXT` =
  `busy-light 0000000-dirty`, 20.25 mm.
- Widest allowed tag `busy-light hw-99.99.99`: 18.87 mm, inside the reserve. Others: `busy-light hw-0.0.0` 16.01 mm,
  `busy-light unreleased` 17.15 mm, `busy-light ${HW_REV}` (unresolved) 17.01 mm.

### Fabricator silkscreen minimum (A5)
JLCPCB capabilities page <https://jlcpcb.com/capabilities/Capabilities>, rigid PCB "Legend" table, read on
2026-12-08 (no date on the page): minimum line width "≥0.15mm", minimum text height "40 mil (1.0mm)", preferred
width-to-height ratio 1:6, pad to silkscreen 0.15 mm. A search-engine summary of an older text gave "6 mil (0.153 mm)";
the page itself says 0.15 mm. Result: 1.0 mm / 0.15 mm meets the published minimum; `TEXT_STROKE_MM` stays 0.15 and
the 56 bottom-map texts need no follow-up. The preferred 1:6 ratio (0.167 mm stroke at 1.0 mm) is not met by the
identity text and the bottom-map texts (1.0 mm / 0.15 mm, ratio 1:6.7); recorded as information, not changed by this
plan. Other silkscreen texts were not measured.

### Generator reproduction (plan R3)
`layout_full.py` (kiutils 1.4.8, `build/venv-golden`) into a scratch folder: `busy_light.kicad_sch` and
`busylight_gate.kicad_sym` byte-equal to the stored files (SHA-256 of the schematic `6e141758...` both); `fp-lib-table`
equal; `sym-lib-table` differs only by the stored, unused `Power_Protection` row. R3 does not occur; S2 uses the kiutils
edit with this generator run as the cross-check (plan 5.2).

### Technical file
The HW-024 evidence pointer goes to `docs/regulatory/technical-file/08-production-and-quality/board-traceability.md`
(INDEX row 08: production control, traceability); written in S4.

### Golden baseline
Record `build/golden-21-s0` (`build/venv-golden`: Python 3.14 with system pcbnew 10.0.8, KiKit 1.8.1, kiutils 1.4.8;
kicad-cli 10.0.8): 44 items, none NOT RUN, every `*.exit` item 0. `pytest.root` 918 passed, 1 warning, 10 subtests;
`pytest.hw` 724 passed, 1 skipped, 1 warning, 2 subtests. Compare with the last plan 20 record
(`build/golden-20-s3`): 44 of 44 EQUAL, so the S0 documents change no hardware output.

Rollback baseline: the S0 commit.

## S1 Identity rules, test first (2026-12-08)

Code: `scripts/hwq/rules_id.py` (ID-01, ID-02; `sexpr.parse` and JSON only, version check against the hwq tested
versions), `scripts/hwq/gate.py` (group `id`, `run_identity`, `KNOWN_RULES`), `scripts/tests/hwq_fixtures.py`
(`title_block`, `board_text`, `identity_project`), `scripts/tests/test_hwq_gate.py` (`GateCase` fixtures carry valid
identity content; pass count and rule count 25), `docs/standards/hw-quality-rules.md` section 3a.

Test first: `scripts/tests/test_hwq_rules_id.py` (27 tests) failed at collection (`cannot import name 'rules_id'`),
then passed. hwq suite 276 passed. ruff check and format clean; `mypy scripts` gives the same pcbnew and KiKit stub
errors as before the change (`panel_tabs.py`, `kelvin_coupon.py`, a host-venv effect; the new files add none);
`reuse lint` and `check_license_map.py` pass; `check_version_names.py` 0 findings (one test string is built from
parts, as the lint wants).

Red state on the stored files (`gate.py --only id`): ID-01 FAIL 10 (schematic title "busy-light full board (spike,
exploratory)", revision `spike`, date `2026-11-04`, the board has no title block, the project has no `HW_REV`, ...);
ID-02 FAIL 2 (no `busy-light ${HW_REV}` text; the old text names the product). S2 turns both green.

Golden `build/golden-21-s0` -> `build/golden-21-s1` with the id map `plan-21/S1-ids.tsv` (27 added ids, none
removed): changed items only `ci_hw.lines` (the `gate:` line, 19 -> 21 failing rules; the frozen tool keeps no ID
lines, plan 6.3) and `pytest.root` (918 -> 945 passed, 10 -> 13 subtests). Every other item EQUAL.

Not in S1 (moved to S2): the test that the constants of `rules_id.py` equal those of `hw/kicad/gen/identity.py` (AST);
`identity.py` is written in S2.
