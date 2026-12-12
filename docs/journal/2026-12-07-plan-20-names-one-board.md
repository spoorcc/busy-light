# 2026-12-07: plan 20, one board and version-free names (plan 18 part 2, first plan)

Continues `2026-12-07-handoff-plan-18-s0-s2.md`.

## Owner decisions on the open hand-off items
| # | Question | Answer |
|---|----------|--------|
| - | Push the plan 18 commits (46b16a2 to a22c518) | Yes. Pushed to `origin/ccr-fff92b31-b7kqlu`. |
| D17 | `button_zone.py`, its test and `tests/data/board-p1-r46.kicad_pcb` | Keep as the evidence of ADR-0026; rename the fixture only |
| - | Next work | Plan 18 part 2, starting with the EGM interview |

## Owner decisions in the plan 20 interview
| # | Question | Answer |
|---|----------|--------|
| D10 | Structure of plan 18 part 2 | Small separate plans, each with its own goldfish review |
| D11 | Which first | Renames and the profile removal |
| D12 | What replaces the profile key `r58r8` | No profile at all: the key, the `P1_PROFILE` switch and the guard go |
| D13 | Historical records with version names | Keep their names |
| D14 | Reach of the rule inside live files | File names, identifiers, string literals, CI artefact names, live-document wording; comments cite the plan or ADR |
| D15 | Board text (`busy-light P1 <commit>`, title block) | Later identity plan; plan 20 leaves the board files byte-identical |
| D16 | Approved HW amendments that say "under profile `r58r8`" | Text not changed; the plan records that it now means the board |

## Found while planning
- A third version-named switch: `P1=1` (one-sided placement). `pcb_full.build` raises without it, so it is always on. Plan 20 S2 removes it.
- "Profile" also names the strict-DRC allowance profiles (`stitched-4l`); plan 20 keeps them.
- `test_pcb_full_r58.py` (28 tests) checks much of the board geometry under the old profile only. Plan 20 S1 ports the generic tests instead of deleting them.

## Not done
- No implementation: plan 20 waits for the goldfish review (RV-029) and the owner's approval.

## Goldfish review RV-029 (2026-12-07)
- Comprehension on Draft 1: understood; 12 unclear points, resolved in Draft 2.
- Antagonistic on Draft 1 (two lenses; both interrupted once by the API usage limit and resumed): 6 Critical, 18 High in total. Main lesson, as in plan 18: hand-written scopes miss files. Draft 2 makes the scopes complete by construction: a frozen golden tool with text items and more coverage, `profile_scope.py` (AST), ports before deletion, a test-id diff per step, and a narrower lint.
- Readiness on Draft 2: NO-GO (7 blocking gaps, resolved in Draft 3).
- Readiness on Draft 3: NO-GO on 1 gap (test-id map without an item column); the reviewer: GO once fixed. Fixed in Draft 4 with the 14 non-blocking gaps. Found: `panel_tabs.py` already refuses another board radius, so Q3 needs no new `fab_check` check. Readiness on Draft 4 (run at an autonomous check-in): **GO**, no blocking gap; 10 non-blocking points added in Draft 5.
- Regulatory check of plan 20: no applicability change; compliance matrix F28 to F30.

## CI regression found and fixed (not committed)
- fab-release run 47822689328 (the push of a22c518) failed: the `test` job runs as root in the KiCad container without `safe.directory`, so `scripts/tests/test_s2_leftovers.py` failed on `git ls-files` (exit 128). Plan 18 S2 regression.
- Test first: `test_fab_release_workflow.py::test_container_jobs_mark_the_checkout_safe_before_git_or_tests` failed, then passed after the `git config --global --add safe.directory` line in the `test` job. 31 workflow tests pass; ruff clean. Not run: actionlint (not installed). CHANGELOG `### Fixed` bullet.
- Not committed: the autonomous check-ins say "do not commit unless the user asked". The fix needs the owner's word to commit and push.

## Open for the owner (recommendation first)
- Commit and push the fab-release fix (recommended: CI is red on the branch until it lands).
- Plan 20 Draft 5 (readiness GO): approve with Q1 to Q6 (plan section 7; recommendations: Q2 refuse `P1_PROFILE`, Q3 rely on the `panel_tabs.py` radius check, Q4 path + SHA-256 + `git describe` meet HW-009 (4), Q5 owner edits the policy or authorises it, Q6 keep the bring-up procedure name).
- Commit the plan 20 documents (with S0, or now as a docs commit).

## Owner decisions on plan 20 Draft 5 and the CI fix (2026-12-07)
| # | Question | Answer |
|---|----------|--------|
| D18 | Commit and push the fab-release `safe.directory` fix | Yes: commit and push |
| D19 | Approve plan 20 Draft 5, the rename map (Q1) and the process s.9 naming rule | **Approved as written** |
| D20 | Q2: a set `P1_PROFILE` after the profile is gone | Exit 2 with a message |
| D21 | Q3: wrong-board protection in the fab flow | The existing `panel_tabs.py` radius check, tied to `mech_outline.R_PCB` by a test |
| D22 | Q4: HW-009 (4) without a profile | Met by the board path, SHA-256 and `git describe` in the report; text unchanged |
| D23 | Q5: the hwq policy file (owner-only) | The assistant is authorised to make the edit as drafted (rename, `board_file`, description); old and new policy sha recorded |
| D24 | Q6: `p1-bring-up-procedure.md` | Keep the name; mark it as a historical draft |

Next: plan 20 S0 (golden tool, `profile_scope.py`, s.9 text, plan 18 note, baseline record; the plan 20 documents go into the S0 commit).

## Plan 20 S0 done (2026-12-07, commit 270d641, not pushed)
- CI on 17b4da9 (the safe.directory fix): `ci` and `fab-release` both green.
- S0: frozen golden tool, `profile_scope.py`, s.9 naming rule, plan 18 note. Baseline record `build/golden-20-s0` (47 items, none NOT RUN); a second record compares 47 of 47 EQUAL. Details in `docs/verification/reports/plan-20-refactor.md`.
- Observation for the owner (no action taken): s.9 also names `docs/verification/releases/<version>.md`; by the same reasoning as the release folders it takes the tag as its name. The approved s.9 text names only the two folders.
- Next: S1a (port the generic r58 tests to the board before any deletion).

## Plan 20 S1a done (commit 93f62cb), S1b in progress (2026-12-07, not committed)
- S1a: ports landed and verified (golden S0 -> S1a, id map `docs/verification/reports/plan-20/S1a-ids.tsv`).
- S1b working tree: `pcb_rules.py`, `pcb_full.py`, `layout_full.py`, `mech_outline.py`, `pcb_power_check.py`, `fab_check.py`, `dc_bias_caps.py` hold the board only (tables written as literals in the placer's input order; `layout_full.py` regenerates the HEAD schematic and intent byte for byte); `test_pcb_full_r58.py`, `test_layout_full_r58.py`, `test_profile_rules.py`, `test_rev8_profile.py`, `tests/data/full-r58.net` deleted; the 19 `r58`-marked tests deleted; `r58` marker and the second CI hardware step removed (ci.yml, fab-release.yml, workflow tests). `SW1_COURT_MM` (TL3342) deleted with `_R58` here, not in S2 (the record that used it is gone).
- Next: full suites, golden S1a -> S1b with the S1b id map, report section, commit.

## Plan 20 S1b done (commit b08ddad), S2 in progress (2026-12-07, not committed)
- S2 working tree: the profile parameter is gone from 89 functions and their callers (scripted AST rewrite in the session scratchpad: definitions lose the parameter, calls lose a `profile=` keyword or a positional profile expression; 428 edits; then the `prof()` record reads became module constants); `mech_outline` has module constants and `_refuse_p1_profile` (exit 2 on a set P1_PROFILE, D20); the guard (`require_profile`, `placement_profile`), the `P1` switch, `fab_check --profile`, the `fab_p1.sh` profile check, `PROFILE_R58`, the `r58r8` marker and the mechanism tests are gone; the layout check names the board (path, SHA-256, `git describe`) and always runs the copper checks (D22); hwq `board_profile` is `board_file` (policy edited under D23; sha dcc50bd9... -> 7c1d0517...); `test_panel_tabs.py` ties the panel radius to `mech_outline.R_PCB` (D21).
- Found and fixed: calls that passed `None` as the profile positionally were not rewritten (the build failed in `cap_centre_mm`); an AST arity check found them and four unknown-profile tests.
- Next: golden S1b -> S2 with the S2 id map, report section, commit.

## Plan 20 S2 done (commit bc2f1aa) and S3 done (2026-12-07)
- S3: lint first (680 findings on the S2 tree), 26 files renamed with path-map rows, 40 consumer files updated through `ref_closure.py`, identifiers and 37 test names renamed, prose edited; lint 0 findings with 24 allow entries, each with a reason. Golden S2 -> S3 EQUAL except the root count (+46 new tests, -2 leftover tests); id map `docs/verification/reports/plan-20/S3-ids.tsv`.
- Found: the golden tool drops parametrized test ids that contain a space (22 lint test ids); counts still cover them; recorded in the report.
- Plan 20 is implemented (S0 to S3). Not pushed. Open for the owner: push the plan 20 commits (CI has not seen them); set plan 20 to Done after reading the report; the follow-ups named in the plan (identity plan for the board text `busy-light P1`, `sw/` comments, the gate plans of plan 18 part 2).

## 2026-12-08: CI red on 376d1c5, fix in the working tree (not committed)
- Owner asked "Commit and push these changes": 270d641..376d1c5 pushed to `ccr-fff92b31-b7kqlu`.
- CI runs 47954244210 (ci, job python-tools) and 47954244312 (fab-release, job test) failed. Two causes, both mine:
  1. `test_version_names_repo.py`: 9 findings in `scripts/check_version_names.py` and its test. The lint scans `git ls-files`; when I ran it before the commit these two new files were not staged, so the local run said 0. Fix: two allow entries (the lint and its tests name the labels on purpose, as the golden tool does).
  2. `ruff format --check hw/kicad/gen/led_cells.py` (CI names this file because `hw/kicad/` is in the ruff exclude; my local `ruff format --check .` skipped it). S2 shortened lines; ruff joins them. Fix: `ruff format`; AST equal to HEAD (checked).
- Local, on the fixed tree, the python-tools job's commands: ruff check and format (repo and led_cells.py) clean, strict mypy clean, `pytest` 918 passed, lint 0 findings; the fab-release `hw/sim/scripts scripts/tests` run 713 passed. CI not re-run (not committed).
- Lesson: run the version-name lint after `git add`, and run the CI step list, not only my own commands, before a push.
- Waiting for the owner: commit and push the fix (suggested message: `fix: lint allow entries for its own files; format led_cells.py (plan 20 S3)`).

## 2026-12-08: CI green on the branch
- The fix was committed as 604168d and pushed with 8bc0055 (CHANGELOG restructure).
- On 604168d: fab-release passed; `ci` was cancelled when the 8bc0055 push replaced it.
- On 8bc0055: `ci` run 47999418974 and `fab-release` run 47999418918 both passed.
- Open for the owner: set plan 20 to Done after reading `docs/verification/reports/plan-20-refactor.md`; the s.9 point on `docs/verification/releases/<version>.md`; choose the next plan (recommended: the board identity plan).

## Owner decisions after green CI (2026-12-08)
| # | Question | Answer |
|---|----------|--------|
| D25 | Plan 20 status | **Done** (recorded in the plan header) |
| D26 | Next plan | The board identity plan (board text and title block `busy-light P1 <commit>`) |
| D27 | s.9: the release record `docs/verification/releases/<version>.md` | Add it: it takes the git tag as its name, as the release folders do (edited in process s.9) |
