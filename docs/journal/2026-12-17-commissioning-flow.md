# 2026-12-17 Setup flow design, prototype pictures and preview tutorial

**Owner request (session):** a friction-free commissioning flow for a first-time user, a tutorial with screenshots of
the setup web page, written for end users.

## What was done
- Design doc `docs/plans/29-commissioning-flow.md` (Draft): the proposed flow, friction points, alternatives, six
  owner decisions (O1 to O6) with recommendations. Not reviewed by goldfish subagents.
- Static design prototype of the setup page: `docs/site/_prototype/setup/` (five screens, phone width, palette from
  `docs/design.md`).
- `scripts/build_setup_screens.sh` renders the five screens with headless Firefox into `docs/site/_art/setup/`.
- Preview tutorial `docs/site/tutorials/set-up-lumnal.md`, linked from the site index and its Tutorials list.
- Changelog entry under `[Unreleased]`.

## What was found
- The setup network and setup page are only in ADR-0006 and in Draft requirements SYS-012, SYS-013 and SYS-014.
  No software requirement covers the page, and `sw/app/src/` has no network code (only power-cap code).
- So the screenshots are renders of a prototype, not of the device, and the tutorial carries a "Preview: not available
  yet" banner, as `docs/site/how-to/connect-jenkins.md` does (plan 28, C1).
- Bracketed values stay in the tutorial as brackets: the 10 minute setup timeout, the long-press time, the web password
  minimum, the ring setup pattern and the recovery procedure. None is invented.

## Not run
- Goldfish review of the design doc. No phone test. No captive-portal test (spike 7.1). No usability test (the tutorial
  has to be run verbatim by someone else on the real device). No firmware.
- Sphinx build with `-W` was run in a scratch venv, from `scripts/requirements-docs.txt`. The CircuitJS build and the browser
  tests in `docs/site/browser_tests` were not run.

## Checks run
- `python3 -I scripts/check_docs_style.py`: no findings.
- `python3 -I scripts/check_traceability.py`: 350 items, 0 errors, 0 warnings.
- `scripts/build_setup_screens.sh`: five PNG files written.
