# 18 -- Blocking quality gates and the v0 product layout (design doc)

- **Status:** **Approved for S0 to S2 only** (owner, 2026-12-07, decision D6 in `docs/journal/2026-12-07-plan-18-gates-and-v0.md`). S3 to S8 are not approved and are to be planned again. Text: Draft 5, Draft 1 plus the resolutions of the comprehension, antagonistic and three readiness reviews (section 9).
- **Date:** 2026-12-07  **Owner:** Ben Spoor
- **Area:** project (CI, checks, repository layout); hw (file locations, project file, title block and board identity)
- **Requirements addressed:** process `docs/process/README.md` s.8 (Definition of Done: no new warnings) and s.9 (configuration management); HW-008 and HW-009 (Approved: shop rules; ERC/DRC results stored with the design revision); new **HW-024** (Draft, board marking, section 5.5). Findings RV-027 A4, A5, B1, B3, B4, B5, B6, B8, C2, D2, F1.
- **Decisions used:** ADR-0027 (Accepted: the round 58.5 mm board replaces the 46 mm board); ADR-0026 (Accepted: the button is at the board centre); ADR-0030 (Accepted: no hardware current gate); plan 13 annex C (gate-only files are frozen and deleted "on the owner's word"; the owner's answer D3 below is that word). New **ADR-0033** "All quality gates block" (ADR-0031 and ADR-0032 are reserved by plans 16 and 14).
- **EGM review record:** RV-028

> **Amendment of 2026-12-07 after S2 (owner rule and decisions D8, D9, journal of the same day):** no version naming in files;
> versions are git tags; one mainline. The S2 names are replaced: `hw/kicad/v0/busy_light_v0.*` is now `hw/kicad/board/busy_light.*`,
> `gen/store_v0.sh` is `gen/store_board.sh`, the DRC reports are in `docs/verification/reports/hw-drc/`. Wherever this plan says
> `v0/`, `busy_light_v0` or "revision `v0.8`", read the plain names. In S5, `identity.json` holds no revision: ID-01 and ID-02
> compare the title block and the silkscreen text with the git tag of the release (`git describe`), written by
> `hw_set_identity.py` at release time. The older version names (`p1`, `rev8`, `r58`/`r58r8` in about 20 files) are renamed in
> plan 18 part 2, together with S8 (D9).
>
> **Note of 2026-12-07 (plan 20, approved; owner decisions D10, D20, D21 in `docs/journal/2026-12-07-plan-20-names-one-board.md`):**
> S8 and the D9 renames moved to plan 20 (`docs/plans/20-version-free-names-one-board.md`). S8's guard is replaced by the
> existing radius check of `scripts/panel_tabs.py`, and the `P1_PROFILE` refusal is kept. S3 to S7 are planned later in
> their own plans (D10).
>
> **Note of 2026-12-08 (plan 21, approved; owner decisions D32 to D34 in `docs/journal/2026-12-08-board-identity-plan.md`):**
> plan 21 (`docs/plans/21-board-identity.md`) replaces the identity design of S5: items 2 (ID-01, ID-02 only) and 4
> (`identity.json`, `identity.py` with `apply_to_board`, `hw_set_identity.py` writing a revision, `gate.py --identity`,
> the policy field `identity_file`). The stored files carry `${HW_REV}`; the revision is stamped at fab time (ADR-0034).
> HW-024 is approved with the text of plan 21 section 4.6. SQ-19 and DQ-07 stay with the gate plans.

## 1. Problem definition

RV-027 found defects late that a check could have found early:
- The approved requirements contradict the board.
- The hardware quality gate fails 19 of 23 rules while CI reports success.
- The schematic carries no part numbers.
- The silkscreen has 604 strict-DRC findings.
- Each requirement has 1 to 8 "shall".
- Review numbers are cited without a record.
- The product board sits in a spike folder and is named as a spike.

The project now works toward a **v0 proof of concept**: a physical test of many concepts. It is not the end product.

This plan has two parts:

1. **Gates.** Every check runs in CI and **blocks** on its findings (owner decision D1). New checks are added where a defect class from RV-027 has no check today.
2. **Layout.** `hw/kicad/spike-gate/` moves to a product layout. The board becomes `hw/kicad/v0/busy_light_v0.*`. The obsolete material is deleted.

Owner decisions of 2026-12-07 (in answer to the planning questions; journal `docs/journal/2026-12-07-plan-18-gates-and-v0.md`):

| # | Question | Answer |
|---|----------|--------|
| D1 | Gate strictness | **Fully blocking now.** Every gate fails on every finding. (A ratchet baseline and report-only were not chosen.) |
| D2 | v0 layout | Board files `hw/kicad/v0/busy_light_v0.*`, generator code in `hw/kicad/gen/`, tests in `hw/kicad/tests/`. Title "busy-light v0 proof of concept", revision `v0.8`. |
| D3 | Obsolete material | Delete it from the tree. Git history keeps it, and the last commit that has it is recorded. |
| D4 | Plan review | Goldfish review (3 passes) before implementation. |

**Out of scope:**
- Fixing the hardware findings the gates report (silkscreen, MPN fields, routing quality): plan 19.
- Rewriting approved requirement texts: only the owner approves them.
- The GitHub branch-protection settings: an owner action, see section 4.2.

## 2. Constraints, facts and assumptions

Measured baselines of 2026-12-07 at b9ae27c (working tree: plus the uncommitted `FREECAD_QT_QPA_PLATFORM` line in `scripts/ci_mech.sh` and `mech/render_*.sh`, which is committed before S2):

| Check | Today | Scope today |
|-------|-------|-------------|
| HW quality gate (`scripts/hwq/gate.py`) | 19 of 23 rules fail | report-only |
| Strict DRC (`scripts/hwq/drc_strict.py`) | 604 findings | report-only |
| `ruff` (repository rules, line length 100) on `hw/kicad/spike-gate` | 3207 findings (2519 E501, 168 UP031, 122 PLR2004, 103 PLC0415, ...) | excluded in `pyproject.toml` |
| `mypy` on `spike-gate/src` | 1836 errors under `strict = true`; about 110 without the two "untyped" codes | not run |
| `shellcheck` on the 23 `*.sh` | 4 findings | not run |
| `actionlint` / `zizmor --offline` | 0 / 7 medium (`artipacked`) | not run |
| `codespell` | 87, mostly domain words (DOUT, SELV, statics) | not run |
| `check_part_evidence.py` | schema checks pass; datasheet checks need the local PDF store (71 errors there, all missing local PDFs) | not in CI |
| Requirement statements with more than one "shall" | 46 of 95 (SYS/SW/HW/MECH) | no check |
| Session/assistant wording in the controlled-language scope (section 4.3) | 41 files, 175 hits | no check |

Facts:
- F1 The `.kicad_pro` names its own files: `meta.filename` (`"busy_light_spike.kicad_pro"`, line 278) and `top_level_sheets` (`"filename": "busy_light_spike.kicad_sch"`, `"name": "busy_light_spike"`, lines 420-421). A plain `git mv` leaves these stale.
- F2 `hw/kicad/spike-gate/tests/test_frozen_gate_files.py` lists the gate-only files frozen by plan 13 annex C, to be deleted "on the owner's word". `sim/ilim_steps.py` is explicitly *not* frozen. It is the U7 limit model behind HW-020 (`hw/sim/scripts/power_budget.py` imports it).
- F3 `store_p1.sh` deletes every file in the target folder except `README.md` (line 18) and copies a fixed list of files back.
- F4 `scripts/ci_sw.sh` and `scripts/ci_hw.sh` run with `set -euo pipefail`: the first failing step stops the rest.
- F5 `ci_hw.sh` always prints "regeneration check NOT RUN - no hw/kicad/src/generate.py" (line 95). That file has never existed.
- F6 The stored `placement.json` carries `"profile": "r58r8"`. `fab_p1.sh` refuses a board of another profile. The hwq policy has `board_profile: r58r8`. The mech tests call `mo.prof("r58r8")`. The Approved HW-009 amendment names the path and the profile.
- F7 `fab-release.yml` sets `BOARD` and a PR `paths` filter on `spike-gate`. It exits 0 with NOT RUN when the board file is missing.
- F8 The rule IDs ADR-0031, ADR-0032 and SQ-11 to SQ-17 are reserved by plans 16 and 14. SQ-19, DQ-07, ID-01, ID-02, HW-024, TC-220, ADR-0033 and RV-028 are free. SQ-18 is reserved for the library pin-type lint of plan 14 (journal 2026-12-04, decision 5.x).

Assumptions (to be challenged):
- A1 After a scripted fix of the two `.kicad_pro` fields (S2), the renamed project opens in KiCad 10. *Verified in S2 by loading the project with `pcbnew` and by `kicad-cli` ERC/DRC on the renamed files.*
- A2 Historical records (`docs/journal/`, `docs/reviews/`, `docs/verification/reports/`, `docs/plans/` of status Done or Abandoned, `CHANGELOG.md`) keep their old paths. They describe the state at their date. The path map `hw/kicad/path-map.tsv` resolves old paths, for readers and for the link check. Draft plans that are still to be implemented (12, 14, 16, 17) get a dated path note at the top.
- A3 The Zephyr SDK minimal tarball and its RISC-V toolchain install on `ubuntu-24.04` runners (S6 item 2). *Not measured. If it fails, S6 records the failure and the target build stays a red job.*

## 3. Alternatives considered (recorded in ADR-0033)

| Option | For | Against |
|--------|-----|---------|
| **A. Fully blocking (chosen by the owner)** | No defect passes silently. The CI status is the truth. | `main` is red until the follow-up work closes the known findings. A red check can stop or hide a check in the same job. |
| B. Ratchet (baseline file; fail only on an increase) | `main` green. No new defects. | Old defects stay invisible in the CI status. The baseline file itself must be governed. |
| C. Report-only (do nothing) | No disruption | This is how RV-027 B3 happened. |

Two rules limit A's drawbacks; ADR-0033 records them as part of the decision.
- **Isolation rule.** A check that is red at the end of this plan runs in **its own CI job**. No job mixes a red check with a green one. The CI scripts run every step and return the worst exit code, using the existing `hwq_worse` pattern of `ci_hw.sh`, so a failing step never stops a later one. `scripts/tests/test_ci_workflow.py` asserts both.
- **Merge rule.** Branch protection requires exactly the jobs that are green. A job joins the required set when it first turns green (owner action, recorded in the journal). A red job therefore never blocks the PR that fixes it, and a green job can never turn red unnoticed. The pre-commit configuration contains only checks that are green.

## 4. Technical plan

### 4.1 Target layout

```
hw/kicad/
  README.md                 index; commits of the move and the deletion; what each folder holds
  path-map.tsv              machine-readable map: old path prefix <TAB> new path prefix | deleted@<sha> (read by check_links.py and ref_closure.py)
  v0/                       the stored board (was spike-gate/board-p1); the git-ignored .kicad_prl stays local
    busy_light_v0.kicad_pro, .kicad_sch, .kicad_pcb, .kicad_dru, .placement.json
    busylight_gate.kicad_sym, CUSTOM.pretty/, fp-lib-table, sym-lib-table
    known-open-violations.json   (was spike-gate/known-open-violations.json; DEV-004)
    identity.json                written by the owner in S5 (product, title, revision, date)
    run_meta.json, README.md
  gen/                      generators (was spike-gate/src) and shell drivers (was spike-gate/*.sh)
  tests/                    (was spike-gate/tests); tests/data keeps gate.net, full-r58.net, full-r58r8.net, drc_*.json
  sim/                      (was spike-gate/sim) the board-level models that stay; their tests stay in tests/ (D2: they import
                            generator modules such as layout_full and read tests/data, so they stay next to gen/)
docs/verification/reports/hw-v0-drc/   the per-pass DRC reports (was board-p1/drc_pass1..3.json; HW-009 keeps them with the revision)
```

The profile key stays **`r58r8`** (F6): it names the board geometry inside the tools. "v0" is the product revision only. The `P1_PROFILE` environment switch and the `r58` profile are removed in **S8**, the last step, after the gates of S3 to S6 exist. That removal touches about 65 kept files (generators, tests, `mech/analysis`, `hw/sim/scripts`, `scripts/fab_*`, workflows), so its scope is defined by a search pattern, not by a hand list. The test files named `*_r58r8.py` and `*rev8*.py` keep their names: they test the one remaining profile.

**Deleted in S1** (exact list; each entry is either gate-only under F2 or obsolete through ADR-0026, ADR-0027 or ADR-0030):

| Path (under `hw/kicad/spike-gate/` unless absolute) | Reason |
|---|---|
| `board/` (the 46 mm board, all files) | ADR-0027 |
| ~~`src/button_zone.py`, `tests/test_button_zone.py`, `tests/data/board-p1-r46.kicad_pcb`~~ **kept** (S1, 2026-12-07) | The reason given here was wrong: these are the plan 09 zone search of the centre-button concepts, the analysis behind ADR-0026 (Accepted), not a side-button analysis. Kept for the owner to decide. |
| `render_readme_images.sh` and its four images `docs/verification/reports/images/spike-{pcb-4layer-layers,pcb-4layer-top3d,schematic-gate-power,schematic-mcu-leds}.png` | added in S1: they render and show only the deleted 46 mm board (found by `test_readme_images.py` as unused images after `board/` went) |
| `src/gen_gate.py`, `src/check_gate.py`, `run_gate.sh`, `run_layout.sh`, `run_writer.sh` | gate fragment generator and its drivers (F2; ADR-0030) |
| `tests/test_gate_logic.py`, `tests/test_gate_logic_full.py`, `tests/test_frozen_gate_files.py` | tests of the gate fragment and of the freeze itself |
| `sim/readback_margin.py`, `sim/gate_rework_levels.py`, `sim/sw005_holdoff_timing.py` and `tests/test_readback_margin.py`, `tests/test_gate_rework_levels.py`, `tests/test_sw005_holdoff_timing.py` | frozen gate-only models (F2) |
| `/hw/sim/scripts/amendment2_numbers.py`, `ilim_switch_leakage.py` and their two tests | frozen gate-only models (F2). They are cited only by the superseded HW-010 and by historical reports. |
| (the `r58` profile and the `P1_PROFILE` switch: **not in S1**, see S8) | |

**Kept and moved:** `sim/ilim_steps.py` (F2; its internal `r58` U7 model is a limit model, not the board profile), `sim/holdoff_cap.py`, `holdoff_tolerance.py`, `supervisor_options.py`, `vdd_u1_clamp.py`, `powerup.cir`, `run_powerup.sh` → `hw/kicad/sim/`; their tests stay in `hw/kicad/tests/`. `hw/sim/scripts/power_budget.py` keeps importing `ilim_steps` through its existing path setup, which is updated to `hw/kicad/sim`. `holdoff_tolerance.py` has no test today: S3 adds `tests/test_holdoff_tolerance.py` (rule 6). Also kept: `tests/data/gate.net`, a fixture of `test_holdoff_cap.py` and `test_lib_tables.py` (the schematic writer `layout_sch.py` stays).

**Before S1 deletes anything**, a reference closure is run (`python3 -I scripts/ref_closure.py <deleted paths>`, new, section 5). For each deleted file it lists every tracked file that imports, opens or names it. It sorts each hit into one class **by path alone**, with no reading of status lines:
- (b) is `docs/requirements/**`, `docs/decisions/**`, `docs/risk/**`;
- (d) is the A2 historical folders, plus `hw/sim/analysis-*.md` (analysis write-ups, kept as records);
- (a) is any other `*.py`, `*.sh`, `*.yml`, `*.toml`, `.gitignore`;
- (e) is `**/tests/data/**` (frozen fixtures: not edited; `gate.net:4` names `gen_gate.py` in its header and stays);
- (c) is the remaining text files (`*.md`, `*.yaml`, `*.txt`, `*.json` outside tests/data). A hit in any other file type stops S1.

| Class | Files at b9ae27c (from the readiness passes) | Action in S1 |
|-------|------------------|--------------|
| (a) code, test or config that names a deleted file | `src/layout_sch.py:7` (comment, check_gate), `src/sourcing.py:15` (comment, gen_gate), `tests/test_netlist_profiles.py:29` (names `test_gate_logic_full`), `scripts/tests/test_ci_hw_script.py:29` (board-p1-r46), `.gitignore:22` (`gen_gate.log`), `scripts/ci_hw.sh:27` (`spike-gate/board/*` branch), `scripts/tests/test_fab_check.py:199,446` (the 46 mm stand-in board), `scripts/tests/test_readme_images.py:20` | edited in S1 (the 46 mm board tests are removed with the board) |
| (b) controlled texts: requirements, ADRs, risk register (never edited by this plan) | `docs/requirements/hw.md:164,190`, ADR-0016:171, ADR-0024:21,109-110, ADR-0025:116, ADR-0026:42,115, `docs/risk/risk-register.md:543,555` | not edited; `path-map.tsv` records `deleted@<sha>` for each path |
| (c) live, non-controlled documentation | `hw/sim/README.md:11,15,21`, `mech/analysis/README.md`, `hw/evidence/parts/tps3808g01.yaml:146` (notes), `hw/evidence/README.md:235-236`, `board-p1/README.md:75` (now `v0/README.md`), `.claude/skills/pcb-route-and-gate/SKILL.md:91` | edited in S1 |
| (d) historical records | journal, reviews, reports, Done plans, `hw/sim/analysis-ilim-switch-leakage.md:8-9` | not edited; the path map resolves them |

S1 proceeds only when `ref_closure.py` reports no hit outside these classes, and every class (b) path has a `path-map.tsv` row. The output goes into the S1 commit message.

### 4.2 CI structure after the plan

| Job | Steps | State expected at the end of the plan |
|-----|-------|---------------------------------------|
| `docs` | traceability; docs style; records lint; link check; codespell; diagrams | green |
| `docs-requirements` | requirements lint | **red** (owner texts) |
| `docs-language` | controlled-language lint | **red** (owner Q1) |
| `docs-changelog` | changelog lint | green after S7 |
| `repo` | repo hygiene; REUSE; license map; shellcheck; actionlint; zizmor; yamllint; part evidence (schema) | green |
| `python-tools` | ruff check and format over the whole repository; mypy (strict for `scripts`, `hw/sim/scripts`, `mech/analysis`; non-strict with `check_untyped_defs` for `hw/kicad/gen`); pytest | green |
| `hardware` | `ci_hw.sh --base`: ERC, DRC, fab check, power check, BOM; `hw/kicad/tests`; part evidence `--netlist` of v0 with `--fail-on-pin-mismatch` | green |
| `hardware-quality` | `ci_hw.sh --quality`: `gate.py` (incl. SQ-19, DQ-07, ID-01, ID-02) and `drc_strict.py`, both blocking | **red** (plan 19; ID rules until S5 item 4) |
| `mechanical` | `ci_mech.sh` | green |
| `software` | structural checks; host compile; clang-tidy (pure modules, as today); twister with coverage and sanitizers; native_sim build | green |
| `software-static` | cppcheck with `--project=compile_commands.json`; clang-tidy over all of `sw/app/src` | measured in S6; red until clean |
| `software-target` | target build `esp32c3_devkitm` (no `ZEPHYR_TOOLCHAIN_VARIANT=host`) | measured in S6 |
| `fab-release.yml` (existing workflow) | as today, with new paths; a missing board **fails** on push and PR | green |
| `mutants.yml` (new workflow) | `scripts/run_mutants.sh`, weekly and on demand; fails on a surviving mutant | report by failure (not a PR gate) |

**NOT RUN rule.** In CI (`CI=true`), a step that cannot run because a tool or input is missing exits 2, and the job fails. Locally it exits 2 as well, unless the developer passes `--allow-not-run` (one rule, so local and CI agree). The dead regeneration check (F5) is deleted. The only accepted NOT RUN is the datasheet-PDF check of the evidence checker in CI, because the PDFs are not in the repository (ADR-0015). It prints one line, `part evidence: datasheet checks NOT RUN (no PDF store in CI)`, and the step still passes.

### 4.3 New checks: what each one catches

| Check | Rule (blocking) | Catches (RV-027) |
|-------|-----------------|------------------|
| `scripts/check_requirements.py` | Per SYS/SW/HW/MECH item: exactly one `shall` in **Statement**; no banned word from `scripts/req_banned_words.txt` (process s.4: fast, robust, user-friendly, etc., appropriate; added: clearly, as needed); all fields of `docs/templates/requirement.md` present; Statement at most 60 words. An `Approved` item with `[value]` placeholders is allowed only if its status line says so (the approved convention of HW-001: "values in square brackets stay open until measured"). Such items are listed in a summary but do not fail. Per document: if any item is `Approved`, the document header must not contain "Nothing here is Approved" or "Nothing here is approved". | A1 (partly), A4, A5 |
| `scripts/check_records.py` | Plan numbers are unique, where `NN-annex-*.md` counts as part of plan NN (so `13-annex-requirement-drafts.md` is not a duplicate); every `RV-nnn`, `ADR-nnnn` and plan number cited in a live document has its file, unless it appears in `docs/id-reservations.md` (new register: reserved IDs with owner and date, seeded with ADR-0031, ADR-0032, SQ-11 to SQ-18, plan 15, plan 19, ADR-0033, RV-025, RV-026 with their reasons; `docs/templates/**` is excluded (its ADR-0000 and RV-000 are examples)); every ADR status line starts with Proposed, Accepted, Superseded, Deprecated or Rejected; review records have the template fields. | B5 |
| `scripts/check_links.py` | In live documents (all `*.md` except the historical folders of A2): every relative Markdown link resolves; every back-ticked token that contains a `/` and starts with a top-level folder or `./` exists. Tokens with `<...>`, `*`, `?` or `{`, and tokens with an all-capital or all-small placeholder segment (`NN`, `nnn`, `nnnn`, `YYYY-MM-DD`, `<rev>`, as in `docs/plans/NN-title.md` or `docs/reviews/RV-nnn.md`) are placeholders or globs and are skipped. A token that names a path that does not exist and never existed (a planned file, such as `scripts/hwq/route_lint.py` in `hw.md:367`, or a path of an unbuilt design, such as `hw/kicad/src/nets.toml` in ADR-0012) passes only when it is listed in `scripts/links-allow.txt`, one line per token with the citing file and a reason. The allow list is seeded in S4 from the first run; at the S4 commit the check is green. Paths relative to the document's own folder are resolved too. A token that does not exist but starts with an old prefix of `hw/kicad/path-map.tsv` passes when the mapped new path exists, or when the row says `deleted@<sha>` and that commit exists. This lets Approved and Accepted texts keep their old paths unchanged. | broken references after the move |
| `scripts/check_controlled_language.py` | In `docs/requirements`, `docs/decisions`, `docs/architecture`, `docs/risk`, `docs/standards`, `docs/verification/test-cases-*.md`, `docs/user`, `docs/regulatory`, `README.md`: no term from `scripts/controlled_terms.txt` (initial: "this session", "in the session", "working session", "the assistant", "Claude", "subagent", "I read", "hand-off"). | B2 |
| `scripts/check_changelog.py` | Keep a Changelog 1.1.0: `## [Unreleased]` first, then `## [x.y.z] - YYYY-MM-DD`; under a version only the six `###` types, each at most once; every bullet under a type; each bullet at most 300 characters. | B4 |
| `scripts/check_repo_hygiene.py` | No tracked file matches the patterns in `scripts/hygiene.toml` (`*.erc`, `*.rpt`, `**/build/**`, `**/__pycache__/**`, `*-backups/**`, `drc_pass*.json` outside `docs/verification/reports/`); no tracked file over 1 MB unless allow-listed with a reason (the board `.kicad_pcb`, the frozen test data, `docs/verification/reports/images/housing-board-exploded.png`); no path containing `spike` under `hw/kicad/`. The title-block words are checked by ID-01, not here. | B1, B6 |
| `codespell` (`.codespellrc`) | Spelling in `*.md`, `*.py`, `*.c`, `*.h`, `*.sh`, `*.yml`, with an ignore list of domain words. Historical folders are included (spelling does not change meaning). | — |
| `shellcheck`, `actionlint`, `zizmor --offline`, `yamllint` (`.yamllint`, relaxed) | As published. The 4 shellcheck findings and the 7 zizmor findings (`persist-credentials: false`) are fixed in S4. | — |
| `check_part_evidence.py` | Schema, ids, units, verified rule; in the hardware job also `--netlist` and `--fail-on-pin-mismatch`. | evidence drift |
| hwq **ID-01** | Schematic and board title blocks equal `title`, `revision`, `date` of `hw/kicad/v0/identity.json`; no "spike" or "exploratory" in the title-block title or comments. | B1 |
| hwq **ID-02** | B.Silkscreen holds exactly one free text equal to `busy-light <revision>` from `identity.json`. | B1 |
| hwq **SQ-19** | Every symbol in the BOM (not `#PWR`, not `#FLG`, not excluded from the BOM) has non-empty `MPN` and `Manufacturer` fields. | C2 |
| hwq **DQ-07** | No free silkscreen text equals a reference designator of the board. | D2 |
| cppcheck | `cppcheck --project=build/compile_commands.json --file-filter='*/sw/app/src/*' --enable=warning,style,performance,portability --error-exitcode=1`. The MISRA addon is **not** added: the MISRA tool is open in ADR-0001 (`coding-sw.md` s.4). | F1 |
| clang-tidy over all of `sw/app/src` | `run-clang-tidy -p build -config-file sw/.clang-tidy '/sw/app/src/'`; GCC-only flags are removed by `--extra-arg-before=--driver-mode=gcc` and an `-Wno-unknown-warning-option`. | F1 |
| target build | `west build -p -b esp32c3_devkitm -d build-esp32c3 sw/app`. The project code already compiles with `-Werror` (`sw/app/CMakeLists.txt:17`); Zephyr's own warnings are not made fatal. | A2, F1 |

**Independence of ID-01.** `identity.json` is written by the owner, not by a tool. ID-01 compares two KiCad files with it. The only tool that writes the title blocks is `hw_set_identity.py`, which `layout_full.py` calls (no second writer).

### 4.4 NFRs
- **Auditability:** every check prints its tool name and version. Python tools are pinned with hashes in `scripts/requirements-ci.txt` (`pip install --require-hashes`, the same practice as `requirements-fab.txt`). This covers ruff, mypy, pytest, reuse, codespell, yamllint, shellcheck-py, actionlint-py, zizmor and pre-commit. cppcheck is the Ubuntu 24.04 package (its version is printed). The Zephyr SDK is pinned by version and checked against the SHA-256 published on its release page.
- **Testability:** each new script has `scripts/tests/test_<name>.py` with at least one passing and one failing fixture per rule. The CI structure (isolation rule, NOT RUN rule, required paths) is tested in `scripts/tests/test_ci_workflow.py` and `test_fab_release_workflow.py`.
- **Security:** `zizmor` covers the workflows. No new secret or write permission is added.
- **Runtime:** each docs job takes under 2 min; the target build takes about 10 min, in parallel.

## 5. Detailed implementation plan

Order: S0 → S8. Each step is one commit (`refactor(hw): ...`, `ci: ...`, `docs: ...` with the IDs). It leaves the green jobs green and changes only the counts it names.

### S0 Golden outputs (before anything changes)
New `scripts/golden_hw.py record|compare <dir>` (Python, for testable normalisation; with `scripts/tests/test_golden_hw.py`: normalisation, the pytest summary, and that `compare` exits 1 on one changed byte). At the commit before S1, `record build/golden` (build output, not committed; the `compare` summary goes into each commit message of S1 to S3) stores:
- the SHA-256 of the stored `.kicad_sch`, `.kicad_pcb`, `.kicad_dru` and `.placement.json`;
- `ci_hw.sh` ERC, DRC and gate counts;
- pytest pass counts per suite;
- the outputs of `run_full.sh` (schematic and netlist);
- `pcb_full.py` (placed board, fixed seed);
- `pcb_rules.write_dru`;
- `pcb_finish`/`pcb_stitch` on the stored board.

S1 to S3 compare against it. When S5 item 4 has run (identity applied, library renamed), the golden set is re-recorded right after that commit (`golden_hw.py record build/golden-s5`), and S8 compares against the newest record. The re-record is listed in the S5 commit message with the reason. Where the project name appears inside an output, the compare replaces `busy_light_spike` with `busy_light_v0` first.

### S1 Delete obsolete material (before the move, so that no deleted file is a leftover of the move)
1. Commit the pending `FREECAD_QT_QPA_PLATFORM` change first.
2. `scripts/ref_closure.py` (new in S1, with `scripts/tests/test_ref_closure.py`: hits by import, by path string and by file name; class sorting per section 4.1; reads `path-map.tsv`). It is run on the S1 list; the result goes into the commit message.
3. Delete per the table in section 4.1; edit the class (a) and (c) files; add the `deleted@<sha>` rows to `path-map.tsv` (the sha is the S1 commit's parent). The `r58` profile is not touched in S1 (S8).
4. `hw/kicad/README.md`: "Deleted at <sha>; last commit with the files: <sha>".
5. **Verification:**
   - Stored board files unchanged (SHA-256).
   - ERC/DRC/gate counts equal to S0 **for the stored P1 board**; the 46 mm board's lines are gone from `ci_hw.sh` output.
   - The golden generator outputs of S0 are equal.
   - The test counts drop only by the deleted tests, listed in the commit message.

### S2 Move
1. `git mv` per section 4.1 (the S1 deletions are already done). The KiCad files are renamed `busy_light_spike.*` → `busy_light_v0.*`. The `drc_pass1..3.json` files move to `docs/verification/reports/hw-v0-drc/`.
2. `scripts/hw_rename_project.py <pro> <new stem>` (new, with test): rewrites `meta.filename` and `top_level_sheets[].filename/name` in the `.kicad_pro` with the `json` module, and keeps everything else byte for byte. **Owner Q4:** this edits a `.kicad_*` file with a repository script rather than a KiCad API. KiCad 10 has no API that renames a project.
3. Update the path references in the live files. The exact file list is the union of:
   - `git grep -lE 'spike-gate|busy_light_spike|board-p1'` minus the historical folders of A2, the KiCad files, `tests/data/`, and the controlled texts `docs/requirements/**`, `docs/decisions/**`, `docs/risk/**` (class (b): never edited by this plan; their old paths resolve through `path-map.tsv`);
   - the relative joins inside the moved code, `git grep -lE '/ "(src|sim)"|\$HERE/(src|sim)|HERE.parent / "src"|"\.\.", "src"|parents\[[0-9]\]' -- hw/kicad hw/sim scripts mech` (the last two catch `os.path.join(..., "..", "src")` and `parents[N]`, whose depth changes because `tests/` moves up one level) (about 52 `/ "src"` and 17 `/ "sim"` joins in `spike-gate/tests/*.py`, and the `"$HERE/src/..."` calls in the drivers, which move into `gen/` and so become `"$HERE/..."`).

   The list is committed as `hw/kicad/README.md` § "Files changed by the move". `hw/kicad/path-map.tsv` gets one row per moved prefix. Draft plans 12, 14, 16 and 17 get one dated path-note line. No ADR is edited: their old paths stay valid through the path map (Q2).
4. Specific consumers:
   - `store_p1.sh` → `gen/store_v0.sh`, with an explicit keep list (`README.md`, `identity.json`, `known-open-violations.json`) and a test that these survive a store. It writes the DRC pass reports to `docs/verification/reports/hw-v0-drc/`.
   - `ci_hw.sh` DQ-05 fallback reads the new report folder.
   - `fab-release.yml`: `BOARD`, the `paths` filter, the two spike-gate pytest steps (lines 52-53), and a missing board fails (line 86 exits 0 today).
   - `hw/sim/scripts/power_budget.py`: the path to `ilim_steps` (`hw/kicad/sim`); `bulk_cap_bounds.py` reaches it through `power_budget` and needs no change. `dc_bias_caps.py:30` (the path to `led_cells`, now `hw/kicad/gen`).
   - `scripts/ci_hw.sh`: `is_spike_board` (lines 27, 30, 39; its `spike-gate/board/*` branch was removed in S1) becomes `is_product_board` for `hw/kicad/v0/*`.
   - `pyproject.toml`: `testpaths` drops the non-existent `hw/kicad/src` (line 68).
   - `REUSE.toml`: `hw/kicad/**/*.sh` and `hw/kicad/gen/**`; the stale `hw/kicad/spike/**` and `hw/kicad/src/**` entries are removed.
   - Skills `pcb-route-and-gate` and `readme-refresh`.
5. **Verification:**
   - SHA-256 of `.kicad_sch`, `.kicad_pcb`, `.kicad_dru` and `.placement.json` equal to S0.
   - `pcbnew.LoadBoard` and `SETTINGS_MANAGER().LoadProject()` on the renamed project succeed.
   - ERC/DRC/gate counts equal to those after S1.
   - pytest counts equal.
   - `reuse lint` passes.
   - Path-like old names (the old folder, the old stem, `board-p1/` or `"board-p1"` as a path or string, `store_p1`) occur only in this allowed set (narrowed in S2 on 2026-12-07: prose such as "the first board-p1" names an earlier stage and is history, and a path inside `git show <commit>:` keeps its old path by definition; the DEV log `docs/standards/deviations.md` is a record and is added to the set):
     - the A2 historical folders;
     - the class (b) controlled texts;
     - `docs/plans/18-*` (this plan);
     - the Draft plans 12, 14, 16 and 17 (path-noted);
     - `hw/kicad/path-map.tsv` and `hw/kicad/README.md`;
     - `tests/data/`.

     `scripts/tests/test_s2_leftovers.py` (deleted again in S8) asserts this; it and `scripts/golden_hw.py` build the pattern from parts so that they do not match themselves. (The link check exists only from S4; S4 verifies the class (b) texts through the path map.)

### S3 Python under the lint policy
1. `pyproject.toml`: remove the `spike-gate` exclude; per-file ignores for `hw/kicad/tests/*` (`PLR2004`, `PLR0913`, `PLR0917`) as for the other test folders.
2. `ruff check --fix`, `ruff format`, then fix the rest by hand. PLC0415 (lazy `pcbnew` imports) is kept only where the import must be lazy, with `# noqa: PLC0415  pcbnew only inside KiCad`.
3. mypy: `[[tool.mypy.overrides]]` with the module names of `hw/kicad/gen/*.py` and `hw/kicad/sim/*.py`, listed by name (they are top-level modules on `sys.path`; `scripts/tests/test_pyproject.py::test_mypy_override_lists_every_gen_and_sim_module` keeps the list complete), with `disallow_untyped_defs = false`, `disallow_untyped_calls = false`, `check_untyped_defs = true`; plus `[[tool.mypy.overrides]] module = ["pcbnew", "kiutils.*"]` with `ignore_missing_imports = true`. Before S3, measure strict mypy on `hw/sim/scripts` and `mech/analysis` and record the counts. If either is above 50, it gets the same override and an entry in the plan 19 list.
4. Add `hw/kicad/tests/test_holdoff_tolerance.py` (the file has no test today; rule 6).
5. **Verification:** ruff and mypy clean; the golden generator outputs of S0 are equal; hardware test count equal to S1 plus the new test.

### S4 Repository and document checks
Create, each with `scripts/tests/test_<name>.py`, all with the signature `main(argv: list[str] | None = None) -> int` and the output `path:line: RULE message`:
- `scripts/check_requirements.py` and `scripts/req_banned_words.txt`. The item parser inside `check_traceability.main()` (line 21) is refactored into `scripts/req_parse.py` (`parse_items(path: Path) -> list[Item]`, `Item` a frozen dataclass with `id`, `title`, `fields: dict[str, str]`, `line`) and shared. Tests: `scripts/tests/test_req_parse.py`; `check_traceability.py` output equal before and after (`314 items, 0 errors, 0 warnings` at b9ae27c).
- `.github/ci-jobs.json`: each CI job with its state `green` or `red` and, for red, the owner and the closing item. `test_ci_workflow.py` reads it for the isolation rule, and `test_precommit.py` reads it to check that the pre-commit hooks are only green checks. ADR-0033 (S7) refers to this file; it does not hold the list itself. The file is created in S4 and updated in every step that adds a job.
- `scripts/check_records.py` and `docs/id-reservations.md`.
- `scripts/check_links.py`.
- `scripts/check_controlled_language.py` and `scripts/controlled_terms.txt`.
- `scripts/check_changelog.py`.
- `scripts/check_repo_hygiene.py` and `scripts/hygiene.toml`.
- `scripts/ref_closure.py` (from S1).
- `.codespellrc`, `.yamllint`, `.pre-commit-config.yaml` (`repo: local` hooks; only the checks that are green, see the merge rule).
- `scripts/requirements-ci.txt` (hashed pins). Test: `scripts/tests/test_requirements_ci.py` checks that every requirement line carries `--hash=sha256:` and an exact `==` version.
- `check_license_map.py`: the root config files `.pre-commit-config.yaml`, `.yamllint`, `.codespellrc` are code (Apache-2.0); they are added to `REUSE.toml` and the map.

Also: fix the 4 shellcheck findings, the 7 zizmor findings and the true codespell findings. Then `ci.yml`: the docs and repo jobs of section 4.2, with the isolation rule. **Verification:** every new test passes. Each check is run on the repository and its count recorded in the commit message. Expected red: requirements lint, controlled-language lint, changelog lint until S7.

### S5 Hardware gates blocking, identity rules, HW-024
1. `scripts/ci_hw.sh`: blocking by default (`HWQ_BLOCKING` removed). Modes `--base` and `--quality`; worst exit code over all steps; `--allow-not-run`; the regeneration check removed (F5). Tests in the existing `scripts/tests/test_ci_hw_script.py`: each mode runs only its steps; a failing step does not stop a later one; NOT RUN gives exit 2, or 0 with `--allow-not-run`.
2. `scripts/hwq/rules_id.py` (ID-01, ID-02), SQ-19 in `rules_sch.py`, DQ-07 in `rules_dq.py`, registered in `gate.py`. The policy `busy-light-p1.json` is renamed `busy-light-v0.json`, with its consumers `scripts/ci_hw.sh:73`, `scripts/tests/test_ci_hw_script.py:114`, `scripts/tests/test_hwq_policy.py:13`, `scripts/tests/test_hwq_policy_r58r8.py:15` and `scripts/tests/test_hwq_stored_sheet_legibility.py:19`. Input of ID-01 and ID-02: `gate.py` gains `--identity <path>`, the policy gains the field `identity_file` (default `hw/kicad/v0/identity.json`), and `ci_hw.sh` passes it. A missing file makes ID-01 and ID-02 NOT RUN, which is exit 2 under the NOT RUN rule. Tests: `scripts/tests/test_hwq_rules_id.py` and cases in the existing rule tests, with fixtures in `hwq_fixtures.py`.
3. Draft **HW-024 Board marking** in `docs/requirements/hw.md`:
   - **Statement:** The bare board shall carry the product name and the hardware revision as copper or silkscreen text.
   - **Rationale:** a built unit must be traceable to its design files (RV-027 B1); SYS-024 asks for the hardware revision to be reported.
   - **Parent:** SYS-024 (Draft; the owner approves both).
   - **Acceptance criteria:** the text `busy-light <revision>` is legible on the bare board at arm's length; the revision equals the revision of the design files (check ID-02 passes).
   - **Verification method:** Inspection. **Verified by:** TC-220. **Category:** Auditability. **Regulatory:** RED/EMCD traceability marking *(guidance)*. **Priority:** Must. **Status:** Draft.
   - Plus **TC-220 Board marking** in `docs/verification/test-cases-hw-mech.md`, and a row for HW-024 in `docs/regulatory/compliance-matrix.md` (traceability marking; guidance, evidence: none yet).
4. After the owner approves HW-024 **and** writes `hw/kicad/v0/identity.json`:
   - `hw/kicad/gen/identity.py` (new) is the only writer of title-block values:
     - `load(path: Path) -> Identity` (a frozen dataclass with `product`, `title`, `revision`, `date`);
     - `apply_to_schematic(sch: kiutils.schematic.Schematic, ident: Identity) -> None` (`kiutils`, no pcbnew);
     - `apply_to_board(board: "pcbnew.BOARD", ident: Identity) -> None` (pcbnew, imported inside the function): sets the title block and replaces the one B.Silkscreen identity text.
   - `layout_full.py` calls `apply_to_schematic` (in place of the literal at line 1085), and `pcb_finish.py` (lines 10, 177, 361 write `busy-light P1 <rev>` to B.SilkS today) calls `apply_to_board` for the identity text, so there is one writer.
   - The library nickname `busylight_gate` is also renamed in `lib_tables.py`, `layout_sch.py`, `run_finish.sh`, `store_v0.sh` and `test_lib_tables.py`.
   - `scripts/hw_set_identity.py <v0 dir>` (new) runs both on the stored files. It also renames the symbol library `busylight_gate` → `busy_light` (the lib_id in the schematic and `sym-lib-table`).
   - Tests: `hw/kicad/tests/test_identity.py` (both functions, on copies in `tmp_path`: the s-expression diff is limited to the title block, the one text and the library nickname).
   - Until this item runs, ID-01 and ID-02 fail; they are in the red `hardware-quality` job.

### S6 Software gates
1. `scripts/ci_sw.sh`: worst-exit-code pattern; modes `--tests` (the `software` job as today), `--static` (cppcheck, full clang-tidy) and `--target` (target build).
2. The SDK: the minimal tarball `zephyr-sdk-<ver>_linux-x86_64_minimal.tar.xz` plus the `riscv64-zephyr-elf` toolchain tarball, downloaded with `curl` and checked with `sha256sum -c` against the `sha256.sum` of that release (no `west sdk install`, so that A3 is replaced by a hash-checked download), cached by `actions/cache` keyed on the version. The Espressif blobs are fetched with `west blobs fetch hal_espressif`, and their hashes are checked by west from the module's manifest. `test_ci_workflow.py` asserts the version variable, a `sha256sum -c` line and the cache key.
3. `.github/workflows/mutants.yml`: `schedule: weekly` and `workflow_dispatch`, running `scripts/run_mutants.sh`. `test_ci_workflow.py` asserts the triggers and the command.
4. Record the first results of `software-static` and `software-target` in `docs/verification/reports/sw-gates-2026-12.md`. A finding that is not fixed in S6 goes to the plan 19 list.

### S7 Documents
- `CHANGELOG.md` restructured to the six types. Each existing entry is kept: long entries are split, not shortened, so that no fact is lost; a bullet over 300 characters becomes several bullets.
- `docs/process/README.md` s.8 and `verification-strategy.md`: the gate table, the isolation, merge and NOT RUN rules.
- `docs/standards/hw-quality-rules.md`: blocking, and the rules SQ-19, DQ-07, ID-01, ID-02.
- **ADR-0033** "All quality gates block" (options A, B, C of section 3, with the isolation and merge rules), Proposed. ADR-0029 is itself only Proposed, so nothing is superseded: ADR-0033 states that, when accepted, the report-only clause of ADR-0029 no longer applies. The rest of ADR-0029 stays Proposed for the owner.
- `README.md`: new paths; the status lists the red jobs.

### S8 Remove the r58 profile and the P1_PROFILE switch (owner D3)
Scope, exact by construction: every hit of
`git grep -nE '\br58\b|"r58"|P1_PROFILE|PROFILE_R58|DEFAULT_PROFILE|prof\("r58"\)' -- '*.py' '*.sh' '*.yml' '*.toml'`
at the S7 commit, except the comment at `hw/sim/scripts/power_budget.py:43` that names the unanchored U7 model `r58` of `ilim_steps` (a limit model, not the board profile). At b9ae27c that is about 65 files: generators, `hw/kicad/tests`, `mech/analysis` (`housing_params.py` `PROFILE_R58`, `check_tolerance.py`, `test_check_tolerance.py`, `test_housing_r58.py`), `hw/sim/scripts/dc_bias_caps.py` and its test, `scripts/fab_check.py`, `scripts/fab_p1.sh`, `scripts/layout_gate.py`, the `scripts/tests` that use them, `run_in_kicad.sh`, both workflows and `pyproject.toml`. The hit list is committed in the S8 commit message.

Rules for each hit:
1. The profile `r58r8` is the only profile. `prof(name)` and `require_profile(path, name)` stay and accept only `r58r8`. The guard against a board of another profile stays: `fab_p1.sh` and `pcb_finish`/`pcb_fix`/`pcb_ring` still refuse a board whose `placement.json` carries another or no profile. A board without the key is refused, as today; the `DEFAULT_PROFILE = "r46"` sentinel becomes `None` with the same refusal.
2. `P1_PROFILE` is no longer read; setting it to anything other than `r58r8` makes the tools exit 2 with a message, so an old command line cannot silently run the wrong profile.
3. A test that asserts facts of `r58` is deleted. The exact set is `pytest --collect-only -q -m r58` in `hw/kicad/tests`, plus the tests of the root suite that pass `"r58"` explicitly (listed by the grep). That includes the marked tests in kept files such as `tests/test_ilim_steps.py:179` and `tests/test_sourcing.py:106,131`. Tests of the switch itself (`test_profile_guards.py`, `test_profile_rules.py`, `test_rev8_profile.py`, and the `P1_PROFILE` cases of `test_fab_p1_script.py` and `test_fab_check.py`) are rewritten to test rules 1 and 2.
4. `pyproject.toml`: the `r58`/`r58r8` markers are removed. `ci.yml`: the second hardware test step is removed. `fab-release.yml`: the `P1_PROFILE=r58` run is removed. `test_ci_workflow.py:57-100` asserts the one-step structure.
5. `scripts/tests/test_s2_leftovers.py` is deleted (its job is done).

**Verification:**
- The golden outputs of S0 are equal: schematic, netlist, placed board, DRU, finish/stitch, and `ci_mech.sh` model numbers. The mechanical result must not change, because `r58r8` was already the active profile.
- The removed tests are exactly the listed set.
- All gates that were green stay green.
- The repeated grep returns only `power_budget.py:43`.

## 6. Test and verification plan

| Item | Test | Pass criterion |
|------|------|----------------|
| S2 move | S0 golden SHA-256; KiCad project load; ERC/DRC/gate counts; test counts; `reuse lint`; leftover `git grep` | identical; loads; no live leftovers |
| `hw_rename_project.py` | test on a copy: only the two fields change (JSON compare) | pass |
| `store_v0.sh` keep list | test: a store into a folder with `identity.json` and `known-open-violations.json` keeps them | pass |
| S1 deletion | `ref_closure.py` output empty for kept code; golden outputs; counts | as section 5 S1 |
| S3 lint | ruff, ruff format, mypy; golden generator outputs | 0 findings; identical outputs |
| S4 each new script | `scripts/tests/test_<name>.py`, pass and fail fixture per rule; exit codes 0/1/2 | all pass |
| S5 rules | unit tests on synthetic sheets and boards | pass/fail as designed |
| S5 `hw_set_identity.py` | test on a copy in `tmp_path`: s-expression diff limited to the title blocks, the one text and the lib nickname | pass |
| S8 profile removal | golden outputs; collected `-m r58` set equals the removed set; repeated grep | equal; equal; only `power_budget.py:43` |
| `test_s2_leftovers.py` | the allowed set of S2 item 6 | pass (S2 to S7) |
| CI structure | `test_ci_workflow.py`: isolation rule (no red check shares a job with a green one: the states are read from `.github/ci-jobs.json`), NOT RUN rule, job list; `test_fab_release_workflow.py`: missing board fails | pass |
| HW-024 | TC-220 (inspection of the bare board) | after the order |

No circuit changes, so no simulation applies. The board files change only in S5 item 4, by script, after approval.

## 7. Risks and open questions

**Red jobs at the end of the plan** (D1: each blocks; isolation and merge rules of section 3):

| Job | Why red | Who closes it |
|-----|---------|---------------|
| `hardware-quality` | 19 rules, strict DRC 604, SQ-19, DQ-07; ID-01/ID-02 until S5 item 4 | plan 19 (schematic and silkscreen by script, after the owner approves it); owner: HW-024 and `identity.json` |
| `docs-requirements` | 46 multi-"shall" statements; header contradictions | owner: approve rewritten texts |
| `docs-language` | 41 files, 175 hits | owner: Q1 |
| `software-static`, `software-target` | unknown until S6 | S6 if small, else plan 19 |

Risks:
- R1 The move breaks a hidden path. *Mitigation:* the S0 golden set, the leftover `git grep`, the link check, `reuse lint`, the full suites after each step.
- R2 The profile removal or the lint fixes change generator output. *Mitigation:* the S0 golden outputs cover the schematic, the netlist, the placed board, the DRU and the finish/stitch results.
- R3 A long-red job is ignored. *Mitigation:* the isolation rule; each red job has an owner in the table above; README lists them.
- R4 `kiutils` rewrites more of the schematic than the title block. *Mitigation:* the S5 diff test fails on any other change. Fallback: set the schematic title block through the generator (`layout_full.py`) and store the regenerated file, verified against the S0 golden netlist.

Open questions for the owner (recommendation first):
- **Q1 Controlled-language lint.** Answered 2026-12-07: keep, blocking, in its own red job.
- **Q2 Accepted ADRs with old paths.** Resolved in Draft 4 without an owner question: the path map only. An erratum line would edit an Accepted ADR, and the readiness pass showed that the path map already makes the old paths resolvable. The owner can still ask for erratum lines.
- **Q3 Branch protection** per the merge rule (owner action in the GitHub settings).
- **Q4 `.kicad_pro` rename by a JSON script.** Answered 2026-12-07: yes, recorded as a DEV entry (exception to rule 12).
- **Q5 `identity.json` values.** Answered 2026-12-07: revision `v0.8`.

## 8. Rollout / rollback and traceability

- **IDs created:** HW-024 (Draft), TC-220, ADR-0033 (Proposed), RV-028, SQ-19, DQ-07, ID-01, ID-02, `docs/id-reservations.md`. DEV entry for Q4 if accepted.
- **S8 rollback:** one commit; reverting it restores the two profiles.
- **IDs changed:** no requirement text. No ADR or requirement is edited (Q2). HW-009's amendment text names old paths: it is not changed; the path map resolves them.
- **Rollback:** each step is one commit and can be reverted. S2 and S1 leave the board files byte-identical. A gate that proves wrong is fixed, not disabled; disabling one needs an owner decision recorded in a journal file.
- **Owner actions:** approve this plan; answer Q1 to Q5; approve HW-024 and SYS-024, write `identity.json` (unlocks S5 item 4); branch protection per the merge rule.

## 9. Review resolutions (RV-028)

The comprehension pass explained the plan correctly. Its eight unclear points were resolved:
1. The r46 remnants are listed exactly in 4.1.
2. The profile key `r58r8` is kept.
3. The identity order is fixed in S5 item 4.
4. The library rename waits for HW-024 too.
5. The `r58r8` test files keep their names.
6. The count is 41 files and 175 hits.
7. A Draft parent is acceptable; the owner approves both.
8. The revision is explained in Q5.

The antagonistic pass (24 findings) was verified against the repository:

| # | Sev. | Resolution |
|---|------|-----------|
| 1 | Critical | Accepted. `ilim_steps.py` is kept and moved (4.1); the delete list comes from the plan 13 annex C freeze list plus the closure check. |
| 2 | Critical | Accepted. Isolation rule: red checks in their own jobs; worst-exit-code scripts; tested. |
| 3 | Critical | Accepted. Merge rule: only green jobs are required; pre-commit holds only green checks. |
| 4 | High | Accepted. A1 rewritten; `hw_rename_project.py`; project-load verification; owner Q4. |
| 5 | High | Accepted. KiCad files and `tests/data` are excluded from the text rewrite; the exact list is committed; the grep includes `board-p1`. |
| 6 | High | Accepted. The profile key `r58r8` stays. |
| 7 | High | Accepted. `gate.net` and `full-r58.net` are kept; `button_zone.py` and the drivers are in the delete list; closure check. |
| 8 | High | Accepted. The DRC pass reports move to `docs/verification/reports/hw-v0-drc/` (HW-009). |
| 9 | High | Accepted. `store_v0.sh` keep list with a test. |
| 10 | High | Accepted. `fab-release.yml` is in S2 and S1; a missing board fails. |
| 11 | High | Accepted. The red set is complete in section 7; changelog red until S7; records lint uses the reservation register; the hygiene title rule moved to ID-01. |
| 12 | High | Accepted. HW-024 rewritten with one "shall" and all fields; TC-220. |
| 13 | High | Accepted. ADR-0033 and SQ-19; `docs/id-reservations.md`. |
| 14 | Medium | Accepted. Draft plans 12, 14, 16, 17 get a path note. |
| 15 | Medium | Accepted. S0 golden outputs include the board generators. |
| 16 | Medium | Accepted. The override lists modules by name, with a completeness test; baseline before S3. |
| 17 | Medium | Accepted. Separate target job without the host variant; cppcheck with `--project`; MISRA addon dropped until ADR-0001; SDK hash; Zephyr warnings not fatal. |
| 18 | Medium | Partly accepted. The bracket rule follows the owner's approved convention; the word limit applies to the Statement only. One-"shall" stays blocking (process s.4). |
| 19 | Medium | Accepted. One NOT RUN rule; the dead regeneration check is deleted. |
| 20 | Medium | Accepted. Link-check token rules defined in 4.3, with tests. |
| 21 | Medium | Accepted. REUSE and license-map entries in S2 and S4. |
| 22 | Medium | Accepted. Simulation files go to `hw/sim/scripts`. ADR-0033 states that the generator code becomes product code under the full lint policy (S3); the `spike_*` DRU rule names are renamed by plan 19 (a `.kicad_dru` content change). |
| 23 | Medium | Accepted. The 46 mm board stays in S2 and goes in S1; S1 states which counts change. |
| 24 | Low | Accepted: hashed pins; one title-block writer; the owner writes `identity.json`; CHANGELOG entries split, not shortened; pending change committed before S1. Not accepted: the mutants workflow fails on a surviving mutant, which is visible but deliberately not a PR gate (15 min run). |

The readiness pass (NO-GO on Draft 2) was resolved in Draft 3:

| Gap | Resolution |
|-----|-----------|
| B1 not approved; owner questions open | Expected: the owner approves the plan and answers Q1 to Q5 before S2. |
| B2 RV-028 record missing | Written with Draft 3: `docs/reviews/RV-028-plan-18-goldfish.md`. |
| B3 SQ-18 reserved for plan 14 | The MPN rule is SQ-19; SQ-18 is seeded in `docs/id-reservations.md`. |
| B4 link check versus unchanged Approved texts | `hw/kicad/path-map.tsv` (old prefix, new prefix or `deleted@<sha>`); the link check and `ref_closure.py` resolve old paths through it. |
| B5 S1 closure could not pass | The closure sorts hits into classes (a) to (d), with the files listed in section 4.1; only class (a) and (c) files are edited. |
| relative path joins | Added to the S2 file list (`/ "src"`, `/ "sim"`, `$HERE/src`). |
| `test_ilim_steps.py` imports `layout_full`; `gate.net` fixture | Simulation files stay next to the generators in `hw/kicad/sim`, which follows D2. Their tests stay in `hw/kicad/tests`. `power_budget.py` gets the new path. |
| `holdoff_tolerance.py` has no test | S3 item 4 adds it. |
| CI test needs a file from S7 | `.github/ci-jobs.json` from S4; ADR-0033 refers to it. |
| title-block writer | `hw/kicad/gen/identity.py` with three signatures; `layout_full.py` and `hw_set_identity.py` call it. |
| parser refactor | `req_parse.parse_items` with a test; the traceability output must be equal. |
| deliverables without a test | `golden_hw.py`, `requirements-ci.txt`, `mutants.yml`, SDK pin, pre-commit hooks, mypy override: a test each (S0, S4, S6, S3). The path map is exercised by the link-check tests. |
| `pyproject.toml` stale entries | `testpaths` in S2 (move); markers in S8. |
| policy rename consumers | Listed in S5 item 2. |
| ADR-0029 is Proposed | Wording in S7: nothing is superseded. |
| target build unmeasured (A3) | Accepted as an open measurement in S6. |
| `.kicad_prl`, `fab-release.yml` pytest steps | Noted in 4.1 and S2 item 5. |

The second readiness pass (NO-GO on Draft 3) was resolved in Draft 4:

| Gap | Resolution |
|-----|-----------|
| B1 the r58/P1_PROFILE removal touches about 65 kept files not listed | Moved to its own last step S8. Its scope is defined by a search pattern, with rules for each hit: the guard stays, the switch is refused, the deleted tests are the collected `-m r58` set, the switch tests are rewritten. Verified by the S0 golden outputs, including the mechanical model. |
| B2 S2 edit set versus unchanged controlled texts | Requirements, ADRs and the risk register are excluded from the S2 edit set. The leftover criterion lists the allowed set, asserted by `test_s2_leftovers.py`. Q2 is resolved as "path map only", so no ADR is edited. |
| closure table incomplete; class rule | Classes by path alone; missing files added (ADR-0025, ADR-0026, `hw.md:190`, `.gitignore`, `v0/README.md`, skill, evidence README lines, the analysis write-up as a record). |
| policy consumer | `test_hwq_stored_sheet_legibility.py:19` added. |
| `bulk_cap_bounds.py`, other path users | Corrected; `dc_bias_caps.py` and `ci_hw.sh` named; the others are in the S2 grep. |
| plan numbers unique fails on the annex | Annex rule `NN-annex-*`. |
| ID rule input | `--identity`, policy field `identity_file`, NOT RUN when missing. |
| `ci_hw.sh` modes untested | Tests named in `test_ci_hw_script.py`. |
| mypy test name | Covers gen and sim. |
| skill edits, path map | The link check covers `.claude/skills/*.md`; the path map is exercised by the link-check and leftover tests. |

The third readiness pass (NO-GO on Draft 4) was resolved in Draft 5:

| Gap | Resolution |
|-----|-----------|
| B1 the move and the deletion contradicted each other (S2 files still under `spike-gate/` during the move) | The order is swapped: S1 deletes, S2 moves. The class (a) list includes the consumers of the 46 mm board (`ci_hw.sh:27`, `test_fab_check.py:199,446`, `test_readme_images.py:20`). Fixtures in `tests/data` are class (e), not edited. Any other file type stops S1. |
| B2 the link check could not be green | Placeholder segments (`NN`, `nnn`, `YYYY-MM-DD`) are skipped; paths that never existed pass only through `scripts/links-allow.txt` with a reason; seeded in S4 from the first run. |
| B3 S8 golden versus S5 item 4 | Golden set re-recorded right after S5 item 4; S8 compares with the newest record. |
| relative joins | `"..", "src"` and `parents[N]` added to the S2 grep. |
| link criterion before S4 | Moved to S4. |
| records lint red | Seed includes plan 19 and ADR-0033; templates excluded. |
| S8 exception file | `power_budget.py:43`. |
| second identity writer | `pcb_finish.py` calls `apply_to_board`; library rename consumers listed. |
| `is_spike_board` lines; marker step; mypy pcbnew; SDK mechanism; compliance row; 1 MB image; self-matching; header rule | Each fixed in the text. |
| `check_part_evidence --netlist` unmeasured | Accepted: measured in S5 when the hardware job runs it; a failure is a finding, not a plan gap. |
