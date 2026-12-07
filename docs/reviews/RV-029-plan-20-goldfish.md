# Review Record RV-029

- **Subject:** `docs/plans/20-version-free-names-one-board.md`, Draft 1 (resolutions in Draft 2)
- **Type:** Design (plan; EGM goldfish protocol)
- **Date:** 2026-12-07  **Reviewer(s):** stateless AI reviewers (comprehension, two antagonistic lenses, implementation readiness), each given only the plan path and the repository  **Independent?** no: AI reviewers of an AI-written plan; the owner has not reviewed it

## Passes

| Pass | On | Result |
|------|----|--------|
| Comprehension | Draft 1 | Architecture, intent and scope explained back correctly. 12 unclear points (decision journal missing, plan 19, plan 18 S8 overturn, `ilim_steps` `r58`, two names, golden normalisation, path-map scope, lint false positives, counts, RV-027 B1, s.9 release folders, `P1_DIAM`). |
| Antagonistic, lens A (hidden dependencies, integration) | Draft 1 | 2 Critical, 8 High, 10 Medium, 3 Low. The proposed lint patterns, run over the proposed scope, gave 1447 lines and 29 paths. |
| Antagonistic, lens B (testability, auditability, verification) | Draft 1 | 4 Critical, 9 High, 12 Medium, 3 Low. |
| Implementation readiness | Draft 2 | **NO-GO**: 7 blocking gaps (not approved; Q5 also blocks S3; VN-03 regex; geometry check at the notch; golden criteria: manifest, renames unknown at S0, r58 ids not recorded; S2 refusal versus grep; `ref_closure` classes), 14 non-blocking. Resolved in Draft 3 (plan section 9). |
| Implementation readiness (repeat) | Draft 3 | **NO-GO** on 1 blocking gap (the test-id map had no item column), which the reviewer judged a small fix after which the plan is GO; 14 non-blocking gaps. All resolved in Draft 4 (plan section 9). The reviewer also found that `panel_tabs.py` already refuses another board radius, so Q3 needs no new check. |
| Implementation readiness (third) | Draft 4 | **GO**: no blocking gap; 10 non-blocking points, added in Draft 5 (plan section 9). Counts re-verified (94/89 functions, 778/19/50 tests, about 1300 lint findings, root pytest 862 passed on the working tree). |

Both antagonistic passes were interrupted once by an API usage limit and resumed from their saved state.

## Findings

Merged where the two lenses found the same defect. Severity is the higher of the two.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Critical | The golden compare cannot work across steps: it stores hashes only, the tool changed in each step, the S1 tree needs `P1=1`, and the `write_dru` parameter changes | S0 makes `golden_hw.py` forward-compatible and freezes it. It stores text items, finds the netlist under either name and detects the parameter. | Resolved in Draft 2 |
| 2 | Critical | S1 misses about 20 unmarked test files that pass `"r58"` or read `full-r58.net` | S1a scope grep over `hw/kicad/tests` and `scripts/tests`; a disposition rule; ports land before the deletion | Resolved in Draft 2 |
| 3 | Critical | HW-009 amendment (4) ("profile named in the report") and (3) (copper checks under `r58r8`) conflict with removing the profile | The report names the board path, SHA-256 and `git describe`; the copper checks are unconditional; owner Q4 | Resolved in Draft 2 (Q4 open) |
| 4 | Critical | The fab flow is neither run nor compared; `fab_p1.sh:179` passes `--profile` (with `set -u`) | Fab outputs are golden items; S2 names line 179 and the option; a test without `P1_PROFILE` | Resolved in Draft 2 |
| 5 | Critical | The S2 and S3 pass criteria cannot hold (`ci_hw.lines` DQ-06; `pytest.root`) | Expected diffs are listed with their text; test ids are diffed against the disposition table | Resolved in Draft 2 |
| 6 | High | The golden does not cover the changed modules (layout check, rules, power, fab_check, sim, mech) | Items added (plan 4.3) | Resolved in Draft 2 |
| 7 | High | Counts alone hide which tests went | `pytest.ids.*` items and a set difference per step | Resolved in Draft 2 |
| 8 | High | Coverage lost from `test_profile_rules.py` and `test_rev8_profile.py` | Their board content is ported in S1a (listed) | Resolved in Draft 2 |
| 9 | High | Guard removed without a replacement; the 46 mm fixture could be packaged | A name-free `geometry` check in `fab_check`, with a negative test; owner Q3 | Resolved in Draft 2 (Q3 open) |
| 10 | High | Regulatory and Approved TC texts would be reworded by the lint | `docs/**` is outside the content scope; `regulatory-check` was run (compliance matrix F28 to F30) | Resolved in Draft 2 |
| 11 | High | CamelCase names escape the lint; the identifier list was called complete | VN-02 and VN-04 are case-aware, with fixtures; the lint output is the list | Resolved in Draft 2 |
| 12 | High | F4 incomplete; VN-02 false positives (`p0-p1`, `patch -p1`, `"p1"`, plunger P1, net `"P1"`) | F4 extended; VN-02 narrowed; the negatives are fixtures | Resolved in Draft 2 |
| 13 | High | Multi-line signatures missed by grep; count wrong; F3 incomplete | `profile_scope.py` (AST); F3 extended (`dq05_waiver_ratchet`, `--drc-profile`, `SPIKE_PROFILE`) | Resolved in Draft 2 |
| 14 | High | Tests of `P1`/`P1_PROFILE` missing from S2 | Listed in S2 item 1; the disposition rule covers further hits | Resolved in Draft 2 |
| 15 | High | `fab-release.yml` path globs miss the renamed fab files | New globs, asserted by a test (S3 item 3) | Resolved in Draft 2 |
| 16 | High | Approved TC procedures name renamed test files | Not edited; they resolve through the path map; `ref_closure.py` per rename | Resolved in Draft 2 |
| 17 | Medium | S2 grep fails on READMEs that are updated only in S3 | The README run commands move to S2 | Resolved in Draft 2 |
| 18 | Medium | `else` branches and module-level branches not in S1 | S1b grep covers `== "r58r8"` and `SHEET[`; `layout_full.py` lines named | Resolved in Draft 2 |
| 19 | Medium | The policy key `board` collides; the policy is owner-only | Key `board_file`; owner Q5 | Resolved in Draft 2 (Q5 open) |
| 20 | Medium | The lint scope drops the exemptions of `test_s2_leftovers.py` | `tests/data` outside the scope; `git show` spans removed; README table allow-listed | Resolved in Draft 2 |
| 21 | Medium | Evidence YAML, owner-only files and `sw/` not handled | Outside the content scope; `sw/` out of scope | Resolved in Draft 2 |
| 22 | Medium | Name collisions (`full.net`, `render_board_images.sh`) | `board.net`, `render_board_readme_images.sh` | Resolved in Draft 2 |
| 23 | Medium | s.9 prescribes `<rev>` folders | The s.9 text covers the release folders (named by the tag) | Resolved in Draft 2 |
| 24 | Medium | The bring-up procedure describes the removed gate | Kept under its name with a note; owner Q6 | Resolved in Draft 2 (Q6 open) |
| 25 | Medium | `git ls-files` in the fab-release `test` job | Confirmed: run 47822689328 failed on a22c518. Fixed in the working tree before the plan (safe.directory, test first). | Fixed, not committed |
| 26 | Medium | Process basis thin: the rule entered s.9 only in S3 | The s.9 text is added in S0 and approved with the plan | Resolved in Draft 2 |
| 27 | Medium | Evidence not retained | A committed step report with the commit and the tool versions | Resolved in Draft 2 |
| 28 | Medium | Stored `placement.json` edit contradicts "board files never change" | Not edited; the golden tool strips the keys | Resolved in Draft 2 |
| 29 | Medium | Q2 reversed a reviewed resolution (RV-028) | The `P1_PROFILE` refusal is kept and recommended | Resolved in Draft 2 (Q2 open) |
| 30 | Medium | Reuse of the name `ILIM_VALUES` | Delete first, check with `git grep -w`, then rename | Resolved in Draft 2 |
| 31 | Medium | Ports not checked independently | Ports land before the deletion and pass on unchanged code; sources quoted | Resolved in Draft 2 |
| 32 | Low | Changelog only in S3; wrong section | A bullet per step; `Removed` | Resolved in Draft 2 |
| 33 | Low | Lint without git | Exit 2 with a message; tested | Resolved in Draft 2 |
| 34 | Low | Second annealing build in CI | Shared fixture | Resolved in Draft 2 |
| 35 | Low | Line numbers and counts off | Corrected; counts given with commands | Resolved in Draft 2 |
| 36 | Medium | No rule for future labels (rev9, P2, v1) | Not accepted as a general pattern (it would match designators and pins). The lint covers listed labels, and s.9 says so. | Rejected with reason |

## Outcome
Readiness GO on Draft 4; Draft 5 adds the non-blocking points. Every finding of the five passes is resolved in writing (plan section 9). Ready for the owner's approval with Q1 to Q6. Approved, or Rejected, only by the owner.
