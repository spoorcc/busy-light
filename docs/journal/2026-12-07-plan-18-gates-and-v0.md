# 2026-12-07: plan 18, blocking gates and the v0 layout

Owner request: "Can you first improve as much as possible gates, linters and other checks in the process, so future issues can be found earlier. Also move everything out of the spike into the main product, we are working towards a first proof of concept v0. This will never be the end product, but a physical test of a lot of concepts."

## Owner decisions (answers to the planning questions)
| # | Question | Answer |
|---|----------|--------|
| D1 | Gate strictness | Fully blocking now (not the recommended ratchet; not report-only) |
| D2 | v0 layout | `hw/kicad/v0` + `hw/kicad/gen` (+ `tests`, `sim`); title "busy-light v0 proof of concept", revision v0.8 |
| D3 | Obsolete material (46 mm board, r58/r46 profiles, current-gate fragment) | Delete from the tree; record the last commit |
| D4 | Plan review | Goldfish review with 3 reviewers before implementation |

## Done (not committed)
- Baseline counts for the plan (ruff, mypy, shellcheck, actionlint, zizmor, codespell, evidence checker), recorded in plan 18 section 2.
- `docs/plans/18-blocking-gates-and-v0-layout.md` Draft 1; goldfish review RV-028 started (comprehension and antagonistic in parallel, readiness after the resolutions).

## Not done
- No implementation. It waits for the owner's approval of plan 18 (process rule 0).

## Goldfish review (RV-028)
- Comprehension pass on Draft 1: understood; 8 unclear points resolved in Draft 2.
- Antagonistic pass on Draft 1: 24 findings (3 Critical: ilim_steps.py is live evidence for HW-020; red checks would stop green ones; requiring all checks blocks every merge). Resolved in Draft 2.
- Readiness pass on Draft 2: NO-GO (SQ-18 reserved for plan 14; link check versus unchanged Approved texts; closure gate could not pass; plus procedural: no approval, no record). Resolved in Draft 3; readiness not repeated on Draft 3.

## Open for the owner (recommendation first)
- Approve plan 18 Draft 3, or ask for a repeat readiness pass first (recommended: repeat it, it is cheap).
- Q1 controlled-language lint as its own red job / drop it. Q2 erratum line in ADR-0016 and ADR-0027 / path map only. Q3 branch protection per the merge rule. Q4 rename the `.kicad_pro` by a JSON script under a DEV entry / keep the old file stem. Q5 revision `v0.8` / another string.

## Owner decisions on Draft 3 (2026-12-07)
| # | Question | Answer |
|---|----------|--------|
| D5 | How to proceed | Re-check readiness on Draft 3; if GO, the plan counts as approved and S0/S1 start |
| Q1 | Controlled-language lint | Keep, blocking, in its own (red) job |
| Q4 | `.kicad_pro` rename by a JSON script | Yes, with a DEV entry (exception to rule 12) |
| Q5 | Revision string | `v0.8` |
Not asked: Q2 (erratum line in ADR-0016 and ADR-0027; the recommendation is applied, the owner can change it) and Q3 (branch protection: an owner action in the GitHub settings).

## Readiness re-check on Draft 3: NO-GO (2026-12-07)
- B1: removing the r58 profile and `P1_PROFILE` touches about 65 kept files (generators, tests, mech analysis, fab scripts, workflows) that Draft 3 did not list. Resolved in Draft 4: own last step S8, scope by search pattern, rules per hit, golden outputs incl. the mechanical model.
- B2: the S1 edit set contradicted "controlled texts are not edited". Resolved in Draft 4: requirements, ADRs and the risk register are excluded; leftovers asserted by a test.
- Q2 changed from "erratum line" to "path map only": an erratum line would edit an Accepted ADR, and the path map already resolves the old paths. The owner can still ask for erratum lines.
- Nothing built (D5: build only on GO). Next: a readiness pass on Draft 4.

## Readiness pass on Draft 4: NO-GO; Draft 5 (2026-12-07)
- Blocking: the move and the deletion contradicted each other (fixed by swapping: S1 deletes, S2 moves); the link check could not be green (placeholder skip rule and `scripts/links-allow.txt`); the S8 golden set versus the S5 identity step (re-record after S5 item 4).
- 15 non-blocking gaps fixed in the text (relative joins, second identity writer in `pcb_finish.py`, SDK by hash-checked tarball, compliance-matrix row for HW-024, and others).
- Nothing built: D5 says build only on GO. Three passes found 5, 2 and 3 blockers; each was new detail, none a flaw in the approach. Decision for the owner.

## Owner decisions on Draft 5 (2026-12-07)
| # | Question | Answer |
|---|----------|--------|
| D6 | Three NO-GO passes; how to go on | **Split the plan**: approve only S0 to S2 (golden outputs, delete, move) now; plan the gates (S3 to S8) again later |
| D7 | Commits | Yes, one commit per step (plus the pending FreeCAD warning fix and the day's documents); no push |

## S0 and S1 done (2026-12-07)
- S0 (46b16a2): `scripts/golden_hw.py` records the outputs of the hardware flow. The regenerated schematic equals the stored one; the DRU too.
- S1: deleted the 46 mm board, the gate fragment and the frozen gate-only models (19 paths), plus the spike render script and its 4 images (found as unused images by `test_readme_images.py`). Closure (`scripts/ref_closure.py`): no unknown file type; every controlled-text reference is in `hw/kicad/path-map.tsv` (deleted@46b16a2).
- Golden compare S0 -> S1: every board file and generator output EQUAL; only the 46 mm board lines left `ci_hw.sh`; test counts dropped by exactly the deleted tests (hw: 44 passed, 27 deselected; root: 10 deleted, 6 new).
- Found: `pcb_finish.py` is not deterministic in item order and uuids (two runs on one tree differ; equal as sorted lines without uuids). The golden set uses that order-free digest for it. Not fixed here.

## Owner decision needed (recommendation first)
- **`button_zone.py`, `test_button_zone.py`, `tests/data/board-p1-r46.kicad_pcb`:** plan 18 listed them as a side-button analysis to delete; they are the plan 09 zone search of the centre-button concepts, the analysis behind ADR-0026 (Accepted). Kept in S1. Keep them as the reproducible evidence of ADR-0026 (recommended), or delete them (the report `analysis-button-disc.md` stays).

## S2 done (2026-12-07)
- Moved per plan 18 section 4.1: `hw/kicad/v0/busy_light_v0.*`, `gen/`, `tests/`, `sim/`; DRC pass reports to `docs/verification/reports/hw-v0-drc/`; `.kicad_pro` file names by `scripts/hw_rename_project.py` (DEV-010, owner Q4).
- `gen/store_v0.sh` keeps `README.md`, `identity.json`, `known-open-violations.json` and writes the DRC reports to the report folder (`DRC_REPORT_DIR`); every store test uses a temporary report folder, so a test run cannot overwrite the committed reports.
- `fab-release.yml` fails without the board (test first: it failed against the old workflow).
- Golden compare S1 -> S2: every item EQUAL, including the ERC/DRC/gate lines and the hardware test counts; the netlist export is byte-identical; the renamed project loads in pcbnew; `ci_mech.sh` numbers identical. Root pytest 853 -> 860 = the 7 new tests.
- Found and fixed during S2: the generic path rewrite also changed paths inside `git show <commit>:<path>` references (they name a file at an old commit); restored. The plan's leftover rule was narrowed to path-like tokens (plan S2 item 5).
- Found, not fixed: on this host mypy reports 3 pcbnew import errors in `scripts/panel_tabs.py` and `scripts/kelvin_coupon.py` (present before plan 18; CI has no KiCad and was green).

## Owner rule and decisions after S2 (2026-12-07)
Owner: "As a general rule don't have V8 or version naming in the files, rely on the VCS, use tags etc. I want to support a single mainline version."
| # | Question | Answer |
|---|----------|--------|
| D8 | Plain names for the S2 board | `hw/kicad/board/busy_light.*`; `gen/store_board.sh`; DRC reports in `docs/verification/reports/hw-drc/` |
| D9 | Older version names (p1, rev8, r58/r58r8) | Rename them in plan 18 part 2 (with the r58 profile removal of S8); only the S2 `v0` names now |
Consequence for plan 18 S5: the revision in the title block and on the silkscreen comes from the git tag (`git describe`) at release, not from a revision field stored in a file.

## Check-in: fab flow on the moved board (2026-12-07)
- `scripts/fab_p1.sh hw/kicad/board/busy_light.kicad_pcb build/fab-check`: exit 0, "all gates passed" (strict ERC, strict DRC with the 5 tolerated findings, pcb_fabcheck PASS, power check, placement rules, panel tabs PASS, KiKit panel and JLCPCB files, fab_check RESULT: PASS). Panel 58.50 x 72.46 mm, 118 assembled refs, `jlcpcb_bom.csv` 34 lines: the same figures as the README states for the CI build before plan 18.
- Deviation from CI: KiKit 1.8.1 was installed by version in a scratch venv; the hashed pins of `scripts/requirements-fab.txt` are for CPython 3.13 (the CI image), and this host runs 3.14, so the hashes do not match. Output not committed (build/).
- The 5 commits of plan 18 (19325e3 to 3a3454a) are local only: the owner approved commits with "no push".
