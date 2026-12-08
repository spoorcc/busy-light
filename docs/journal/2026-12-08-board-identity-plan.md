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
