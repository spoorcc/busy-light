# 25 -- Rebrand to Lumnal and widen the product concept (design doc)

- **Status:** **Approved** as the plan (owner, Ben Spoor, 2026-12-13, chat: "Fix commit message accept plan and perform rename"; recorded by the assistant in `docs/journal/2026-12-13-plan-25-approval.md`). The approval does **not** cover the requirement and deviation drafts (S0b), the exact hashes (O2b), O4 or O3. Three goldfish passes and three readiness passes (all NO-GO, findings fixed in Draft 5) are recorded in RV-035; the fourth readiness pass was recommended and has not run. **S0b (2026-12-16, D98, D99):** the owner approved the drafts; PR #20 is merged before S3.
- **Date:** 2026-12-12 **Owner:** Ben Spoor (decides); written by the assistant
- **Area:** project (sw, hw, mech, docs, regulatory)
- **Requirements addressed (rule 1 fix, review finding):** a rename of `sw/`, `hw/` and `mech/` content has no Approved requirement today. S1 therefore drafts, with skill
  `write-requirements`, **one NEED ("one product name and identity in every artefact") and one SYS requirement** (**NEED-023, SYS-048 and SYS-049**; next free numbers, highest existing NEED-022 and SYS-047), plus a **Draft RISK-060** (highest existing RISK-059)
  entry (O5). Nothing in S2 to S5 starts until the owner has approved them in S0b. Also amends the wording of NEED-004 and the concept paragraph of
  `docs/requirements/needs.md` (all NEEDs `Draft`; the owner approval O2c is the needs-gate approval) and the literal board text of HW-024 (`Approved`, owner 2026-12-08;
  new owner approval O2a, version bumped, revision note kept).
- **Context:** owner request of 2026-12-12 (chat): rebrand "the entire product and use cases" to **lumnal**, "a join of lumen and signal", "a way to
  communicate info with lumen". Owner answers of 2026-12-12 to the Elephant's questions: one combined plan; history stays untouched; Teams, Slack and Zoom
  sources and button reports are "software options that can be added later"; "the busy light and Jenkins status use cases are still the first we want to tackle".
- **EGM review record:** RV-035 (`docs/reviews/RV-035-plan-25-goldfish.md`: comprehension, three antagonistic passes, readiness passes)

## 1. Problem definition

**Problem.** The product is called `busy-light`. That name names one use case (a presence light) and no longer describes the intent. The owner wants a name
that covers "communicate information with light" and wants the stated use cases widened: a status shown by colour; a local user who accepts or reports
something with the button, which changes the local status and colour; light colours that follow any information source (Teams, Slack or Zoom presence,
CI job status); and any place where a local user must report an incident or an intervention.

**Two parts, one plan (owner decision).**
- **Part A -- name.** Replace the product name in all live files: identifiers, file names, board text, library names, Kconfig, devicetree compatible,
  package metadata, CI, tests, documentation, README.
- **Part B -- concept.** Reword the product concept, the README positioning and the future-use-case statements. **No new requirement, no new behaviour, no new
  source and no button function is added.** The first release scope does not change: busy light and Jenkins status (NEED-004 to NEED-006).

**Out of scope (explicit).**
- Any new source (Teams, Slack, Zoom), any outbound event from the device, any new button function, any change to the ring, the board layout or the housing geometry.
  They are future software options. When one is planned it gets its own NEED, ADR and plan.
- Rewriting history: `docs/journal/`, `docs/reviews/`, `docs/verification/reports/`, `docs/plans/` (this plan excepted), Accepted ADRs and git tags keep their text.
  This follows the existing rule in `docs/process/README.md` section 9 ("Historical records keep the names they were written with") and the immutability of Accepted ADRs.
- Renaming the GitHub repository and any trademark filing: owner actions (O3, O4). The plan only sequences around them.
- A logo or visual identity.

## 2. Constraints and assumptions

| # | Assumption or constraint | Source or status |
|---|---|---|
| C1 | CLAUDE.md rule 12: `.kicad_*` and `.FCStd` files are not hand-edited; changes go through scripts kept in `scripts/` or `hw/kicad/gen/`. | CLAUDE.md |
| C2 | The stored board is the output of `hw/kicad/hand/run_hand.sh` plus `run_finish.sh` (CHANGELOG, plan 22 S5). A full regeneration may move copper. A rename must not move copper. | Elephant analysis; **to verify** in S3 |
| C3 | `scripts/hwq/approved-hashes.json` pins 8 files that the owner approved. Two of them contain the old name: `scripts/hwq/policy/busy-light.json` and `docs/verification/plan-22-two-layer-criteria.md`. A changed byte needs a new owner approval of the hash (HW-019 (5)). | repo |
| C4 | HW-024 (Approved) states the literal text `busy-light <revision>`; `scripts/fab_identity.py`, `hw/kicad/gen/identity.py`, `.github/workflows/fab-release.yml` and TC-220/TC-221 enforce it. | repo |
| C5 | No order and no release exists (README "Honest status"; no `hw-*` tag). The name has not reached a manufactured board, a DoC or a label. | repo; **assumption A1: verify with `git tag`** |
| C6 | The Zephyr devicetree `compatible` and the binding file name must match; the vendor prefix list must contain the prefix or twister rejects the binding. | `sw/app/dts/bindings/` |
| A2 | **Assumption (to confirm, O1):** spelling `Lumnal` in prose and titles; `lumnal` in identifiers, file names, the library nickname, the Kconfig symbol (`LUMNAL_*`) and the board text. No hyphen, no underscore. | owner wrote "lumnal" |
| A3 | **Assumption:** the name "Lumnal" is free to use as a product name in the EU. **Not verified.** The Elephant cannot search registers. | O4 |
| A5 | No out-of-tree overlay or user depends on the devicetree compatible `busy-light,pins` (no release exists). To confirm in S0 by the owner. | owner |
| A4 | The old name is kept visible only where history needs it: one "formerly busy-light" statement in the README, `docs/user/glossary.md` and the CHANGELOG entry. | proposal |

## 3. Alternatives considered

**Naming scope for live files**
1. **Full rename of live files, history untouched (recommended; owner chose the history part).** One name in everything a reader or a tool uses today.
   Cost: a large diff (about 150 live files by `grep -rIil "busy[-_ ]\?light"` outside `docs/journal`, `docs/reviews`, `docs/plans`, `docs/verification/reports` and `hw/kicad/tests/data`; the exact list is the output of the S1 checker, not this number), new hashes to approve.
2. **Display name only** (README and manuals say Lumnal, identifiers stay `busy_light`). Cheap and no hash churn. Rejected: two names in one repository for
   years; the board silkscreen and the fab gate would still print `busy-light`; every new contributor must learn the mapping.
3. **Do nothing** until the trademark check is finished. Safe for A3. Not chosen by the owner; but see section 7 on the order of work: the check can run
   in parallel because no order exists (C5).

**Mechanics for the KiCad files (C1, C2)**
1. **A scripted, reproducible token substitution (`scripts/rename_product.py`) restricted to a closed list of patterns, then prove byte-identity and unchanged gates (recommended).** The patterns are only: the title and company strings, the board `gr_text`, `lib_id`/library nickname strings, `generator` strings, and the three `.kicad_pro` filename fields (the last through `scripts/hw_rename_project.py`, DEV-010). A `pcbnew` re-save is **rejected**: it reformats the whole file, so byte-identity (TC-322) could not be shown. This is a scripted change, not a hand edit, but it is not "through the scripting API" of CLAUDE.md rule 12, so a **deviation `DEV-nnn` is drafted in S1** for the owner to approve in S0b (O9).
   `identity.py` constants (`PRODUCT`, `BOARD_TEXT`, `TITLE`, `COMPANY`, `LIBRARY`) drive text; a new script `scripts/rename_product.py` applies the file renames
   and the library nickname change; a geometry check proves the board is unchanged except for text.
2. **Regenerate the board with the generators.** Rejected: C2; regeneration may change routing and so invalidates the gate results of the stored board.
3. **Hand edit the files.** Rejected by CLAUDE.md rule 12.

**Concept wording**
1. **Reposition README and needs wording only, list the future cases as "Future directions, not requirements" (recommended).** No orphan IDs, no unapproved NEEDs.
2. **Create NEEDs for every new use case now.** Rejected by the owner (future software options) and it would put unapproved scope into the traceability checks.

No ADR is needed for the name: it is reversible only at the cost of this same rename, which is a reason to run the check of O4 first, but the choice is a
branding decision, not an architecture decision. The owner may ask for an ADR; the Elephant recommends against it.

## 4. Technical plan

### 4.1 Name map (single source of truth)

| Old | New | Where |
|---|---|---|
| `busy-light` (product, kebab) | `lumnal` | board text, title block, company, package names, URLs (after O3), CI artefacts, `NOTICE`, `REUSE.toml` |
| `busy_light` (snake) | `lumnal` | KiCad file names and library nickname, shell variables, Kconfig file, tests |
| `busylight` (one word, identifier) | `lumnal` | any live identifier found by the checker; `busylight_gate` (legacy data in `hw_set_identity.py`) is **not** mapped |
| `BusyLight`, `Busylight` | `Lumnal` | class-like names and prose |
| `BUSY_LIGHT_DATASHEETS` | `LUMNAL_DATASHEETS`, old name kept as alias | S3 item 6 |
| `Busy Light`, `Busy-Light` (prose) | `Lumnal` | `docs/user/README.md` title, README, diagram titles |
| prose `busy light` / `Busy light` | **rule for each hit:** if the word names the product, it becomes `Lumnal`; if it names the first use case, it stays. The implementer decides per hit in S4; the checker accepts only a line with the marker `use case` or a file named in the config; any hit the implementer cannot classify is listed in the S6 report for the owner. | README, needs, glossary, diagram titles |
| `BUSY_LIGHT_*`, `CONFIG_BUSY_LIGHT*` | `LUMNAL_*`, `CONFIG_LUMNAL*` | Kconfig and C |
| devicetree vendor prefix and compatible `busy-light,pins` | `lumnal,pins` | `sw/app/dts/bindings/` |
| `busy-light-tools` | `lumnal-tools` | `pyproject.toml`, `scripts/diagrams/package*.json` |

The board text becomes `lumnal ${HW_REV}`. `identity.RESERVE_TEXT` sizes the free strip (`first_free_box`, `pcb_finish.py`), so a shorter name would change the box. **Decision:** the strip is
pinned: `RESERVE_TEXT` is **renamed** to `RESERVE_STRIP_TEXT` (one constant, no second one): `RESERVE_STRIP_TEXT = "busy-light " + 7 * WIDEST_HEX + "-dirty"` is kept as the *sizing* string (named for what it does, with a comment that it fixes the strip at the width of
plan 21). Users to update (all of them): `identity.py` lines 6, 100 and 108 (`first_free_box`), `pcb_finish.py` line 13 (docstring), `scripts/fab_identity.py` lines 19, 231 and 242, `hw/kicad/tests/test_identity.py` lines 28 (asserts the strip literal `busy-light 0000000-dirty`, kept, as the strip is pinned), 93 and 101 (use `I.RESERVE_STRIP_TEXT`), and the stamp literals in lines 100 and following of that test (changed to `lumnal` where they assert a stamp, kept where they assert the strip constant). `hw/kicad/tests/test_pcb_finish.py` line 206 is checked and changed only if it names the constant. The stamped text is `BOARD_TEXT` with `${HW_REV}` and its justification is unchanged; a new test in `hw/kicad/tests/test_identity.py` asserts, with `F.text_box(text, centre, I.TEXT_H_MM)` at the **centre of the stored text item** (so the anchor does not matter), that the box of `lumnal 0000000-dirty` lies inside the box of `RESERVE_STRIP_TEXT`. The stored strip box therefore does not change (TC-322); a later plan may shrink it. (Exactly two allow-list entries, each a regex for one line with the reason "strip pinned at the width of plan 21": the `RESERVE_STRIP_TEXT = ...` line of `identity.py` and line 28 of `hw/kicad/tests/test_identity.py`, which changes to `self.assertEqual(I.RESERVE_STRIP_TEXT, "busy-light 0000000-dirty")`.) `hw/kicad/tests/test_identity.py` and the strip test check that it fits. A library nickname change touches only the `lib_id` strings of symbols and the
footprint library references, not coordinates; `scripts/rename_product.py` is **kept** (rule 12: reproducible), allow-listed in the checker with the reason "holds the old-to-new map".

### 4.2 Guard against drift (written first)

A new checker `scripts/check_product_name.py` fails when a live file contains an old-name pattern. It reads `scripts/product_name.toml`, which lists the old patterns,
the **excluded historical paths, exactly**: `docs/journal/*`, `docs/reviews/*`, `docs/plans/*` (plan 25 itself included), `docs/verification/reports/*`; and an allow list
with a reason per entry: the "formerly" statements, the three Accepted ADRs `ADR-0001`, `ADR-0015`, `ADR-0034` ("Accepted ADR, immutable"), and `scripts/rename_product.py` while it exists.
`docs/requirements/*`, `docs/risk/*`, other ADRs and `docs/verification/*.md` are **checked**; `hw/kicad/tests/data/*` is excluded (author paths and scratch names, see S3 item 5). A Proposed ADR that names the old product is a finding to fix. **Pattern spec (review finding, critical):** matching is on UTF-8 text of every tracked file including SVG (no git or grep binary heuristic). Case-sensitive patterns: `busy-light`, `busy_light`, `Busy-Light`, `BUSY_LIGHT`, `BusyLight`, `Busylight`, `busylight`, `Busy Light` (title case with space). The use-case phrase `busy light` and sentence-initial `Busy light` are **allowed only on a line that contains the marker words "use case"** (the implementer rewrites each surviving line so that it carries the marker; a line naming the product becomes `Lumnal`) **and in the glossary entry of `docs/user/glossary.md`**; no other file is allowed as a whole. The diagram titles in `docs/diagrams/plantuml/arch-system-blocks.puml` (`Busy light - proposed blocks`, `Busy light (ESP32-C3 module, Zephyr)`) name the product and become `Lumnal` (README, needs.md, glossary, the `.puml` title decision); tests cover both a permitted and a forbidden occurrence. **Frozen legacy: allow-listed PER LINE (regex per entry, reason per entry), not per file.** Lines that hold *old-old* names as data stay unchanged: the patterns of `scripts/version_names.toml` and `scripts/version-names-allow.txt`, the old-name pairs and removal regex in `scripts/golden_hw.py`, `scripts/hw_set_identity.py` and their tests (`busylight_gate`, `busy-light-p1.json`, the `P1` text), the history map `hw/kicad/path-map.tsv`, and the entries DEV-010 and DEV-011 of `docs/standards/deviations.md`. **Lines in the same files that name a *current* file or name (the stored board path, the policy path `scripts/hwq/policy/busy-light.json`, the product name in a message) are changed** in S3. S3 items 2 and 6 and S4 mean exactly this and no more; the checker run shows any remaining hit. `CHANGELOG.md` below the `[Unreleased]` section, and URLs of `github.com/spoorcc/busy-light` until O3 (also `$id` of `hw/evidence/schema/part-evidence.schema.json`). Allow-list entries live and die with their files: an entry is removed in the same commit that removes its reason (PN-00).
The checker runs in the `docs` job of `.github/workflows/ci.yml` (not in `scripts/ci_hw.sh`, which runs in the KiCad container); `scripts/tests/test_ci_workflow.py` is updated for the new step.
**CI mode:** see S1: not in CI before S5, blocking from S5. "Each step ends green" means all existing tests and the checker's own tests pass; the checker run on the repository is red until S5 and is run locally only.

### 4.3 Concept text (draft wording for the owner to approve; section 5, S4)

> **Lumnal** (lumen + signal) is a Wi-Fi connected ring of individually controllable RGB LEDs with one button. It communicates information with light:
> a status shown by colour and animation, or a level shown like a gauge.
> **First release:** a busy light and a Jenkins build or agent indicator.
> **Future directions (not requirements, not built):** follow other sources such as Teams, Slack or Zoom presence or CI job status; let a local user accept or
> report something with the button so that the local status and colour change; report a local status to other systems; signal an incident or an intervention
> where a local user must report one.
> Lumnal is an indicator. It is not a safety-rated alarm and the project makes no safety-function claim.

The last sentence is new and deliberate (rule 3, 4): "incident" and "intervention" invite reliance. Section 7 R3 explains.

### 4.4 Failure behaviour and NFRs

- **Testability.** The rename is verified by the checker (4.2), the full existing test suites (section 6) and a **geometry-equality test** for the board (S3).
- **Auditability.** The board marking, the title blocks, the SPDX package name and the SBOM inputs carry the new name from one commit on. Old releases do not exist (C5). If A1 fails, the old tag keeps its name.
- **Security / CRA.** No behaviour change, no new attack surface in this plan. The firmware sends nothing outbound beyond what the Jenkins poll (NEED-006) needs. "Report a local status to other systems" in 4.3 is a future direction only, not built; it needs its own NEED and ADR (CRA review) before any work. Future-use sentences in the README must not promise features
  (wording "future directions, not built").
- **Regulatory.** `regulatory-check` run in S5: manufacturer and product identification in `docs/regulatory/technical-file/` and the DoC and label placeholders use the new name; no evidence is created or claimed; "not certified" stays.
- **Resources.** No firmware size change expected (strings only: a shorter product name); `west build` size is recorded before and after.
- **Accessibility/usability.** User documentation: title and glossary updated; ASD-STE100 style check must pass.

## 5. Detailed implementation plan

**Order of work is test-first (increments S0 to S6). Each step is a commit-ready unit; commits are made only when the owner asks (CLAUDE.md rule 14), one per step if asked.**
Journal records of owner decisions (including the approval that `approved-hashes.json` points at) are drafted by the assistant and become effective only when the owner states the approval in chat; the assistant never records an approval that was not given.

### S0 -- Owner decisions and preconditions (only evidence files change; no live file changes)
**S0a -- facts, recorded in `docs/verification/reports/plan-25-baseline.md` (new, a report, so excluded from the checker):**
1. A1: `git tag -l` and `gh api repos/spoorcc/busy-light/tags` and `.../releases` show no `hw-*` or `sw-*` tag and no release or draft release.
2. Plan 24 is closed or merged (precondition, R7); the branch point commit is recorded.
3. Baselines **observed, with commands, tool versions and commit**, as files with sha256: strict ERC, strict DRC, fab check, power check and quality gate output on the stored board
   (expected 0 / 5 tolerated / PASS / within 50 mV / 25 of 27 with DQ-05 and DQ-06 failing; these are CHANGELOG claims until observed here, and the failing rules are compared by
   message, not only by count); twister pass counts; `west build` size, or the statement that firmware cannot be built in this environment (then TC-325 is "not run" in S6).
4. **Pin the "before" files:** the commit id (`git rev-parse HEAD`) and the sha256 of `hw/kicad/board/busy_light.{kicad_pcb,kicad_sch,kicad_pro,kicad_sym}` and `sym-lib-table`.
5. C2 verified: is the stored board reproduced bit-for-bit by `run_hand.sh` + `run_finish.sh`? If yes, regeneration is allowed as an extra proof of the rename; if no, only the scripted rename is used.
6. List of Approved requirements, ADRs and test cases that contain the old name (grep), each with a document-control decision (O8).
7. List of `docs/regulatory/**` files that contain the name; `regulatory-check` run **now** (before any edit) so S4 changes are compared with it.
**S0b -- owner decisions:** O1 to O8 of section 7; the owner approves the new NEED, SYS, RISK drafts, the deviation DEV-nnn (O9) and the HW-024 amended text (O2a). O2b (the hashes) is **not** asked here; it is asked in S3 item 7 after the diff exists. **S2 to S5 do not start before this.**

### S1 -- Guard first
- Create `scripts/product_name.toml`, `scripts/check_product_name.py` (usage: `python3 -I scripts/check_product_name.py [--paths DIR_OR_FILE ...]`; with `--paths` only those tracked paths are checked, which is what "green for their directories" means in S2 to S4; without it the whole repository is checked and is red until S5; output `path:line: PN-nn message`; exit 0 clean, 1 findings, 2 usage error).
  Rules: **PN-01** old pattern in the content of a live file; **PN-02** old pattern in a live path; **PN-00** stale allow-list entry.
- Create `scripts/tests/test_check_product_name.py` (fixtures in a temp git repo, same style as `scripts/tests/test_check_version_names.py`).
- Draft, in S1 (status `Draft`, or `In Review` for the amendment of an Approved item, a status the process defines in section 2; S1 adds a test that `check_traceability.py` accepts it): the NEED-023, SYS-048, SYS-049 and RISK-060 entries (SYS-049, a second SYS, was added because a risk mitigation must become a requirement, process section 1 gate 3); the amendment of HW-024, TC-220 and TC-221 (literal `lumnal <revision>`, version bump, revision note); the concept text of `docs/requirements/needs.md` (O2c, section 4.3); and the new deviation `DEV-nnn` appended to `docs/standards/deviations.md` (O9). Also write the TC stubs in the existing test case files by level (no new file); each of TC-321 to TC-329 names the requirement it verifies (SYS-048; TC-324 and TC-327 also HW-024). Run `check_traceability.py` on this layout **in S1** (it must scan the new file and ignore the unnumbered "Future directions" section; if not, fix the checker with a test).
- **CI mode:** the checker runs locally in S1 to S4. It is added to the `docs` job of `.github/workflows/ci.yml` in S5 as a blocking step. No step leaves CI red; no `|| true` is used.
- The allow list for Accepted ADRs is **derived from the ADR `Status:` line** (Accepted or Superseded), not from a list of ids.
- Negative tests: "busy light" (with a space, as the use case) is allowed only in the files named in the config; `BusyLight`, `Busylight`, `busy-light-tools` and `busy_light_` are found.

### S2 -- Software (`sw/`)
Files to change (all paths exact):
`sw/app/Kconfig.busy_light` -> `sw/app/Kconfig.lumnal` (git mv), `sw/app/Kconfig`, `sw/app/CMakeLists.txt`,
`sw/app/dts/bindings/busy-light,pins.yaml` -> `sw/app/dts/bindings/lumnal,pins.yaml` (compatible `lumnal,pins`), `sw/app/dts/bindings/vendor-prefixes.txt`,
`sw/app/boards/esp32c3_devkitm.overlay`, `sw/app/boards/native_sim_native_64.overlay` (compatible string),
`sw/app/src/{app_config.c,app_config.h,led_driver.h,led_driver_stub.c,led_out.h,main.c,power_cap.h,power_cap_hw.c,power_cap_hw.h,power_cap_zephyr.c,power_cap_zephyr.h}`,
`sw/app/tests/README.md`, `sw/app/tests/{led_out,power_cap,power_cap_zephyr}/**` (`testcase.yaml`, `CMakeLists.txt`, `Kconfig`, `src/main.c`).
Also in S2 (review finding): every `*.conf` (`prj.conf`, board `.conf`), `*.cmake`, `west.yml`, `sample.yaml`, the overlay label `busy_light_pins` and node `busy-light-pins` (-> `lumnal_pins`, `lumnal-pins` in both overlays; used in `power_cap_zephyr.c` lines 16-17 via `DT_NODELABEL`), any `DT_DRV_COMPAT` define, and `sw/app/tests/mutants` (scanned; no hits expected). A stale label gives a build that compiles with zero instances, and the log string `busy-light starting` in `main.c`. The binding file name `lumnal,pins.yaml` changes with the compatible. New checks (TC-325): (a) `sw/app/tests/power_cap_zephyr` gets a test case that asserts `DT_NODE_EXISTS(DT_NODELABEL(lumnal_pins))` and a non-zero pin count; (b) new `scripts/tests/test_sw_config_names.py` reads the generated `.config` of a build when one exists (else skipped and reported as not run) and asserts `CONFIG_LUMNAL_*` present and `CONFIG_BUSY_LIGHT_*` absent; (c) no test or script parses the old log string (grep).
Data structures and signatures: **no change** except identifiers that contain the name (macros, Kconfig symbols, log module names). Public function names that contain `busy_light` (found by the checker) are renamed with the same prefix mapping (`busy_light_` -> `lumnal_`).
Tests: the existing twister suites are the tests; a build with `-Werror` and the native_sim run must give the same pass counts as before (recorded in S0 as the baseline).

### S3 -- Hardware generators, stored board, fixtures, gate
1. Rename files (git mv): `hw/kicad/board/busy_light.{kicad_dru,kicad_pcb,kicad_pro,kicad_sch,kicad_sym,placement.json}` -> `lumnal.*`; `scripts/hwq/policy/busy-light.json` -> `scripts/hwq/policy/lumnal.json`.
2. Change constants and strings in `hw/kicad/gen/identity.py` (`PRODUCT`, `BOARD_TEXT`, `RESERVE_STRIP_TEXT` (renamed, value kept), `TITLE`, `COMPANY`, `LIBRARY`), `layout_sch.py` (`NS_LIB`, `company`), `write_sch.py`, `lib_tables.py`, `custom_fp.py` (`generator` string in the two `CUSTOM.pretty` footprints), `pcb_full.py`, `pcb_finish.py`, `pcb_pick.py`, `pcb_rules.py`, `place_table.py`, `button_zone.py`, `mech_outline.py`, and the shell scripts `run_pcb.sh`, `run_best.sh`, `run_finish.sh`, `run_place_best.sh`, `run_repass.sh`, `store_board.sh`, `render_board_readme_images.sh`; `hw/kicad/path-map.tsv`; `hw/kicad/hand/inputs/ring.kicad_pro.src`. **The project-file stem is renamed by `scripts/hw_rename_project.py` (plan 18 S2, DEV-010; KiCad 10 has no rename API), which `rename_product.py` calls; this is decided now: DEV-010 is reused as it stands and the only new deviation is the one of O9.**
3. New script `scripts/rename_product.py` (**kept in `scripts/`, rule 12 reproducibility; unit tests with a small fixture board in `scripts/tests/test_rename_product.py`**; usage: `python3 -I scripts/rename_product.py --check|--apply`; `--check` exits 1 when a stored file still carries an old name or differs from the byte-identical expectation of item 4): reads the name map of 4.1, renames the library nickname, the title block, the company and the board text of the **stored** KiCad files by text substitution of the closed pattern list of section 3 (no re-serialisation; copper data lines are never matched), and writes a before/after record.
4. New test `hw/kicad/tests/test_rename_geometry.py`: the "before" files are pinned by the sha256 of S0a (item 4); the "before" content is taken from git at the recorded commit. **Pass criterion (TC-322 passes only when both parts hold):** (i) geometry: the `pcbnew`/`kicad-cli` comparison of section 6 (footprints, tracks, vias, zones, nets, pad-net assignments identical), which is independent of the script; (ii) text: the comparison below, where the expected "after" is computed by a **second, independent** plain `str.replace` over the closed pattern list written inside the test (not by importing `rename_product.py`). After applying the name map to the "before" text, the normalised files are **byte-identical** to the stored "after" files for `.kicad_pcb`, `.kicad_sch`, `.kicad_pro`, `.kicad_sym` and `sym-lib-table`; the **allowed delta** is exactly: the title and company strings, the `gr_text "busy-light ${HW_REV}"`, the `lib_id` and library nickname strings, the generator strings and the file names. Also asserted: `kicad-cli` netlist equal except the nickname; pad-net assignment by reference, layers, UUIDs and float formatting equal (they are inside the byte-identical comparison). The existing tests "stored schematic equals generator output" and the generator-equals-stored tests must pass unchanged in meaning (they are part of TC-322). **Lifecycle:** the git "before" content needs full history (`ci.yml` checks out at depth 1), so the byte-identical comparison is a **recorded S3 run** (result in the S6 report), while the permanent CI test is `scripts/rename_product.py --check` on the stored files (no old name, names consistent) plus a text-fit test: `lumnal ${HW_REV}` with the widest stamp (`-dirty` included) stays inside the pinned strip (the text anchor of the mirrored B.SilkS text is stated in `identity.py` and tested).
5. **Fixtures are not refreshed and not text-substituted** (review finding, verified: `gate.net` line 16 names a scratch generator under `/tmp/claude-1000/...`, `board.net` line 4 an author path `/home/ben/Programming/busy-light/...`; a substitution would fabricate evidence). `hw/kicad/tests/data/*` is excluded from the checker (as in `check_version_names.py`). Only a test that fails because the stored board file name changed is repaired, by changing the path it reads; a fixture is regenerated only by its own documented generator when a test needs it, with the command recorded in the S6 report. The claim "fixtures cannot move copper" is withdrawn. Update `hw/kicad/tests/*.py` and `scripts/tests/*.py` strings (the list in the checker output).
6. Update `scripts/fab_identity.py` (`STORED_BOARD`, literal `lumnal {text}`), `scripts/fab.sh`, `scripts/fab_release_notes.sh`, `scripts/hw_set_identity.py`, `scripts/golden_hw.py`, `scripts/ci_hw.sh`, `scripts/hwq/rules_id.py`, `scripts/hwq/__init__.py`, `scripts/hwq/canary/test_canary.py`, `scripts/{check_part_evidence,check_power_budgets,kelvin_coupon,part_evidence,sourcing_check}.py`, `hw/sim/scripts/detour_excess.py`, `.github/workflows/fab-release.yml` (`BOARD:` path), `hw/evidence/**` and the contributor environment variable `BUSY_LIGHT_DATASHEETS` (used by `scripts/part_evidence.py`, `check_part_evidence.py`, `hw/evidence/README.md`): the new name `LUMNAL_DATASHEETS` is read first and the old one is kept as a documented, tested alias with a deprecation note in the CHANGELOG, so no contributor setup breaks silently (including `hw/evidence/schema/part-evidence.schema.json`: if its `$id` or title is a published identifier it is listed to the owner, not silently changed), `scripts/version_names.toml`, `scripts/version-names-allow.txt`. **These lists are a starting point; the S1 checker output is the authoritative list, and S3/S4 are complete only when the checker is green for their directories.** The release dry run of TC-324 also covers a stamped package made before the change (it must fail the new gate, by design).
6a. **Chain of recorded board hashes (review finding):** the board bytes change, so `hw/kicad/hand/**/run_meta.json` (`input_board_sha256`, `routed_board_sha256`), the `inputs` hashes recorded by `scripts/hwq/gate.py` and the fab check, and `known-open-violations.json` are inspected; each pinned or recorded hash of the stored board is either re-recorded by its generator or noted in `docs/verification/reports/plan-25-rename.md` as knowingly broken (traceability to the routed board is then the rename record). A sha-chain check is part of TC-322. A clean run of `store_board.sh` and `run_finish.sh` against a scratch copy proves they find the new stem (they are otherwise only text-renamed); the git-ignored `busy_light.kicad_prl` copy in `store_board.sh` is covered.
7. Hash controlled files (C3): the order is (a) make the final bytes of `scripts/hwq/lumnal.json` (renamed, content change is the name only) and `docs/verification/plan-22-two-layer-criteria.md` (5 name hits edited); (b) show the owner the exact diff and the sha256 values; (c) **the owner approves those exact values (O2b, after the diff exists)**; (d) only then update `scripts/hwq/approved-hashes.json`: both the `path` field of the policy entry and the two hashes, with `approved` pointing at the journal record of (c), drafted by the assistant and effective only when the owner has said yes. Until (c), `test_hwq_approved_hashes.py` is expected to fail and S3 is not committed. Also: a test that the policy is loaded by its new path through every loader (`scripts/hwq/__init__.py`, `rules_id.py`, `canary/test_canary.py`, `test_hwq_policy*.py`). S3 is **one atomic commit**, prepared in the working tree and committed only after the owner's hash approval of step (c), so the commit is green; it contains the files of `hw/`, `scripts/`, `.github/`, **plus the two hash-pinned items with the journal record of their approval** (`docs/verification/plan-22-two-layer-criteria.md`, `docs/journal/<date>-plan-25-hash-approval.md`); everything else in `docs/` is S4. Ownership of the documents: **S1 drafts** the HW-024, TC-220 and TC-221 amendment (status `In Review`); the **owner approves it in S0b**; **S4** edits no requirement or test-case text again (it edits only the name tokens of `docs/process/README.md` and `CLAUDE.md`, with a diff review). The `docs/process/README.md` section 9 and `CLAUDE.md` name edits are S4.
8. **Gate result must not change:** re-run the strict ERC and DRC, fab check, power check and the hardware quality gate on the stored board; the results must equal the stored baseline (strict ERC 0, strict DRC 5 tolerated findings, quality gate 25 of 27, **DQ-05 and DQ-06 still failing**). Any difference is a defect of the rename.

### S4 -- Mechanics, documentation, positioning
- `mech/freecad/{housing.py,accessory.py,coupons.py}`, `mech/analysis/fem_disc.py`, `mech/render_board_images.sh`: names only (`hw/kicad/gen/mech_outline.py` line 9 cites a file `mech/freecad/busy_light_housing.py` that does not exist; the file is `mech/freecad/housing.py`, so the comment is corrected to that path). No dimension changes; the existing mech tests must give the same results.
- `README.md`: title, tagline, intro, badges' repository URLs (only after O3), a new "Use cases" section (first release / future directions, wording of 4.3), the "formerly busy-light" line; no number in the "Honest status" paragraph changes. Run the `readme-refresh` skill after the other steps.
- `docs/requirements/needs.md`: product concept paragraph; NEED-004 statement keeps its meaning, its examples read "a busy light, a Jenkins agent or build indicator"; a new unnumbered section "Future directions (not requirements)" with the sentences of 4.3. **No NEED id is created or changed in status.**
- `docs/requirements/hw.md` HW-024 (and TC-220/221 text in `docs/verification/test-cases-hw-mech.md`): literal text `lumnal <revision>`. **This edit is made in S1/S0b, before S3**: the amended text is an owner decision (O2a) and HW-024 is `Approved` again, with a version bump and revision note, *before* `fab_identity.py`, the workflow or the board text change. The assistant never sets `Approved` itself; while the owner has not approved, S3 does not start. `check_traceability.py` must accept the status text used (tested in S1). ADR-0034 and plan 21 keep the old literal as history. The same literal in `docs/process/README.md` section 9 is changed in S4 with a diff review showing only name tokens changed (same for `CLAUDE.md`).
- Other Approved items found by S0a item 6: each is edited as "editorial, name only" with a revision note, or re-approved, as the owner decides in O8.
- `docs/user/README.md` title, `docs/user/glossary.md` (new entries: **Lumnal** = the product; **busy light** = a use case; one term per concept), `docs/process/README.md` (section 9 board-text sentence and the new naming note, one paragraph), `docs/standards/hw-quality-rules.md` and `docs/standards/deviations.md` (current-name lines only; DEV-010 and DEV-011 stay; the new deviation of O9 is appended with the new name), `docs/regulatory/technical-file/08-production-and-quality/board-traceability.md`, `docs/diagrams/plantuml/arch-system-blocks.puml` (titles) and the generated SVG by `scripts/build_diagrams.sh`, `CLAUDE.md` (title line and the sentence about the product), `.claude/skills/{pcb-route-and-gate,readme-refresh}/SKILL.md`.
- Accepted ADRs (`ADR-0001`, `ADR-0015`, `ADR-0034`) are **not edited**. The glossary and the README carry the former-name statement; the checker allows these ADR paths with the reason "Accepted ADR, immutable".

### S5 -- Legal, packaging, changelog, regulatory
- `NOTICE` line 1, `REUSE.toml` (`SPDX-PackageName`; `SPDX-PackageDownloadLocation` only after O3), `LICENSE.md` line 34 (neutral wording only: "none of these licences grants any right to the name "lumnal" or its logo"; **the words "descriptive and not registered" are removed and are not replaced by any claim about registration** until O4 is closed; this plan makes no trademark statement). O4 clearance is also a line of the release checklist for the first `hw-x.y.z` and `sw-x.y.z` (added to the release record template in S5), `pyproject.toml`, `scripts/diagrams/package.json` and its lock file (by `npm install --package-lock-only`, not by hand).
- `CHANGELOG.md` `[Unreleased]`: entry "Changed: product renamed from busy-light to Lumnal (plan 25) ..." and the link line at the end after O3. Run `regulatory-check`; update `docs/regulatory/` where the product name is stated; no compliance claim.
- Make the checker of S1 blocking in CI.

### S6 -- Verification and close
Run everything of section 6; write the verification report `docs/verification/reports/plan-25-rename.md` with the observed results and what was **not** run; run `python3 -I scripts/check_traceability.py`, `check_docs_style.py`, `check_version_names.py`, `scripts/build_diagrams.sh --check`.

**Gates and what this plan can start (readiness review, items 1 and 3).** This design doc is ready when the goldfish say GO; the *owner* gates are separate: S2 to S5 wait for S0b. Today only S0a (facts) and S1 (drafts and checker) can begin. Plan 24 is "approved for the first steps" only; if it is still open when S0a runs, **S3 waits** (its hash cycle would collide) and, **by default (the owner may override)**, S2 and the documentation parts of S4 go ahead alone while S3 and the hardware parts of S4 wait for plan 24. **Observed in the Claude cloud container on 2026-12-12: `pcbnew` does not import and `kicad-cli` and `west` are not on PATH.** S3 and the firmware part of TC-325 therefore need the KiCad container of CI or the owner's machine; the assistant cannot complete or verify them here. If KiCad is not available in the working environment, S0a records that, TC-322 to TC-324 are "not run" and S3 is not committed.

## 6. Test and verification plan

| ID | Check | Level and tool | Pass criterion |
|---|---|---|---|
| TC-321 | Product name in live files (also `scripts/tests/test_check_product_name.py`) | `python3 -I scripts/check_product_name.py` and `scripts/tests/test_check_product_name.py` | exit 0; every allow-list entry has a reason and matches (PN-00 clean); checker tests pass, including a planted old name that must be found |
| TC-322 | Stored board unchanged except names | `hw/kicad/tests/test_rename_geometry.py` (pcbnew, kicad-cli) | footprints, tracks, vias, zones, nets identical; only text items and the library nickname differ |
| TC-323 | Gate results unchanged | strict ERC, strict DRC, fab check, power check, hwq quality gate on the stored board | equal to the baseline recorded in S0: ERC 0, DRC 5 tolerated findings, gate 25 of 27 with DQ-05 and DQ-06 failing |
| TC-324 | Board marking | `scripts/tests/test_fab_identity.py`, `hw/kicad/tests/test_identity.py` and a dry run of `scripts/fab.sh` | stamped board and panel carry exactly `lumnal <text>`; reserve strip still fits |
| TC-325 | Firmware builds and unit tests (includes the node test of S2 (a) and `scripts/tests/test_sw_config_names.py`) | `west build -b esp32c3_devkitm sw/app` (size recorded) and twister on native_sim | build with `-Werror` clean; the same pass counts as the S0 baseline; devicetree binding accepted |
| TC-326 | Docs checks and concept wording (new `scripts/tests/test_concept_wording.py`: the not-a-safety-alarm sentence and "future directions, not built" appear in `README.md` and `docs/requirements/needs.md` wherever the future-use list appears) | `check_docs_style.py`, `check_traceability.py`, `build_diagrams.sh --check` | all pass |
| TC-327 | Approved hashes (includes the loader test of S3 item 7) | `scripts/tests/test_hwq_approved_hashes.py` | pass with the hashes approved in S3 item 7 (not in S0) |
| TC-328 | Packaging and lint | `reuse lint`, `scripts/check_license_map.py`, `ruff check`, `ruff format --check`, `mypy scripts` on the new and changed scripts | all pass (or: not run, with the reason, in the S6 report) |
| TC-329 | Name map is collision-free and `rename_product.py` works (`scripts/tests/test_rename_product.py`) | `scripts/tests/test_rename_product.py` | the map applied to the stored sources gives no duplicate symbol, Kconfig, file or library name; fixture-only legacy names (`busylight_gate`) are not mapped |
| existing | all `scripts/tests`, `hw/kicad/tests`, mech tests | pytest | same pass counts as baseline |

TC numbers continue from TC-320 (highest found). They are registered in the existing test case files by level (S1): `test-cases-system.md` (TC-321, 326, 328, 329), `test-cases-hw-mech.md` (TC-322, 323, 324, 327), `test-cases-sw.md` (TC-325); results go in the S6 report.
What this plan **cannot** verify: that the name is free to use (A3), that GitHub redirects keep external links alive, that a user can read the new silkscreen (no board is made).

## 7. Risks and open questions

**Open questions for the owner**
- **O1 Spelling.** Confirm `Lumnal` (prose) / `lumnal` (identifiers, board text). Alternative: a stylised `LUMNAL` on the board. Default: as in A2.
- **O2 Approvals in one decision.** (a) Amend HW-024's literal text; (b) approve the new hashes of the two gate files (C3); (c) approve the concept wording of 4.3 for `needs.md` and the README. The Elephant sets no status itself.
- **O3 Repository rename and URLs.** The GitHub repository `spoorcc/busy-light` is renamed by the owner. Default: URLs (`README` badges, `REUSE.toml`, CHANGELOG link) are changed in a follow-up commit after the rename; until then they stay on the old, working URL. GitHub redirects the old URL, but the plan does not depend on that.
- **O4 Name clearance.** The owner searches EU trade-mark registers (EUIPO), domain names and "luminal"-like marks before the first order or release. The plan does not need the result to rename, because no order exists (C5), but it must be known before `hw-x.y.z`. If the result is bad, a second rename is this plan run again with a new map; the checker and the script make that cheap.
- **O5 Risk entry.** Default (changed after review): a **Draft `RISK-nnn` is written now** in S1 for "an indicator mistaken for a safety alarm" (incident and intervention wording); a deferred risk is a lost risk. The disclaimer sentence goes in with it, and a test (TC-326) checks that the disclaimer and the words "future directions, not built" appear in `README.md` and `docs/requirements/needs.md` wherever the future-use list appears. The owner may instead drop "incident" and "intervention" from the public text until a NEED exists.
- **O9 Deviation for the rename mechanism.** Approve `DEV-nnn`: the stored KiCad files change by a scripted, closed-pattern text substitution (CLAUDE.md rule 12 names the scripting APIs; a re-save would reformat the files).
- **O7 (was A5).** Confirm no out-of-tree overlay, user or document depends on the compatible `busy-light,pins`.
- **O8 Document control of name-only edits.** For each Approved requirement, ADR (Proposed), test case or process document that contains the old name (list from S0a item 6): editorial change with a revision note and version bump, or re-approval.
- **O6 Old-name statement.** Keep the "formerly busy-light" line (A4) in README, glossary and CHANGELOG only, or drop it after one release. Default: keep.

**Risks**
- **R1 Silent layout change.** A rename tool could rewrite more than names. Mitigation: TC-322/TC-323, the script substitutes only the closed pattern list and byte-identity is tested, the "before" board is a fixture.
- **R2 Hash-gate churn.** The gate files are owner-approved; a bulk replace could touch other pinned files. Mitigation: only the two files of C3 contain the old name (verified by grep on 2026-12-12); TC-327 catches the rest.
- **R3 Over-promising.** "Incident" and "intervention" in public text suggest a safety or reliability role the project does not claim or verify. Mitigation: wording "future directions, not built", the not-a-safety-alarm sentence, O5. Residual: marketing copy elsewhere is outside the repository.
- **R4 Name collision (A3).** See O4.
- **R5 Incomplete rename.** A missed identifier would pass the builds. Mitigation: the PN checker covers contents and paths, three spellings and prose capitalisation; plus a human grep in S6 for `busy` (case-insensitive) with each remaining hit explained in the report.
- **R6 Devicetree compatible change** breaks any out-of-tree overlay that uses `busy-light,pins`. Mitigation: none exists (no release, no external users known; assumption A5: to confirm in S0).
- **R7 Merge conflicts** with other open plans (22, 23, 24 touch the same hw files and pinned generators). Mitigation: "plan 24 closed or merged" is a precondition in S0a; record the branch point.

## 8. Rollout / rollback and traceability

- **IDs created:** TC-321 to TC-329, each tracing to the SYS requirement of this plan (TC-324 and TC-327 also to HW-024). **Created in S1 as drafts: one NEED, one SYS, one RISK** (ids assigned then; the owner approves in S0b). No SW, HW or MECH id is created. **Amended:** HW-024 text (owner re-approval, O2), TC-220/TC-221 wording, needs.md concept text (Draft).
- **Branch:** the session's development branch (`claude/tender-thompson-1nap0r` at the time of writing); one commit per step S1 to S5 so each can be reverted alone; no history rewrite on `main`; a PR only when the owner asks.
- **Rollback:** revert the commits of S2 to S5 together (S3 is one atomic commit, because the KiCad project file, the library table, the hash file and the fab gate must agree); the checker's config (S1) is reverted last. A revert is accompanied by a journal record "approval of the hashes of plan 25 withdrawn", because the approval record would otherwise point at hashes that no longer exist. HW-024 returns to its previous version with a revision note.
- **Release effect:** none yet (C5). If A1 fails, `docs/verification/releases/<tag>.md` and the tag keep their names and the rename starts after that release.
