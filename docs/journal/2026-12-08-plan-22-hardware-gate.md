# 2026-12-08: plan 22, blocking hardware quality gate that passes (plan 18 part 2)

Uncontrolled working notes (journal). Decisions continue the numbering of `docs/journal/2026-12-08-board-identity-plan.md`.

## Owner decisions (EGM interview)
| # | Question | Answer |
|---|----------|--------|
| D44 | First plan of plan 18 part 2 | **Hardware gates** (ADR-0033, `ci_hw.sh` blocking, SQ-19, DQ-07) |
| D45 | Who fixes the failing gate findings | **Inside the same plan**: the gate blocks and the board passes it |
| D46 | Requirements lint and controlled-language lint | Keep, in the **last** plan of part 2 (own red jobs, Q1 of plan 18) |
| D47 | envy-ast MISRA evaluation (offered as plan 22) | **Not now**; the gate plans take the next numbers |
| D48 | How a failing rule is made to pass | **Fix the design only**: no rule change, no new waiver |
| D49 | 599 silkscreen findings of the strict DRC | **Key references only on silkscreen** (connectors, button, test points, polarity) at 1.0 mm; the rest on the Fab layer and the assembly drawing |
| D50 | Re-route | **Full re-route allowed** (placement, Freerouting, finish; power, DRC and simulation checks run again) |
| D51 | Possible circuit findings (SQ-07 R1/R28, SQ-08 CC TVS, SQ-09 TVS2) | **Analyse first, decide per item**; a circuit change needs a requirement trace and owner approval |
| D52 | HW-019 and `docs/standards/hw-quality-rules.md` are Draft | **Owner approval in step S0** of the plan, before design work |
| D53 | U9 courtyard overlaps (HW-005, DEV-004, Approved) against D48 | **HW-005 and DEV-004 stay**: an Approved deviation is the waiver HW-019 allows |
| D54 | DQ-06 two-layer evidence | **Run a two-layer trial** on the new placement as part of the re-route; the result is stored as evidence whatever it shows |
| D55 | SQ-07 R1 with R28 (redundant pull-up of plan 11 C1; HW-021 item (4) tests "R1 open with R28") | **Keep R28; draft a DEV naming SQ-07** for owner approval (the one exception to D48, the form HW-019 allows) |
| D56 | SQ-08 TVS3 and TVS4 on CC1 and CC2 (ADR-0024 decision 3A) | **Replace by one multi-channel array** (analyse a 4-channel part for D+, D-, CC1, CC2); circuit change: ADR-0024 amendment or new ADR, sourcing, owner approval |
| D57 | SQ-09 TVS2 on BUTTON | Owner asked whether a board in a housing is at ESD risk. Answer given: air discharge (EN 61000-4-2, about 8 kV) through the button gap can reach the switch and trace; path about 8 mm, not proven; part costs cents, a failed test costs a respin; F2 (no ESD requirement) is open. **Keep TVS2; add BUTTON to `exposed_nets`** with the reason, the policy edit approved by the owner in S0 |
| D58 | Two-layer trial passes | **Switch to two layers** (assistant: only through a new ADR the owner accepts, with an EMC argument; criteria frozen before the trial) |
| D59 | End state of the plan | **Gate green on main, no release**; the first `hw-x.y.z` release and order is a later step |
| D60 | SQ-01 `Function` texts for 133 parts | **Assistant writes, owner spot-checks** (goldfish reviewers read them) |
| D61 | Router batches (hours) | **Assistant starts them** in the container with the pinned jar, seeds and hashes recorded |

## Measured state before the plan (golden record `build/golden-21-s2`, plan 21 S2)
- `gate.py`: 19 rules fail, 6 pass, 0 not run (SQ-01 133, SQ-02 83, SQ-03 2, SQ-04 3, SQ-05 133, SQ-07 1, SQ-08 1,
  SQ-09 1, RQ-01 7, RQ-02 56, RQ-03 28, RQ-04 4, RQ-05 3, RQ-06 3, DQ-01 33, DQ-02 6, DQ-03 3, DQ-05 3, DQ-06 1).
- Strict DRC (DQ-04, record `build/golden-21-s0`): 604 findings: silk_overlap 199, silk_over_copper 144,
  text_thickness 128, text_height 128, courtyards_overlap 4, items_not_allowed 1.
- Not built yet: ADR-0033, `ci_hw.sh --base/--quality`, SQ-19, DQ-07. 133 schematic symbols carry `MPN`.

## Plan 22 Draft 1
- Written `docs/plans/22-blocking-hardware-gate.md` (S0 owner gate, S1 new rules, S2a schematic hygiene, S2b ESD array,
  S3 generator fixes, S4 two-layer trial, S5 final route, S6 blocking CI). Order point: the two-layer trial runs before
  the final route, because a pass switches the board (D58).
- Next: goldfish review RV-031.

## Two-layer probe (owner: "start routing test asap", 2026-12-08)
- Plan 22 is not approved, so nothing under `hw/` changes. Started instead a **probe** with the current generators
  (frozen copy `git archive d85171f`), outside the repository: `~/Programming/busy-light-tools/twolayer-2026-12-08/`
  (`batch.sh`: `run_full.sh`, then `run_best.sh <full> <out> 6 2 B` with SEED_OFFSET 0 and 96; KiCad container, pinned
  Freerouting jar, packages of `scripts/requirements-fab*.txt` installed with hashes into `pydeps/` inside the container).
- First start failed at once (no numpy in `pydeps`; outputs left in place, root-owned). Restarted 16:3x CET with all pinned
  packages. Status file `batch.status` (ALLDONE when finished).
- It is evidence only. It is **not** the S4 trial of plan 22: the generator fixes of S3 are missing and the criteria are
  not frozen by the owner.

## RV-031 goldfish (Draft 1)
- Comprehension: understood the intent, order and scope; 13 unclear points (main: `drc_strict.py` exits 2 until the
  plan 12 S6 canary `LOAD_PROVEN`; `exposed_nets` is a list of `{net, reason}` in `policy.py`; `diff_pairs` must follow the
  S2a net renames; one or several owner gates for policy edits; policy `layers.adr` points to ADR-0020, which is
  Superseded by ADR-0028; DQ-06 with two layers; DQ-07 module; placeholders; ceilings after the re-route; the 25-rule
  count; `--allow-not-run` and the datasheet NOT RUN; merge rule; S2a pin-type change vs "no circuit change").
- Antagonistic lenses A and B stopped on the API usage limit; resumed after the reset.
- Lens B (tests, audit, process): 1 Critical (no step runs the plan 12 S6 canary, so `drc_strict.py` exits 2 and the
  gate cannot pass), 6 High (no `*-2l` profiles in `known-open-violations.json`, so a two-layer gate is NOT RUN; missing
  policy diffs in schema form; approval and hash chain, waiver file not in the hash set; criterion 5 tool written after
  the freeze; a new ESD array may not match the gate's `TVS`/`ESD`/`USBLC` patterns; HW-019 text points to plan 12 and
  covers "released" revisions only), 10 Medium, 7 Low. Effect on the running probe: its strict-DRC numbers for the
  `*-2l` profiles are incomplete (no waiver profile); the routing results (unconnected items, power) stay usable.
- Lens A (failure, integration): 1 Critical (canary, as B), 8 High (`pcb_finish.py` moves references back to the
  silkscreen and writes the bottom map of owner answer 13, so DQ-07 fails; clipping silk in the board gives
  `lib_footprint_mismatch`; no two-layer profiles or tool modes; HW-018 (Approved) missing, its +5V via rule cannot hold on
  two layers; DQ-01 includes 4 ERC severities; policy JSON shape; `diff_pairs` after the net renames; USB pair on one layer
  impossible at J1), 11 Medium, 5 Low.
- Draft 2 resolves all findings of C, A and B (plan section 9): new canary step S1b with owner gate G1 (`LOAD_PROVEN`);
  owner gates G0 to G5, each policy or waiver edit approved as a diff with its hash, `scripts/hwq/approved-hashes.json`;
  two-layer tools in S3; `gnd_coverage.py` written and frozen before the trial; silk clipping in `CUSTOM.pretty`;
  `pcb_finish.py` keeps references on Fab except an explicit KEY_REFS list; HW-018 and HW-020 note (3) (VBUS 0.65 mm)
  included. New owner question Q4: the bottom map of owner answer 13 conflicts with DQ-07 and D49 (recommendation:
  the assembly drawing replaces it). Readiness review of Draft 2 started.
- Readiness on Draft 2: NO-GO, 2 blocking gaps (no approved starting hashes for thresholds, strict rule file and waiver
  file; tests compared with the git-ignored `build/`), 17 non-blocking. All resolved in Draft 3 (plan section 9). Record
  `docs/reviews/RV-031-plan-22-goldfish.md` written. Readiness on Draft 3 started.
- Readiness on Draft 3: NO-GO, 3 blocking (criterion 4 failed by construction through the HW-018 +5V via rule; the ring
  cells' +5V pads are hidden from the router and rely on the In2 plane, so two layers leave them open; tests that compare
  with `board.net` go red from S2a), 14 non-blocking. All resolved in Draft 4. Readiness on Draft 4 started.
- Probe: batch 1 (`RING=1`, offset 0) gave no result in all 6 runs: `java: not found` in the container
  (`run_in_kicad.sh` defaults to `/usr/lib/jvm/java-25-openjdk-amd64`, which has no `bin/java` on this host; the stored
  run used Java 27). Batch 2 stopped. New `batch_ring0.sh`: `KC_JAVA_HOME=/usr/lib/jvm/java-27-openjdk`, `RING=0`
  (finding B2), offsets 0 and 96, outputs `r0_0`, `r0_96`, status `ring0.status`.
- Readiness on Draft 4: NO-GO, 2 blocking (most strict findings are Fab-layer `${REFERENCE}` texts, Value fields and
  silk of 17 footprint types, which the silkscreen step did not cover; the policy test goes red in S2a/S2b), 9
  non-blocking. Measured per footprint from `build/golden-21-s0` and resolved in Draft 5. Readiness on Draft 5 started.

## SWIG DeprecationWarnings in the hardware tests (owner report, 2026-12-08)
- Owner: `hw/kicad/tests` shows a deprecation warning for SwigPyPacked in ci.yml. Cause: importing KiCad's SWIG-built
  `_pcbnew` (KiCad 10.0.8, Python 3.13) warns "builtin type SwigPyPacked/SwigPyObject/swigvarlink has no __module__
  attribute". Not project code; not fixable here.
- Fix (test first): `pyproject.toml` `[tool.pytest.ini_options] filterwarnings` ignores exactly these three messages
  (anchored regexes, DeprecationWarning only). `scripts/tests/test_pytest_warning_filters.py` (5 tests; 2 failed before
  the filter) keeps the filter narrow and asserts that KiCad's own "SWIG-based Python interface ... deprecated" warning
  stays visible (the IPC API move is an open decision, not noise).
- Evidence: KiCad container, `hw/kicad/tests/test_identity.py`: 4 warnings before, 1 after (the KiCad deprecation).
  Host: `scripts/tests` 698 passed, 1 warning (the same KiCad deprecation); ruff check/format and mypy clean on the new
  test. Committed as e9df0ab (owner: "Commit and push each step"). Not run: the full `hw/kicad/tests` suite in the
  container (CI runs it).
- Readiness on Draft 5: NO-GO, 1 blocking (the run picker's gate command is invalid, `--only` appends; the picker has no
  inputs for it; the exit rule indexes the old tuple), 12 non-blocking (footprint-name lookups after the `CUSTOM:` rename;
  `dc_bias_caps.py` counts U6; two-layer waiver profiles; and others). Resolved in Draft 6. Readiness on Draft 6 started.
- Readiness on Draft 6: **GO**, no blocking gap, 12 non-blocking points (S5 order of G5; USB pair router method; S6
  regeneration compare of the project file as JSON; two more tests; S4 gate command; canary lint; `profile` parameter
  names; U9 silk vs D15 to D18; one library source; `refs_any`; argparse; small points). Added in Draft 7 as plan
  section 5.1. Plan 22 Draft 7 is ready for the owner (G0 items in S0; open questions Q1 to Q4).

## Owner decisions on plan 22 Draft 7 (2026-12-08)
| # | Question | Answer |
|---|----------|--------|
| D62 | Approve plan 22 Draft 7 | **Approved as written** |
| D63 | Q4 bottom map (owner answer 13 of 2026-11-17) | **Replaced by the assembly drawing** (`assembly-bottom.pdf` and the CPL file); answer 13 superseded |
| D64 | Q1 criterion 5 GND coverage on B.Cu | **0.80** |
| D65 | Q3 KEY_REFS | **J1, SW1, U9, TP1 to TP12, TVS2** |
Q2 (ESD part) is decided in ADR-0035 in S2b. Next: S0 (G0 documents for the owner; golden record; committed fixtures).

## Plan 22 S0a: G0 documents drafted (2026-12-08)
- `docs/standards/hw-quality-rules.md` Draft 3: SQ-19 and DQ-07 rows; DQ-06 text names `layers.board_file` and the
  "more than two layers" condition; RQ-06 fails on a listed net without a pad. HW-019 amended (stored board on `main`,
  criterion (5) with the waiver file and `approved-hashes.json`, parent SYS-022, priority Must); TC-218 automated line.
- `docs/decisions/ADR-0033-all-quality-gates-block.md` (Proposed). DEV-011 (Proposed). DEV-004 status line, location and
  scope updated; DEV-002 status line; DEV-003 and DEV-006 proposed Closed and Withdrawn.
- Tests: `scripts/tests` 698 passed; traceability 319 items, 0 errors. All of it waits for the owner at G0.

## Owner decisions at plan 22 gate G0 (2026-12-08)
| # | Question | Answer |
|---|----------|--------|
| D66 | Rules standard Draft 3 (SQ-19, DQ-07), HW-019 as amended, ADR-0029, ADR-0033 | **All approved**: standard Approved, HW-019 Approved, ADR-0029 Accepted (report-only clause replaced), ADR-0033 Accepted |
| D67 | Deviations | **As listed**: DEV-011 Approved; DEV-004 status, location and scope confirmed; DEV-003 Closed; DEV-006 Withdrawn; DEV-002 stays Proposed |
| D68 | Hashes (HW-019 (5)) | **Approved**: policy after the G0 diff `1c39e104d84caaf318d7fd0c5d924d87ea7258a4cd9b5dfaaa995fafd7dd0d98`; `scripts/hwq/thresholds.py` `7310190e59d1b2a032fe9253f2ddc4ed262af883b5a79ce9e92199c92fac2706`; `scripts/hwq/rules/strict.kicad_dru` `fbf06645fd585f4fbf72b300cb53638e7c50a25f91229407d1ca543276ef7cb2`; `hw/kicad/board/known-open-violations.json` `7c86ff0a291efa9e1d24a66824160f4bcde4b1efd8d7ca483f7ff243bf9930d1` |
The policy diff shown to the owner: `exposed_nets` BUTTON (reason D57); waiver SQ-07 `CC_OUT1_N/VBUS_IC` DEV-011; `layers.adr`
ADR-0020 → ADR-0028; `_comment` without PROVISIONAL. It loads with `hwq.policy.load_policy`.
- G0 checker commit: policy with the approved diff (`1c39e104…`), `scripts/hwq/approved-hashes.json` (four entries, each
  `…#D68`), new `scripts/tests/test_hwq_approved_hashes.py` (red without the file: 3 failed), `test_hwq_policy_board.py`
  (only the approved waiver; no PROVISIONAL; BUTTON exposed; a gate dry run of the schematic group: SQ-07 PASS with 1
  waived, SQ-09 PASS), `test_hwq_policy.py` (stored policy waiver). `scripts/tests` 703 passed; ruff clean; mypy
  `scripts`: 5 errors in `kelvin_coupon.py` and `panel_tabs.py`, the same without this change (host environment; CI
  green on them). `check_license_map.py` not run on the host (no `reuse` there; `scripts/**` is covered by REUSE.toml).

## Plan 22 S0b: committed fixtures (2026-12-08)
- New `hw/kicad/gen/golden_fixtures.py` (reads the netlist and board as text with `scripts/hwq/sexpr.py`, no pcbnew) and
  `hw/kicad/tests/test_golden_fixtures.py` (6 tests; red before the script and the fixtures existed).
- Written from `hw/kicad/tests/data/board.net` (equal to the `run_full.sh` netlist of d85171f except the header lines)
  and the stored board: `hw/kicad/tests/data/golden-22-s0-netgraph.json` (87 nets, SHA-256
  `9e9dff5cc1aa4321974530593b6113be70a34ab3446a1021eb6d788755c15963`) and `golden-22-s0-fixed.json` (J1, U9, SW1, D1 to
  D36, 3 Edge.Cuts arcs; SHA-256 `b080b69e362fa64049f9a900a47cb24e816877c925bec1e5d06f365b63bcb9c8`).
- Golden record `build/golden-22-s0` is running (host, `build/venv-golden`); its counts are restated in a later entry.

## Plan 22 S1 checker commit (2026-12-08)
- SQ-19 (`rules_sch.sq19_sourcing`; `sch.Symbol.in_bom` with default True), DQ-07 (`rules_dq.dq07_silk_refs`, run in
  `gate.run_settings`; loader `pcb.Board.silk_texts` with default `()`: board `gr_text`/`gr_text_box` and footprint user
  texts on F.SilkS/B.SilkS; `${REFERENCE}` expanded to the owner), RQ-06 finding "<net>: not on the board" for a listed
  net without a pad (the approved text says "no pad"; the RQ-06 fixtures gained pads). Fixtures: `in_bom`, footprint
  user texts; the clean gate fixture has MPN and Manufacturer. Rule count 25 → 27.
- Tests first: 12 failed before the code; after: `scripts/tests` 712 passed; ruff clean; mypy only the 5 earlier host
  errors. `thresholds.py` unchanged (hash as approved).
- Gate on the stored board (all groups): SQ-19 PASS (0), DQ-07 FAIL 56 (the bottom-map texts; removed in S3 item 7,
  D63), RQ-06 FAIL 3 (as before), SQ-07 PASS (1 waived), SQ-09 PASS; 18 rules fail, 9 pass.
- Next: S1 item 4 (producer tags, a generator commit of its own).

## Plan 22 S1 item 4: producer tags (generator commit, 2026-12-08)
- New `hw/kicad/gen/prod_tags.py` (`tag <before> <after> <producer>`, `strip <board>`; KiCad groups `prod:ring|router|stitch|fix`,
  work folders only) and `hw/kicad/gen/rq_attrib.py` (RQ findings per producer, read from a gate JSON and the board text, no
  pcbnew). `run_pcb.sh` tags after the ring, both router imports, the stitcher and the clean-up; `run_finish.sh` strips the
  groups before the finishing passes, so the stored board never holds one.
- Tests (red first where code did not exist yet): `test_rq_attrib.py` (3), `test_prod_tags.py` (pcbnew: tag then strip; wiring of
  `run_pcb.sh` and `run_finish.sh`), `test_stored_board.py::StoredBoardText::test_no_producer_group_is_stored`.
  `hw/kicad/tests` on the host (KiCad 10, `build/venv-golden`): 750 passed, 1 skipped (Freerouting jar).
- Not run yet: the A2 measurement on a new four-layer run with these tags (next); `run_pcb.sh` end to end with the tags.
- Probe observation (frozen d85171f, `RING=0`, batch 1 of 6, still running, evidence only, not the S4 trial): run 6 ended with 0
  unconnected items, 6 `starved_thermal`, DEV-004's 4 + 1 and 1 `silk_overlap`; run 5: 2 unconnected, 2 `starved_thermal`; run 4:
  23 unconnected and 14 `item_on_disabled_layer` (copper on an inner layer of a two-layer board: a tool without a two-layer mode,
  plan S3 item 8). No `*-2l` waiver profile exists, so every run exits 1 as expected.

## Plan 22 S0 item 8: golden record `build/golden-22-s0` (2026-12-08)
- Recorded from a frozen worktree of 2a22086 (S0 complete, before the S1 rules), host, `build/venv-golden`; 44 items.
  Compared with `build/golden-21-s2` (plan 21 S2): 39 EQUAL, 5 DIFF, all explained: the gate line (19 → 17 failing rules:
  SQ-07 now waived by DEV-011, SQ-09 passes with BUTTON exposed) and the test counts and ids (hardware 736 → 742 passed,
  scripts 957 → 1017 passed; the new ids are the S0 and plan 21 S3 test files).
- Counts restated from this record: gate 17 rules fail, 0 not run, 8 pass (of 25; SQ-19, DQ-07 do not exist in this tree);
  failing (17): SQ-01 133, SQ-02 83, SQ-03 2, SQ-04 3, SQ-05 133, SQ-08 1, RQ-01 7, RQ-02 56, RQ-03 28, RQ-04 4, RQ-05 3,
  RQ-06 3, DQ-01 33, DQ-02 6, DQ-03 3, DQ-05 3, DQ-06 1 (the first version of this line left out SQ-08 and listed a
  meaningless "ID-xx"; corrected from `build/golden-22-s0/items/ci_hw.lines.txt`, which also shows DQ-04 FAIL 604 from
  `drc_strict.py`, a separate tool). Strict DRC (DQ-04): 604 findings (silk_overlap 199, silk_over_copper 144,
  text_height 128, text_thickness 128, courtyards_overlap 4, items_not_allowed 1). ERC 0; DRC stitched-4l: 5 findings (DEV-004).
- With S1 (SQ-19 passes, DQ-07 adds 56 bottom-map findings) the stored board has 18 failing rules of 27.
- S0 is complete. Next: the A2 measurement (tagged four-layer run), then S1b (canary, owner gate G1).

## Plan 22 S1b finding: KiCad ignores a rejected rule file (2026-12-08)
- Canary item (c) of plan 12 S6, tried in the pinned container (KiCad 10.0.8; the host `kicad-cli` is 10.0.8 too): a rule
  file with a bad constraint name, and one with a syntax error, both give exit 5, no message, and a report made with the
  board's own rules. On a clean board such a run looks exactly like a clean pass, so `LOAD_PROVEN = True` would have been
  unsafe with the old `drc_strict.py`.
- Fix (checker, test first; 20 tests red before): `drc_strict.py` appends a sentinel rule (`load_sentinel`, assertion
  "false" on every footprint) to its temporary copy of the rule file. A loaded file makes KiCad report one
  `assertion_failure` per footprint; no such finding means NOT RUN, with any exit code and any other findings. Sentinel
  findings are removed before the tally and from the `--out` report (key `load_sentinel_findings`). The approved
  `strict.kicad_dru` is not changed (hash unchanged). `LOAD_PROVEN` is still False.
- Real run on the stored board (host kicad-cli 10.0.8): 604 findings, same classes as before, 139 sentinel findings removed.
  `scripts/tests` 719 passed; ruff and format clean; mypy only the 5 earlier errors.
- For the owner at G1: this goes beyond the plan text (the plan said the canary would show whether a rejected file looks
  clean; it does, so the runner now fails closed). Next: the canary items (a), (b), (d) to (g).

## Results: A2 measurement and the two-layer probe (2026-12-08)
Both are evidence for planning only. Not the S4 trial: the S3 generator fixes are missing and the criteria are not frozen.

**A2 (S1 item 4), one new four-layer run** (`~/Programming/busy-light-tools/a2-2026-12-08/`, sources = git archive of
bb27493, producer groups from `prod_tags.py`; RQ findings of the finished run attributed by `rq_attrib.py`). The assumption
was "the RQ-02 and RQ-03 findings on GND and +5V come from the stitching and ring cells". Measured:

| Rule | Total | ring (`pcb_ring.py`) | router | stitch | fix |
|------|-------|----------------------|--------|--------|-----|
| RQ-02 (45 degree grid) | 24 | 18 | 6 | 0 | 0 |
| RQ-03 (acute corners) | 26 | 16 | 8 | 2 | 0 |
| RQ-04 (collinear fragments) | 13 | 5 | 6 | 1 | 1 |
| RQ-01 (width steps) | 8 | 0 | 8 | 0 | 0 |

So the ring cells cause 34 of the 50 RQ-02 and RQ-03 findings, the router 14 and the stitcher only 2. A2 is half right:
S3 item 3 should put the octilinear work into `pcb_ring.py` first and rely on the DSN `snap_angle` for the router; the
stitcher change matters little. RQ-05 (1) and RQ-06 (3) carry no location, so they are not attributed.

**Two-layer probe, 12 runs** (`~/Programming/busy-light-tools/twolayer-2026-12-08/`, frozen d85171f, `RING=0`, 2 batches of 6,
seed offsets 0 and 96, pinned jar, KiCad 10.0.8 container):
- 0 unconnected items in 2 of 12 runs (`r0_0` run 6, `r0_96` run 2); 1 or 2 in 6 more; the rest 6 to 74.
- Every run has 2 to 6 `starved_thermal` errors (GND thermal relief on two layers: a design finding the four-layer
  board never shows), DEV-004's 4 + 1, and 0 to 4 `silk_overlap`.
- Runs with many unconnected items also show `track_dangling` and `item_on_disabled_layer` (14 to 57): some tool puts
  copper on an inner layer of a two-layer board. This is the missing two-layer mode of plan S3 item 8.
- The power check says FAIL in all 12 runs (6 to 11 items). Not a result: `pcb_power_check.py` models In1/In2 planes.
- The first `RING=1` start never ran: no `java` in the container (Java 25 path missing; Java 27 used) and, separately,
  the ring cells leave +5V to an In2 plane, which two layers do not have (finding B2 of the readiness review).
Reading: two layers can reach full connectivity with today's tools, but `starved_thermal` and the missing two-layer checks
are open. The S4 trial decides, with the frozen criteria.
