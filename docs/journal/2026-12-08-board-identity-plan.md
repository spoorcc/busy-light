# 2026-12-08: board identity plan (follow-up of plan 20, D15 and D26)

Continues `2026-12-07-plan-20-names-one-board.md` (D25 to D27).

## Found while planning
- The board text `busy-light P1 f2abd32` is the commit of the tools that ran `pcb_finish.py`, not of the board files.
- A file cannot hold the commit or tag that contains it: a revision written into the stored board is a planned tag
  name or out of date.
- The stored board has no title block; the schematic title block says "spike, exploratory", revision "spike", and
  "ADR-0012 is Proposed" (ADR-0012 is Accepted).
- No git tags exist yet.
- `fab.sh` makes the Gerbers with `kikit fab jlcpcb` (pcbnew plotter), not with `kicad-cli`.
- Plan 18 S5 (not approved, to be planned again) holds an earlier identity design: `identity.json`, `identity.py`,
  `hw_set_identity.py`, hwq ID-01 and ID-02, HW-024, TC-220.

## Owner decisions in the identity plan interview
| # | Question | Answer |
|---|----------|--------|
| D28 | Where the revision is written | Fab-time stamp: the stored files carry a placeholder; `fab.sh` sets the value from `git describe` on its work copy only |
| D29 | Hardware release tag | `hw-<major>.<minor>.<patch>` (for example `hw-1.0.0`), apart from firmware tags |
| D30 | Untagged or dirty tree | The fab package carries the `git describe` text and is marked not for order; only a clean tagged build is orderable |
| D31 | Scope (multi-select) | HW-024 and TC-220 (Draft); title blocks of the schematic and the board; hwq ID-01 and ID-02 (report-only); the symbol library rename `busylight_gate` to `busy_light` |

## Spike (session scratchpad, not in the repository)
- KiCad 10.0.8: a board text `busy-light ${HW_REV}` shows `busy-light unreleased` with `"text_variables": {"HW_REV": "unreleased"}` in the project file; `kicad-cli pcb export gerbers -D HW_REV=<x>` gives different B.SilkS Gerbers for two values. `BOARD.SetProperties()` after loading did not change the shown text.
- Widths at 1.0 mm / 0.15 mm: today's text 17.87 mm; `busy-light hw-1.0.0` 16.01 mm; `busy-light 8bc0055-dirty` 20.11 mm; `busy-light hw-1.0.0-3-g8bc0055-dirty` 31.44 mm.

## Plan 21 Draft 1
- `docs/plans/21-board-identity.md` written; goldfish review RV-030 started (comprehension and two antagonistic lenses in parallel).
- RV-030 on Draft 1: comprehension understood (10 unclear points); antagonistic lens A (fab, release, git) 5 High, 9 Medium, 7 Low; lens B (tests, scope) 1 Critical, 7 High, 11 Medium, 8 Low. Main lessons: CI's untracked out dir would make every release "dirty"; `describe --exact-match` hides several tags; `orderable` must include the gates; the stamped folder needs the whole board folder; release integrity must follow s.9 (annotated tag, `main`, release record).
- Draft 2 resolves all findings (plan section 9; record `docs/reviews/RV-030-plan-21-goldfish.md`). Readiness review of Draft 2 started.
- Readiness on Draft 2: NO-GO, 5 blocking gaps (check-panel `${` rule vs the 132 footprint `${REFERENCE}` texts; the bare `spike` scope search; `actions/checkout` and lightweight release tags; package subfolder vs `gh release upload fab-package/*`; allow-list edits too late) and 13 non-blocking. All resolved in Draft 3. Readiness on Draft 3 started.
- Readiness on Draft 3: NO-GO, 3 blocking gaps (undefined `${HW_REV}` is an ERC/DRC error where the generated schematic's minimal project lacks it; unlisted scope hits; `bottom_obstacles` contract), 13 non-blocking. All resolved in Draft 4. Readiness on Draft 4 started.
- Readiness on Draft 4: NO-GO, 2 blocking gaps (generator run would overwrite the stored U9 library footprint; hw_set_identity test needs its own old-form input), 17 non-blocking. All resolved in Draft 5. Readiness on Draft 5 started.
- Readiness on Draft 5: NO-GO, 2 blocking gaps (the 20 x 20 mm `OnABoard` test fixture; the gpg-missing test), 16 non-blocking. The generator reproduces the stored schematic byte for byte (reviewer, kiutils 1.4.8). All resolved in Draft 6. Readiness on Draft 6 started.
- The readiness review of Draft 6 stopped on the API usage limit and was resumed after the reset: **GO**, no blocking gap, 14 non-blocking points, added in Draft 7.

## Hand-off (state at the stop)
- Not committed: `docs/process/README.md` (s.9 release record, D27), `docs/plans/20-version-free-names-one-board.md` (status Done, D25), `docs/journal/2026-12-07-plan-20-names-one-board.md` (D25 to D27, green CI), this journal, `docs/plans/21-board-identity.md` (Draft 7), `docs/reviews/RV-030-plan-21-goldfish.md`.
- Superseded by D32 to D39 below: plan 21 approved; next is S0.

## Owner decisions on plan 21 Draft 7 (2026-12-08)
| # | Question | Answer |
|---|----------|--------|
| D32 | Approve plan 21 Draft 7 | **Approved as written** |
| D33 | Q1, Q2, Q4, Q5, Q6 | All as recommended (short commit text; no status claim in the title block; `hw-`/`sw-` tag lines and release steps in s.9; library rename kept; signature recorded, enforced later) |
| D34 | Q3: the S0 owner gate | **Pre-approved**: HW-024 approved and ADR-0034 accepted as drafted from plan sections 4.6 and 3; the assistant continues into S1 to S4 |
| D35 | Commits and pushes | One commit per finished step on this branch, pushed, CI checked; the pending documents too |
| D36 | A surprise the plan does not cover | Stop that step, record it, continue with independent work; the owner decides later |
| D37 | A5: fabricator silkscreen minimum | Look it up on the web (no project data sent); record value and URL in the S0 report |
| D38 | KiCad container for S2/S3 runs | Allowed (`run_in_kicad.sh`, pinned image; pip packages into the scratchpad) |
| D39 | CI red after a push | Fix it test first, commit and push without asking; journal entry |

## Plan 21 S0 done (2026-12-08)
- HW-024 (Approved, D34), TC-220, TC-221, ADR-0034 (Accepted, D34), compliance-matrix section (F31 to F33), plan 18 note.
- Scope search: 88 hits in 22 files, all classified. Glyphs: digits widest (20.25 mm reserve). JLCPCB page: line width >= 0.15 mm, text height 1.0 mm, so `TEXT_STROKE_MM` stays 0.15. Generator reproduces the stored schematic byte for byte. Golden `build/golden-21-s0`: 44 items, 44 of 44 EQUAL to plan 20 S3. Report `docs/verification/reports/plan-21-identity.md`.
- Next: S1 (hwq ID-01, ID-02 rules, tests first).
- Plan 21 S1 done: ID-01 and ID-02 in hwq (27 tests, red on the stored files as planned); golden S0 -> S1 shows only the gate line and the new tests.

## Hand-off after S1 (2026-12-08)
- Pushed: 502b1c0 (plan 21 approved), 3ec2958 (S0), d3bbb1c (S1). PR #17 title and description updated (owner: keep them in sync after each push).
- Golden records: `build/golden-21-s0`, `build/golden-21-s1` (host, `build/venv-golden`).
- Next: S2 (plan section 5.3): `hw/kicad/gen/identity.py`, `pcb_finish.py` extraction, `pcb_full.write_project` and `lib_tables.write_minimal_project` call `apply_to_project`, `layout_full.py` title block, library rename, `scripts/hw_set_identity.py` with its old-form test, run on `hw/kicad/board/`, `board.net`, strict ERC/DRC and `drc_stored.json`, allow rows 9 to 12 out and two in, AST constant test, golden S1 -> S2 with id map.
- Owner note (not part of plan 21): consider ragjarik/envy-ast for MISRA checks. Assessment given in the session (Windows x64 only, created 2026-11-29, one maintainer, not qualified; fits the open MISRA-tool question of ADR-0001). Offered: an evaluation plan 22 after plan 21; no owner answer yet.

## Plan 21 S2 (2026-12-08)
| # | Question | Answer |
|---|----------|--------|
| D40 | The kiutils edit of the stored schematic re-formats about 60 numbers (`127.0` -> `127`), so the S2 cross-check against the generator fails. How does `hw_set_identity.py` write the schematic? | **Use the generator**: `layout_full.write` into a temporary folder, copy only the schematic (S0 proved byte-for-byte reproduction). Plan 21 amended (5.2). |

Found in S2:
- pcbnew writes the project variable into the board file as `(property "HW_REV" "unreleased")`, but only when the project defined it at the first load of that board in the process. `hw_set_identity.py` therefore checks the board state as text (hwq.sexpr) and loads it with pcbnew only after the project edit, so the stored board carries the property every time. When the property and the project disagree, the project wins (pcbnew 10.0.8, scratchpad test). For S3: the stamp's compare must allow this property line (it becomes the stamped value).
- `hw_set_identity.py` checks the board state and the library files before it changes any file, so exit 2 leaves the folder unchanged (tested).
- Plan 21 S2 done: stored files converted (ID-01, ID-02 pass; strict DRC and ERC tallies equal; golden S1 -> S2 as planned). Owner D40 (generator for the schematic). Found: pcbnew writes HW_REV as a board property; a test leaked the pcb_finish measure global (fixed).
- CI maintenance (owner report of deprecation warnings): actions bumped to Node 24 versions (checkout v7.0.1, setup-python v7.1.0, upload-artifact v7.0.2), step renamed; test_workflow_actions.py. Effect on plan 21 S3: checkout >= v6.0.2 keeps annotated release tags (RV-030 readiness B3); the planned tag re-fetch step becomes a second safeguard. Not changed: KiCad's SWIG deprecation warning in pytest output (pcbnew itself; moving to the IPC API is a separate decision).

## Hand-off after S2 (2026-12-08)
- Pushed: 92090de (S2), 2ecd682 (CI actions on Node 24, step renamed), e9adf28 (lint fix of 2ecd682: the command chain committed although ruff failed; lesson: stop on the first failing check before `git commit`). PR #17 description updated.
- Golden records: `build/golden-21-s0`, `-s1`, `-s2` (host, `build/venv-golden`).
- Next: S3 (plan sections 4.2 and 5.2): `scripts/fab_identity.py` (revision, stamp, check-panel, drc-parity) with `test_fab_identity.py` in a synthetic repository; `fab.sh` (usage with `--release-tag`, tool check and `mktemp` before `mkdir`, revision and stamp before `mkdir`, stored-board gates, stamped DRC and parity, panel from the stamped copy, check-panel, orderable, `not-for-order`, manifest); `fab_package.py` (`manifest` signature, `not-for-order`); `fab_release_notes.sh` (Board identity section); `fab-release.yml` (`safe.directory` and tag re-fetch on release, `FAB_RELEASE_TAG`, skip non-`hw-` releases, outputs `orderable`/`hw_revision`, fail step, `fab-latest` asset clean-up); `run_in_kicad.sh` (`KC_ROOT`, `safe.directory`); readme-refresh docker line. The stamp compare must allow the `(property "HW_REV" ...)` line. Then the 6.2 runs (a) to (c) in a throwaway clone.
- Plan 21 S3 done: code 5f1f76d; release rehearsal (a) orderable, (b) dirty and (c) no release tag not for order; B.SilkS Gerbers of two stamps differ (A3 holds for KiKit 1.8.1). A first rehearsal set had origin/main missing (my setup error), recorded in the report.
- Plan 21 S4 done: README images and text, last allow rows removed, s.9 release steps, technical-file pointer. Plan 21 implemented (S0 to S4); open for the owner: set plan 21 to Done after reading the report; Q6 signing key and tag protection; TC-220 after the first order.
- CI: fab-release run 48050133013 (61383ad) passed with the S3 flow in the container: stamped 'busy-light 52b520d' (merge commit), NOT FOR ORDER (no release tag), tree clean.
- CI green on 966fc64 (head after plan 21 S4, the README refresh and the S3 CI note): ci run 48051853771 and fab-release run 48051853755 both success. This is the first completed ci run since d3bbb1c (later runs were cancelled by newer pushes).

## Hand-off (end of session, 2026-12-08)
- Plan 21 implemented S0 to S4; head pushed; CI green on 966fc64. PR #17 title and description current.
- Open for the owner: set plan 21 to Done (report `docs/verification/reports/plan-21-identity.md`); Q6 signing key and `hw-*` tag protection; TC-220 after the first order; plan 22 (ragjarik/envy-ast MISRA evaluation) yes or no; the gate plans of plan 18 part 2 (EGM interview).

## Owner decisions after the hand-off (2026-12-08)
| # | Question | Answer |
|---|----------|--------|
| D41 | Set plan 21 to Done | **Yes** (plan status changed by the assistant) |
| D42 | PR #17 draft state | **Mark ready for review**; the owner merges |
| D43 | Next work | **Plan 18 part 2 gates**, starting with the EGM interview (small separate plans, D10) |
