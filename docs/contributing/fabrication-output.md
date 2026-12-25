# Fabrication output

The fabrication output is the order package. It holds the files that a board shop and an assembler need to make and
fit the board: the Gerber files, the drill data, the bill of materials, the placement file, the assembly drawings and
the result of every gate. The package is made by `scripts/fab.sh` (plan 08, [HW-008](../site/reference/requirements/hardware.md#hw-008-shop-manufacturability), [HW-009](../site/reference/requirements/hardware.md#hw-009-design-checks)).

**Status, 2026-12-17:** no release tag `hw-x.y.z` exists yet. No package is orderable. Every package you find
now is a draft, a diagnosis or a test.

## Where to find it

| You want | Where | What it is |
|----------|-------|------------|
| The package of a release | The GitHub release `hw-x.y.z`, under its files | The only order source. Its files are never replaced. |
| The package of the latest `main` | The draft release `fab-latest` | Built after each push to `main`. Its notes say it is not an order source. |
| The package of one build | The run of the `fab-release` workflow, artifacts `fab-package` and `fab-notes` | Also kept when a gate failed, so the failure can be read. |
| A package made on your machine | `scripts/fab.sh <board> <out dir>` | Needs KiCad 10.0 (`kicad-cli`, `pcbnew`), KiKit 1.8.1 and git. The out dir must be empty or new. |

The board file is `hw/kicad/board/lumnal.kicad_pcb`. The schematic must be next to it.

The folder `hw/fabrication/` in the repository is empty. A copy of a released package may be committed there after its
tag (`docs/process/README.md`, section 9). None is committed.

## Run it

```sh
scripts/fab.sh hw/kicad/board/lumnal.kicad_pcb fab-package
```

To make a release package, pass the tag that is on `HEAD`:

```sh
scripts/fab.sh --release-tag hw-x.y.z hw/kicad/board/lumnal.kicad_pcb fab-package
```

The exit code tells what happened:

| Exit code | Meaning |
|-----------|---------|
| 0 | Every gate passed. |
| 1 | A gate failed. The package is still written, for diagnosis. |
| 2 | A tool or an input is missing, or a step could not be made. The package is incomplete. |

Exit code 0 does not make a package orderable. Section 3 gives the conditions.

## Board identity

Each package carries a board text, `lumnal <revision>`, and the same text is stamped on the copy of the board that is
ordered (plan 21, [HW-024](../site/reference/requirements/hardware.md#hw-024-board-marking), ADR-0034).

- On a release, the revision is the tag, for example `hw-1.0.0`. No such tag exists yet.

- Otherwise the revision is the commit. Such a package is never orderable.

## When a package is orderable

A package is orderable only when all of these hold. The reasons that fail are written to `manifest.json` and to
`NOT-FOR-ORDER.txt`.

1. The build is a release build of a tag `hw-x.y.z` on `HEAD`.
2. The tag is an annotated tag, and `HEAD` is on `origin/main`.
3. The working tree is clean, and the board is the stored board.
4. The release record `docs/verification/releases/hw-x.y.z.md` exists at `HEAD`.
5. Every gate of `fab.sh` passed (section 4).
6. The board text of the package is the release tag.

A release is published only when these conditions hold (`.github/workflows/fab-release.yml`).

## What is in the package

| File | What it is | Made by |
|------|------------|---------|
| `manifest.json` | The revision, the commit, the orderable flag and its reasons, the tool versions, the inputs and the SHA-256 of every file | `fab_package.py manifest` |
| `NOT-FOR-ORDER.txt` | Present only when the package is not orderable. Lists the reasons. | `fab_package.py not-for-order` |
| `gerbers.zip` | Gerber and drill files of the panel. Renamed `gerbers-NOT-FOR-ORDER.zip` when not orderable. | `kikit fab jlcpcb` |
| `jlcpcb_bom.csv` | Bill of materials for the assembly order | `kikit fab jlcpcb` |
| `jlcpcb_cpl.csv` | Placement file: position, rotation and side of each part | `kikit fab jlcpcb` |
| `bom_full.csv` | The full bill of materials of the schematic: every part, with do-not-populate marks, MPN, manufacturer and LCSC number. The column "JLCPCB library" is "not known". | `kicad-cli sch export bom`, `fab_package.py full-bom` |
| `assembly.pdf`, `assembly-bottom.pdf` | Assembly drawings of the top and bottom side. Values are left out. Do-not-populate parts are crossed out. | `kicad-cli pcb export pdf` |
| `panel.kicad_pcb`, `panel.json`, `panel_bbox.txt` | The panel with its tabs, the panel settings it was made with, and the outline size | `kikit panelize`, `pcb_edge_bbox.py` |
| `stamped_lumnal.kicad_pcb` | The copy of the board with the board text. The panel and the Gerbers come from this copy. | `fab_identity.py stamp` |
| `erc.txt`, `erc.json` | Strict electrical rule check of the schematic | `kicad_strict.py erc` |
| `drc.txt`, `drc.json`, `drc_stamped.json` | Strict design rule check of the board and of the stamped copy. The two must agree. | `kicad_strict.py drc`, `fab_identity.py drc-parity` |
| `pcb_fabcheck.json` | Fabricator limits of the board. No via in a solder pad. | `pcb_fabcheck.py` |
| `power_check.json` | Voltage drop of each supply net, and of the input path from the connector to the regulator | `pcb_power_check.py` |
| `layout_rules.json` | Measured placement and copper rules | `pcb_layout_check.py`, `layout_gate.py` |
| `panel_tabs.json` | Check of the panel tab positions | `panel_tabs.py` |
| `fab_check.txt` | Order checks: parts with no LCSC number, must-place parts, owner waivers | `fab_check.py` |
| `order_notes.txt` | Options to set by hand on the order page: tented vias, through-hole assembly of J1, LED bake, checks in the placement preview | `scripts/order_notes.txt` |
| `fab_missing_lcsc.txt`, `fab_owner_waivers.txt` | Copies of the two lists in `scripts/` that the check reads | `fab.sh` |
| `kikit_fab_warnings.txt` | The warning lines of the panel and order step, or a line that there were none | `fab.sh` |

The release notes that the workflow writes list the same results in plain text. They are in the job summary and in the
release body.

## Gates of the package

`fab.sh` runs these checks on every build. A failed check makes the exit code 1 and the package not orderable:

- strict electrical rule check of the schematic;

- strict design rule check of the board, and parity with the stamped copy;

- fabricator limits and the power check;

- the placement rules and the copper checks;

- the panel tab check and the panel identity;

- the order check of the parts (`fab_check.py`).

The quality gate of the hardware (`scripts/hwq/`, the RQ and SQ rules) is not part of `fab.sh`. It runs in
`scripts/ci_hw.sh`. It reports only, unless `HWQ_BLOCKING=1` is set. See
[routing strategy](routing-strategy.md).

## What the package does not contain

- The sourcing data and the stock and price snapshots. See [sourcing](sourcing.md).

- The order itself. The owner places the order from a published release.

- Any test result of the built board. The bench procedure is in
  [the bring-up procedure](../verification/bring-up-procedure.md), and no bench test has run.

Background: [ADR-0020](../decisions/ADR-0020-pcb-fab-rules-and-inner-layer-use.md) (fabricator rules),
[ADR-0034](../decisions/ADR-0034-board-revision-at-fab-time.md) (board revision at fab time),
[plan 21](../plans/21-board-identity.md) (board identity) and the workflow
[fab-release](../../.github/workflows/fab-release.yml).

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../site/reference/requirements/index.md).

- [HW-008](../site/reference/requirements/hardware.md#hw-008-shop-manufacturability) Shop manufacturability
- [HW-009](../site/reference/requirements/hardware.md#hw-009-design-checks) Design checks
- [HW-019](../site/reference/requirements/hardware.md#hw-019-hardware-quality-gate) Hardware quality gate
- [HW-024](../site/reference/requirements/hardware.md#hw-024-board-marking) Board marking
- [SYS-022](../site/reference/requirements/system.md#sys-022-orderable-from-a-prototype-shop) Orderable from a prototype shop

<!-- requirements:end -->
