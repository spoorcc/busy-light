# 21 -- Board identity: version-free stored files, revision stamped at fab time (design doc)

- **Status:** **Done** (owner, Ben Spoor, 2026-12-08, decision D41 in `docs/journal/2026-12-08-board-identity-plan.md`,
  after the report `docs/verification/reports/plan-21-identity.md` and green CI on 966fc64; recorded by the assistant).
  Was **Approved** (owner, Ben Spoor, 2026-12-08, "Approve as written", Q1, Q2, Q4, Q5, Q6 as recommended,
  Q3 pre-approved; decisions D32 to D39 in `docs/journal/2026-12-08-board-identity-plan.md`; recorded by the
  assistant). Text: Draft 7 (readiness GO on Draft 6, RV-030; Draft 7 adds its 14 non-blocking points, section 9).
- **Date:** 2026-12-08  **Owner:** Ben Spoor
- **Amendment of 2026-12-08 (owner decision D40, S2):** `hw_set_identity.py` writes the schematic with the generator
  (`layout_full.write` into a temporary folder; only the schematic is copied), not with a kiutils edit: the kiutils edit
  re-formats about 60 numbers and so fails the byte-for-byte cross-check. Section 5.2 is read with this change. Also
  found in S2: pcbnew mirrors `HW_REV` into the board file as `(property "HW_REV" "unreleased")`; the S3 stamp compare
  allows that line (journal of the same day).
- **Area:** hw (generators, stored board folder, symbol library name); project (fab flow, fab-release workflow, hwq
  rules, plan 18 note)
- **Requirements addressed:**
  - new **HW-024 Board marking** (Draft; text in section 4.6; drafted into `docs/requirements/hw.md` in S0; the ID was
    reserved inside plan 18 for the same meaning);
  - process `docs/process/README.md` s.9 (no version labels in live files; a release is an annotated signed tag plus
    `docs/verification/releases/<version>.md`). The library rename (D31) traces to s.9 only as name hygiene; see Q5.
  - HW-008 and HW-009 (Approved) are **not** amended. The package keeps meeting them; the manifest gains fields
    within HW-009's "records of the build".
- **Decisions used:** D15, D26 (journal `docs/journal/2026-12-07-plan-20-names-one-board.md`); D28 to D31 (journal
  `docs/journal/2026-12-08-board-identity-plan.md`); new **ADR-0034** "Board revision is stamped at fab time"
  (Proposed, drafted in S0).
- **Replaces:** the identity design of plan 18 S5 items 2 (ID rules part) and 4 (`identity.json`, `identity.py`
  with `apply_to_board`, `hw_set_identity.py` writing a revision, `gate.py --identity`, policy field
  `identity_file`). Plan 18 is not approved for S5; S0 adds a note to its header.
- **EGM review record:** RV-030

## 1. Problem definition

The stored board carries the bottom silkscreen text `busy-light P1 f2abd32`.
1. `P1` is a version label in a live file (s.9). Plan 20 allow-listed it (D15): six rows in
   `scripts/version-names-allow.txt`.
2. `f2abd32` is the commit of the tools that ran `pcb_finish.py` (`board_id()`, `hw/kicad/gen/pcb_finish.py:167`),
   not of the board files. A built board cannot be traced to its design files.
3. The schematic title block says `busy-light full board (spike, exploratory)`, revision `spike`, "ADR-0012 is
   Proposed" (ADR-0012 is Accepted). The board file has no title block.

Why now: plan 20 is Done (D25). The gate plans of plan 18 part 2 would otherwise check a board that still carries the
old text.

**Out of scope:** serial or batch numbers; the product or housing label (RED Art. 10(6) concerns the product);
firmware reporting of the hardware revision (SYS-024 is Draft; the board has no revision-ID resistors); making the
hwq gate blocking; DQ-07 (the 56 bottom-map texts equal designators by design, so DQ-07 needs its own decision); the
ADR-0016 gate-fragment generator `hw/kicad/gen/layout_sch.py`, whose title block says `spike, version 3b`
(a spike of its own, a follow-up item); firmware tags `sw-*` (Q4 only names them).

## 2. Constraints and assumptions

- C1 A file cannot contain the commit or tag that contains it.
- C2 The stored board comes from placement, Freerouting and three finishing passes. Freerouting is not deterministic:
  the plan changes the stored board **in place** with a script and never re-routes it.
- C3 The Gerbers are made by `kikit fab jlcpcb` (pcbnew plotter) from a KiKit panel.
- C4 No git tags exist (2026-12-08).
- C5 The hwq policy `scripts/hwq/policy/busy-light.json` is an owner file; this plan does not change it.
- C6 CLAUDE.md rule 12 (CAD changes through KiCad APIs): board and schematic changes go through pcbnew and kiutils.
  The project file `.kicad_pro` is JSON that KiCad's own Python API does not write; it is edited with Python `json`, as
  `pcb_full.write_project` already does (`hw/kicad/gen/pcb_full.py:917`). ADR-0034 records this reading of rule 12.
- A1 (checked 2026-12-08, KiCad 10.0.8, session scratchpad) A board text `busy-light ${HW_REV}` shows
  `busy-light unreleased` when the project file holds `"text_variables": {"HW_REV": "unreleased"}`;
  `kicad-cli pcb export gerbers -D HW_REV=<x>` gives different B.SilkS Gerbers for two values;
  `BOARD.SetProperties()` after loading does not change the shown text. A pcbnew save does not rewrite `.kicad_pro`
  (RV-030 reviewer, scratchpad).
- A2 (checked by RV-030 reviewers with `--help`, kicad-cli 10.0.8) `pcb drc`, `sch erc`, `pcb export gerbers` and
  `pcb export pdf` take `-D`; `sch export bom` and `sch export netlist` do not. The assembly PDF of `fab.sh` plots no
  B.SilkS and no title block. So `fab.sh` passes `-D` to no command: every tool reads the value from the stamped
  project file and the literal board text.
- A3 (**not checked**) KiKit 1.8.1 `panelize` keeps board-level texts of the source board unchanged. The plan does not
  rely on it: the stamp writes a literal text before panelizing, and `check-panel` (4.2) checks the panel file.
- A4 Widths at 1.0 mm height, 0.15 mm stroke (pcbnew, 2026-12-08): `busy-light P1 f2abd32` 17.87 mm,
  `busy-light 0000000-dirty` 20.25 mm, `busy-light hw-10.10.10` 18.87 mm, `busy-light hw-100.100.100` 21.73 mm,
  `busy-light hw-1.0.0-3-g8bc0055-dirty` 31.44 mm. Glyph widths (fifth RV-030 readiness reviewer, seven of a glyph
  after `busy-light ` and before `-dirty`): digits `0-9` 20.25 mm; `a`, `b`, `d` 19.92 mm; `c`, `e` 19.58 mm; `f`
  17.58 mm. Digits are the widest, so `WIDEST_HEX = "0"`. (An earlier reviewer's note that all 16 are equal was
  wrong; S0 measures them again.)
- A5 The board design rules allow text down to 0.8 mm / 0.08 mm (`busy_light.kicad_pro`, written by
  `pcb_full.py:942`); `fab_check.py` has no silkscreen-text rule. The fabricator's published minimum line width is not
  known to this plan (a reviewer recalls about 0.153 mm for JLCPCB, unchecked). S0 records the published value with its
  source; if it is above 0.15 mm, `TEXT_STROKE_MM` and the ID-02 limit take that value (the 56 bottom-map texts are
  then a follow-up finding, not changed here).

## 3. Alternatives considered (recorded in ADR-0034)

| | Option | For | Against |
|---|---|---|---|
| **A (chosen, D28)** | Stored files hold `${HW_REV}` (project default `unreleased`); `fab.sh` stamps a literal revision, computed from git, into a work copy | No version in stored files (s.9); the revision comes from the commit that is built, so it cannot be stale or guessed; untagged builds are visibly not releases | The ordered board differs from the stored board in one text and the title block; needs the checks of 4.2 that the stamp is exact and complete |
| B | A release commit writes the planned tag into the stored files (plan 18 S5 amendment) | Stored file equals ordered file | Version label in live files; the tag is a promise until created (C1); a forgotten release commit leaves a wrong text |
| C | Keep the commit of the tools, drop `P1` only | No new code | Does not identify the board files |
| Do nothing | | | Leaves defects 1 to 3 and the allow-list rows |

## 4. Technical plan

### 4.1 Stored files (no version)
- Board: exactly one board-level text on B.SilkS, `busy-light ${HW_REV}`, mirrored, 1.0 mm high, 0.15 mm stroke
  (A5), placed by the finishing step in a free place large enough for `RESERVE_TEXT` (below) at the same position and
  justification. No fallback: if no place is free, `pcb_finish.py` exits 1 (today it shrinks to 0.8 mm or drops
  `busy-light `).
- `RESERVE_TEXT` = `busy-light ` + seven times the widest glyph of `0-9a-f` + `-dirty` (S0 fixes the glyph; Draft 1
  used `0`, which is not the widest in every font).
- Project file `busy_light.kicad_pro`: `"text_variables": {"HW_REV": "unreleased"}`. KiCad shows
  `busy-light unreleased` in the editor, DRC and renders.
- Title blocks of the schematic and the board: title `busy-light`, revision `${HW_REV}`, no date (an absent `date`
  node and `""` both count as empty), company `busy-light`, comment 1
  `Revision: the hw-x.y.z tag of the fab package (ADR-0034)`, no other comment. No status claim (Q2).
- Symbol library: nickname and file `busylight_gate` become `busy_light` (D31): `busylight_gate.kicad_sym` is renamed
  `busy_light.kicad_sym`; `sym-lib-table`; the schematic `lib_id`s **and** the cached `lib_symbols` names (7 `lib_id`s and 7 `lib_symbols` names).
- The pipeline keeps it: `pcb_full.write_project` and `lib_tables.write_minimal_project` (`lib_tables.py:64-74`, the
  project file that `layout_full.write` puts next to the generated schematic, `layout_full.py:924-927`) call
  `identity.apply_to_project`; `pcb_finish.py` calls `identity.set_title_block` and `identity.place_board_text`;
  `layout_full.py` calls `identity.apply_to_schematic`. A full re-route and store therefore produces the same identity
  (RV-030 F7).
- **Rule: every project file next to a file that uses `${HW_REV}` defines it.** Without it, strict ERC reports
  `unresolved_variable` as an **error** for the title block, and DRC reports the same for the board text (RV-030
  readiness reviewer, kicad-cli 10.0.8, scratchpad). That would break `run_full.sh:10` (strict ERC of the generated
  schematic) and `hw/kicad/tests/test_layout_full_board.py:278-283`.

### 4.2 Fab-time stamp (`scripts/fab_identity.py`, called by `scripts/fab.sh`)

**Revision** (`fab_identity.py revision`, one call; `fab.sh` uses its JSON for the text, the manifest and the notes and
drops its own `git describe` line, `fab.sh:65`):
1. `git rev-parse --verify HEAD` fails (not a repository, "dubious ownership", git missing) -> exit 2 with git's
   message. `commit` = the full SHA; `short` = its first 7 characters (always 7; `--short` can return more).
2. `dirty` = `git status --porcelain --untracked-files=no` is not empty (tracked changes anywhere), **or**
   `git status --porcelain --untracked-files=all --ignored -- <board folder>` lists any path other than
   `*.kicad_prl` (any change, new or ignored file inside the board folder; the `.kicad_prl` is KiCad's git-ignored
   view-settings file, `.gitignore:13`, copied in by `store_board.sh:27` and `run_finish.sh:26`, not a design input
   and not copied by the stamp). Untracked files outside the board folder, such as CI's `fab-package/`, do not count
   (RV-030 F1).
3. `board_ok` = the board path is the stored path `hw/kicad/board/busy_light.kicad_pcb` (a board elsewhere, e.g. under
   `build/`, is never a release).
4. `tags` = `git tag --points-at HEAD --list 'hw-*'` filtered by
   `TAG_RE = ^hw-(0|[1-9][0-9]?)\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]?)$` (two digits per field, so every allowed tag fits
   `RESERVE_TEXT`; S0 proves the widest, `hw-99.99.99`). More than one -> exit 2 (ambiguous). `hw-*` tags that do not
   match `TAG_RE` are listed as a warning.
5. `text` = the tag when exactly one matches and not `dirty` and `board_ok`; otherwise `short`, plus `-dirty` when
   `dirty`.
6. `release_ok` (needed for orderable, each failure is a named reason): a `--release-tag <t>` was given and equals the
   tag of step 5; the tag is annotated (`git cat-file -t refs/tags/<t>` = `tag`); HEAD is an ancestor of `origin/main`
   (`git merge-base --is-ancestor HEAD origin/main`); `docs/verification/releases/<t>.md` exists at HEAD
   (`git cat-file -e HEAD:<path>`). The tag signature is checked with `git verify-tag --raw` (5.2) and its result is recorded
   (`verified`, `unverified`, `no key`, or `not checked` when gpg is missing); it is not a condition until the owner
   decides Q6. Values (one list, also in 5.2): `verified`, `unverified` (bad or unknown signature), `unsigned` (an
   annotated tag without a signature, the only kind possible today), `no key`, `not checked` (gpg missing),
   `no tag`.

**Stamp** (`fab_identity.py stamp`): only a board folder tracked by git can be stamped (an untracked folder, such as
one under `build/`, gives exit 2 with the message "board folder not tracked"; local experiments on such boards use
`fab.sh` before this plan or copy the folder into a branch). Copy every tracked file of the board folder (board, schematic, `.kicad_pro`,
`.kicad_dru`, `sym-lib-table`, `fp-lib-table`, `*.kicad_sym`, `CUSTOM.pretty/`) to `$work/stamped/`. In the copy:
set `text_variables.HW_REV = text`; with pcbnew replace the one `busy-light ${HW_REV}` text by `busy-light <text>`
and the board title-block revision by `<text>`. The schematic is not edited; its `${HW_REV}` resolves from the
stamped project file. Checks (exit 1 on failure): the stamped text's bounding box lies inside the box of
`RESERVE_TEXT` at the same position and justification; a normalised s-expression compare (`scripts/hwq/sexpr.py`)
of stored and stamped board differs only in that text string and the title block. No identity text in the input ->
exit 2.

**DRC parity** (`fab_identity.py drc-parity <stored drc.json> <stamped drc.json>`): compares the two strict-DRC
reports with `kicad_strict.tally` (`hw/kicad/gen/kicad_strict.py:50`): equal violation types and counts, and both
reports hold the schematic-parity section. Exit 1 on a difference.

**Imports.** `fab_identity.py` runs under `python3 -I`. It imports only the standard library at module level. Inside
its functions it puts `hw/kicad/gen` and `scripts` on `sys.path` the way `scripts/hwq/gate.py:28-29` does and imports
`identity`, `kicad_strict` and `hwq.sexpr`. Reason: `test_fab_release_workflow.py:179-215` resolves module-level
imports only inside `scripts/` and would count these as unpinned third-party modules. `identity.py` imports
`pcb_finish` (and pcbnew, kiutils) inside functions only, so `pcb_finish` -> `identity` is not a cycle.

**Repository.** `revision` and `stamp` take `--repo <path>` (default: the repository that contains the script,
`git -C`); the tests pass a temporary clone.

**Use in `fab.sh`** (exit-code contract `fab.sh:8-10` kept):
- Usage becomes `scripts/fab.sh [--release-tag <tag>] <board.kicad_pcb> <out dir>` (the argument check of
  `fab.sh:27` is rewritten; `FAB_RELEASE_TAG` in the environment is the same as the option, for the workflow).
- The tool check (`fab.sh:36`) and the `mktemp`/`trap` of `$work` (`fab.sh:43`) move before `mkdir` (`fab.sh:34`);
  then `revision`, still before `mkdir`. Exit 2 of `revision` -> `die` (exit 2).
- Stamp next, into `$work/stamped/`, still before `mkdir` of the out dir, so a stamp failure leaves no partial
  package. Exit 1 or 2 -> `die` (exit 2): no later step runs on an unstamped board.
- Strict ERC, strict DRC, `pcb_fabcheck`, power check and placement rules keep reading the **stored** board (the
  layout report keeps naming the stored path, SHA-256 and `git describe`, HW-009 criterion 4). A second strict DRC
  runs on the stamped copy, report `$out/drc_stamped.json` (a package file and release asset, like `drc.json`);
  `drc-parity` compares the two. The exit code of `kicad_strict` on the stamped copy is not a gate of its own (its
  findings are the stored board's findings, already counted by the first DRC); only `drc-parity` decides: exit 1 ->
  `failed+=("stamped DRC")`, exit 2 -> `blocked+=("stamped DRC")`.
- Data flow: `revision --json` writes `$work/revision.json`; `fab.sh` reads `text`, `release_ok` and `reasons` with
  `python3 -c` (the last two, with the `failed`/`blocked` lists, give `orderable` and the reason list) and passes the
  file to the manifest step (`fab_package.py manifest ... --revision $work/revision.json --orderable yes|no
  --not-orderable-reason <r>...`).
- Panel tabs read the stamped board, and the `.kicad_pro`/`.kicad_dru` copy before panel tabs (`fab.sh:121-123`)
  takes them from the stamped folder. KiKit reads the tabbed copy of the stamped board.
- No `-D` on any `kicad-cli` call (A2).
- After `kikit fab jlcpcb`: `fab_identity.py check-panel <panel.kicad_pcb> <text> --panel-json scripts/panel.json`:
  the number of board-level B.SilkS texts equal to `busy-light <text>` equals rows x cols of `panel.json`; no
  board-level `gr_text` or `gr_text_box` on F.SilkS or B.SilkS and no title-block field of the panel contains
  `${`. Footprint texts are not checked: the 132 `${REFERENCE}` texts on F.Fab and B.Fab are KiCad's normal
  footprint fields (RV-030 readiness B1). Failure -> `failed+=("panel identity")`.
- `orderable` = `release_ok` and no entry in `failed` or `blocked`. Computed after step 5 (order checks), before the
  manifest. When false, `scripts/fab_package.py not-for-order <pkg> --reason R...` (new subcommand, runs before
  `manifest`) writes `NOT-FOR-ORDER.txt` listing every reason, renames `gerbers.zip` to `gerbers-NOT-FOR-ORDER.zip`
  and adds the same file into it (when KiKit was blocked and no `gerbers.zip` exists, it writes only
  `NOT-FOR-ORDER.txt`); the summary line of `fab.sh` starts with `NOT FOR ORDER:`. `orderable` does not change
  `fab.sh`'s exit code.
- The dirty rule counts every ignored file in the board folder except `*.kicad_prl`: KiCad GUI leftovers
  (`*-backups/`, `fp-info-cache`, `*.lck`, `_autosave-*`, `.gitignore:12-18`) make a local build dirty. Intended: a
  release is built by CI from a fresh checkout, and a local package with GUI leftovers is not a release.
- DRC reports name the temporary `$work` path of the stamped copy; `fab_check.py --compare` of two builds will show
  that path difference. Accepted and noted in the report (the tallies, not the paths, are the evidence).
- Manifest (`scripts/fab_package.py manifest`) gains: `hw_revision`, `commit` (full SHA), `orderable`,
  `not_orderable_reasons`, `tag_signature`, and the input `stamped_board`: the stamped board is copied to the
  package **root** as `stamped_busy_light.kicad_pcb` (no subfolder: the publish job uploads `fab-package/*`,
  `fab-release.yml:143,152`, which takes files only) and hashed like every package file. `--git-describe` is replaced
  by these fields plus `git describe --tags --always --dirty` from `revision`. New signature:
  `manifest(pkg: Path, *, revision: dict, orderable: bool, reasons: list[str], tools: dict[str, str], inputs: dict[str, Path]) -> dict`
  (`inputs` stays `Path`-valued as today, `fab_package.py:129,149`; the describe text keeps its key `git_describe`, so
  `test_fab_check.py:534` stays; `stamped_busy_light.kicad_pcb` is a package file, hashed with the package, not an
  `--input`, because its `rel()` path lies outside the repository);
  CLI `manifest <pkg> --revision <json> --orderable yes|no [--not-orderable-reason R]... --tool K=V... --input K=V...`.
  The callers in `test_fab_check.py:431, 530-534` move to keywords.
- `fab-latest`: in the existing `if` branch of the publish step, one line before the upload,
  `gh release view fab-latest --json assets --jq '.assets[].name' | xargs -r -I{} gh release delete-asset fab-latest {} -y`,
  so `gerbers.zip` and `gerbers-NOT-FOR-ORDER.zip` never sit side by side. The publish job may only run `gh` lines and
  shell control (`test_publish_runs_no_repository_code`, `test_fab_release_workflow.py:129-142`); this line keeps to
  that.
- Notes (`scripts/fab_release_notes.sh <pkg> <label>`): a new first section `### Board identity` with the lines
  `Revision: <text>`, `Commit: <commit>`, `Orderable: yes` or `Orderable: NO` followed by one line per reason, and
  `Tag signature: <status>`, read from the manifest with `python3`. Without `manifest.json` (when `fab.sh` stopped
  with `die` before writing it) the section reads `Board identity: NOT RUN (no manifest.json)`, as
  `fab_release_notes.sh:19` does for other missing files (the script runs under `set -euo pipefail`). Test in
  `scripts/tests/test_fab_release_notes.py` (new).
- Build job outputs: the step that sets `orderable` and `hw_revision` defaults to `orderable=false` and an empty
  `hw_revision` when no manifest exists. A new step "Fail when a release is not orderable", after both uploads and
  modelled on "Fail when a gate failed" (`fab-release.yml:112-116`), with `if: github.event_name == 'release'`, fails
  the job with the reasons, so the package is still uploaded for diagnosis.

**Workflow `fab-release.yml`:**
- `fetch-depth: 0` is already set in the `build` job (`fab-release.yml:73`); a test now pins it (none does today).
- On `release`, after `actions/checkout`: a step sets `git config --global --add safe.directory "$GITHUB_WORKSPACE"`
  (today this is set only inside "Build the order package", `fab-release.yml:82`, and
  `test_fab_release_workflow.py:68-79` requires it before any git command) and then re-fetches the release tag as it is
  on the remote,
  `git fetch --force origin "+refs/tags/${FAB_RELEASE_TAG}:refs/tags/${FAB_RELEASE_TAG}"` (env variable, no
  expression interpolation). Reason: `actions/checkout` before v6.0.2 can leave the tag of the event as a lightweight
  tag (actions/checkout issue #290, read by the RV-030 readiness reviewer, not run here), and the annotated-tag
  condition would then always fail. The pinned checkout version is not changed by this plan.
- A tag created from the GitHub release page is lightweight. The owner pushes an annotated tag first, then publishes
  the release on it; S4 writes this into the release steps of s.9 (with Q4).
- On `release`: when `github.event.release.tag_name` does not start with `hw-`, the `build` and `publish` jobs are
  skipped (a firmware release does not turn the workflow red). When it starts with `hw-`, `fab.sh` gets
  `--release-tag <tag_name>` (passed as the env `FAB_RELEASE_TAG`, so the tag name is never interpolated into the
  script text). The build step reads the manifest and sets two new job outputs, `orderable` (`true`/`false`) and
  `hw_revision`, next to `gates_ok` (the publish job cannot read the manifest: it runs no repository code). On a
  release, the build job fails with the reasons when `orderable` is not `true` or `hw_revision` differs from the tag;
  `publish`'s `if:` adds `needs.build.outputs.orderable == 'true'` for the release event.
- On push, pull request and dispatch no release tag is passed, so the package is never orderable, even when a tag
  points at the pushed commit (RV-030). A PR build stamps the merge commit's SHA; accepted (not orderable).
- `git` in the KiCad container needs `safe.directory` (already set in the jobs: commit 17b4da9, the fix of a plan 18
  S2 regression); `run_in_kicad.sh` gets the same for S3: it passes `-e KC_ROOT="$ROOT"` and adds
  `git config --global --add safe.directory "$KC_ROOT"` after `mkdir -p "$HOME"` inside its single-quoted `sh -c`
  string (`run_in_kicad.sh:29`; `$ROOT` itself does not exist in the container). The readme-refresh docker line
  (`SKILL.md:43-44`) becomes `sh -c 'mkdir -p "$HOME"; git config --global --add safe.directory <mount>; exec
  scripts/fab.sh ...'`, because its `HOME` folder may not exist.

### 4.3 One writer
`hw/kicad/gen/identity.py` is the only code that writes identity values into stored files (through `pcb_full`,
`pcb_finish`, `layout_full` and `hw_set_identity.py`); `scripts/fab_identity.py` is the only code that writes a
revision, and only into a work copy. `identity.py` imports pcbnew and kiutils inside functions only.

### 4.4 hwq rules (report-only, as all hwq rules today)
- **ID-01** Title blocks and project variable: schematic and board title blocks have title `busy-light`, revision
  `${HW_REV}`, an empty date, company `busy-light`, comment 1 equal to `COMMENT_1` and no other comment, and no field
  containing `spike` or `exploratory` (case-insensitive); the project file has `text_variables.HW_REV ==
  "unreleased"`. A missing `--sch`, `--pcb` or `--pro` file: NOT RUN.
- **ID-02** Board text: exactly one board-level `gr_text` on B.SilkS equals `busy-light ${HW_REV}`, mirrored, at least
  1.0 mm high with at least `TEXT_STROKE_MM` stroke; no other `gr_text` or `gr_text_box` on any layer contains
  `busy-light`.
- Both parse the files with `sexpr.parse` and JSON only, no pcbnew and **not** the hwq loaders `sch.load`/`pcb.load`
  (they refuse a `sheet` or an `arc`, `pcb.py:190`, which would change the NOT RUN count of
  `test_a_hierarchical_schematic_leaves_every_sq_rule_not_run`, `test_hwq_gate.py:~188`). They read the `version`
  node and compare it with the `TESTED_VERSIONS` of `pcb.py` and `sch.py`: another version gives NOT RUN, as for the
  other groups (so `test_hwq_gate.py:178-182`, `test_old_board_version_exits_2`, keeps exit 2). hwq does not import
  generator code, and `rules_id.py` must not contain the string `hw/kicad/gen` even in a comment
  (`test_hwq_independence.py:52-56`): the constants are repeated in `rules_id.py`, and the AST comparison with
  `identity.py` lives in `scripts/tests/test_hwq_rules_id.py`, so it never skips for a missing pcbnew.
- `gate.py`: group `id` in `GROUPS`, `rules_id.RULES` in `KNOWN_RULES`, `run_identity(args)`. The shared `GateCase`
  fixtures of `scripts/tests/test_hwq_gate.py` get valid title blocks, the board text and the project variable, so
  every existing case keeps its expected exit code (exit 2 cases stay exit 2: "failure outranks not run",
  `gate.py:9-11`, would otherwise turn them into exit 1); the pass count at `test_hwq_gate.py:134` and the rule count
  at `test_hwq_gate.py:325` become 25. `scripts/tests/hwq_fixtures.py` gains a title-block builder for `SchBuilder`
  and `PcbBuilder` and a board-text builder for `PcbBuilder`, plus a project-file helper.

### 4.5 Non-functional
- Testability: section 6; every runtime check of 4.2 has a unit test, and S3 runs `fab.sh` end to end.
- Auditability: the manifest names the commit, the revision, the stamped board and its hash, the reasons when not
  orderable and the signature status; the text names the tag of the release record.
- Safety: none (silkscreen only; no copper change; the stamped-DRC tally check proves it for each package). Security:
  git only, no network; the tag name reaches the shell only through an env variable. Resources: one more pcbnew load
  and one more strict DRC in `fab.sh` (minutes).
- Manufacturability: A5.

### 4.6 HW-024 (draft text for S0)
- **Statement:** The bare board shall carry the silkscreen text `busy-light <revision>`, where `<revision>` is the
  `hw-x.y.z` release tag of the order package that the board was made from.
- **Rationale:** a built unit must be traceable to its design files (RV-027 B1); the stored files carry no version
  (s.9, ADR-0034).
- **Parent:** SYS-024 (Draft).
- **Acceptance criteria:** (1) on an ordered bare board the text is legible at arm's length and equals the release
  tag of its package (TC-220); (2) an order package is orderable only when its stamped board and panel carry exactly
  `busy-light <tag>` for an annotated `hw-` tag on `main` with a release record, and every fab gate passed (TC-221);
  (3) the stored design files carry the placeholder `${HW_REV}` and no revision (ID-01, ID-02).
- **Verification method:** Inspection (1); Test (2, 3). **Verified by:** TC-220, TC-221. **Category:** Auditability.
  **Regulatory:** RED/EMCD traceability *(guidance)*. **Priority:** Must. **Status:** Draft.

## 5. Detailed implementation plan

### 5.1 Files
| File | Change |
|---|---|
| `hw/kicad/gen/identity.py` (new) | constants and writers (5.2) |
| `hw/kicad/gen/pcb_finish.py` | `board_id()` and the fallbacks removed; the inline obstacle list and closures extracted (5.2); title block and text via `identity`; exit 1 on no room; docstring line 10 |
| `hw/kicad/gen/pcb_layout_check.py` | docstring line 249 (cites `pcb_finish.board_id`) |
| `hw/kicad/gen/pcb_full.py` | `write_project` calls `identity.apply_to_project` |
| `hw/kicad/gen/layout_full.py` | title block via `identity.apply_to_schematic`; docstring without "Spike ... not a product design" (Q2) |
| `hw/kicad/gen/run_finish.sh` | lines 9 (comment), 20 and 29 (library file name); no `BOARD_ID` |
| `hw/kicad/gen/store_board.sh` | lines 16 and 26 (library file name); `identity.json` removed from the keep list (lines 4, 23; the file never existed) |
| `hw/kicad/gen/run_in_kicad.sh` | `-e BOARD_ID` removed (line 28); `safe.directory` for git |
| `hw/kicad/gen/lib_tables.py` | nickname `busy_light`; `write_minimal_project` calls `identity.apply_to_project` (rule of 4.1) |
| `hw/kicad/gen/layout_sch.py` (nickname only) | `busy_light` |
| `scripts/tests/hwq_fixtures.py` | identity builders (4.4) |
| `pyproject.toml` (52-66) | PLR2004 per-file ignores for `test_fab_identity.py`, `test_fab_package.py`, `test_hw_set_identity.py` and `test_fab_release_notes.py` (`test_hwq_rules_id.py` matches the existing glob) |
| `.claude/skills/readme-refresh/SKILL.md` (lines 43-44) | the existing docker line gains `git config --global --add safe.directory`, else `revision` exits 2 after S3 |
| `docs/regulatory/technical-file/` | the HW-024 evidence pointer, with the compliance-matrix row (S0), filled in S4; S0 names the file after reading the folder's index (folders 01 to 09) and records it in the report |
| `hw/kicad/board/busy_light.kicad_pcb`, `.kicad_sch`, `.kicad_pro`, `sym-lib-table`, `busylight_gate.kicad_sym` -> `busy_light.kicad_sym` | changed only by `scripts/hw_set_identity.py` (S2) |
| `hw/kicad/tests/data/board.net` | regenerated with `kicad-cli sch export netlist` from the S2 schematic, written from a fixed path; expected diff: library nickname and URI, title block, date, source path |
| `sym-lib-table` (stored) | regenerated by `lib_tables.sym_lib_table`; expected change: the nickname and file, and the unused `Power_Protection` row dropped (the generator no longer writes it; strict ERC in S2 confirms nothing uses it) |
| `docs/verification/reports/hw-drc/drc_stored.json` (new) | strict DRC of the board as stored: written in S2 by a separate step after `hw_set_identity.py` (`python3 hw/kicad/gen/kicad_strict.py drc hw/kicad/board/busy_light.kicad_pcb stitched-4l --out docs/verification/reports/hw-drc/drc_stored.json`, in the container; the script itself runs no DRC), and by `store_board.sh` on every store as a copy of the run's `drc3.json` (the DRC of the same finished board; `store_board.sh` runs no kicad-cli), so it is never older than the board; `ci_hw.sh:71` falls back to it first, then to the newest `drc_pass*.json`; tally equal to S0 |
| `scripts/ci_hw.sh` | the fallback order of line 71 |
| `hw/kicad/tests/test_lib_tables.py` (lines 90, 101, 121, 127, 131), `scripts/tests/test_finish_scripts.py` (lines 31, 245; 155-166 assert the `identity.json` keep and change with it), `hw/kicad/tests/test_pcb_finish.py` (lines 41, 107-110, and the `OnABoard` fixture at 146-180), `hw/kicad/tests/test_pcb_rules.py` (290-300, `write_project`), `scripts/tests/test_fab_check.py` (431, 530-534, `manifest(... git_describe)`), `scripts/tests/test_ci_hw_script.py` | updated with the code they test (6.1) |
| `scripts/hw_set_identity.py` (new) | applies 4.1 to a board folder in place (5.2) |
| `scripts/fab_identity.py` (new) | `revision`, `stamp`, `check-panel` |
| `scripts/fab.sh`, `scripts/fab_package.py`, `scripts/fab_release_notes.sh` | 4.2 |
| `.github/workflows/fab-release.yml` | release tag filter, `FAB_RELEASE_TAG`, publish condition |
| `scripts/hwq/rules_id.py` (new), `scripts/hwq/gate.py` | 4.4 |
| `docs/standards/hw-quality-rules.md` | section "Identity rules (ID)" |
| `scripts/version-names-allow.txt` | **S2:** rows 9 to 12 removed (their files change in S2) and two rows added for `scripts/hw_set_identity.py` and `scripts/tests/test_hw_set_identity.py` (reason: they find and remove the old label); **S4:** rows 25 and 26 removed with the README edits. A row that matches nothing is itself a finding (VN-00), so each edit lands in the step that changes its file |
| `scripts/golden_hw.py` (frozen) | not changed; it still sets `BOARD_ID="golden"`, which `pcb_finish.py` then ignores (recorded in the report) |
| `README.md`, `hw/kicad/board/README.md` | identity sentences; images re-rendered (`readme-refresh` skill) |
| `docs/plans/18-blocking-gates-and-v0-layout.md` | header note: S5 identity items replaced by plan 21 |
| `docs/requirements/hw.md`, `docs/verification/test-cases-hw-mech.md` (TC-220, TC-221), `docs/regulatory/compliance-matrix.md`, `docs/decisions/ADR-0034-board-revision-at-fab-time.md` | S0 drafts |
| `docs/verification/reports/plan-21-identity.md` (new), `CHANGELOG.md` | evidence; `Changed`/`Added` bullets |

**Scope by search.** S0 runs `git grep -n -i -e busylight_gate -e 'busy-light P1' -e BOARD_ID -e 'board_id(' -e
'spike, exploratory' -e 'rev "spike"' -e 'revision="spike"' -e 'spike, version' -e identity.json -- hw scripts .github
README.md` and stores the output in the report. (A bare `spike` gives 243 hits with other meanings, such as
`SPIKE_ALLOW_KNOWN_OPEN` and the path map; they are not identity and not in scope.) Known out-of-scope hits, listed
with their reason in the report: `board_identity` (a function name matched by `-i BOARD_ID`, unrelated) at
`hw/kicad/gen/pcb_layout_check.py:259,276,280` and `hw/kicad/tests/test_pcb_layout_check.py:291`; the docstring
`hw/kicad/tests/test_pcb_full.py:2` ("PCB spike (ADR-0012 spike, exploratory)"), which describes the history of the
PCB generator, not the board identity; `scripts/golden_hw.py:527` (`identity.json` there is the golden tool's own
record file, unrelated). Each hit is a row above, a
historical file (journal, reviews, reports, plans: unchanged) or an out-of-scope item of section 1 with a reason. A hit
with none of these stops S0.

### 5.2 Signatures
`hw/kicad/gen/identity.py`:
```python
PRODUCT = "busy-light"; VAR = "HW_REV"; PLACEHOLDER = "unreleased"
BOARD_TEXT = "busy-light ${HW_REV}"; RESERVE_TEXT = "busy-light " + 7 * WIDEST_HEX + "-dirty"  # WIDEST_HEX fixed in S0
TEXT_H_MM = 1.0; TEXT_STROKE_MM = 0.15            # or the fabricator minimum (A5)
TITLE = "busy-light"; COMPANY = "busy-light"; COMMENT_1 = "Revision: the hw-x.y.z tag of the fab package (ADR-0034)"
LIBRARY = "busy_light"
def apply_to_schematic(sch: "kiutils.schematic.Schematic") -> None
def apply_to_project(pro: Path) -> bool            # sets text_variables.HW_REV = PLACEHOLDER; json indent 2, trailing newline; True if changed
def set_title_block(board: "pcbnew.BOARD") -> None
def bottom_obstacles(board: "pcbnew.BOARD", exclude: "pcbnew.PCB_TEXT | None" = None) -> list[Rect]
def place_board_text(board: "pcbnew.BOARD", obstacles: list[Rect]) -> tuple[float, float] | None
```
Extraction from `pcb_finish.main` (no change of behaviour for the bottom map): `part_box` and `obstacle_boxes`
(`pcb_finish.py:205-217`) and `in_board`/`inside_box` and `bounds` (`pcb_finish.py:199-201, 223-224, 336-337`) become
module-level functions of `pcb_finish.py` that take the board (`board_geometry(board) -> (inside_box, bounds)`).
`bottom_obstacles` returns exactly today's list of `pcb_finish.py:339-345` (the obstacle boxes of B.Cu parts, J1's
boxes, the vias) plus the box of every **visible text on B.SilkS**, board-level texts and footprint fields alike,
except `exclude`. Inside `main` these are the boxes in `placed["B"]`, which also holds the B-side footprint reference
fields (`pcb_finish.py:311`); on the stored board these are 14 designators (TP1 to TP12, C4, C32) and 56 bottom-map
texts. `place_board_text` sets `pcb_finish._measure` to the pcbnew measurement with stroke `TEXT_STROKE_MM` (the
lambda at `pcb_finish.py:195` uses the default 0.15 mm; the stamp's box check measures with the same stroke)
(`pcb_finish.py:48, 77-80`;
without it `first_free_box` uses the estimate, 25.2 mm instead of the measured 20.25 mm), calls
`first_free_box(RESERVE_TEXT, TEXT_H_MM, obstacles, inside_box, bounds, margin=1.0)` (the 1.0 mm margin is kept as
clearance to the neighbours), and adds `BOARD_TEXT` at the centre found. The golden `pcb_finish` item proves the bottom
map is unchanged (6.3). Feasibility (RV-030 readiness reviewer, pcbnew 10.0.8): the reserve box fits on the stored
board with the 1.0 mm margin, at about (42.2, 24.24) mm.

`scripts/hw_set_identity.py <board_dir>` (exit 0 done or nothing to do, 1 no place, 2 unexpected state):
- Schematic: **always** kiutils on the stored file (title block via `apply_to_schematic`, `lib_id`s, `lib_symbols`
  names), so the script and its test do not depend on later generator changes. The generator path is a cross-check
  only: in S2, `layout_full.write` (with the S2 `layout_full.py`) runs into a **temporary folder** and its
  `busy_light.kicad_sch` must equal the script's output byte for byte (the RV-030 reviewer showed that the generator
  reproduces today's stored schematic and `busylight_gate.kicad_sym` byte for byte with kiutils 1.4.8). Never into
  the board folder: `layout_full.write` also writes `sym-lib-table`, `fp-lib-table`, library files and
  `CUSTOM.pretty` (`layout_full.py:924-927`, `lib_tables.py:103,105`), and the stored
  `CUSTOM.pretty/ESP32-C3-MINI-1.kicad_mod` is the pcbnew-made footprint of `pcb_full.derive_u9_footprint`
  (`pcb_full.py:118-128`), which `custom_fp.u9_mod` would replace.
- Library: the file `busylight_gate.kicad_sym` is renamed `busy_light.kicad_sym` (content unchanged, never
  regenerated); `sym-lib-table` is written with `lib_tables.sym_lib_table(lib_tables.nicknames(text)[0])`, where
  `text` is the new schematic text (`nicknames` returns `(sym, fp)`). `CUSTOM.pretty/` and `fp-lib-table` are never
  touched.
- Project: `apply_to_project`. (`lib_tables.write_minimal_project` returns early when the project file exists,
  `lib_tables.py:73`; `apply_to_project` runs in both branches, so an existing project also gets `HW_REV`.)
- Board: if exactly one B.SilkS board-level text matches the old form (`(busy-light )?` + the old label + a 7 to 40
  hex SHA), remove it, `set_title_block`, `place_board_text(bottom_obstacles(board))`. If exactly one text equals
  `BOARD_TEXT` and no old text exists and the title block matches: no change (idempotent, exit 0). Any other state:
  exit 2.
- Library file states: only `busylight_gate.kicad_sym` -> rename; only `busy_light.kicad_sym` -> already done; both or
  neither -> exit 2.
- S2 cross-check: if the `layout_full.write` output (temporary folder) differs from the script's schematic, S2 stops and
  the diff is recorded in the report.
- Prints the old and new SHA-256 of each file.

`scripts/fab_identity.py` (exit 0 pass, 1 check failed, 2 cannot run):
```python
TAG_RE = re.compile(r"^hw-(0|[1-9][0-9]?)\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]?)$")
@dataclass(frozen=True)
class Revision:
    text: str; commit: str; describe: str; tag: str | None; dirty: bool; board_ok: bool
    release_ok: bool; reasons: tuple[str, ...]
    tag_signature: str   # "verified" | "unverified" | "unsigned" | "no key" | "not checked" | "no tag"
def revision(repo: Path, board: Path, release_tag: str | None) -> Revision   # CLI: revision [--repo R] --board B [--release-tag T] --json
def stamp(repo: Path, board: Path, out_dir: Path, text: str) -> Path        # CLI: stamp [--repo R] --board B --out D --text T
def check_panel(panel: Path, text: str, panel_json: Path) -> list[str]      # CLI: check-panel P T --panel-json J
def drc_parity(stored: Path, stamped: Path) -> list[str]                    # CLI: drc-parity A B
```
`stamp` prints the stamped board path. `check-panel` and `drc-parity` print one problem per line; exit 0 none, 1
problems, 2 a file cannot be read (`fab.sh`: exit 2 of `check-panel` or `drc-parity` -> `blocked+=`).
`--release-tag ""` and an empty `FAB_RELEASE_TAG` mean "no release tag" (the workflow sets the variable from an
expression that is empty on push).
Signature status from `git verify-tag --raw <t>` (git 2.56.1 behaviour checked by the RV-030 reviewer):
"no signature found" (git does not call gpg for an unsigned tag) -> `unsigned`; "cannot exec" or "cannot run" of the
gpg program -> `not checked`; status lines `GOODSIG`/`VALIDSIG` -> `verified`; `ERRSIG`/`NO_PUBKEY` -> `no key`; any
other result of a signed tag (`BADSIG`, `EXPKEYSIG`, `REVKEYSIG`, `NODATA`, `FAILURE`, no status line) ->
`unverified`; no tag -> `no tag`. Tests: an unsigned annotated tag; a tag with a dummy
`-----BEGIN PGP SIGNATURE-----` block made with `git mktag` (no gpg needed) and `gpg.program=/nonexistent` set in the
synthetic repository's own config -> `not checked`; the same tag with a runnable gpg -> `unverified` (skipped when no
gpg is installed). `revision()` takes no git-config argument: the test configures the repository.

`scripts/hwq/rules_id.py`: `RULES = {"ID-01": id01_title_blocks, "ID-02": id02_board_text}`, each
`fn(sch: Path, pcb: Path, pro: Path) -> list[Finding]`.

### 5.3 Order of work (one commit per step, each citing plan 21, HW-024, ADR-0034)
- **S0 Documents and baseline (no code in `hw/`, `scripts/`).** HW-024 (4.6), TC-220, TC-221, ADR-0034 (Proposed),
  compliance-matrix row; `regulatory-check` skill; plan 18 header note; golden record `build/golden-21-s0`; the
  generator-reproduction check of the schematic; the scope search; the widest hex glyph and the widest allowed tag
  measured with pcbnew; the fabricator's silkscreen minimum with its source (A5); `check_traceability.py`,
  `check_docs_style.py`. Rollback baseline: the S0 commit SHA. **Owner gate:** approve HW-024 and accept ADR-0034;
  answer Q1 to Q6.
- **S1 Rules first.** `rules_id.py`, `gate.py`, standard section, tests. On the stored files ID-01 and ID-02 fail
  (the red state, recorded). Golden S0 -> S1: changes only in `ci_hw.lines` and the pytest items (id map).
- **S2 Stored files.** `identity.py`, `pcb_finish.py`, `pcb_full.py`, `layout_full.py`, library rename,
  `lib_tables.py`, `hw_set_identity.py`, run on `hw/kicad/board/`; `board.net`; strict ERC and DRC of the changed board
  (tallies equal to S0, `drc_stored.json`); `run_finish.sh` (lines 9, 20, 29, `BOARD_ID`), `store_board.sh` (library
  name, `identity.json`, `drc_stored.json`), `ci_hw.sh` (fallback), `pcb_layout_check.py:249`, `run_in_kicad.sh`
  (`-e BOARD_ID`); allow-list rows 9 to 12 out, two rows in; ID-01 and ID-02 pass; `test_stored_board.py`. Golden S1 ->
  S2 per 6.3.
- **S3 Fab flow.** `fab_identity.py`, `fab.sh`, `fab_package.py`, notes, workflow, `run_in_kicad.sh`
  (`safe.directory`), the readme-refresh skill's `fab.sh` call; end-to-end runs of 6.2.
- **S4 Records.** Allow-list rows 25 and 26, READMEs and images (the renders show the stored board, so the board
  bottom reads `busy-light unreleased`; the order-panel image comes from a package built on the committed S3 state and
  shows that package's stamp, which the README caption names), s.9 tag lines and release steps (Q4), technical-file
  pointer, report, CHANGELOG, doc checks. The s.9 edit also says where release Gerbers live: s.9 names
  `hw/fabrication/<rev>/` in the tagged tree, but by C1 the tagged commit cannot hold its own stamped package; the
  edit makes the published GitHub release (its package assets and manifest) the place of the release Gerbers, and
  `hw/fabrication/<rev>/` a copy committed after the tag if the owner wants one (Q4). For the same reason the release
  record at the tagged commit cannot hold the hashes of its own package: the s.9 edit points the record to the
  release manifest for the artefact hashes.

**Container runs.** The golden records (S0, S2) and the 6.2 `fab.sh` runs use `run_in_kicad.sh` with `KC_PYTHONPATH`
set to a folder installed from `scripts/requirements-fab.txt` and `scripts/requirements-fab-test.txt` (KiKit, kiutils;
the image lacks both). For the readme-refresh skill, which may run where the Java folder of `run_in_kicad.sh` is
missing, S3 instead adds `git config --global --add safe.directory` to its existing docker line (`SKILL.md:43-44`).

## 6. Test and verification plan

### 6.1 Tests (with the code, test first)
| Test file | Cases |
|---|---|
| `scripts/tests/test_hwq_rules_id.py` (new) | ID-01 pass on a minimal set; fail on: wrong title, `spike` in a comment, date set, an extra comment, wrong company, literal revision, missing variable, variable `hw-1.0.0`; absent date node passes; NOT RUN on each missing file. ID-02 pass; fail on: no text, two texts, literal revision, not mirrored, 0.8 mm, thin stroke, an F.SilkS or `gr_text_box` `busy-light` text. Constants equal to `identity.py` (AST) |
| `scripts/tests/test_hwq_gate.py` | the new group; the `GateCase` fixtures carry valid identity content, so every existing case keeps its exit code; pass count 25; a waiver on ID-01 is accepted as a known rule |
| `hw/kicad/tests/test_identity.py` (new) | `apply_to_schematic` fields; `apply_to_project` changes one key only (rest byte-equal); `place_board_text`: the box of `RESERVE_TEXT` is free at the chosen place and every stamp of 7 widest glyphs plus `-dirty` and `hw-99.99.99` fits inside it; `bottom_obstacles` counts the TP fields and fiducials |
| `hw/kicad/tests/test_pcb_finish.py` | `BOARD_ID` ignored; the title block is set; the `OnABoard` fixture board (146-180) widened from 20 x 20 to 40 x 20 mm (T1 stays at the top-left corner, so FID1 still takes the spot below it) and `test_no_designator_on_a_fiducial` keeps `returncode == 0`; the same fixture at 20 x 20 mm gives exit 1 and no shorter text (no room for `RESERVE_TEXT`, 20.25 mm plus margin); the old `busy-light P1` strings replaced: line 41 by the measured row `("busy-light 0000000-dirty", 1.0, 20.25, 1.70)` (A4; measured height 1.6965 mm), lines 107-110 by `BOARD_TEXT`. The bottom map is not re-tested here: the golden `pcb_finish` item covers it (6.3). `main` passes `bottom_obst + placed["B"]` to `place_board_text`; `bottom_obstacles(board)` is used by `hw_set_identity.py`, and a test checks on the stored board that it contains the 14 B-side designator boxes and the 56 map-text boxes |
| `hw/kicad/tests/test_pcb_rules.py` (290-300, `write_project`) | the written `.kicad_pro` holds `HW_REV = unreleased` |
| `hw/kicad/tests/test_lib_tables.py`, `scripts/tests/test_finish_scripts.py` | library name and file; `write_minimal_project` defines `HW_REV`, and strict ERC of a generated schematic with `${HW_REV}` has no `unresolved_variable` (container); `identity.json` no longer kept; `store_board.sh` copies `drc3.json` to `drc_stored.json` |
| `hw/kicad/tests/test_layout_full_board.py` (278-283) | unchanged; must keep passing (strict ERC without errors on the generated schematic) |
| `scripts/tests/test_hwq_gate.py` (325, ~188) | rule count 25; the hierarchical-schematic case keeps its 11 NOT RUN lines |
| `scripts/tests/test_ci_hw_script.py` | fallback order: `drc_stored.json` first |
| `scripts/tests/test_fab_check.py` (431, 530-534) | `manifest` without `git_describe`, with the new fields |
| `hw/kicad/tests/test_stored_board.py` | the identity test checks `BOARD_TEXT`, both title blocks and the project variable (replaces the old regex); every `${KIPRJMOD}` URI in `sym-lib-table` exists |
| `scripts/tests/test_hw_set_identity.py` (new) | input: a copy of the stored folder **turned back into the old form by the test** (pcbnew: `BOARD_TEXT` -> `busy-light P1 f2abd32`, title block cleared; kiutils: the old schematic title block, `busy_light:` -> `busylight_gate:` in `lib_id`s and `lib_symbols`; library file and its `sym-lib-table` row renamed back; `HW_REV` removed from `.kicad_pro`), so the test works after S2 and in a shallow CI checkout. Asserts: only the expected nodes change (title blocks, the one text, `lib_id`s, `lib_symbols` names, `sym-lib-table`, the library file name, the project key); `CUSTOM.pretty/*`, `fp-lib-table` and the library file content are byte-equal before and after; second run exit 0 and byte-identical; no old and no new text -> exit 2; two old texts -> exit 2. The old strings in the test are covered by the S2 allow row of this file |
| `scripts/tests/test_fab_identity.py` (new) | in a **synthetic** temporary repository (not a clone of the shallow CI checkout) with its own `user.name`/`user.email`, `GIT_CONFIG_GLOBAL` pointing at an empty file (no developer `tag.gpgSign` or identity leaks in; the CI container runs as root without a git identity), holding a minimal board folder: clean annotated tag + release tag + on `origin/main` + record -> `release_ok`; each missing condition -> its named reason; lightweight tag -> not ok; `hw-1.0.0-rc1` and `hw-1.0.0` on one commit -> tag `hw-1.0.0`; two valid tags -> exit 2; untracked file outside the board folder -> clean; untracked or ignored file inside -> dirty; tracked change -> `<short>-dirty`; an ignored `.kicad_prl` in the board folder -> clean; `short` always 7 characters; board path under `build/` -> not `board_ok`; not a repository -> exit 2; gpg missing -> `not checked`. `stamp`: copies every tracked file of the folder and no `.kicad_prl`; writes text, title block, variable; too-wide text -> exit 1; the s-expression compare flags an extra change. `check_panel`: pass; one copy missing; a board-level silkscreen text with `${`; a footprint `${REFERENCE}` text on F.Fab passes. `drc_parity`: equal; one count differs; parity section missing |
| `scripts/tests/test_fab_package.py` (new) | manifest fields; `stamped_busy_light.kicad_pcb` at the package root; `not-for-order`: `NOT-FOR-ORDER.txt`, the archive rename and the file inside the zip; nothing of this when orderable; no subfolder in the package |
| `scripts/tests/test_finish_scripts.py` (`run_in_kicad.sh`) | text assertions: no `-e BOARD_ID`; `safe.directory` set inside the `sh -c` string after `mkdir -p "$HOME"`, so `test_container_creates_its_home_before_the_command` (366-370) still passes |
| all new Python files | `ci.yml` `python-tools` runs `pytest` (testpaths `scripts`) without pcbnew, `mypy scripts` (strict) and `ruff check .`: tests that need pcbnew or kiutils (`test_hw_set_identity.py`, the `stamp` and `check_panel` cases) use `skipUnless`; `fab_identity.py` and `hw_set_identity.py` use the `# type: ignore[import-not-found,unused-ignore]` pattern of `scripts/kelvin_coupon.py:25,42` for `identity`, `kicad_strict`, `pcbnew` and `layout_full`; new tests get the PLR2004 per-file ignore that the other tests have |
| `scripts/tests/test_fab_release_notes.py` | the `### Board identity` section for an orderable and a not-orderable manifest |
| `scripts/tests/test_fab_script.py` | usage with and without `--release-tag`; tool check and revision before `mkdir`; stamp failure -> exit 2; stored-board inputs of ERC, DRC, power, placement; stamped inputs of panel tabs and its `.kicad_pro`/`.kicad_dru` copy; no `-D` on any `kicad-cli` call; `orderable` false when `failed` is not empty |
| `scripts/tests/test_fab_release_workflow.py` | `fetch-depth: 0` pinned; `safe.directory` before the tag re-fetch step; the re-fetch step on `release` and its env use; `fab_identity.py` passes `test_fab_requirements_cover_what_fab_runs` (179-215); the `fab-latest` asset clean-up; non-`hw-` release skips; `FAB_RELEASE_TAG` from the event via env; publish condition |

### 6.2 Runs
- `pytest` and the CI step lists of `ci.yml` and `fab-release.yml`; the version-name lint after `git add`.
- `scripts/ci_hw.sh` on the stored board: ID-01 and ID-02 pass; other rule counts as S0.
- `fab.sh` in the container, in a throwaway clone in the session scratchpad (never in the working repository, so the
  test tag cannot be pushed). The clone holds only committed work: S3 is committed first (locally, not pushed without
  the owner's word), or applied and committed inside the clone. The clone's own `run_in_kicad.sh` mounts the clone;
  `safe.directory` is that root. Runs: (a) annotated `hw-0.0.0` on a commit with a release record, the
  clone's `origin/main` set to it, `--release-tag hw-0.0.0`, output inside the clone -> `orderable: true`, panel check
  pass, stamped DRC tally equal; (b) the same with a tracked change -> `NOT-FOR-ORDER.txt` with the reason; (c) no
  release tag -> not orderable.
- One-time evidence in S3: panel B.SilkS Gerbers of two stamp values differ, and the stamp read back from the panel
  file equals the stamp of the stamped board (covers A3 for this KiKit version).
- `check_version_names.py`: 0 findings; `check_traceability.py`; `check_docs_style.py`.

### 6.3 Golden compare (expected changes per step; any other change stops the step)
- S0 -> S1: `ci_hw.lines` (two new rules), `pytest.*` summaries and ids (id map
  `docs/verification/reports/plan-21/S1-ids.tsv`).
- S1 -> S2: the board, schematic and project digests; `layout_full.full.kicad_sch`; the `pcb_finish` output item
  (bottom-map positions equal, the identity text and title block changed); the `pcb_full.*` items (their input is
  `board.net`, `golden_hw.py:272-276`; the project output gains `HW_REV`; the library nickname in the netlist changes
  nothing else, which the compare shows); `ci_hw.lines` (only the `gate:` summary line changes: the frozen tool keeps
  only `[SRD]Q-nn` and `gate:` lines, `golden_hw.py:83-86`, so the ID-01/02 lines themselves are recorded from the
  `ci_hw.sh` output of 6.2, in S1 failing and in S2 passing); pytest items with the S2 id map. The library file and `sym-lib-table` are not
  golden items: `test_hw_set_identity.py` and the strict ERC cover them.
- S2 -> S3: `fab.exit` and pytest items. The frozen tool records only `fab.exit`, `fab_check.txt`, BOM, CPL and
  `panel_bbox` (`golden_hw.py:445-462`); BOM, CPL and `panel_bbox` must stay EQUAL. The manifest fields, the archive
  name and the notes are covered by the 6.2 runs and the unit tests, not by the golden compare.

### 6.4 Not covered
- TC-220 runs after the first order. The first CI run with `orderable: true` is the first real `hw-` release; 6.2 (a)
  is the closest rehearsal.

## 7. Risks and open questions

| # | Risk | Mitigation |
|---|---|---|
| R1 | KiKit drops or changes the text (A3) | Literal text before panelize; `check-panel`; one-time Gerber evidence |
| R2 | The text moves to another place | Allowed; strict DRC; golden lists it |
| R3 | The generator does not reproduce the stored schematic | S0 checks; kiutils fallback with the node-list test |
| R4 | A tag on a commit whose gates failed | `orderable` needs every gate; publish needs `orderable` and `hw_revision == tag` |
| R5 | A tag is moved or re-created | The manifest records the full commit; Q6 (tag protection) |
| R6 | The first orderable CI run is the first real release | 6.2 (a) rehearsal; the owner may tag a pre-release `hw-0.1.0` first |

Open questions for the owner (recommendation first):
- **Q1** Untagged board text = the 7-character commit (`8bc0055`, `8bc0055-dirty`), not the full `git describe`
  (31 mm, does not fit). The manifest keeps the full describe. Recommended: yes (refines D30).
- **Q2** The title block makes no status claim: "unreleased" marks every stored state, and the status stays in ADR-0012
  (gate G2) and the release record. Recommended: remove "spike, exploratory" from the title block and the
  `layout_full.py` docstring.
- **Q3** Approve HW-024 and accept ADR-0034 after S0.
- **Q4** Name the tag lines `hw-x.y.z` and `sw-x.y.z` in s.9 (S4), with the release steps (annotated tag pushed
  before the GitHub release is published) and the place of release Gerbers (the published release; an optional copy
  in `hw/fabrication/<rev>/` committed after the tag). Recommended: yes.
- **Q5** The library rename traces to s.9 name hygiene and D31 only, not to a requirement. Recommended: keep it in this
  plan (it touches the same files and the same golden step).
- **Q6** Signed tags: s.9 asks for signed release tags, but no signing key or allowed-signers file exists. Recommended:
  record the signature status now; make "verified" a condition of `orderable` once the owner has set up a key and
  protected `hw-*` tags with a GitHub ruleset (owner action, outside this plan).

## 8. Rollout / rollback and traceability
- IDs created: HW-024 (Draft), TC-220, TC-221, ADR-0034 (Proposed), ID-01, ID-02, RV-030.
- Rollback: revert the step commits to the S0 commit; the golden record is comparison evidence only.

## 9. Resolution of RV-030 (Draft 1 -> Draft 2)
Comprehension (U1-U10) and antagonistic (lens A: fab, release, git; lens B: tests, scope) findings. Full table in
`docs/reviews/RV-030-plan-21-goldfish.md`. Summary:
- Accepted and changed: describe picks one tag silently (4.2 step 4, `tag --points-at`); `orderable` ignored the gates
  (4.2); git state of the repo, not of the board (`board_ok`, board-folder check); stamped copy incomplete (whole
  folder; DRC tally compare); release integrity vs s.9 (annotated tag, `main`, release record; signature recorded, Q6);
  `-D` on `sch export bom` (A2; only `pcb export pdf`); `fab-latest` orderable when a tag is pushed with the commit
  (release tag must be passed); non-`hw` releases (skip); dirty definitions disagree (one `revision` call); CI out dir
  makes the tree dirty (Critical F1; untracked files outside the board folder do not count); container git
  (`safe.directory`, exit 2); width limits (7 characters, widest glyph, two-digit tag fields, box containment); panel
  count from `panel.json`, `${` check; pipeline drops `HW_REV` (`pcb_full.write_project`, `pcb_finish` title block);
  marker easy to miss (archive name); `fetch-depth` already set (text corrected, test pins it); `board.net` diff
  (listed); `lib_symbols` and the library file (4.1, 5.1); VN lint rows; test tag in the working repo (throwaway
  clone); stamped board not in the manifest (added); idempotence contradiction (defined); stale DRC evidence (S2
  report); HW-024 not specified (4.6), HW-008/009 not amended (stated); plan 18 S5 overlap ("Replaces"); missing test
  files and breaking tests (6.1); golden expected items per step (6.3); `bottom_obstacles` test (counted contents, no
  "list used before"); constant test skipping (AST); ID rule gaps (mirror, company, comment, `gr_text_box`, absent
  date); `layout_sch.py` spike title (out of scope, named); other consumers (5.1); rule 12 reading (C6, ADR-0034);
  rollback baseline (S0 SHA); doc checks (6.2).
- Rejected: storing the reserve box as a B.Fab marker for hwq (adds a drawing to the stored board for a check that
  `pcb_finish` and `stamp` already make with pcbnew); using the PR head SHA in the manifest (a PR package is never
  orderable).

Readiness review of Draft 2: **NO-GO**, 5 blocking gaps, 13 non-blocking. Resolved in Draft 3:
- B1 `check-panel` `${` rule would fail on the 132 footprint `${REFERENCE}` Fab texts (verified): limited to
  board-level silkscreen texts and the title block; passing test with a Fab `${REFERENCE}` text.
- B2 the bare `spike` search gives 243 hits with other meanings: narrowed pattern; `test_lib_tables.py`,
  `test_finish_scripts.py` and `pcb_layout_check.py:249` added.
- B3 `actions/checkout` before v6.0.2 can make the release tag lightweight (issue #290, not run here): explicit tag
  re-fetch step; owner pushes an annotated tag before publishing.
- B4 a package subfolder breaks `gh release upload fab-package/*` (verified at `fab-release.yml:143,152`): stamped
  board at the package root; test that the package has no subfolder.
- B5 allow-list edits too late: rows 9 to 12 out and two rows in at S2, rows 25 and 26 at S4.
- Non-blocking 1 to 13: extraction of `bottom_obstacles`/`board_geometry` and `_measure` specified; `.kicad_prl`
  excluded from the dirty check and the stamp; `sym-lib-table` `Power_Protection` row listed; `drc-parity` with
  `kicad_strict.tally` and tests; `fab.sh` usage, tool-check order, panel-tabs inputs; notes content and test; test
  files corrected (`test_pcb_rules.py`, `test_fab_check.py`, `test_pcb_finish.py`); `GateCase` fixtures get identity
  content, pass count 25; A2 corrected (no `-D` at all); golden S2 -> S3 limited to what the frozen tool records;
  `drc_stored.json` named, written on every store; imports and `git tag -v` without gpg; commit 17b4da9 described
  correctly.

Readiness review of Draft 3: **NO-GO**, 3 blocking gaps, 13 non-blocking. The reviewer re-measured A4
(`RESERVE_TEXT` 20.25 mm, `busy-light hw-99.99.99` 18.87 mm) and reported all 16 hex glyphs as equal in width; the
fifth reviewer corrected this (A4). Resolved in Draft 4:
- B1 `${HW_REV}` without a definition is an ERC and DRC **error** (`unresolved_variable`, verified with kicad-cli);
  the generated schematic's project file comes from `lib_tables.write_minimal_project`: it now defines `HW_REV`; rule
  "every project file next to a `${HW_REV}` file defines it"; tests.
- B2 the scope search still had unlisted hits (`board_identity`, `test_pcb_full.py:2`): listed as out of scope with
  reasons.
- B3 `bottom_obstacles` contradicted `placed["B"]`: now every visible B.SilkS text including footprint fields (14
  B-side designators).
- Non-blocking 1 to 13: `safe.directory` before the tag re-fetch; imports inside functions (workflow requirement
  test); `hwq_fixtures.py` builders, rule count at `test_hwq_gate.py:324`, version checks in the ID rules; the
  readme-refresh skill's `fab.sh` call; one list of signature values; `manifest` signature, data flow, stamped-DRC
  report name, `--repo`; `drc_stored.json` as a copy of `drc3.json`; `fab-latest` asset clean-up; step assignment of
  the scripts; no import cycle; s.9 release Gerbers (S4, Q4); untracked board folders refused; technical file.

Readiness review of Draft 4: **NO-GO**, 2 blocking gaps, 17 non-blocking. The reviewer confirmed with pcbnew 10.0.8
that a load and save of the stored board is byte-identical and that the text and title-block change gives a diff of
only those nodes. Resolved in Draft 5:
- B1 `layout_full.write` writes `CUSTOM.pretty`, `fp-lib-table` and library files next to the schematic and would
  replace the pcbnew-made U9 footprint: it runs in a temporary folder, only the schematic is copied, the library file
  is renamed and never regenerated, and the test asserts `CUSTOM.pretty`, `fp-lib-table` and the library content are
  byte-equal.
- B2 after S2 the test had no old-form input: the test turns a copy back into the old form itself.
- Non-blocking 1 to 17: line references (`test_hwq_gate.py:325`, `pcb_finish.py:223-224`); ID rules use `sexpr.parse`
  and the version node, not the hwq loaders; the AST test lives in `scripts/tests/`; the `fab-latest` clean-up as one
  `gh` line and new build outputs `orderable`/`hw_revision` for `publish`; `$work` created before `revision`;
  `fab_package.py not-for-order`; full `stamp` signature and CLIs; empty release tag; signature classification from
  `git verify-tag --raw`; synthetic test repositories with isolated git config; stroke in the measurement; container
  Python packages and the readme-refresh docker line; exit 2 of `check-panel`/`drc-parity` -> `blocked`; technical-file
  file named in S0; release record points to the manifest for hashes; `run_in_kicad.sh` text test; temporary paths in
  DRC reports accepted.

Readiness review of Draft 5: **NO-GO**, 2 blocking gaps, 16 non-blocking. The reviewer ran `layout_full.write` with
kiutils 1.4.8: the schematic and `busylight_gate.kicad_sym` came out byte-identical to the stored files (R3 holds).
Resolved in Draft 6:
- B1 the `OnABoard` fixture of `test_pcb_finish.py:146-180` (20 x 20 mm) can never fit `RESERVE_TEXT`: widened to
  40 x 20 mm; the 20 x 20 mm board is the new "no room -> exit 1" case.
- B2 the "gpg missing" test could not be built (git does not call gpg for an unsigned tag; real gpg gives `NODATA`):
  the test uses a `git mktag` tag with a dummy signature block and `gpg.program` in the repository config; "cannot
  exec" -> `not checked`; any other signed-tag result -> `unverified`.
- Non-blocking 1 to 16: `drc_stored.json` written by a separate S2 step; `hw_set_identity.py` always edits with
  kiutils (generator output is a cross-check); `skipUnless`, mypy and ruff patterns for the new files; `inputs`
  stays `Path`, `git_describe` key kept, stamped board is a package file; `nicknames(text)[0]`; measured width pair;
  the bottom map is covered by the golden item, `main` passes `bottom_obst + placed["B"]`; the throwaway-clone run
  needs committed S3 and its own `run_in_kicad.sh`; `safe.directory` after `mkdir -p "$HOME"`; GUI leftovers make a
  local build dirty (intended); stamped-DRC exit code not a gate, `drc-parity` decides; `not-for-order` without
  Gerbers; `write_minimal_project` early return; README renders; golden `pcb_full.*` items; A4 text aligned.

Readiness review of Draft 6: **GO**, no blocking gap, 14 non-blocking points, all added in Draft 7: glyph widths
corrected (digits widest, A4); golden `ci_hw.lines` keeps only the `gate:` line, ID lines recorded from `ci_hw.sh`;
`pyproject.toml` PLR2004 rows; release notes and job outputs without a manifest; the "Fail when a release is not
orderable" step; one signature command (`git verify-tag --raw`); `safe.directory` inside `run_in_kicad.sh` and the
readme-refresh docker line; `hw_set_identity.py` cross-check failure and library-file states; `fab.sh` reads
`release_ok` and `reasons`; the notes test file is new; the line-41 test row with its height; "7 `lib_id`s and 7
`lib_symbols` names"; `golden_hw.py:527` classified; the stamp runs before `mkdir`. Not checked by any reviewer:
KiKit's handling of board texts (A3, covered by 6.2), the `actions/checkout` tag behaviour (B3 of Draft 2), gpg, and
any container, golden or `fab.sh` run.
