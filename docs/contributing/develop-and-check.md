# Build and check the project

This page says how to build the firmware and run the checks that CI runs. Read the
[project status](../site/reference/project-status.md) first.

**Software** (needs the Zephyr SDK and `west`):

```sh
west init -l sw
west update
west build -b <board> sw/app
```

**Repository checks:**

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --group dev --group hw
python3 -I scripts/check_traceability.py     # requirements, decisions, risks and tests are linked
python3 -I scripts/check_docs_style.py       # user documentation style
scripts/build_diagrams.sh --check            # diagrams are up to date
.venv/bin/ruff check . && .venv/bin/pytest   # Python tooling
```

**Hardware and mechanical checks** run in CI through `scripts/ci_hw.sh` (KiCad 10) and `scripts/ci_mech.sh` (FreeCAD).
`ci_hw.sh` runs the strict ERC and DRC on the stored board, the no-via-in-pad check, the power check and the hardware
quality gate (`scripts/hwq/`, report-only in CI; on the stored board all 35 rules pass).
`ci_mech.sh` generates the housing models and runs the tolerance check. A check without input reports
**NOT RUN** (for example the regeneration check, which has no generator file yet), so a skipped check is never mistaken
for a pass.

**Order package** (needs KiCad 10 with its Python, KiKit 1.8.1 from `scripts/requirements-fab.txt`, and git):

```sh
scripts/fab.sh hw/kicad/board/lumnal.kicad_pcb build/fab-package   # gates, panel, JLCPCB files
```

A package built this way carries the commit in its board text and is marked NOT-FOR-ORDER. An orderable package comes
only from the `fab-release` workflow on a published `hw-x.y.z` release (the steps are in process s.9).
