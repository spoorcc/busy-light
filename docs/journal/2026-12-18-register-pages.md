# Register pages on the documentation site

Date: 2026-12-18. Branch `docs-led-data-bits`.

## Done

- `scripts/docs_registers.py` writes two copies at each site build: the risk register (`docs/risk/risk-register.md`,
  61 entries) and the evidence register (`hw/evidence/parts/*.yaml`, 511 claims). Two pages under
  `docs/site/reference/` include them.
- Every risk ID and every evidence claim named on a site page links to its entry. The links are added by
  `link_all` in the requirement pages (`docs_requirements.py`) and the circuit source tables (`docs_sim.py`).
- RISK-060 (indicator mistaken for a safety alarm): the residual-risk line now says "Lumnal is an indicator: it is
  not a safety-rated alarm." This is wording only. The entry stays Open and the owner has not reviewed the change.
  The reason: the site test for SYS-049 requires that boundary in every section that names incident or
  intervention use, and the generated copy of the register failed it.

## Checks run (recorded 2026-12-18)

- `.venv/bin/python -m pytest scripts/tests scripts/test_*.py`: 1001 passed, 17 skipped.
- `.venv/bin/python scripts/docs_registers.py --check`: up to date.
- `python3 -I scripts/check_docs_style.py`: no findings.
- `python3 -I scripts/check_traceability.py`: 362 items, 0 errors, 0 warnings.
- Sphinx build with `-W --keep-going` (scratch venv from `scripts/requirements-docs.txt`): no warnings.
- `scripts/build_circuitjs.sh` ran and built the simulator into `build/`.
- `pytest docs/site/browser_tests`: 89 passed.

## Not done

- Sphinx and the browser tests were run on this machine only. The CI `site` job was not run.
- The Playwright Chromium install used the fallback build because the OS is not officially supported. The
  `--with-deps` step was not run (it needs sudo).
- Nothing here is approved. The owner reviews the RISK-060 wording.
