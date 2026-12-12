# 20 -- One board, version-free names (design doc)

- **Status:** **Done** (owner, Ben Spoor, 2026-12-08, after the report `docs/verification/reports/plan-20-refactor.md` and green CI on 8bc0055; recorded by the assistant). Was **Approved** (owner, Ben Spoor, 2026-12-07, "Approve as written", with Q1 to Q6 answered as recommended; decisions D18 to D24 in `docs/journal/2026-12-07-plan-20-names-one-board.md`; recorded by the assistant). Text: Draft 5 (Draft 4 had readiness GO, RV-029; Draft 5 adds the 10 non-blocking points, section 9).
- **Date:** 2026-12-07  **Owner:** Ben Spoor
- **Area:** project (names, CI steps, the golden-output tool, a repository lint, process s.9); hw (generator, check and test code; the layout-check report); mech (analysis code). Not sw (section 1, out of scope).
- **Requirements addressed:**
  - the process `docs/process/README.md` s.9 naming rule, added by this plan in S0 and approved with it (text in section 4.5). It writes down the owner rule of 2026-12-07: "no version naming in files, rely on the VCS, one mainline" (D8 and D9 in `docs/journal/2026-12-07-plan-18-gates-and-v0.md`);
  - HW-009 (Approved) amendment criteria (3) and (4), which S2 must keep meeting (section 4.4).
  - RV-027 B1, in part: B1 found the product board named as a spike. Its suggested fix, a revision letter in file names, is replaced by D8: the revision comes from the git tag.
- **Decisions used:** owner decisions D10 to D17 of 2026-12-07 (section 1); ADR-0027 (Accepted: the round 58.5 mm board); ADR-0028 (the revision-8 changes of plan 11). No new ADR: each step is a reversible refactor of tooling (`git revert`). The rule it applies is the owner's.
- **EGM review record:** RV-029 (`docs/reviews/RV-029-plan-20-goldfish.md`)
- **Part of:** plan 18 part 2. Decision D10 splits part 2 into small plans, and this is the first. It takes over plan 18 S8 (remove the `r58` profile) and the D9 renames. Plan 18 S3 to S7 (the gates) get their own plans later.

## 1. Problem definition

The tools still carry two board profiles and two switches. Many live names carry version labels.

- **Profile `r58`** is the board before revision 8, with the current gate. No stored board uses it. CI still runs the hardware suite twice (the second time with `P1_PROFILE=r58`). The generators keep two sets of constants.
- **Profile `r58r8`** is the stored board. The profile machinery exists only to choose between the two:
  - `P1_PROFILE`, `mech_outline.PROFILES`, `prof()`;
  - 89 functions and lambdas with a board-profile parameter (AST count, section 2);
  - the `require_profile` guard and the `"profile"` key of `placement.json`;
  - `fab_check --profile`;
  - `board_profile` in the hwq policy.
- **Switch `P1=1`** selects one-sided placement. `pcb_full.build` raises without it (`pcb_full.py:617`), so it is always on.
- **Version labels in names:**
  - file names (`fab_p1.sh`, `test_rev8_counts.py`, `p1-pcb-top3d.png`, ...);
  - identifiers (`REV8`, `_PIN_TIES_R58R8`, `P1_TAB_CAP_MM`, `R58Profile`, `BoardP1`, ...);
  - CI artefacts (`p1-fab`).

Owner decisions of 2026-12-07 (journal `docs/journal/2026-12-07-plan-20-names-one-board.md`):

| # | Question | Answer |
|---|----------|--------|
| D10 | Structure of plan 18 part 2 | Small separate plans, each with its own goldfish review |
| D11 | Which first | Renames and the profile removal (this plan) |
| D12 | What replaces the profile key `r58r8` | No profile at all: the key, the switch and the guard go |
| D13 | Historical records with version names | Keep their names |
| D14 | Reach of the rule inside live files | File names, identifiers, string literals, CI artefact names, live-document wording; a code comment that explains history cites the plan or ADR without the version label |
| D15 | Board text (`busy-light P1 <commit>` on B.SilkS; title block "spike, exploratory") | A later identity plan; the board files stay byte-identical |
| D16 | Approved HW amendments that say "under profile `r58r8`" | Text not changed; this plan records that it now means the board |
| D17 | `button_zone.py`, its test and the 46 mm fixture | Keep as the evidence of ADR-0026; rename the fixture only |

**Plan 18 S8 overturned in part.** Plan 18 S8, as resolved under RV-028, did two things:
- it kept a guard that accepts only `r58r8`;
- it made a set `P1_PROFILE` exit 2.

D12 removes the guard. This plan keeps the exit 2 for a set `P1_PROFILE`, because old commands in historical reports set it (Q2). The guard needs no replacement in the fab flow: `scripts/panel_tabs.py` already refuses a board whose Edge.Cuts radius is not 29.25 ± 0.5 mm (`panel_tabs.py:73-74,144-146`), and `fab_p1.sh` runs it as a gate (line 130). Plan 20 ties that constant to `mech_outline.R_PCB` by a test (Q3). S0 adds a dated note to plan 18.

**Out of scope:**
- The stored board files: `*.kicad_pcb`, `*.kicad_sch`, `*.kicad_dru`, `*.kicad_pro` and `busy_light.placement.json` (D15). The `spike_*` DRU rule names belong to plan 19, which is reserved and not yet written.
- The gates of plan 18 S3 to S7.
- Any requirement, ADR, test-case, risk, regulatory or standards text. Old paths in these texts resolve through the path map.
- `sw/` (comments in `sw/app/boards/*.overlay` say "P1 board"; a follow-up, because a `sw/` change needs its own trace).
- The word "spike" where it names a stage.

## 2. Facts and assumptions

Counts at a22c518. Each count is reproducible with the command given.

| Item | Command | Value |
|------|---------|-------|
| Functions with a parameter whose name contains `profile` | `python3 -I scripts/profile_scope.py --all` (new in S0; AST) | 94 (functions and lambdas), of which 89 are board-profile (including the lambda `test_pcb_check_stitch.py:302`) and 5 are the F3 meanings |
| Hardware tests collected | `cd hw/kicad && pytest --collect-only -q tests` | 778 |
| Tests marked `r58` / `r58r8` | `pytest --collect-only -q -m r58` / `-m r58r8` | 19 / 50 |
| Unmarked hardware test files that pass `"r58"` or read `full-r58.net` | `git grep -lE '"r58"\|full-r58\.net' -- hw/kicad/tests` | listed in the S1 disposition report |
| Findings of the version-name lint before S3 | `python3 -I scripts/check_version_names.py` (new in S3) | recorded in S3 |

Facts:
- **F1** `mech_outline.PROFILES["r58r8"]` is `dataclasses.replace(_R58, sw1_court=B3U_COURT_MM)` (`mech_outline.py:258`). The board geometry is the `r58` record plus the SW1 courtyard.
- **F2** The default of `P1_PROFILE` is `r58r8` everywhere it is read (`mech_outline.py:263`, `pcb_rules.py:222`, `fab_p1.sh:30-34`). Every stored output was made under `r58r8` and `P1=1`.
- **F3** "Profile" has other meanings. This plan keeps all of them, and `profile_scope.py` lists them by name:
  - strict-DRC allowance profiles: `pcb_fix.auto(..., profile="stitched-4l")`, `pcb_pick.strict_fails(..., profile=)`, `scripts/hwq/drc_strict._load_allowance(path, profile)`, `kicad_strict.allowed_for(profile_entry, ...)`, `scripts/hwq/rules_dq.dq05_waiver_ratchet(..., profile)`, `gate.py --drc-profile`;
  - the experimental `SPIKE_PROFILE` switch (`pcb_rules.py:48`, `run_in_kicad.sh:27`);
  - `housing_params.HousingProfile` (only `PROFILE_R58` goes).
- **F4** "P1" has other meanings. They stay, and the lint either does not match them or allow-lists them:
  - process option P1 of ADR-0011 (a controlled text, outside the lint scope);
  - the plunger placeholder P1 of plan 17 (`mech/analysis/housing_params.py:148`, `mech/freecad/button_geometry.py:11`, `mech/analysis/test_button_disc.py:228`);
  - a point `p1` in geometry code (`p0, p1 = ...`, "segment p0-p1", `mech_outline.py:136`);
  - `patch -p1` (`scripts/run_mutants.sh:121`, `scripts/tests/test_run_mutants.py:69`);
  - a string `"p1"` used as a test name (`test_place_table.py:26`);
  - the net name `"P1"` in `scripts/tests/test_hwq_rules_pcb.py:259,263`.
- **F5** The stored `hw/kicad/board/busy_light.placement.json` holds `"p1": true` and `"profile": "r58r8"` (lines 265-266):
  - it is written by `pcb_full.build` (`placement_info`, `pcb_full.py:819-822`);
  - it is read by `pcb_rules.placement_profile` and `scripts/fab_p1.sh:30-34`;
  - it is part of the stored generation record (`store_board.sh:16`, `run_meta.json`), so this plan does not edit it (out of scope). The next store, by a later plan, writes it without the two keys.
- **F6** hwq DQ-06 (`scripts/hwq/rules_dq.py:107-147`) uses `policy.layers.board_profile` in two finding messages and in one search: the two-layer evidence must name it. The policy has `"two_layer_evidence": null`, so today DQ-06 reports "no stored two-layer trial for profile r58r8". That line is in the golden `ci_hw.lines`. The policy file is owner-controlled (`busy-light-p1.json:2`: "PROVISIONAL ... An assistant does not edit it"). It also has a top-level `"board"` description that names P1 and `r58r8` (line 4).
- **F7** `scripts/golden_hw.py`:
  - stores only SHA-256 digests (`golden.json`);
  - normalises text at record time (`NORMALISE`);
  - sets `P1=1` and `P1_PROFILE=r58r8` (lines 154, 162, 169);
  - passes `profile='r58r8'` to `write_dru` (line 161);
  - reads `tests/data/full-r58r8.net` (line 152);
  - runs the hardware suite with `-m "not r58"` (line 184).

  It does not run the fab flow, `ci_mech.sh`, `pcb_layout_check`, `pcb_power_check`, `fab_check` or `hw/sim/scripts`.
- **F8** `scripts/fab_p1.sh` reads the profile at lines 30-34 and passes `--profile "$board_profile"` to `fab_check.py` at line 179 (`fab_check.py:6,420,610,631`, `run_checks` at 412).
- **F9** `pcb_layout_check.build_document` runs the copper checks `strip` and `vias` only `if profile == "r58r8"` (`pcb_layout_check.py:246-260`). This is HW-009 amendment criterion (3).

  Criterion (4) says: "the board file profile is named in the report, so that a result cannot be read for another revision" (`docs/requirements/hw.md:137`).
- **F10** `ilim_steps.py` has no `r58` token. The comment at `power_budget.py:43` is reworded in S3. The `r58`-marked test at `test_ilim_steps.py:179` asserts the gate-era `R_ILIM2`, `R_ILIM3` and switch values. The board has none of these (`test_layout_full_r58r8.py:87`), so it is an r58 fact. `ilim_steps.candidate_p1()` is the plan 08 trim T1 resistor set; it becomes `candidate_trim_t1()`.
- **F11** `P1_DIAM` is read by no code. Only `run_in_kicad.sh:28` passes it.
- **F12** The fab-release `test` job did not set `safe.directory`, so `test_s2_leftovers.py` failed on `git ls-files` (run 47822689328). It is fixed in the working tree (`fab-release.yml` sets it first in the `test` job; `test_fab_release_workflow.py` asserts it for both container jobs; one CHANGELOG bullet) and is committed as its own commit before S0 (S0 item 0). Every lint test of this plan relies on that fix.
- **F13** `fab-release.yml:20-21` triggers pull requests on `scripts/fab_*` and `scripts/panel_*`; these globs do not match `scripts/fab.sh` or `scripts/panel.json`.

Assumptions (to be challenged):
- **A1** Removing the `r58` branches changes no output of the board flow, because every output is made under `r58r8` (F2). *Verified per step by the S0 golden tool, which covers every changed module (section 4.3).*
- **A2** The generic assertions of the deleted test files hold for the board. The expected value for the board comes from a source: a requirement, an ADR, a named constant, or a datasheet record. *Checked test by test in S1a. The ported tests land before the deletion and must pass on the unchanged code.*
- **A3** Nobody outside this repository runs the tools. *A set `P1_PROFILE` exits 2 (Q2). `P1` is ignored, because it was always 1.*

## 3. Alternatives considered

| Option | For | Against |
|--------|-----|---------|
| **A. Tool first (S0), ports first (S1a), then delete `r58` (S1b), remove the machinery (S2), rename (S3) (chosen)** | Each diff has one purpose. The golden tool is frozen before anything changes, so every compare uses one tool. Ported tests are proven on unchanged code. | Five commits |
| B. One step | One commit | A difference cannot be traced to a cause, and the review surface is the whole plan. This is how plan 18 failed readiness three times. |
| C. Keep a profile key under a plain name (`round58`) and the guard | Keeps the wrong-board guard | Rejected by the owner (D12). The existing radius check of `panel_tabs.py` gives the protection in the fab flow with no name. |
| D. Do nothing | No work | Violates the owner rule. The suite runs twice. The `r58` code is dead weight in every later plan. |

The version-name check is a repository lint run as a root pytest test (chosen), not a new CI job. The CI job structure belongs to the later gate plans.

## 4. Technical plan

### 4.1 End state
- One board geometry: `mech_outline` holds module-level constants (the values of `PROFILES["r58r8"]`). There is no `Profile` record, `PROFILES`, `prof()` or `P1_PROFILE` read; a set `P1_PROFILE` exits 2 (Q2).
- No function has a board-profile parameter. `profile_scope.py` lists only the F3 functions, and a test asserts this.
- `pcb_full.build` always places one-sided. `p1_enabled` is gone, and the `P1` variable is ignored.
- `pcb_full` writes no `"profile"` and no `"p1"` key. No tool reads either.
- The layout-check report names the board by repository path, SHA-256 of the `.kicad_pcb` and `git describe` (HW-009 (4), section 4.4). The copper checks always run (HW-009 (3)).
- The fab flow refuses a board of another radius through the existing `panel_tabs.py` check, whose constant a test ties to `mech_outline.R_PCB` (Q3, section 4.4).
- Every live file name, and every identifier and string in the linted content, is free of the version labels of section 4.2. The only exceptions are the allow-listed lines.
- CI runs the hardware suite once.

### 4.2 The version-name lint
`scripts/check_version_names.py`:
- signature `main(argv: list[str] | None = None) -> int`;
- output `path:line: VN-nn message`;
- exit 0 clean, 1 findings, 2 usage error or no git (a message, never a silent pass).

**Path scope (VN-01):** the paths of all tracked files, minus these paths:
- the historical folders `docs/journal/`, `docs/reviews/`, `docs/verification/reports/` (except `images/`), `docs/plans/`;
- the controlled folders `docs/requirements/`, `docs/decisions/`, `docs/risk/`;
- `hw/kicad/tests/data/`.

**Content scope (VN-02 to VN-05):** these tracked text files:
- `*.py *.sh *.yml *.yaml *.toml *.json *.txt` under `scripts/`, `hw/kicad/gen/`, `hw/kicad/sim/`, `hw/kicad/tests/` (without `data/`), `hw/sim/scripts/`, `mech/` and `.github/`;
- the root `*.toml`;
- `README.md`, `hw/kicad/README.md`, `hw/kicad/board/README.md`, `mech/analysis/README.md`;
- `.claude/skills/**/*.md`.

Not in the content scope:
- `docs/**`: controlled texts and dated records; their paths resolve through the path map;
- `hw/evidence/**`: evidence records that cite historical paths;
- `sw/` (out of scope);
- the owner-only files `scripts/fab_owner_waivers.txt`, `scripts/fab_missing_lcsc.txt` and `scripts/hwq/policy/*.json` (F6).

Binary files (a NUL byte in the first 8 KiB) are skipped. Generated lock files (`**/package-lock.json`, `**/*.lock`) are outside the content scope: a regenerated hash can contain any label (`scripts/diagrams/package-lock.json:1866,3876` match VN-02 today).

Before matching, the lint removes every `git show <sha>:<path>` span from a line, because that path names a file at an old commit.

Rules: case-sensitive regular expressions in `scripts/version_names.toml`, so the lint source names no token.

| Rule | Label | Pattern |
|------|-------|---------|
| VN-02 | P1 as the board stage | `(?<![A-Z0-9])P1(?![0-9a-z])` (P1, `P1_TAB`, `BoardP1`, `P1Switch`) and `(?<![A-Za-z0-9])p1(?=[_-][a-z])\|(?<=[a-z][_-])p1(?![A-Za-z0-9])` (`fab_p1`, `p1_enabled`, `p1-fab`; not `p0-p1`, not `-p1`, not a lone `p1`) |
| VN-03 | revision label | `(?i)(?<![a-z0-9])rev ?8(?![0-9])\|(?<![a-z0-9])revision[- ]8(?![0-9]\|\.[0-9])` (`rev8`, `REV8`, `_REV8_`, `X_REV8`, `test_rev8_counts`, `test_testpoints_rev8`, `revision 8`, `revision-8`; not `prev8`, not `revision 8.1`; "revision 8." at the end of a sentence is a finding). `\b` is not used, because `_` is a word character. |
| VN-04 | profile names | `(?<![A-Z0-9])R(58\|46)(R8)?(?![0-9a-z])\|(?<![A-Za-z0-9])r(58\|46)(r8)?(?![0-9a-z])` (`R58Profile`, `InsideMaskR58`, `_R58R8`, `u9_pose_r58`, `r58r8`) |
| VN-05 | the S2 names (from `test_s2_leftovers.py`, which goes) | `hw/kicad/v0`, `busy_light_v0`, `store_v0`, `hw-v0-drc`, `spike-gate`, `busy_light_spike`, `store_p1` |

The lint covers these listed labels only. A new label (for example `rev9` or `P2`) is added to the TOML when it is first seen. The s.9 rule forbids new labels; the lint does not prove their absence.

**Allow list** `scripts/version-names-allow.txt`:
- format: `<path glob><TAB><regex matched against the line><TAB><reason>`;
- an entry that matches no finding is a finding itself (VN-00), so the list cannot go stale;
- it is seeded in S3, with every line given a reason:
  - the F4 lines;
  - the board-content writer in `pcb_finish.py` (`busy-light P1`, D15) and its tests;
  - the `P1_PROFILE` refusal (Q2) and its test;
  - `scripts/golden_hw.py` and `scripts/tests/test_golden_hw.py` as whole files (frozen tool and its fixtures: legacy environment, normalisation pairs, the item `pytest.ids.hw-r58`, the marker check);
  - `hw/kicad/board/README.md:8` (a link to the historical report `p1-board.md` and "Revision 8" in its history sentence);
  - the Q5-held lines without `board_profile` (`test_hwq_rules_dq.py:179-194`, `test_hwq_gate.py:59`), each by line regex;
  - `ref_closure.py` and its test;
  - the path table in `hw/kicad/README.md`;
  - `docs/verification/p1-bring-up-procedure.md` (VN-01; kept as a historical draft, Q6);
  - the lint's own tests and configuration.

**Tests:**
- `scripts/tests/test_check_version_names.py`:
  - per rule, one fixture that passes and one that fails;
  - the F4 non-matches (`p0, p1 = seg`, `segment p0-p1`, `patch -p1`, `write(t, "p1", ...)`, a designator `R4`, a sha512 hash with `wP1X` inside it in a lock file, which is outside the scope);
  - the F4 lines that VN-02 does match and the allow list must cover: the plunger "P1" lines and the net `"P1"` (`test_hwq_rules_pcb.py:259,263,267`): a fixture with the line and its allow entry passes, and without the entry fails;
  - each rule pattern is compiled on its own (`re.compile` per pattern, never joined), so an inline `(?i)` is always at the start of its pattern;
  - the CamelCase positives (`R58Profile`, `InsideMaskR58`, `BoardP1`, `P1Switch`);
  - `git show 0f999ea:hw/kicad/spike-gate/x` passes;
  - an allow entry that is used passes, and a stale one is a finding;
  - a binary file is skipped;
  - no git gives exit 2;
  - the exit codes.
- `scripts/tests/test_version_names_repo.py`: the repository has 0 findings. It replaces `scripts/tests/test_s2_leftovers.py` and carries over that file's `git show` case. Its coverage is different, not wider: the old test scanned every tracked text file outside a list, for the S2 names only. The new lint scans file paths everywhere and content only in the content scope, for all labels. `docs/**` content (outside `docs/plans/` and the historical folders) is no longer scanned for the S2 names; those names were removed there by plan 18 S2.

A VN-01 finding has the path as its "line", so an allow entry for a path is `<path glob><TAB><regex on the path><TAB><reason>`.

**Q5 not yet answered:** until the owner edits the policy, `scripts/hwq/policy/busy-light-p1.json` keeps its name. It gets allow entries, each with the reason "owner file, Q5":
- the path itself (VN-01);
- `*` with the regex `busy-light-p1\.json` (the references in `ci_hw.sh:73`, `test_ci_hw_script.py:115`, `test_hwq_policy_r58r8.py:15`, `test_hwq_policy.py:13`);
- `scripts/tests/test_hwq_policy_r58r8.py` (VN-01 path and the `board_profile == "r58r8"` assertion at line 34);
- `scripts/tests/hwq_fixtures.py`, `scripts/tests/test_hwq_rules_dq.py`, `scripts/tests/test_hwq_gate.py`, `scripts/tests/test_hwq_policy.py` with the regex `board_profile`: the hwq fixtures with `"board_profile": "r58"` (`hwq_fixtures.py:294`, `test_hwq_rules_dq.py:172`, `test_hwq_gate.py:59,64`, `test_hwq_policy.py:27`) test the DQ-06 logic on a key, not the board; their disposition is "Q5-held": they stay until the Q5 follow-up commit changes the key.

The entries turn stale (VN-00) when the Q5 follow-up commit lands, and are then deleted.

### 4.3 The golden tool (S0) and what it covers
`scripts/golden_hw.py` is extended once in S0. It is then frozen until S3 is done, so that every record of this plan is made by one tool.

- **Forward compatibility:**
  - It always sets `P1=1` and `P1_PROFILE=r58r8` in its run environment. They are built from parts and allow-listed.

    They are needed by the trees before S2. After S2, `P1` is ignored. `P1_PROFILE` would make the S2 tools exit 2 (Q2), so the tool sets it only when `mech_outline` still defines `PROFILES` (checked with `ast` on the tree's source).
  - It calls `write_dru` with `profile='r58r8'` only when the tree's `write_dru` has that parameter (checked with `ast`).
  - It opens the netlist as `tests/data/board.net` or `tests/data/full-r58r8.net`, whichever exists.
  - It strips the top-level keys `"p1"` and `"profile"` from every placement JSON before hashing.
  - `NORMALISE` gets the file renames of the S3 rename table (section 5 S3 item 2), which is fixed in this plan: paths, the policy name, the netlist name and the artefact names. Identifier and test-function renames are not in `NORMALISE`, because they come from the S3 lint output. Test ids are mapped by a file instead (next item).
- **Test ids by map file:** `compare <a> <b> --id-map <tsv>` reads a committed map, one line per test id and item: `<item><TAB><old id><TAB><new id>`, `<item><TAB><old id><TAB>-` for a removed id, or `<item><TAB>-<TAB><new id>` for an added id, where `<item>` is the golden item (`pytest.ids.root`, `pytest.ids.hw`, `pytest.ids.hw-r58`). For each item it applies that item's lines to the ids of `<a>` and requires the result to equal the ids of `<b>`; any id that is not explained is a DIFF. An item that exists in `<a>` but not in `<b>` must have every one of its ids as a `-` line of that item (so the whole `pytest.ids.hw-r58` item is listed as removed in S1b); an item only in `<b>` must have every id as an added line. Each step writes its map (`docs/verification/reports/plan-20/<step>-ids.tsv`) from its disposition table and its renames. The map is the evidence, and the tool does not change after S0.
- **Ids of both profiles:** S0 to S1a record the hardware ids twice: `pytest.ids.hw` (the default run, `-m "not r58"`) and `pytest.ids.hw-r58` (`P1_PROFILE=r58`, `-m "not r58r8"`, as the second CI step). The tool runs the second only when the tree still has the `r58` marker in `pyproject.toml`, so the 19 `r58` ids are recorded before S1b removes them.
- **Environment and NOT RUN:** `record` runs in one Python: this host's Python 3.14 with pcbnew 10.0.8 (system site packages), in a venv (`build/venv-golden`, `--system-site-packages`) with pytest, kikit 1.8.1 and the hw and dev dependency groups, installed by version because the hashed pins are for CPython 3.13 (as in the plan 18 fab check). FreeCAD is the `freecad` command that `ci_mech.sh` calls (`/usr/bin/freecad` on this host). `NORMALISE` is applied to the text items, never to the `pytest.ids.*` items: test ids are mapped only by the id map. In the skip reasons, the `file:line` part is replaced by the file name, because S1a shifts line numbers. An item whose tool is missing is recorded as `NOT RUN (<tool>)`; `compare` treats two NOT RUN items as NOT RUN (listed in the step report, never EQUAL), and a NOT RUN against a value as a DIFF.
- **Text, not only hashes:** for each item, it writes the normalised text next to the digest (`<dir>/items/<item>.txt`). `compare` prints a unified diff of each differing item, so an expected difference can be read and checked.
- **Coverage:** new items, so that every module that S1 and S2 change has a recorded output.

  | Item | Module covered |
  |------|----------------|
  | `layout_check.json` | `pcb_layout_check.py` on the stored board, with the volatile fields (board sha, `git describe`, run time) normalised |
  | `layout_rules.txt` | `pcb_layout_check.all_rules()`, `pcb_full.layout_rules()`, `pcb_full.input_path_rules()` |
  | `pcb_rules.txt` | `pin_ties`, `blocks`, `multi_via`, `twins`, `net_weight`, `star`, `silk_waiver_refs` |
  | `power_cases.txt` | `pcb_power_check.cases()` and the check on the stored board |
  | `led_cells.txt` | `led_cells.cell_refs`, `chain_order`, `cap_assignment` |
  | `fab_check.txt` | `fab_check.ilim_values()`, `must_place()` |
  | `dc_bias.txt` | `hw/sim/scripts/dc_bias_caps.py` output |
  | `power_budget.json` | `hw/sim/scripts/power_budget.py` output |
  | `ci_mech.txt` | the full standard output of `scripts/ci_mech.sh`, with absolute paths, times and durations normalised (FreeCAD is the `freecad` command, `/usr/bin/freecad` on this host) |
  | `fab/` | `scripts/fab_p1.sh` (or `fab.sh`) on the board: `fab_check.txt` (lines with the date, the commit or an absolute path normalised), `jlcpcb_bom.csv`, `jlcpcb_cpl.csv`. Not `manifest.json`: it holds the hashes of package files that change with the date (`fab_check.py:34-36`). |
  | `pytest.ids.*` | `pytest --collect-only -q` node ids per suite; the skip reasons come from the existing counting run, now run with `-rs` |

  Kept from today: the stored files, `layout_full`, `pcb_full.build`, `write_dru`, `pcb_finish`, and `ci_hw.lines`.

  **Not covered by a golden item** (verified by their unit tests only, which run in every step): `pcb_fix`, `pcb_stitch`, the `pcb_ring` entry point, `rev8_room` (later `proximity_room`) and `pcb_quality.placement_metrics`. A1 therefore holds for the covered modules only; for these five the evidence is the unchanged pass of their tests.
- **Identity:** each record holds the commit (`git describe --always --dirty`), `kicad-cli version`, and the Python and pytest versions.
- Tests in `scripts/tests/test_golden_hw.py` cover:
  - the key stripping;
  - the netlist fallback;
  - the parameter and `PROFILES` detection (on two small fixture trees);
  - the text items;
  - the diff output;
  - the id map (removed, added, renamed, and an unexplained id is a DIFF);
  - NOT RUN on one side and on both sides.

### 4.4 HW-009 criteria and the wrong-board risk after the profile is gone
- **Criterion (4)** "the board file profile is named in the report, so that a result cannot be read for another revision". With no profile, the report names the board itself. `pcb_layout_check.build_document(board, rules, board_path: Path | None)` (the `profile` parameter is replaced) writes `board` (the repository-relative path of `board_path`), `board_sha256` (of that file) and `revision` (`git describe --always --dirty`, or `"unknown"` when git fails, as `pcb_finish.board_id` does at lines 165-175; the CI hardware job has no `safe.directory`). With `board_path=None`, as in the unit tests that pass `pcbnew.BOARD()`, the three fields are `null`. `main()` passes the board path of its argument. These identify the board more exactly than a profile name did. The owner confirms this reading (Q4). `test_pcb_layout_check.py` asserts the three fields.
- **Criterion (3)**: the copper checks run on every board, unconditionally. The test at `test_pcb_layout_check.py:278` passed `"r58"` to show that no copper checks run, so it is an r58 fact and is deleted. A new test asserts that `copper` is always present.
- **Wrong board.** With the guard gone, the profile no longer stops a tool from reading another board. In the fab flow, where a wrong board costs money, `scripts/panel_tabs.py` already refuses a board whose Edge.Cuts radius differs from `RADIUS_R58 = 29.25` by more than 0.5 mm (`panel_tabs.py:73-74,144-146`; tested in `test_panel_tabs.py:136-146`), and `fab_p1.sh` runs it as a gate (line 130). The 46 mm fixture (radius 23) fails it. Recommended (Q3): keep that as the name-free check, and add `test_panel_tabs.py::test_the_board_radius_is_the_mech_outline_radius`, which loads `mech_outline` by path and asserts `RADIUS_R58 == mech_outline.R_PCB` (S2). The constant is renamed by the S3 lint (`BOARD_RADIUS_MM`). No new check is added to `fab_check`.

### 4.5 Process s.9 naming rule (added in S0, approved with this plan)
Text to add to `docs/process/README.md` s.9:

> **Names.** File names, identifiers, string literals and CI artefact names carry no version or revision labels (for example P1, rev8, r58). Versions are git tags on the one mainline. The release folders `hw/fabrication/<rev>/` and `mech/exports/<rev>/` take the git tag of the release as their name, so they follow this rule. Historical records (journal, reviews, reports, plans) keep the names they were written with. `scripts/check_version_names.py` checks the listed labels; a new label is added to its list when it is first seen.

### 4.6 NFRs
- **Auditability:** each step appends a section to `docs/verification/reports/plan-20-refactor.md` (committed):
  - the commit, the tool versions, and the golden compare summary with each expected diff;
  - the test-id diff: removed ids with their disposition, added ids with their source, and renamed ids through the map;
  - the `profile_scope.py` and lint counts, and the `ref_closure.py` output.

  This follows verification-strategy §Evidence.
- **Testability:** no test leaves without a recorded disposition. Ported tests land before the deletion (S1a).
- **Resources:** the hardware CI step runs once. S1b records the CI duration of the `hardware` job before and after (from the run log). The ported board build shares the module fixture of `test_pcb_board.py`, so CI gains no second annealing build.
- **Safety, security, regulatory:** the board, the firmware, the requirements and the regulatory records do not change. A wrong-board check is added (Q3). The `regulatory-check` skill is run on the plan before approval, and its result goes in RV-029.

## 5. Detailed implementation plan

Each step is one commit, on the current branch: `refactor(hw): ... (plan 20 Sn; process s.9)`, plus `HW-009` in S2. Each step adds its own CHANGELOG bullet at the top of `[Unreleased]`, in the form of the existing recent bullets (`- Removed: ...` for removals, `- Changed: ...` otherwise, with the date and the plan step). Golden records go to `build/golden-20-<step>` (not committed); the step report is committed.

**Common disposition rule** for every test hit in S1a, S1b and S2. A test that names `r58`, the profile mechanism or `P1` gets exactly one of these:
- **port**: the same property on the board, with the old assertion, the new assertion and the source of the expected value. A value read from a fresh run is not a source.
- **covered**: a named existing test asserts it, with the asserting line quoted.
- **r58 fact**: the property exists only on the old board.
- **mechanism**: the test tests the profile or switch mechanism itself.

The table is in the step report. The pass criterion of each step is that the set difference of the `pytest.ids` equals the table.

### S0 Tooling and baseline (no product code changes)
0. Precondition: the F12 fix (`fab-release.yml`, `test_fab_release_workflow.py`, its `CHANGELOG.md` bullet) is committed before S0, as its own commit. The plan 20 documents (this plan, RV-029, the journal, and the compliance-matrix section F28 to F30) are committed with S0. The line numbers of `fab-release.yml` in this plan are those of that commit; the steps below name its lines by content as well.
1. Write `scripts/golden_hw.py` per section 4.3, with its tests.
2. Write `scripts/profile_scope.py`:
   - signature `main(argv: list[str] | None = None) -> int`;
   - it uses `ast` on every tracked `*.py` to list each function and each lambda (multi-line signatures included) with a parameter whose name contains `profile`, and each module-level read of the environment keys `"P1_PROFILE"` or `"P1"` (a string literal used as the key of `os.environ[...]`, `os.environ.get(...)`, `os.getenv(...)` or an `env` dict passed to `subprocess`) or of the name `PROFILES`;
   - an explicit exemption list in the script: the F3 functions (section 2), the refusal function `mech_outline._refuse_p1_profile` (S2 item 2) and the test of the refusal in `test_mech_outline.py` (by test name), and the two tools themselves (`scripts/profile_scope.py`, `scripts/golden_hw.py`) and their tests. "Read" means any `Subscript` or `.get(...)`/`getenv(...)` call whose key is the string literal `"P1_PROFILE"` or `"P1"`, wherever it appears in a module (inside functions too), including the form `(os.environ if env is None else env).get("P1")` (`pcb_full.py:303`), and any dict literal with such a key;
   - options `--all` (no exemptions) and `--expect-empty` (exit 1 when the list after exemptions is not empty);
   - tests in `scripts/tests/test_profile_scope.py`: a multi-line signature, a lambda, an exempt function, a module-level read, and the exit codes.
3. Add the process s.9 text (section 4.5). Add a dated note to plan 18: "S8 and the D9 renames moved to plan 20; S8's guard is replaced by the existing radius check of `panel_tabs.py`, and the `P1_PROFILE` refusal is kept."
4. Record `build/golden-20-s0`. Start `docs/verification/reports/plan-20-refactor.md` with the baseline: counts of section 2, and the CI duration of the last green `hardware` job.

### S1a Port tests (before any deletion)
1. Find the scope:

   ```
   pytest --collect-only -q -m r58
   git grep -nE '"r58"|full-r58\.net|P1_PROFILE.{0,3}r58' -- hw/kicad/tests scripts/tests mech hw/sim/scripts
   ```

   The scope also includes the files `test_pcb_full_r58.py`, `test_layout_full_r58.py`, `test_profile_rules.py`, `test_rev8_profile.py` and `test_profile_guards.py`.
2. Apply the disposition rule to every test. Ports go into the file that will hold them:
   - the shared build: `run_build` moves from `test_pcb_full_r58.py` into the new helper module `hw/kicad/tests/board_build.py`, as `board_build.build() -> Path`. It builds the board once per test session (`functools.cache`, in a temporary folder removed at exit) without `P1_PROFILE`. `test_pcb_r58r8.py:20` imports it from there, and so does the new `test_pcb_full_build.py`. This is the one annealing build of the suite (section 4.6). The schematic helpers that `test_layout_full_r58r8.py:21` imports from `test_layout_full_r58.py` (`A2_MM`, `FRAME_MARGIN_MM`, `HAVE_KICAD_CLI`, `Schematic`, `build_sheet`, `export_netlist`, `strip_design`) move into the new helper module `hw/kicad/tests/sheet_build.py`, and both test files import them from there;
   - `test_pcb_layout_check.py:303-307` ("a missed rule alone is exit 1") passes `"r58"` only to switch the copper checks off: it is ported to a small synthetic board that passes `strip` and `vias` (no 3.3 V copper near the strip, no via to count), so the missed rule alone still gives exit 1 after S2;
   - `test_pcb_full_r58.py` generics go to `test_pcb_full_build.py` (new);
   - `test_layout_full_r58.py` generics go to `test_layout_full.py`;
   - `test_profile_rules.py` board content goes to `test_pcb_rules.py` and `test_pcb_layout_check.py`: no gate part in rules or blocks; the U8-U9, C55 and U6-J1:VBUS limits; the tie values; `twins() == ()`; `star() == {}`; `net_weight`; `silk_waiver_refs`; the copy semantics of `pin_ties`;
   - `test_layout_full_r58r8.py` gets the `SHEET` rows;
   - `test_rev8_profile.py` content goes to `test_mech_outline.py` and `test_led_cells.py`: centre radius 6.4 mm, the SW1 courtyard 4.8 x 3.3 mm, the foot-gap clearance of the centre LEDs, and the `_sw1_box` size;
   - tests that use `"r58"` only as a fixture (for example ring links, power cases, the mask, quality arcs) are ported to the board.
   - `test_fab_check.py`: its `check()` helper defaults to `profile="r58"` (line 130), and `PARTS`/`BOM_ROWS` hold the r58 `R_ILIM2`/`R_ILIM3`. Its tests are ported to the board's parts and `profile="r58r8"` (the parameter goes in S2).
3. Every new test passes on the unchanged code, in both CI steps: a port of content that exists only under `r58r8` (for example `pin_ties`, `blocks`, the SW1 courtyard) gets `@pytest.mark.r58r8`, so the second step (`P1_PROFILE=r58 -m "not r58r8"`) deselects it. S2 removes the marker.
4. Verification: both CI hardware steps are run on the S1a tree, `cd hw/kicad && GATE_NET=tests/data/gate.net python3 -m pytest -q -rs -m "not r58" tests` and the same with `P1_PROFILE=r58` and `-m "not r58r8"`, and both pass; then the golden compare S0 to S1a with `--id-map docs/verification/reports/plan-20/S1a-ids.tsv`: every item EQUAL. The map holds only added ids.

### S1b Delete the `r58` profile
1. Code scope:

   ```
   git grep -nE '\br58\b|"r58"|_R58\b|R58\b|== *"r58r8"|!= *"r58r8"|PROFILE_NAMES|SHEET\[' -- hw/kicad/gen hw/kicad/sim hw/sim/scripts mech scripts .github pyproject.toml
   ```

   Delete every `r58` record, constant, branch and table entry. A conditional on the profile name keeps its `r58r8` branch; this includes the module-level ones in `layout_full.py` (lines 124, 230, 254, 301, 332, 339-340, 350, 366, 519-525) and the `SHEET` dict, which keeps one entry. `PROFILES` keeps the one key `"r58r8"`. A constant pair `X` / `X_R58R8`: delete `X`, check with `git grep -w X` that nothing still uses it, then rename `X_R58R8` to `X`. This covers `ILIM_VALUES`, `MUST_PLACE`, `_PIN_TIES`, `_BLOCKS`, `MULTI_VIA`, `_LAYOUT_RULES` and `_INPUT_PATH_RULES`. `REV8` locals become unconditional code. `mech_outline.SW1_COURT_MM` (8.5 x 6.0, the TL3342 of the old board) stays until S2, because `_R58` uses it (`mech_outline.py:255`). `hw/evidence/README.md:191` names `full-r58.net`, deleted here: its path reference is fixed in this step.
2. Delete the tests of the S1a table marked r58 fact, and the tests whose port landed in S1a. Delete `test_layout_full_r58.py`, `test_pcb_full_r58.py` (its generics are in `test_pcb_full_build.py`, its build in `board_build.py`) and `tests/data/full-r58.net`. In `test_netlist_profiles.py`, drop the per-profile part and keep the "no typed LED references" part.
3. Configuration:
   - `pyproject.toml`: remove the `r58` marker.
   - `.github/workflows/ci.yml`: delete the step "Spike-gate tests, profile r58, the old profile" (lines 87-98) and the `-m "not r58"` filter of the step before it.
   - `fab-release.yml`, step "Spike-gate, simulation and order-package tests": delete the run line with `P1_PROFILE=r58` (line 54 after the F12 commit), the `-m "not r58"` filter of the line before it, and `pytest-spike-r58.txt` from the two summary lines.
   - `test_ci_workflow.py` and `test_fab_release_workflow.py`: assert one hardware test step.
4. `mech/analysis/check_tolerance.py`, `test_check_tolerance.py`, `test_housing_r58.py`, `hw/sim/scripts/dc_bias_caps.py` and its test: drop the `r58` cases.
5. Verification: golden compare S1a to S1b with `--id-map .../S1b-ids.tsv`: every item EQUAL (the 19 `r58` ids of `pytest.ids.hw-r58` and the deleted unmarked ids are `-` lines; the S1b tree has no `pytest.ids.hw-r58` run, so every id of that item is a `-` line of `pytest.ids.hw-r58`). `ruff check` and `ruff format --check` on the changed files under `scripts/`, `mech/` and `hw/sim/scripts/` (no new finding); `hw/kicad/gen` and `hw/kicad/tests` are in the ruff exclude list today (428 existing findings in three of the changed files), so for them the criterion is the unchanged test pass. Bringing them under ruff is a later gate plan. The hardware suite passes in the KiCad environment. The CI duration is recorded after the push.

### S2 Remove the profile machinery and the `P1` switch
1. Scope: `python3 -I scripts/profile_scope.py` (89 at a22c518, fewer after S1b) and the grep

   ```
   git grep -nE 'P1_PROFILE|require_profile|placement_profile|p1_enabled|\bprof\(|PROFILES|--profile' -- . ':!docs' ':!CHANGELOG.md' ':!scripts/profile_scope.py' ':!scripts/golden_hw.py' ':!scripts/tests/test_profile_scope.py' ':!scripts/tests/test_golden_hw.py'
   ```

   (`board_profile` is added to the pattern only when Q5 is answered). Every hit in code is removed, except the refusal of item 2. Every hit in a test gets a disposition. Known hits:
   - `pcb_quality.py:171` (`placement_profile` in `placement_metrics`);
   - `test_p1_finish_scripts.py:411`;
   - `test_pcb_full.py:219-225`;
   - `test_mech_outline.py:477-489`;
   - `test_pcb_rules.py:557-562`;
   - `test_lib_tables.py:153`;
   - `test_pcb_r58r8.py:36,65`;
   - `test_fab_check.py:122`;
   - `test_fab_p1_script.py:79`.
2. `mech_outline.py`: the fields of `PROFILES["r58r8"]` become module constants, with the values of `_R58` plus `sw1_court=B3U_COURT_MM`:

   | Field | Constant |
   |-------|----------|
   | `r_pcb`, `r_ring`, `r_out`, `t_wall`, `n_led` | `R_PCB`, `R_RING`, `R_OUT`, `T_WALL`, `N_LED` (names kept) |
   | `n_arc`, `n_ring`, `n_centre` | `N_ARC`, `N_RING`, `N_CENTRE` |
   | `arc_first_deg`, `arc_span_deg`, `centre_r` | `ARC_FIRST_DEG`, `ARC_SPAN_DEG`, `CENTRE_R` |
   | `mod_off` | `MODULE_OFFSET_MM` (not `MOD_OFF`: `MECH["MOD_OFF"]` = -4.0 is another value, `mech_outline.py:67`) |
   | `wall_foot_width`, `wall_foot_clear`, `wall_foot_r0` | `WALL_FOOT_WIDTH`, `WALL_FOOT_CLEAR`, `WALL_FOOT_R0` |
   | `cap_inward_max`, `r_move_margin` | `CAP_INWARD_MAX`, `R_MOVE_MARGIN` |
   | `sw1_court` | none: readers use `B3U_COURT_MM` |

   Before each new name is added, `git grep -w <name>` must show no other definition. Delete `Profile`, `PROFILES`, `_R58`, `_read_profile` and `prof`. Add the refusal (Q2) as `_refuse_p1_profile()`, called once at import: if `P1_PROFILE` is in the environment, it prints "P1_PROFILE is no longer read (plan 20): there is one board; unset it" to stderr and calls `sys.exit(2)`. Tested in `test_mech_outline.py` with a subprocess.
3. Every board-profile parameter is removed, and the callers drop the argument.

   `pcb_rules.py`: delete `PROFILE_NAMES`, `_check_profile`, `_active`, `DEFAULT_PROFILE`, `placement_profile`, `require_profile`, and the `profile` command of `__main__`. Delete each `require_profile(...)` call: `pcb_finish.py:188`, `pcb_fix.py:383,714,773`, `pcb_layout_check.py:267`, `pcb_power_check.py:373`, `pcb_ring.py:59`, `pcb_stitch.py:377`.
4. `pcb_full.py`: delete `p1_enabled` and the raise at line 617. `placement_info` loses `"p1"` and `"profile"`, and a test asserts that. Remove the `P1` save and restore from `netlist_path.py` and `test_pcb_ring.py`. `run_in_kicad.sh:28`: drop `-e P1 -e P1_PROFILE -e P1_DIAM` (F11).
5. `pcb_layout_check.py`: the copper checks are unconditional; the report gets `board`, `board_sha256` and `revision` (section 4.4); tests.
6. `fab_p1.sh`: delete lines 30-34 and `--profile "$board_profile"` at line 179. `fab_check.py`:
   - delete `PROFILES` (`fab_check.py:76`), `_check_profile`, the `--profile` option and the `run_checks` parameter;
   - `ilim_values()` and `must_place()` lose their parameter;
   - add a test that runs `fab_p1.sh` without `P1_PROFILE`.
7. hwq (only after Q5):
   - `policy.py`: replace `layers.board_profile` with `layers.board_file`. `board_file` is a repository path. A policy that still has `board_profile` is rejected with a message.
   - `rules_dq.py` DQ-06: search the evidence for the `board_file` path, and name it in its two messages.
   - Tests: `test_hwq_policy.py` and `test_hwq_rules_dq.py`.
   - The owner makes, or authorises, the policy file edit: the key change and the top-level description text. The step report records the old and new `policy_sha256`.
8. `pyproject.toml`: remove the `r58r8` marker and the decorators. `mech/analysis/housing_params.py`: delete `PROFILE_R58`; `check_tolerance.py` uses the module values. Update the `mech/freecad/housing.py` comments. Update the run commands in `hw/kicad/board/README.md:24`, the `--profile` text at `hw/kicad/board/README.md:59`, `hw/kicad/README.md:15-16`, and the comments that name the profile at `ci.yml:73`, `fab-release.yml:52` (line 51 before the F12 commit) and `panel_tabs.py:73`. `mech_outline.SW1_COURT_MM` goes with `_R58`. Its two checks are r58 facts: the test at `test_led_cells_kicad.py:101-102`, and only the assertion at line 126 of `test_courtyard_sizes_are_the_library_file_coordinates` in `test_mech_outline.py` (the rest of that test stays). Test files use their current names in S2 (`test_pcb_r58r8.py`, `tests/data/board-p1-r46.kicad_pcb`); S3 renames them.
9. Delete `test_profile_guards.py`, `test_profile_rules.py` (its content was ported in S1a) and `test_rev8_profile.py` (ported in S1a).
10. Verification:
    - golden compare S1b to S2: EQUAL, except the expected diffs, each checked against its text:
      - `pytest.ids.*` per the table;
      - `ci_hw.lines`, only when Q5 is answered: only the DQ-06 line changes, to "no stored two-layer trial for hw/kicad/board/busy_light.kicad_pcb";
      - `layout_check.json`: it gains `board`, `board_sha256` and `revision` (their values normalised by the tool); the rule rows and the copper rows are equal. (The report has no `profile` field today, `pcb_layout_check.py:252-262`.)

      Every other item is EQUAL, including the fab BOM, the CPL, `ci_mech.txt` and `placement.json` (whose keys are stripped).
    - `python3 -I scripts/profile_scope.py --expect-empty` exits 0. A permanent test, `scripts/tests/test_profile_scope_repo.py`, asserts this.
    - The S2 grep of item 1 shows only the refusal (`mech_outline.py`, `_refuse_p1_profile`), its test, and tests that remove `P1_PROFILE` from a subprocess environment (each listed in the report).

### S3 Rename and lint
1. Test first. Add the lint files of section 4.2 with an empty allow list. Run the lint and record its findings by rule in the report.
2. Rename map. These are live files only (D13). Each rename gets a `hw/kicad/path-map.tsv` row. Existing rows whose target is renamed are updated, so that each old path resolves in one step (for example row 38, `render_p1_images.sh`). The map header becomes "Path map of the repository"; `ref_closure.py:132` reads it at its place and matches any prefix.

| Old | New |
|-----|-----|
| `scripts/fab_p1.sh` | `scripts/fab.sh` |
| `scripts/panel_p1.json` | `scripts/panel.json` |
| `scripts/hwq/policy/busy-light-p1.json` | `scripts/hwq/policy/busy-light.json` (after Q5) |
| `scripts/tests/test_fab_p1_script.py` | `scripts/tests/test_fab_script.py` |
| `scripts/tests/test_hwq_policy_r58r8.py` | `scripts/tests/test_hwq_policy_board.py` |
| `scripts/tests/test_p1_finish_scripts.py` | `scripts/tests/test_finish_scripts.py` |
| `hw/kicad/gen/render_p1_images.sh` | `hw/kicad/gen/render_board_readme_images.sh` (`mech/render_board_images.sh` exists; `render_readme_images.sh` was deleted in plan 18 S1) |
| `hw/kicad/gen/rev8_room.py` / `tests/test_rev8_room.py` | `hw/kicad/gen/proximity_room.py` / `tests/test_proximity_room.py` |
| `hw/kicad/tests/test_board_p1.py` | `hw/kicad/tests/test_stored_board.py` |
| `hw/kicad/tests/test_rev8_counts.py` | `hw/kicad/tests/test_board_counts.py` |
| `hw/kicad/tests/test_testpoints_rev8.py` | `hw/kicad/tests/test_testpoints.py` |
| `hw/kicad/tests/test_pcb_r58r8.py` | `hw/kicad/tests/test_pcb_board.py` |
| `hw/kicad/tests/test_layout_full_r58r8.py` | `hw/kicad/tests/test_layout_full_board.py` (the board schematic: parts, nets, ERC, regenerated netlist, two builds) |
| `hw/kicad/tests/test_netlist_profiles.py` | `hw/kicad/tests/test_netlist_source.py` |
| `hw/kicad/tests/data/full-r58r8.net` | `hw/kicad/tests/data/board.net` (`full.net` was the old 46 mm netlist, deleted at 4bb9d9d and named in ADR-0024) |
| `hw/kicad/tests/data/board-p1-r46.kicad_pcb` | `hw/kicad/tests/data/board-46mm.kicad_pcb` (D17) |
| `mech/analysis/test_housing_r58.py` | `mech/analysis/test_housing_board.py` |
| `docs/verification/reports/images/p1-<name>.png` (8 files) | `docs/verification/reports/images/board-<name>.png` |
| CI artefacts `p1-fab`, `p1-fab-notes`; files `pytest-spike*.txt` | `fab-package`, `fab-notes`; `pytest-hw.txt` |

   Not renamed: `docs/verification/p1-bring-up-procedure.md`. It describes the removed gate (U14, U15, R_ILIM2, R_ILIM3), and it is linked by the risk register. It gets a dated note at the top: "Historical draft: describes the gate removed by plan 13; kept under its name." The lint allow-lists it (Q6).
3. Update the consumers. First, `scripts/ref_closure.py` class (b) is widened to the texts that section 1 puts out of scope: `docs/verification/test-cases-*.md`, `docs/standards/**`, `docs/regulatory/**` and `docs/process/**` (only s.9 is edited, by S0), next to the existing `docs/requirements`, `docs/decisions`, `docs/risk` (`ref_closure.py:37,50-62`). A case per new folder goes into `scripts/tests/test_ref_closure.py`. Then run `python3 -I scripts/ref_closure.py <every old path>` and fix every class (a) and (c) hit (for example `hw/evidence/README.md`, which names `full-r58r8.net`: path reference only). Class (b) is not edited and resolves through the map. That includes:
   - the Approved TC procedures at `test-cases-hw-mech.md:54,231,243`;
   - `docs/standards/deviations.md:74,104`;
   - `hw.md`;
   - `risk-register.md:626`.

   The output goes in the report.

   `fab-release.yml` `pull_request.paths`: `scripts/fab*`, `scripts/panel*`. `test_fab_release_workflow.py` asserts both globs.
4. Identifiers and strings in the content scope, by the lint findings (the lint output is the list, not a hand list). Examples:
   - `P1_TAB_*` → `TAB_*`; `DNP_REFS_P1` → `DNP_REFS`; `set_p1_fields` → `set_sourcing_fields`;
   - `candidate_p1` → `candidate_trim_t1`; `BOARD_P1` → `BOARD_46MM` (`button_zone.py:29`, the 46 mm board);
   - `REV8_*` → the plain name; the test classes `R58Profile`, `R58Ring`, `R58Module`, `R58Feet`, `R58Outline`, `R58Housing`, `R58Land` → `BoardGeometry`, `Ring`, `Module`, `Feet`, `Outline`, `Housing`, `Land`;
   - test function names without the label.

   Each rename is checked against the docstring of the renamed item. In comments, "revision 8" becomes the plan or ADR number, and `power_budget.py:43` is reworded.
5. Delete `scripts/tests/test_s2_leftovers.py`. Seed the allow list per section 4.2.
6. Update the live wording in `README.md`, `hw/kicad/README.md`, `hw/kicad/board/README.md`, `mech/analysis/README.md` and every skill with a lint finding (at a22c518: `.claude/skills/readme-refresh/SKILL.md`). Add a dated note line to the draft plans 12, 14, 16 and 17: "Names: see the plan 20 rename map."
7. Verification:
   - golden compare S2 to S3 with `--id-map .../S3-ids.tsv`: every item EQUAL. The map lists every renamed id (file renames and test-function renames, from `git diff -M` and the lint run), the added ids of the two lint test files and of `test_ref_closure.py`, and the removed ids of `test_s2_leftovers.py`;
   - lint: 0 findings;
   - `check_traceability.py`, `check_docs_style.py`, `build_diagrams.sh --check`, `reuse lint` and `check_license_map.py` as before;
   - root pytest, the hardware suite and `ci_mech.sh` (equal to the S0 item);
   - `scripts/fab.sh hw/kicad/board/busy_light.kicad_pcb build/fab-check`: the `fab/` items are equal to S2 after `NORMALISE`.

## 6. Test and verification plan

| Item | Test | Pass criterion |
|------|------|----------------|
| Golden tool | `test_golden_hw.py` (key strip, netlist fallback, parameter detection, text items, diff, id map) | pass |
| `profile_scope.py` | `test_profile_scope.py`; `test_profile_scope_repo.py` from S2 | pass; empty list |
| S1a ports | new tests on unchanged code; golden S0→S1a | pass; only added ids |
| S1b deletion | golden S1a→S1b; id diff = table | EQUAL except ids |
| S2 machinery | golden S1b→S2 with the four listed expected diffs; S2 grep | as listed; empty |
| HW-009 (3), (4) | `test_pcb_layout_check.py`: copper always present; report has board, sha, revision | pass |
| Wrong board (Q3) | `test_panel_tabs.py`: the radius constant equals `mech_outline.R_PCB`; the existing wrong-radius cases stay | pass |
| `P1_PROFILE` refusal (Q2) | `test_mech_outline.py` subprocess | exit 2 with message |
| DQ-06 `board_file` | `test_hwq_policy.py`, `test_hwq_rules_dq.py` | pass; old key rejected |
| Lint | `test_check_version_names.py`; `test_version_names_repo.py` | pass; 0 findings |
| CI structure | `test_ci_workflow.py`, `test_fab_release_workflow.py` (one hardware step, artefact names, path globs, `safe.directory`) | pass |
| Fab flow | golden `fab/` items at every step | equal, or the listed S2 diff |

No circuit, firmware or housing change. No simulation or FEM applies. `ci_mech.sh` and `hw/sim/scripts` outputs are compared by the golden tool.

Not run locally: the firmware build (no `west` on this host), and actionlint (not installed). CI runs after the push.

## 7. Risks and open questions

- **R1** A port weakens an assertion. *Mitigation:* the source rule, ports landing before the deletion, and the table in the committed report.
- **R2** A function of the F3 meanings loses its parameter. *Mitigation:* the explicit F3 list in `profile_scope.py`; their tests run unchanged (`test_pcb_fix.py`, `test_pcb_pick.py`, `test_hwq_drc_strict.py`, `test_kicad_strict.py`, `test_hwq_rules_dq.py`, `test_hwq_gate.py`).
- **R3** Lint false positives. *Mitigation:* the F4 negatives as fixtures, the allow list with reasons, and the stale-entry rule. No designator `R46` or `R58` exists (resistors run R1 to R28).
- **R4** Controlled texts keep old paths and the profile wording (D16). *Mitigation:* the path map, and `ref_closure.py` in each step. The owner may amend the texts later.
- **R5** The golden tool itself is wrong. *Mitigation:* its tests, the text items that can be read, and freezing it after S0.

Owner questions, all answered on 2026-12-07 with the recommended option (D18 to D24): Q1 rename map as written; Q2 exit 2; Q3 the existing `panel_tabs.py` check; Q4 path, SHA-256 and `git describe` meet HW-009 (4); Q5 the assistant is authorised to edit the policy file as drafted, so S2 item 7 and the policy rename are done in S2 and S3 and the Q5 interim allow entries are not needed; Q6 keep the bring-up procedure name with a historical note. The questions as asked:
- **Q1** Approve the rename map of S3 item 2.
- **Q2** A set `P1_PROFILE` exits 2 with a message (recommended: old commands in historical reports set `P1_PROFILE=r58`, and they must not run silently on the board geometry), or is ignored. `P1` is ignored either way.
- **Q3** Rely on the existing radius check of `panel_tabs.py` as the name-free wrong-board check in the fab flow, with a new test that ties its constant to `mech_outline.R_PCB` (recommended), or add a further check (LED count) to `fab_check`.
- **Q4** HW-009 (4) is met by the board path, SHA-256 and `git describe` in the report (recommended), or the owner amends the text.
- **Q5** The owner edits `scripts/hwq/policy/busy-light-p1.json` (rename, `board_file`, description text) as drafted in the S2 report, or authorises the assistant to do it. Until then, S2 item 7 and the policy rename wait: `board_profile` stays in `policy.py`, `rules_dq.py` and the policy file; the S2 grep leaves out `board_profile`; the `ci_hw.lines` item stays EQUAL; S3 allow-lists the policy path (section 4.2). The rest of S2 and S3 can be done. When the owner answers, a short follow-up commit does S2 item 7, the rename, and deletes the then-stale allow entry.
- **Q6** Keep `p1-bring-up-procedure.md` under its name as a historical draft (recommended), or rename it.

## 8. Rollout / rollback and traceability

- **IDs created:** RV-029; lint rules VN-00 to VN-05. No requirement, ADR or test-case ID.
- **IDs changed:** none. DQ-06 keeps its ID; its input changes (S2 item 7).
- **Rollback:** one commit per step. `git revert` in reverse order restores the previous state. The stored board files never change.
- **Owner actions:** approve this plan with Q1 to Q6 (this approves the s.9 text of section 4.5); Q5 policy edit; push when asked.

## 9. Review resolutions (RV-029)

Comprehension pass (Draft 1): the plan was understood. 12 unclear points, all resolved in Draft 2:
- the decision journal was written;
- plan 19 is marked as reserved;
- plan 18 S8 overturn: note added; the guard is replaced by the Q3 check and the refusal kept (Q2);
- `ilim_steps` (F10);
- names (`candidate_trim_t1`, `test_layout_full_board.py`);
- golden normalisation (4.3);
- path map scope (S3 item 2);
- lint false positives (F4, fixtures);
- counts are now given with commands;
- B1 wording;
- s.9 release folders (4.5);
- `P1_DIAM` (F11).

Antagonistic passes (two lenses; 6 Critical, 18 High and 20 Medium/Low findings, partly the same; checked against the repository):

| Finding (merged) | Resolution |
|------------------|-----------|
| Golden compare cannot work across steps (hashes only; tool changed per step; S1 tree needs `P1=1`; `write_dru` parameter) | Accepted. S0 makes the tool forward-compatible and freezes it; text items; netlist fallback; parameter detection (4.3). |
| Golden covers too little (layout check, rules, power, fab, mech, sim) | Accepted. Items added for every module that S1 and S2 change (4.3). |
| S1 misses unmarked tests that use `"r58"` or `full-r58.net` | Accepted. S1a scope grep over `hw/kicad/tests` and `scripts/tests`; disposition rule; ports first. |
| HW-009 (4) and (3) conflict | Accepted. Section 4.4; Q4. |
| Fab flow not compared; `fab_p1.sh:179` `--profile`; `set -u` | Accepted. `fab/` golden items; S2 item 6 names line 179 and the option; test without `P1_PROFILE`. |
| S2 and S3 pass criteria impossible (`ci_hw.lines` DQ-06; `pytest.root`) | Accepted. Expected diffs listed with their text; ids diffed against the table. |
| Counts cannot show which tests went | Accepted. `pytest.ids.*` items and the set difference per step. |
| Coverage lost from `test_profile_rules.py` and `test_rev8_profile.py` | Accepted. Their board content is ported in S1a (listed). |
| Guard removed without replacement; 46 mm fixture | Accepted as Q3. Draft 4: the existing `panel_tabs.py` radius check already refuses the 46 mm board in the fab flow; a test ties its constant to `mech_outline`. |
| Regulatory and TC records reworded by the lint | Accepted. `docs/**` is outside the content scope; dated records and controlled texts keep their words; `regulatory-check` runs on the plan. |
| CamelCase names escape the lint; identifier list "complete" is false | Accepted. VN-02 and VN-04 are case-aware, with fixtures; the lint output is the list. |
| F4 incomplete; VN-02 false positives (`p0-p1`, `patch -p1`, `"p1"`, plunger P1, net `"P1"`) | Accepted. F4 extended; VN-02 narrowed; negatives as fixtures. |
| Multi-line `def` missed; count wrong; F3 incomplete | Accepted. `profile_scope.py` (AST); 89 board-profile functions; F3 adds `dq05_waiver_ratchet`, `--drc-profile` and `SPIKE_PROFILE`. |
| Tests of `P1`/`P1_PROFILE` missing from S2 | Accepted. Listed in S2 item 1; the disposition rule covers any further hit. |
| S2 grep fails on READMEs updated only in S3 | Accepted. The run commands in both READMEs move to S2 item 8. |
| `else` branches and module-level branches not in S1 | Accepted. S1b grep includes `== "r58r8"` and `SHEET[`; `layout_full.py` lines named. |
| `board` key collides; the policy is owner-only | Accepted. Key `board_file`; Q5. |
| Lint scope versus fixtures, `git show`, README path table | Accepted. `tests/data` outside the scope; the `git show` span is removed; the README table is allow-listed. |
| Evidence records, owner-only files, `sw/` missing | Accepted. Outside the content scope (4.2); `sw/` out of scope (section 1); `ref_closure.py` over every renamed path. |
| Name collisions (`full.net`, `render_board_images.sh`) | Accepted. `board.net`, `render_board_readme_images.sh`. |
| s.9 contradicts the rule | Accepted. The s.9 text covers the release folders (4.5). |
| Bring-up procedure describes the removed gate | Accepted. Kept under its name, with a note (Q6). |
| `git ls-files` in the fab-release test job | Confirmed in CI (run 47822689328 failed). Fixed before this plan (F12). |
| Process basis thin | Accepted. The s.9 rule is added in S0 and approved with the plan; commits cite it. |
| Evidence not retained | Accepted. Committed step report with versions and commit (4.6). |
| Changelog only in S3 | Accepted. A bullet per step; `Removed` for removals. |
| `ILIM_VALUES` name reuse risk | Accepted. Delete first, check with `git grep -w`, then rename (S1b item 1). |
| Line numbers and counts off | Accepted. Corrected (ci.yml 87-98, DQ-06 107-147, `fab_p1.sh` 30-34); counts given with commands. |
| Q2 reversed a reviewed resolution | Accepted. The refusal is kept and recommended (Q2). |
| Stored `placement.json` edit contradicts "board files never change" | Accepted. Not edited (F5); the golden tool strips the keys. |
| Second annealing build in CI | Accepted. Shared fixture (4.6). |
| Lint fragile without git | Accepted. Exit 2 with a message; tested. |
| Generalise the lint to future labels | Not accepted as a pattern: `P\d` and `rev\d` would match designators and pins. The lint covers listed labels, and s.9 says so. |

The readiness pass on Draft 2 was NO-GO, with 7 blocking gaps. They were resolved in Draft 3:

| Gap | Resolution |
|-----|-----------|
| B1 not approved; RV-029 missing | Expected: the owner approves the plan with Q1 to Q6. RV-029 is written (`docs/reviews/RV-029-plan-20-goldfish.md`). |
| B2 Q5 also blocks S3 (policy path, `board_profile` grep) | Q5 interim rule: the policy path is allow-listed until the owner acts; `board_profile` is left out of the S2 grep; a follow-up commit after Q5 (section 7 Q5, section 4.2). |
| B3 VN-03 `\b` misses `_REV8_`, `test_rev8_counts` | Lookbehind `(?<![a-z0-9])` in place of `\b`, with the examples as fixtures. |
| B4 geometry check fails the board at the notch; `fab.sh` on the fixture exits 2 | Outline radius = the largest radius over the Edge.Cuts arcs and circles (no centre needed); LED count by library id; constants in `fab_check.py`, tied to `mech_outline` by a test; the fixture is tested on `geometry()` only. |
| B5 golden criteria: manifest hashes; S3 renames unknown at S0; r58 ids never recorded | `manifest.json` dropped from the items; test ids are compared through a committed id map per step (`--id-map`), so the tool stays frozen; `pytest.ids.hw-r58` is recorded while the marker exists; NOT RUN handling and the host environment named. |
| B6 S2 refusal versus the S2 grep and `profile_scope --expect-empty` | `profile_scope.py` exempts `_refuse_p1_profile` and the two tools; the grep excludes the tool files and expects only the refusal and its test. |
| B7 `ref_closure` class (b) is narrower than the out-of-scope texts | S3 widens class (b) to test cases, standards, regulatory and process texts, with tests. |

Non-blocking gaps from the same pass, resolved:
- the `fab-release.yml` lines after the F12 commit are named by content, and the second `-m "not r58"` filter is included;
- F7 now cites line 152;
- lambdas are counted by `profile_scope.py`;
- the `run_build` import goes to the shared `board_build.py`;
- constant names avoid `MOD_OFF`, and `SW1_COURT_MM` is deleted;
- the A1 coverage is stated with the five modules that only their unit tests cover;
- the lint coverage claim is corrected;
- the CHANGELOG form follows the existing bullets;
- the skills edited are those with findings;
- the "line" of a path finding is defined;
- the `hw/evidence/README.md` fix is named;
- the S3 size (about 1300 findings at a22c518, many removed by S1b and S2) is noted in the report as a baseline.

The readiness pass on Draft 3 was NO-GO on one blocking gap. The reviewer said that once it is fixed, the plan is GO. Resolved in Draft 4:

| Gap | Resolution |
|-----|-----------|
| B1 the id map had no item column; `pytest.ids.hw` and `pytest.ids.hw-r58` share about 728 ids; an item missing on one side was undefined | Map lines are `<item><TAB><old><TAB><new>`; an item present on one side only must have all its ids listed; tests for both cases (section 4.3) |

Non-blocking gaps from the same pass, resolved:
- the count is 94 (89 board-profile, with the lambda at `test_pcb_check_stitch.py:302`);
- the ruff criterion applies to `scripts/`, `mech/` and `hw/sim/scripts/`; `hw/kicad` stays excluded (428 existing findings);
- **Q3 simplified:** `panel_tabs.py` already refuses a radius other than 29.25 ± 0.5 mm in the fab flow, so no `fab_check` geometry check is added (it would also have broken `test_fab_check.py:506,526`); a test ties the constant to `mech_outline.R_PCB`;
- `test_fab_check.py` (`check()` defaults to `"r58"`) is in the S1a port list;
- the `revision` field has a fallback (`"unknown"`), as `pcb_finish.board_id` has;
- `build_document(board, rules, board_path)` is specified;
- ports of r58r8-only content are marked so that the second CI step skips them;
- the Q5 interim allow entries cover the references and the hwq fixtures (disposition "Q5-held");
- lock files are outside the lint scope;
- the net `"P1"` and the plunger lines are allow-listed, not non-matches;
- the S2 grep end state allows tests that unset `P1_PROFILE`, and names the comment lines to clean;
- `ci_mech.sh` uses the `freecad` command;
- `hw/evidence/README.md` names `full-r58.net` (fixed in S1b);
- `SW1_COURT_MM` goes in S2 with `_R58` and its two tests;
- the `ref_closure.py` lines are 37 and 50-62; the `test_pcb_layout_check.py` line is 278;
- S2 uses the current file names;
- skip reasons come from the counting run;
- the `ci_mech` item is the normalised full output;
- "read of `P1`" is defined;
- the patterns are compiled one by one;
- the commit that carries the compliance-matrix section is named.

The readiness pass on Draft 4 was **GO**, with no blocking gap. Its 10 non-blocking points are added in Draft 5:
- the schematic helpers go to `sheet_build.py`, and `test_pcb_full_r58.py` is deleted by name;
- the allow-list seed covers the board README, the remaining Q5-held lines, and the golden tool and its test as whole files;
- `NORMALISE` is never applied to the test ids, and skip reasons lose their line numbers;
- the `profile_scope.py` exemptions cover the refusal test, and "read" is defined (the `env` form, inside functions too);
- the layout-check "missed rule alone" port uses a synthetic board;
- the count is 89 everywhere;
- the FreeCAD command and the `fab-release.yml` line are corrected;
- S1a runs both CI hardware steps;
- a marker, not an argument, deselects the r58r8-only ports;
- VN-03 catches "revision 8." at the end of a sentence;
- only the `SW1_COURT_MM` assertion is deleted from `test_mech_outline.py`;
- `fab_check.PROFILES` is named.
