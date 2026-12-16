# Plan 25 baseline (S0a), observed 2026-12-13

Commit: `4de985dff0e1d9c90cf67de6fafb0f5dbb525c2c` (branch `claude/tender-thompson-1nap0r`, after the plan 25 draft). Environment: the Claude cloud container (Python 3.13.18; `ruff`, `mypy`, `pytest` present).

## A1: no release exists
- `git tag -l`: empty.
- GitHub tags: 0. GitHub releases: 1, a **draft** with the rolling tag `fab-latest`, name "P1 order package (latest main, draft)", 25 assets, created 2026-11-29. It is not a `hw-*` or `sw-*` release, is not published and is a NOT-FOR-ORDER package. Its stamped board text carries the old name; the `fab-release` workflow rebuilds it after the rename lands. A1 holds in substance; the draft is named here so that it is not a surprise.

## Plan 24
Plan 24 is `Approved` for its first steps only (owner, 2026-12-11); its part C (In2 change) is on hold and HW-025 is Draft. It is not closed. By the default of plan 25 section 5 (gates), **S3 and the hardware parts of S4 wait**.

## Pinned "before" files (hardware, S3 item 4)
| File | sha256 |
|---|---|
| `hw/kicad/board/busy_light.kicad_pcb` | `ad5ebe4c6e612cb75c0ab23ec1f256ee5cd430bb74450ddc96305e8a39105201` |
| `hw/kicad/board/busy_light.kicad_sch` | `989500812d80831b31a6198a96bf54bc71c047b8b7ed419330b3f7399a220345` |
| `hw/kicad/board/busy_light.kicad_pro` | `ff959617b665e3cd4cd9507eb755d9c988ab3d515a61765bb334b14d67e6e20a` |
| `hw/kicad/board/busy_light.kicad_sym` | `fd51b0a8e1e9210ab82db7c1e5eca2e10937a9e42ee59302368c51b5cdfbef53` |
| `hw/kicad/board/sym-lib-table` | `f174eef9a7c2bbf8dfc4480a80c5e7f49ae34c029cbee56fee567c970129478b` |

Taken at commit `4de985d` above. If plan 24 changes the board before S3 runs, these are re-pinned.

## Observed results
| Check | Command | Result |
|---|---|---|
| Script tests | `python3 -m pytest scripts/tests` | 726 passed, 16 skipped |
| Traceability | `python3 -I scripts/check_traceability.py` | exit 0, 322 items, 0 errors, 0 warnings |
| Docs style | `python3 -I scripts/check_docs_style.py` | exit 0, no findings |
| Version names | `python3 -I scripts/check_version_names.py` | exit 0, 0 findings |
| KiCad tests | `python3 -m pytest hw/kicad/tests` | **not run**: 12 collection errors, `pcbnew` cannot be imported |

## Not run (and why)
- Strict ERC and DRC, fab check, power check, quality gate (25 of 27 with DQ-05 and DQ-06 failing): need `kicad-cli` and `pcbnew`, which are absent here. The values in the CHANGELOG are **claims, not observed here**.
- `west build` and twister (firmware): `west` and `twister` are absent. No firmware size baseline.
- `reuse lint`: `reuse` is absent.
- FreeCAD and mechanical tests: not run (not needed for this baseline).

## Live files with the old name in controlled documents (S0a item 6)
- `docs/requirements/hw.md` (HW-024, Approved; other mentions to be listed in S1)
- `docs/requirements/needs.md` (all NEEDs Draft)
- `docs/verification/test-cases-hw-mech.md` (TC-220, TC-221)
- `docs/verification/plan-22-two-layer-criteria.md` (hash-pinned, approved, 5 hits)
- `docs/regulatory/technical-file/08-production-and-quality/board-traceability.md`
- ADR-0001, ADR-0015, ADR-0034 (Accepted, immutable, not edited)
`docs/risk/` and `docs/architecture/` have no hit.
