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

## S2 Stored files (2026-12-08)

Code: `hw/kicad/gen/identity.py` (new: constants, `apply_to_schematic`, `apply_to_project`, `set_title_block`,
`bottom_obstacles`, `place_board_text`); `pcb_finish.py` (`board_id()` and its fallbacks removed; `part_box`,
`obstacle_boxes`, `in_board_test`, `board_geometry` at module level; title block and text through `identity`; exit 1 when
no place is free); `pcb_full.write_project` and `lib_tables.write_minimal_project` define `HW_REV`; `layout_full.py`
title block through `identity`; library nickname and file `busy_light` (`layout_sch.NS_LIB`, `lib_tables.CUSTOM_SYM`,
`run_finish.sh`, `store_board.sh`); `store_board.sh` drops `identity.json` from the keep list and writes
`drc_stored.json`; `ci_hw.sh` falls back to `drc_stored.json` first; `run_in_kicad.sh` passes no `BOARD_ID`;
`pcb_layout_check.py:249` docstring; `scripts/hw_set_identity.py` (new); allow rows 9 to 12 out, two rows in.

Amendment D40 (owner): `hw_set_identity.py` writes the schematic with the generator. The planned kiutils edit
re-formatted about 60 numbers (`127.0` -> `127`) and failed the byte-for-byte cross-check; the generator output equals
the stored schematic before the change (S0) and after it (S2).

Run of `scripts/hw_set_identity.py hw/kicad/board` (host, `build/venv-golden`):

| File | SHA-256 before | after |
|------|----------------|-------|
| `busy_light.kicad_sch` | `6e141758d0c61037` | `65de96a483d4fa34` |
| `busy_light.kicad_pcb` | `ef0739f4a7f9edeb` | `21a0dfa90479f63a` |
| `busy_light.kicad_pro` | `ed93cacdb8abc73d` | `be0d7989b5b7e3d3` |
| `sym-lib-table` | `104cfe03f4850a3b` | `f174eef9a7c2bbf8` |
| `busylight_gate.kicad_sym` -> `busy_light.kicad_sym` | `d7f08742af8f2de7` | `d7f08742af8f2de7` (renamed, content equal) |

Diffs against HEAD:
- Schematic: the title block (title `busy-light`, revision `${HW_REV}`, no date, company, comment 1) and the library
  nickname in 7 `lib_id`s and 7 `lib_symbols` names; byte-equal to the generator output.
- Board: the new title block; the old text `busy-light P1 f2abd32` at (40.7, 24.24) out; `busy-light ${HW_REV}` in at
  (42.2, 24.24), mirrored, 1.0 mm / 0.15 mm (the place the RV-030 reviewer predicted); and
  `(property "HW_REV" "unreleased")`. The property is pcbnew's copy of the project variable, written when the project
  defines it at the first load; when the two disagree the project wins (pcbnew 10.0.8, scratchpad test). Not planned;
  recorded in the plan amendment; the S3 stamp compare allows it.
- Project: `"text_variables": {"HW_REV": "unreleased"}`; the rest byte-equal.
- `sym-lib-table`: the nickname and file; the unused `Power_Protection` row dropped (as planned).
- `hw/kicad/tests/data/board.net`: regenerated with `kicad-cli sch export netlist` from the generator output in the
  session scratchpad; diff: library nickname, URI and `logical` name, title block (`rev` reads `unreleased`, the
  variable resolved), source path, date, and a new `textvar` `HW_REV`.

Checks on the changed board: hwq `--only id` ID-01 PASS, ID-02 PASS. Strict DRC (`kicad_strict.py drc ... stitched-4l`)
of the HEAD board and of the changed board: equal text output and equal tallies (5 tolerated findings:
courtyards_overlap 4, items_not_allowed 1; parity section present with 0 items; 0 unconnected). Strict ERC: 0 findings
on both. The DRC report of the changed board is `docs/verification/reports/hw-drc/drc_stored.json`.

Tests (test first where the behaviour is new): `hw/kicad/tests/test_identity.py` (new, 6); `test_pcb_finish.py`
(fixture board 40 x 20 mm, identity text and title block, `BOARD_ID` ignored, no room -> exit 1 on the 20 x 20 mm
board, measured row `busy-light 0000000-dirty` 1.0 mm 20.25 x 1.70); `test_pcb_rules.py` (`HW_REV` in `write_project`);
`test_lib_tables.py` (library name, `HW_REV` in the generated project, no `unresolved_variable` in ERC);
`test_stored_board.py` (identity text, title blocks, project variable, every `${KIPRJMOD}` library exists);
`scripts/tests/test_hw_set_identity.py` (new, 8: old form built by the test; schematic, project, tables and library equal
to the stored files; `CUSTOM.pretty` and `fp-lib-table` untouched; only identity nodes change on the board; second run
changes nothing; two exit-2 cases leave the folder unchanged); `test_hwq_rules_id.py` (AST constant test, 13 subtests);
`test_finish_scripts.py` (`identity.json` not kept, `drc_stored.json` written, no `BOARD_ID`); `test_ci_hw_script.py`
(fallback order).

Found and fixed while testing: `place_board_text` set the module global `pcb_finish._measure` and did not restore it,
so a later test of the pure box estimate got KiCad's measure (1.6965 against the 1.70 it checks). It now restores the
value; the test that sets it adds a cleanup.

Static checks: ruff check and format clean; `mypy scripts` shows only the 5 errors that exist without this change
(pcbnew and KiKit stubs in the host venv); `check_version_names.py` 0 findings.

Golden `build/golden-21-s1` -> `build/golden-21-s2` (recorded again after the `_measure` fix) with the id map
`plan-21/S2-ids.tsv` (root: 13 ids added, 1 renamed away, `test_store_keeps_the_identity_and_the_waiver_list`; hw: 12
added): 33 items EQUAL. Changed, as plan 6.3 expects: `stored.kicad_sch`, `stored.kicad_pcb`, `stored.kicad_pro`,
`layout_full.full.kicad_sch` (equal to the stored schematic, `65de96a4...`), `pcb_full.busy_light.kicad_pro` (`HW_REV`),
`pcb_finish.kicad_pcb.unordered` (only the identity: the golden tool's `BOARD_ID="golden"` text at (38.2, 19.24) is
replaced by `busy-light ${HW_REV}` at (42.2, 24.24), the title block and the `HW_REV` property; the bottom map is
unchanged), `ci_hw.lines` (the `gate:` line, 21 -> 19 failing rules, 4 -> 6 passing: ID-01 and ID-02 pass),
`pytest.root` 945 -> 957 passed (13 -> 23 subtests), `pytest.hw` 724 -> 736 passed. Every `*.exit` item 0.

## S3 Fab flow (2026-12-08)

Code (commit 5f1f76d): `scripts/fab_identity.py` (revision, stamp, check-panel, drc-parity); `fab.sh` (usage with
`--release-tag` or `FAB_RELEASE_TAG`; tool check, `mktemp`, revision and stamp before the out dir; gates on the stored
board; stamped strict DRC and `drc-parity`; panel tabs and KiKit on the stamped copy; `check-panel`; orderable;
`fab_package.py not-for-order`; manifest with `hw_revision`, `commit`, `orderable`, `not_orderable_reasons`,
`tag_signature`; `stamped_busy_light.kicad_pcb` at the package root); `fab_release_notes.sh` (Board identity
section); `fab-release.yml` (only `hw-` release tags run; tag re-fetch; outputs `orderable`, `hw_revision`; "Fail when a
release is not orderable"; publish needs `orderable` on a release; `fab-latest` drops old assets);
`run_in_kicad.sh` and the readme-refresh docker line set `safe.directory`.

Tests: `test_fab_identity.py` 28 (synthetic repositories with their own git config: release ok; no, wrong, lightweight,
off-main and unrecorded tags; rc tag beside a valid tag; two valid tags exit 2; long tag fields ignored; untracked files
outside the board folder clean, inside dirty, `.kicad_prl` ignored; 7-character commit; another board path; not a
repository; a signed tag without gpg `not checked`; panel and parity pass and fail cases; stamp writes text, title block,
variable, copies the folder without the source `.kicad_prl`; the widest commit stamp fits, a 10-character one does not;
no identity text and an untracked folder exit 2); `test_fab_package.py` 5; `test_fab_release_notes.py` 3;
`test_fab_release_workflow.py` (+5: hw- releases only, the release tag only through the environment and no expression in
a script, history and tag re-fetch, the release gate after the uploads, the draft's asset clean-up);
`test_fab_script.py` (+6 identity cases); `test_finish_scripts.py` (`safe.directory` after `mkdir -p "$HOME"`).
Root `pytest` 1007 passed. ruff, format, `mypy scripts` (only the 5 earlier stub errors), version-name lint, REUSE,
license map, traceability and docs style pass.

Release rehearsal (plan 6.2), in a throwaway clone in the session scratchpad: a commit with the release record
`docs/verification/releases/hw-0.0.0.md`, an annotated tag `hw-0.0.0` (never pushed), `origin/main` set to that commit,
the package written inside the clone (`fab-package-<run>`, untracked). Host tools, not the container: KiCad 10.0.8
(the container's version), KiKit 1.8.1, `build/venv-golden`.

| Run | Command | Board text | Orderable | Reasons | Exit |
|-----|---------|------------|-----------|---------|------|
| (a) | `fab.sh --release-tag hw-0.0.0` | `busy-light hw-0.0.0` | yes | none | 0, all gates passed |
| (b) | (a) with a tracked change (`README.md`) | `busy-light ecbb033-dirty` | no | dirty tree | 0, all gates passed |
| (c) | no release tag | `busy-light hw-0.0.0` | no | not a release build | 0, all gates passed |

In each run the stamped strict DRC equalled the stored board's (`drc-parity`), and `check-panel` found the literal
text once on B.SilkS of the 1 x 1 panel. (b) and (c) carry `NOT-FOR-ORDER.txt` and `gerbers-NOT-FOR-ORDER.zip`; (a)
carries `gerbers.zip` and no marker. Tag signature `unsigned` (an annotated tag without a signature). The untracked
package folders in the clone did not make the tree dirty (RV-030 F1).

A first set of runs had `origin/main` missing (removing the clone's remote also removed the ref set before it); every
run then added the reason "origin/main is not available" and none was orderable. The runs above were made after
setting the ref again.

Assumption A3 (KiKit keeps board texts): the panel file of each run holds the stamped text; the B.SilkS Gerber
(`gerber/panel-SilkBottom.gbo`) of run (a) (`hw-0.0.0`) differs from run (b) (`ecbb033-dirty`). So the stamp reaches the
fabricator's files with KiKit 1.8.1. Not covered: a run in the KiCad container and a run on GitHub (the first CI run of
the release path is the first real `hw-` release, plan risk R6).

## S4 Records (2026-12-08)

- README images re-rendered with `hw/kicad/gen/render_board_readme_images.sh` from the stored board and the panel of a
  package of commit `61383ad` (host tools; `fab.sh` exit 0, all gates passed, NOT FOR ORDER: no release tag). Changed
  files: `board-pcb-bottom3d.png` (the bottom text reads `busy-light unreleased`), `board-pcb-top3d.png`,
  `board-panel-top3d.png`; the schematic crops and the copper-layer image are byte-equal to the previous ones.
- `README.md` and `hw/kicad/board/README.md`: the identity sentences; the last two version-name allow rows (25, 26) are
  removed; `check_version_names.py` 0 findings with no allow row for the board text.
- Process s.9: tag lines `hw-` and `sw-`, the hardware release steps (annotated tag before the GitHub release), release
  Gerbers as release assets with their hashes in the manifest (Q4, owner decision D33).
- Technical file: `08-production-and-quality/board-traceability.md` (evidence pointer); INDEX row 08 and the HW-024 row
  of the compliance matrix point to it.
- Not done: TC-220 (no board); a run of the release path on GitHub (risk R6); signed tags (Q6, owner action).

### S3 on GitHub (2026-12-08)
`fab-release` run 48050133013 (pull request, head 61383ad, KiCad container by digest) passed: `fab.sh` stamped
`busy-light 52b520d` (GitHub's merge commit of the pull request), the strict DRC of the stamped board and the panel
identity check passed, all gates passed, and the package was marked NOT FOR ORDER with the one reason "not a release
build". The `fab-package/` folder inside the checkout did not make the tree dirty (RV-030 F1, now seen on CI). The
release path itself (a published `hw-` release) has still not run (risk R6).
