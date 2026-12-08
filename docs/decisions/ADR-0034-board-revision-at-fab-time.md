# ADR-0034: Board revision is stamped at fab time

- **Status:** Accepted (owner, Ben Spoor, 2026-12-08, pre-accepted with plan 21, decision D34 in `docs/journal/2026-12-08-board-identity-plan.md`; recorded by the assistant)
- **Date:** 2026-12-08
- **Deciders / reviewers:** owner (Ben Spoor); goldfish review RV-030 of plan 21
- **Related:** HW-024, HW-008, HW-009, process `docs/process/README.md` s.9, plan 21 (`docs/plans/21-board-identity.md`), ADR-0012

## Context and problem
The stored board carried the silkscreen text `busy-light P1 f2abd32`. `P1` is a version label, which process s.9 forbids
in live files. `f2abd32` is the commit of the tools that finished the board, not of the board files. A built board
must be traceable to its design files (HW-024), but a file cannot contain the commit or tag that contains it: a
revision written into a stored file is either a planned tag name, unchecked until the tag exists, or out of date at the
next commit.

Not known: whether KiKit 1.8.1 keeps board-level texts unchanged when it panelizes (plan 21 assumption A3; the fab
flow checks the panel file instead of relying on it).

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| The ordered board names exactly the design files it was made from | 5 | HW-024, HW-009 |
| No version label in stored files | 4 | process s.9 |
| A non-release build cannot be mistaken for a release | 5 | HW-024 (2), HW-008 |
| Few moving parts, testable | 3 | process s.5 |

## Alternatives considered

### A. Placeholder in the stored files, literal revision stamped into a work copy at fab time
The stored board text is `busy-light ${HW_REV}`; the project file sets `HW_REV = unreleased`; the title blocks carry
`${HW_REV}`. `scripts/fab_identity.py` computes the revision from git (the `hw-x.y.z` tag of a clean release build,
else the 7-character commit, plus `-dirty`), copies the board folder to a work folder, and writes the literal text,
title-block revision and variable there. The fab flow checks that the stamp changed nothing else, that the panel
carries the text once per board, and that the strict DRC of the stamped copy equals the stored one. Only a
release-event build of an annotated `hw-` tag on `main` with a release record and passing gates is orderable.
- Pros: no version in stored files; the revision comes from the commit that is built, so it cannot be stale or
  guessed; untagged builds visibly say `unreleased` (stored) or a commit (packages).
- Cons: the ordered board differs from the stored board in one text and the title block; needs the checks above.
- Evidence: KiCad 10.0.8 resolves `${HW_REV}` from the project file when it shows or plots the text, and two values
  give different Gerbers (plan 21 A1, session scratchpad, 2026-12-08); a pcbnew load and save of the stored board is
  byte-identical, and changing the text and the title-block revision changes only those nodes (RV-030 reviewer).

### B. A release commit writes the planned tag into the stored files
`hw_set_identity.py` writes `busy-light hw-x.y.z` into the stored board and schematic, then the tag is created
(the plan 18 S5 amendment).
- Pros: the stored file equals the ordered file.
- Cons: a version label in live files (against s.9); the tag is a promise until it exists; a forgotten or failed
  release commit leaves a wrong text on an ordered board.

### C. Keep the commit of the tools, drop only `P1`
- Pros: no new code.
- Cons: the text does not identify the board files.

### D. Do nothing / defer
- Cons: the s.9 allow-list rows stay; the board text stays untraceable; the title block keeps "spike, exploratory".

## Comparison
| Criterion | A | B | C | D |
|-----------|---|---|---|---|
| Ordered board names its design files | yes (tag or commit of the build) | only if the release commit was made | no | no |
| No version in stored files | yes | no | yes | no |
| Non-release cannot pass as release | yes (orderable rules) | weak (text says a tag before it exists) | no | no |
| Few moving parts | medium | medium | high | high |

## Decision
We choose A. It is the only option that names the design files exactly and keeps the stored files free of versions,
and the orderable rules make a non-release package visible as such.

**Reading of CLAUDE.md rule 12 (CAD changes through KiCad APIs).** Board and schematic changes go through pcbnew and
kiutils. The project file `.kicad_pro` is JSON that KiCad's Python API does not write; it is edited with Python `json`
(indent 2, trailing newline), as `hw/kicad/gen/pcb_full.write_project` already does.

## Consequences
- Positive: one rule for every build; the manifest names the commit, the revision, the stamped board and the reasons
  when a package is not orderable.
- **Negative / trade-offs accepted:** one more pcbnew load and one more strict DRC per `fab.sh` run; the ordered board
  is not byte-equal to the stored board; local builds with KiCad GUI leftovers in the board folder are "dirty".
- New risks: KiKit could change texts when it panelizes (covered by the panel check); a moved or re-created tag
  (the manifest records the full commit; tag protection is an owner action, plan 21 Q6).
- Requirements created or changed: HW-024 (new). HW-008 and HW-009 unchanged.

## Verification and revisit
TC-221 (tests and the `fab.sh` runs of plan 21 section 6.2) and TC-220 (inspection of the first ordered board).
Revisit when KiCad or KiKit is upgraded (text-variable or panel behaviour), when signed tags become a condition
(plan 21 Q6), or if the fabricator rejects the text.

## Critical review notes
Strongest objection (RV-030): the revision comes from the git state, which CI can disturb (an untracked output folder
made every build "dirty"; `git describe --exact-match` silently picks one of several tags; a tag pushed with a commit
made a `main` build look like a release). Answer: one `revision` call with a defined dirty rule (tracked changes
anywhere, any change inside the board folder), `git tag --points-at` with exit 2 on two valid tags, and orderable
only on the release event with the release tag passed explicitly.
