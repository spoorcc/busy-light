# Review Record RV-030

- **Subject:** `docs/plans/21-board-identity.md`, Draft 1 (resolutions in Draft 2)
- **Type:** Design (plan; EGM goldfish protocol)
- **Date:** 2026-12-08  **Reviewer(s):** stateless AI reviewers (comprehension, two antagonistic lenses, implementation readiness), each given only the plan path and the repository  **Independent?** no: AI reviewers of an AI-written plan; the owner has not reviewed it

## Passes

| Pass | On | Result |
|------|----|--------|
| Comprehension | Draft 1 | Architecture, intent and scope explained back correctly. 10 unclear points (U1 to U10 below). |
| Antagonistic, lens A (failure modes, fab flow, release integrity, git) | Draft 1 | 5 High, 9 Medium, 7 Low. The reviewer checked git and KiCad behaviour in a scratchpad (describe with several tags, untracked files, `kicad-cli -D` support, text widths). |
| Antagonistic, lens B (testability, auditability, scope) | Draft 1 | 1 Critical, 7 High, 11 Medium, 8 Low (F1 to F27). Verdict: not ready. |
| Implementation readiness | Draft 2 | **NO-GO**: 5 blocking gaps (B1 `check-panel` `${` rule vs 132 footprint `${REFERENCE}` texts; B2 bare `spike` search gives 243 hits; B3 `actions/checkout` can make the release tag lightweight; B4 package subfolder breaks `gh release upload`; B5 allow-list edits too late), 13 non-blocking. All resolved in Draft 3 (plan section 9). |
| Implementation readiness (repeat) | Draft 3 | **NO-GO**: 3 blocking gaps (B1 `${HW_REV}` undefined in the generated schematic's project file is an ERC/DRC error, verified with kicad-cli; B2 unlisted scope-search hits; B3 `bottom_obstacles` contract contradicted `placed["B"]`), 13 non-blocking. All resolved in Draft 4 (plan section 9). All 16 hex glyphs measured equal in width. |
| Implementation readiness (third) | Draft 4 | **NO-GO**: 2 blocking gaps (B1 `layout_full.write` would overwrite the stored `CUSTOM.pretty` U9 footprint and the library file; B2 the `hw_set_identity` test has no old-form input after S2), 17 non-blocking. All resolved in Draft 5 (plan section 9). |
| Implementation readiness (fourth) | Draft 5 | **NO-GO**: 2 blocking gaps (B1 the `OnABoard` 20 x 20 mm fixture of `test_pcb_finish.py` cannot fit the reserve text; B2 the planned "gpg missing" test cannot be built), 16 non-blocking. All resolved in Draft 6 (plan section 9). The reviewer confirmed that the generator reproduces the stored schematic byte for byte (kiutils 1.4.8). |
| Implementation readiness (fifth) | Draft 6 | **GO**: no blocking gap; 14 non-blocking points, added in Draft 7 (plan section 9). Interrupted once by the API usage limit and resumed. The reviewer corrected the glyph-width note of the third pass (digits are widest). |

Several findings were raised by more than one pass; they are merged below and keep the first ID.

## Findings

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| F1 | Critical | In CI the out dir `fab-package/` is an untracked folder in the checkout, so `git status --porcelain` makes every release "dirty"; `describe --dirty` disagrees (lens A, lens B, U5) | Dirty = tracked changes anywhere, or any change inside the board folder; one `revision` call feeds text, manifest and notes; revision computed before `mkdir`; tests for untracked files inside and outside the folder (plan 4.2, 6.1) | Resolved in Draft 2 |
| A1 / F3 | High | `describe --exact-match` picks one of several tags silently; an rc tag can hide a valid tag; no check that the stamped text equals the release tag | `git tag --points-at`, filter by `TAG_RE`, exit 2 on two valid tags; publish requires `hw_revision == tag_name` (4.2) | Resolved in Draft 2 |
| A2 | High | `orderable` ignored the gate results; a failed tagged build still said orderable | `orderable` = `release_ok` and no failed or blocked step (4.2) | Resolved in Draft 2 |
| A3 | High | Revision from the repository, not the board files; a board under `build/` could be stamped as a release | `board_ok` (stored path only) and the board-folder check (4.2 steps 2, 3) | Resolved in Draft 2 |
| A4 / F2 / U2 | High | The stamped folder held only board and project; DRC parity, custom rules and library counts would silently change | Whole tracked board folder copied; stamped DRC tally must equal the stored one, parity section required (4.2) | Resolved in Draft 2 |
| A5 / F4 | High | Release integrity weaker than s.9 (annotated signed tag, release record); tags can move; no commit in the manifest | Annotated tag, ancestor of `origin/main`, release record at HEAD; full commit in the manifest; signature recorded, enforcement is owner question Q6 | Resolved in Draft 2 (Q6 open) |
| F5 | High | Idempotence test contradicts exit 2 on "not exactly one old text" | Idempotent state defined (exit 0, byte-identical) (5.2) | Resolved in Draft 2 |
| F6 / U1 | High | Library rename misses the `.kicad_sym` file, `run_finish.sh` and `store_board.sh` lines, tests, `lib_symbols` cache | Added to 4.1, 5.1, 6.1; strict ERC in S2; URI-exists test | Resolved in Draft 2 |
| F7 | High | `pcb_full.write_project` and the store step drop `HW_REV`; the board title block has no writer in the pipeline | `write_project` and `pcb_finish` call `identity`; stored-board tests for variable and title blocks | Resolved in Draft 2 |
| F8 | High | Stored DRC evidence goes stale; the layout report would name the stamped copy; the stamped board is not hashed | S2 stores a new DRC report; ERC/DRC/power/placement keep reading the stored board; stamped board copied and hashed in the manifest | Resolved in Draft 2 |
| A6 / F21 | Medium | `-D` breaks `kicad-cli sch export bom`; DRC/ERC take no `-D` | Only `pcb export pdf` gets `-D` (A2; test) | Resolved in Draft 2 |
| A7 / F17 | Medium | `fab-latest` orderable when a tag is pushed with the commit; non-`hw` releases would fail; `fetch-depth` already set; "as today" wrong (U3, U4) | Release tag passed only on `release` events; non-`hw` releases skip; text corrected, test pins `fetch-depth` | Resolved in Draft 2 |
| A8 | Medium | Container git as root without `safe.directory`; rc 128 confused with "no tag" | `rev-parse --verify` first, exit 2; `tag --points-at` exits 0; `safe.directory` in `run_in_kicad.sh` | Resolved in Draft 2 |
| A9 / F11 | Medium | Reserve box too small for long tags or an 8-character SHA; only width checked; one glyph measured | 7 characters fixed; widest glyph of `0-9a-f`; two-digit tag fields; box containment (4.1, 4.2) | Resolved in Draft 2 |
| A10 / F16 | Medium | Panel check counts from the panel itself; `${` elsewhere passes; no Gerber evidence | Count from `panel.json`; `${` check on all texts; one-time Gerber evidence in S3 | Resolved in Draft 2 |
| A11 | Medium | NOT-FOR-ORDER marker easy to miss; "first line" ambiguous | Archive `gerbers-NOT-FOR-ORDER.zip` with the marker inside; summary line named | Resolved in Draft 2 |
| F9 | Medium | HW-024 not specified; HW-008/009 "amended" without text; rename has no requirement | HW-024 text in 4.6; HW-008/009 not amended (stated); rename: Q5 | Resolved in Draft 2 (Q5 open) |
| F10 | Medium | Plan 18 S5 identity design stays on record; `store_board.sh` keeps `identity.json` | "Replaces" line; plan 18 header note in S0; keep-list entry removed | Resolved in Draft 2 |
| F12 | Medium | `bottom_obstacles` test against a list never saved; TP fields unclear | Contents stated (TP fields, fiducials); test checks contents | Resolved in Draft 2 |
| F13 | Medium | Breaking tests not listed (`test_hwq_gate.py`, `test_fab_script.py`, `KNOWN_RULES`); `test_fab_package.py` does not exist | Listed; marked new | Resolved in Draft 2 |
| F14 / A-Low | Medium | VN-02 flags the old pattern in `hw_set_identity.py` and its test | Two allow rows with a reason | Resolved in Draft 2 |
| F15 / A-Low | Medium | Golden expected items incomplete; `board.net` diff larger than the nickname | Per-step lists with id maps (6.3); `board.net` diff listed | Resolved in Draft 2 |
| F18 | Medium | No end-to-end test of the orderable path | `fab.sh` in a throwaway clone with an annotated test tag (6.2 a to c); residual R6 | Resolved in Draft 2 (residual risk) |
| F19 | Medium | Failure handling of the new steps undefined | Revision or stamp failure -> exit 2; panel check -> `failed` | Resolved in Draft 2 |
| A-Low | Low | Test tag in the working repository could be pushed | Throwaway clone in the scratchpad | Resolved in Draft 2 |
| A-Low / A5 | Low | 0.15 mm stroke may be under the fabricator minimum | S0 records the published value; constant follows it | Resolved in Draft 2 |
| A-Low | Low | PR build stamps a temporary merge commit | Accepted: a PR package is never orderable | Rejected (no change needed) |
| F20 | Low | Constant-equality test may skip without pcbnew | AST compare; imports inside functions | Resolved in Draft 2 |
| F22 | Low | ID rule gaps (mirror, company, comment, `gr_text_box`, absent date, reserve area) | Added, except the reserve-area marker: rejected, `pcb_finish` and `stamp` check the box with pcbnew | Resolved in Draft 2 (one part rejected) |
| F23 | Low | `layout_sch.py` title block `spike, version 3b` missed | Named out of scope (separate spike generator) | Resolved in Draft 2 |
| F24 / U7 | Low | `run_in_kicad.sh`, `golden_hw.py`, READMEs, `test_pcb_full.py` docstring not in 5.1 | Added; the scope search now covers `spike` and `identity.json` | Resolved in Draft 2 |
| F25 | Low | CLAUDE.md rule 12 and JSON edits of `.kicad_pro` | C6; recorded in ADR-0034 | Resolved in Draft 2 |
| F26 | Low | Rollback baseline not durable | S0 commit SHA | Resolved in Draft 2 |
| F27 | Low | Doc checks missing from the runs | Added to S0, S4 and 6.2 | Resolved in Draft 2 |
| U6 | - | Release gate wiring unclear | `FAB_RELEASE_TAG`; publish condition (4.2) | Resolved in Draft 2 |
| U8 | - | Measured box and the 1.0 mm margin | Margin kept as clearance, stated in 5.2 | Resolved in Draft 2 |
| U9 | - | Which allow rows go | Six `busy-light P1` rows; two new rows | Resolved in Draft 2 |
| U10 | - | `docs/id-reservations.md` missing; ADR-0029 Proposed | Plan 21 cites the reservation inside plan 18; "report-only, as all hwq rules today" no longer cites ADR-0029 | Resolved in Draft 2 |

## Outcome
Readiness **GO** on Draft 6; Draft 7 adds the non-blocking points. Not approved: the owner decides (plan section 7, Q1 to Q6).
