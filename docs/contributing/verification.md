# Verification

Verification answers one question for each requirement: what evidence shows that the requirement is met? The project's
rule is that nothing is done without executable or recorded evidence. This page describes how the checks are
organised, what runs today, and how far the test procedures have been written.

**Status, 2026-12-17:** the strategy is written. Most of the test procedures are not. Of 116 test case blocks, 76 have
no procedure yet. The test case files have no result recorded in them.

## The strategy

The strategy (`docs/process/verification-strategy.md`) sets one approach per area:

- **Software.** Every change ships with a test in the same change ([SYS-025](../site/reference/requirements/system.md#sys-025-host-testable-logic)). A bug fix starts with a failing regression test. The
  tests run on the development host and in CI, and coverage targets are set per requirement.

- **Hardware.** Verify by simulation and analysis before the board is made, and by measurement after ([HW-009](../site/reference/requirements/hardware.md#hw-009-design-checks)). The techniques
  are electrical rule checks, design rule checks, SPICE simulation, worst-case and Monte Carlo analysis, power budget,
  thermal analysis, and bring-up measurements compared with the simulation. Each result is stored and referenced by a
  test case.

- **Mechanical.** Clearance checks ([MECH-004](../site/reference/requirements/mechanics.md#mech-004-access-to-usb-c-and-button)) against the board's STEP file, tolerance stack-ups, finite element analysis where a
  risk justifies it, and first-article inspection of printed parts.

- **Evidence.** Each report names the requirements and test cases, the revision under test, the tool versions, the
  setup, the raw data, the pass or fail, the author and the date.

If a requirement cannot be simulated, the test case says what replaces it (analysis, inspection or a bench test) and why.

## What runs today

The CI workflow (`.github/workflows/ci.yml`) has these jobs:

- **docs:** the traceability check, which confirms that every requirement, decision and test reference points at an existing item.

- **python-tools:** the search for passwords and keys in the files (`scripts/check_secrets.py`), the licence check, the lint and type checks, and the unit tests of the Python scripts.

- **hardware:** the electrical and layout checks, the quality gate and the simulation scripts.

- **mechanical:** the tolerance and clearance checks of `mech/analysis/`.

- **software:** the firmware build and its tests on the host (`scripts/ci_sw.sh`).

- **software-sanitizers:** the same tests with checks for memory errors, in two halves.

- **simulation:** the firmware on a computer, with a browser (`scripts/ci_sim.sh`). **simulation-target** checks the image for the ESP32-C3, also for options that open the device (`scripts/check_firmware_options.py`). **simulation-target-c6** does this for the ESP32-C6, and compares its pins with the pin list (`scripts/check_pins.py`).

- **site:** the build of this site and its browser tests.

The checks that run are reported with their result. A check that could not run is reported as *not run*, not as a
pass. The order package has its own gates, listed in [fabrication output](fabrication-output.md).

## How far the procedures are written

The test case files hold one block per test case, with the requirement it verifies, its level, the procedure, the
expected result, whether it is automated and the evidence.

| File | Test case blocks | Procedure still `TBD` |
|------|------------------|------------------------|
| System (`test-cases-system.md`) | 62 | 47 |
| Hardware and mechanical (`test-cases-hw-mech.md`) | 42 | 25 |
| Software (`test-cases-sw.md`) | 12 | 4 |

The software file says that its procedures are draft stubs and that nothing has been run. The owner approved the
working procedures of five software test cases on 2026-11-07. The test plan (`docs/verification/test-plan.md`) is a
draft outline, and it holds no procedure.

Two examples of open procedures are the diffusion test of the housing (TC-302) and the thermal test (TC-305). Both are
listed in [housing and mounting](../site/explanation/housing.md) as open.

## Where results go

Reports are stored in `docs/verification/reports/`. The board and analysis reports name what was not run. For example, a board report lists the RF, thermal and bench checks as not run. The spike reports
record their own limits.

The bring-up procedure for the first board is in `docs/verification/`. No bench test has been run on a built board.

## What is not verified

- The software test case files record no result.

- No radio or emission measurement exists (see [radio and antenna](../site/explanation/radio-and-antenna.md)).

- No bench measurement of the built board exists. The hardware results are simulations and analyses.

- No security test has run (see [security](../site/explanation/security.md)).

- The compliance evidence is open (see [regulatory](../site/explanation/regulatory.md)).

Background: [verification strategy](../process/verification-strategy.md),
[system test cases](../verification/test-cases-system.md),
[hardware and mechanical test cases](../verification/test-cases-hw-mech.md),
[software test cases](../verification/test-cases-sw.md) and the
[CI workflow](../../.github/workflows/ci.yml).

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../site/reference/requirements/index.md).

- [HW-009](../site/reference/requirements/hardware.md#hw-009-design-checks) Design checks
- [HW-019](../site/reference/requirements/hardware.md#hw-019-hardware-quality-gate) Hardware quality gate
- [MECH-004](../site/reference/requirements/mechanics.md#mech-004-access-to-usb-c-and-button) Access to USB-C and button
- [NEED-011](../site/reference/requirements/needs.md#need-011-professionally-engineered-testable-and-auditable) Professionally engineered, testable and auditable
- [SW-003](../site/reference/requirements/software.md#sw-003-fuzz-tests-of-external-inputs) Fuzz tests of external inputs
- [SYS-025](../site/reference/requirements/system.md#sys-025-host-testable-logic) Host-testable logic
- [SYS-037](../site/reference/requirements/system.md#sys-037-firmware-runs-in-pc-simulation) Firmware runs in PC simulation

<!-- requirements:end -->
