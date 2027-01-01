# System Test Cases (stubs)

- **Status:** Draft -- stubs. Procedures are written together with the domain requirements.

### TC-001 Status indicator ring

- **Verifies:** SYS-001
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-001
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** Run at every power level (DEFAULT, HIGH_LOCKED, HIGH) with the status frames of the product; the power-level axis is added when each procedure is written; a procedure that is still TBD stays a release condition and is not written in plan 13 (annex B).

### TC-002 Status model

- **Verifies:** SYS-002
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-002
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** Run at every power level (DEFAULT, HIGH_LOCKED, HIGH) with the status frames of the product; the power-level axis is added when each procedure is written; a procedure that is still TBD stays a release condition and is not written in plan 13 (annex B).

### TC-003 Push input

- **Verifies:** SYS-003
- **Level:** System
- **Procedure:** plan 36, section 6, row N5, in the PC simulation. The same on a board.
- **Expected result / pass criteria:** see acceptance criteria of SYS-003
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, simulation: 100 messages. Not run on a board)

### TC-004 Push authentication

- **Verifies:** SYS-004
- **Level:** System
- **Procedure:** plan 36, section 6, rows N2 and N6, and plan 39, section 6, row P8 (replacement of the token), in the PC simulation.
- **Expected result / pass criteria:** see acceptance criteria of SYS-004
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, host and simulation); replacement: `docs/verification/reports/sw-wifi-and-web-tests.md` step 4 (2026-12-26, PC)

### TC-005 Push robustness

- **Verifies:** SYS-005
- **Level:** System
- **Procedure:** plan 36, section 6, rows N2 and N13. The same on a board.
- **Expected result / pass criteria:** see acceptance criteria of SYS-005
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, host and simulation, 10 002 requests. Not run on a board)

### TC-006 REST polling

- **Verifies:** SYS-006
- **Level:** System
- **Procedure:** plan 38, section 6, rows M3, M5, M7a, M8 and M12. The interval was measured one time in the simulation, with 30 s, and with false time in the suites.
- **Expected result / pass criteria:** see acceptance criteria of SYS-006
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board). `src.poll` for other REST servers does not exist yet

### TC-007 Jenkins preset

- **Verifies:** SYS-007
- **Level:** System
- **Procedure:** plan 38, section 6, rows M3, M4, M8, M16 and M18.
- **Expected result / pass criteria:** see acceptance criteria of SYS-007
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`; M18 by hand
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board). Folders, pipelines and single sign-on: not run

### TC-008 Value mapping

- **Verifies:** SYS-008
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-008
- **Automated:** TBD
- **Evidence:** TBD

### TC-009 Source precedence

- **Verifies:** SYS-009
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-009
- **Automated:** TBD
- **Evidence:** TBD

### TC-010 Stale and failed data

- **Verifies:** SYS-010
- **Level:** System
- **Procedure:** plan 38, section 6, rows M5, M7, M7a and M12; plan 36, row N12, for the push receiver.
- **Expected result / pass criteria:** see acceptance criteria of SYS-010
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board); `docs/verification/reports/sw-push-unit-and-simulation-tests.md`

### TC-011 Safe start state

- **Verifies:** SYS-011
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-011
- **Automated:** TBD
- **Evidence:** TBD

### TC-012 Provisioning access point

- **Verifies:** SYS-012
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-012
- **Automated:** TBD
- **Evidence:** TBD

### TC-013 Provisioning security

- **Verifies:** SYS-013
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-013
- **Automated:** TBD
- **Evidence:** TBD

### TC-014 Web interface

- **Verifies:** SYS-014
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-014
- **Automated:** TBD
- **Evidence:** TBD

### TC-015 Configurable settings

- **Verifies:** SYS-015
- **Level:** System
- **Procedure:** plan 39, section 6, rows N7 and P5: `sw/app/tests/web_api/`, `sw/app/sim_tests/test_web.py` and `test_web_page.py`. Flows of the user (plan 31) have no procedure yet.
- **Expected result / pass criteria:** see acceptance criteria of SYS-015
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 4 to 6 (2026-12-26, PC. Not run on a board)

### TC-016 Interface access control

- **Verifies:** SYS-016
- **Level:** System
- **Procedure:** plan 39, section 6, rows N7 and P6. The same on a board.
- **Expected result / pass criteria:** see acceptance criteria of SYS-016
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` step 4 (2026-12-26, PC. Not run on a board)

### TC-017 Button

- **Verifies:** SYS-017
- **Level:** System
- **Procedure:** plan 39, section 6, rows N8, N9 and P9. On a board: the same presses with the button itself.
- **Expected result / pass criteria:** see acceptance criteria of SYS-017
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` step 6 (2026-12-26, PC. Not run on a board)

### TC-018 Device status patterns

- **Verifies:** SYS-018
- **Level:** System
- **Procedure:** plan 39, section 6, row N11: `sw/app/tests/device_pattern/` and `flow_mux/`. The blind test with people and the real ring: TBD.
- **Expected result / pass criteria:** see acceptance criteria of SYS-018
- **Automated:** partly: `scripts/ci_sw.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` step 6 (2026-12-26, PC. Not run on a board). No person looked at a real ring
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** Run at every power level (DEFAULT, HIGH_LOCKED, HIGH) with the status frames of the product; the power-level axis is added when each procedure is written; a procedure that is still TBD stays a release condition and is not written in plan 13 (annex B).

### TC-019 Configuration persistence

- **Verifies:** SYS-019
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-019
- **Automated:** TBD
- **Evidence:** TBD

### TC-020 Power

- **Verifies:** SYS-020
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-020
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** bench at each level with the measurement definitions of SYS-020 criterion (1): average over [1] s, forced 100 % Wi-Fi transmit, meter accuracy stated, scope on R22 for peaks, the raise time timed by a GPIO.

### TC-021 Unit cost

- **Verifies:** SYS-021
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-021
- **Automated:** TBD
- **Evidence:** TBD

### TC-022 Orderable from a prototype shop

- **Verifies:** SYS-022
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-022
- **Automated:** TBD
- **Evidence:** TBD

### TC-023 Programming and test access

- **Verifies:** SYS-023
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-023
- **Automated:** TBD
- **Evidence:** TBD

### TC-024 Version and build identity

- **Verifies:** SYS-024
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-024
- **Automated:** TBD
- **Evidence:** TBD

### TC-025 Host-testable logic

- **Verifies:** SYS-025
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-025
- **Automated:** TBD
- **Evidence:** TBD

### TC-026 Resource margin

- **Verifies:** SYS-026
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-026
- **Automated:** TBD
- **Evidence:** TBD

### TC-027 Fault recovery

- **Verifies:** SYS-027
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-027
- **Automated:** TBD
- **Evidence:** TBD

### TC-028 Size

- **Verifies:** SYS-028
- **Level:** Inspection
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-028
- **Automated:** no
- **Evidence:** TBD

### TC-029 Firmware update over the network

- **Verifies:** SYS-029
- **Level:** System
- **Procedure:** plan 40, section 6.
- **Expected result / pass criteria:** see acceptance criteria of SYS-029
- **Automated:** in part: `sw/app/sim_tests/test_update.py` (an update, the way back, refused files, a stop at each step of the flash) and `sw/app/sim_tests/test_web_page.py` (the page), on the PC without a bootloader; `scripts/mcuboot_sim.sh` (the bootloader). On a board: `scripts/board_update.py` (B1 to B5). Open: real power cuts (B6)
- **Evidence:** `docs/verification/reports/update-board.md` (2027-01-01, development kit): B1 to B5 pass. B6, 100 real power cuts, is not run


### TC-030 User-supplied trust certificates

- **Verifies:** SYS-030
- **Level:** System
- **Procedure:** plan 38, section 6, rows M2, M6b, M7c, M9 and M16.
- **Expected result / pass criteria:** see acceptance criteria of SYS-030
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board). The page is that of the simulation, not the web interface of the device


### TC-031 Time for certificate checks

- **Verifies:** SYS-031
- **Level:** System
- **Procedure:** plan 38, section 6, rows M6, M6b, M7c and M9.
- **Expected result / pass criteria:** see acceptance criteria of SYS-031
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` (2026-12-26, host and simulation. Not run on a board)


### TC-032 Level display

- **Verifies:** SYS-032
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-032
- **Automated:** TBD
- **Evidence:** TBD
- **Amendment (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex B):** per Q11 (A.2a).


### TC-033 Push liveness

- **Verifies:** SYS-033
- **Level:** System
- **Procedure:** plan 36, section 6, row N12, in the PC simulation. The same on a board.
- **Expected result / pass criteria:** see acceptance criteria of SYS-033
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, simulation. Not run on a board)


### TC-034 LAN transport protection

- **Verifies:** SYS-034
- **Level:** System
- **Procedure:** plan 36, section 6, rows N4, N5 and N14, for the push receiver. The web interface needs its own procedure.
- **Expected result / pass criteria:** see acceptance criteria of SYS-034
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, simulation, only the push receiver)


### TC-035 User-supplied device certificate

- **Verifies:** SYS-035
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-035
- **Automated:** TBD
- **Evidence:** TBD


### TC-036 Headroom for WPA2-Enterprise

- **Verifies:** SYS-036
- **Level:** Analysis
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-036
- **Automated:** TBD
- **Evidence:** TBD


### TC-037 Firmware runs in PC simulation

- **Verifies:** SYS-037
- **Level:** System
- **Procedure:** Run `scripts/ci_sim.sh` (plan 32 section 6). Covers the start command, the LED values, the PCB layout and the expected frames. The button, push events, stored settings and the power cut are added by later plans.
- **Expected result / pass criteria:** see acceptance criteria of SYS-037
- **Automated:** partly (CI job `simulation`)
- **Evidence:** TBD


### TC-038 Wi-Fi range

- **Verifies:** SYS-038
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-038
- **Automated:** TBD
- **Evidence:** TBD


### TC-039 Web password rules

- **Verifies:** SYS-039
- **Level:** System
- **Procedure:** plan 39, section 6, rows N5 and P6. The same on a board.
- **Expected result / pass criteria:** see acceptance criteria of SYS-039
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` steps 3 and 4 (2026-12-26, PC. Not run on a board)


### TC-040 Push request format

- **Verifies:** SYS-040
- **Level:** System
- **Procedure:** plan 36, section 6, rows N1, N2, N3a and N6.
- **Expected result / pass criteria:** see acceptance criteria of SYS-040
- **Automated:** yes: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md` (2026-12-25, host and simulation. Not run on a board)


### TC-041 Factory reset scope

- **Verifies:** SYS-041
- **Level:** System
- **Procedure:** plan 39, section 6, rows N9 and P10. On a board: the same, with a search of the flash of the module.
- **Expected result / pass criteria:** see acceptance criteria of SYS-041
- **Automated:** partly: `scripts/ci_sw.sh`, `scripts/ci_sim.sh`
- **Evidence:** `docs/verification/reports/sw-wifi-and-web-tests.md` step 6 (2026-12-26, PC. Not run on a board)


### TC-042 Stable device name

- **Verifies:** SYS-042
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-042
- **Automated:** TBD
- **Evidence:** TBD

### TC-043 Secure boot and flash encryption

- **Verifies:** SYS-043
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-043
- **Automated:** TBD
- **Evidence:** TBD

### TC-044 Software bill of materials

- **Verifies:** SYS-044
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-044
- **Automated:** TBD
- **Evidence:** TBD

### TC-045 Vulnerability handling and support period

- **Verifies:** SYS-045
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-045
- **Automated:** TBD
- **Evidence:** TBD

### TC-046 Recovery of a locked unit

- **Verifies:** SYS-046
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-046
- **Automated:** TBD
- **Evidence:** TBD

### TC-047 Automatic ring orientation

- **Verifies:** SYS-047
- **Level:** System
- **Procedure:** TBD
- **Expected result / pass criteria:** see acceptance criteria of SYS-047
- **Automated:** TBD
- **Evidence:** TBD

### TC-321 Product name in live files

- **Verifies:** SYS-048 (1), (2)
- **Level:** Test (unit and repository run)
- **Procedure:** (1) Run `python3 -m pytest scripts/tests/test_check_product_name.py`: the checker finds every spelling of the former name in content and in paths, finds a planted name, allows the use-case phrase only with its marker, skips historical paths and Accepted ADRs, reads an SVG as text, and reports a stale allow entry (PN-00). (2) Run `python3 -I scripts/check_product_name.py` on the repository.
- **Expected result / pass criteria:** (1) all tests pass. (2) exit 0, 0 findings, 0 stale allow entries, every allow entry with a reason.
- **Automated:** yes (`scripts/check_product_name.py`, `scripts/tests/test_check_product_name.py`; CI `docs` job from S5)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-326 Concept wording and the not-a-safety-alarm statement

- **Verifies:** SYS-049
- **Level:** Test (documentation)
- **Procedure:** Run `python3 -m pytest scripts/tests/test_concept_wording.py` and `python3 -I scripts/check_docs_style.py`. Read the introduction of the user documentation for a procedure on incident or intervention use, if one exists.
- **Expected result / pass criteria:** every section of `README.md` and `docs/requirements/needs.md` that lists incident or intervention use carries the sentence and the words "future directions" and "not built"; the style check has no finding.
- **Automated:** planned in S4 (the test file does not exist yet)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-328 Packaging and lint of the new scripts

- **Verifies:** SYS-048
- **Level:** Test
- **Procedure:** Run `reuse lint`, `python3 -I scripts/check_license_map.py`, `ruff check`, `ruff format --check` and `mypy` on the new and changed scripts.
- **Expected result / pass criteria:** all pass, or the report names the check that could not run and why.
- **Automated:** yes (CI `python-tools` job)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-329 Name map has no collision and the rename script works

- **Verifies:** SYS-048
- **Level:** Test (unit)
- **Procedure:** Run `python3 -m pytest scripts/tests/test_rename_product.py`: the map applied to the stored sources gives no duplicate symbol, Kconfig symbol, file or library name; legacy data names (`busylight_gate`) are not mapped; `--check` exits 1 on a stored file with the former name.
- **Expected result / pass criteria:** all tests pass.
- **Automated:** planned in S3 (the script does not exist yet)
- **Evidence:** see `docs/verification/reports/plan-25-rename.md` (2026-12-16)

### TC-340 Circuit generator takes values and states from their sources

- **Verifies:** SYS-054
- **Level:** Test (unit)
- **Procedure:** Run the generator tests: values from netlist, evidence and analysis; a failing fixture for an unknown reference, a missing claim and a changed MPN.
- **Expected result / pass criteria:** all tests pass.
- **Automated:** `scripts/tests/test_docs_sim.py`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-341 Drawn circuit connectivity equals the netlist

- **Verifies:** SYS-054
- **Level:** Test (unit)
- **Procedure:** Run the connectivity tests, with a rewired fixture and a swapped-pin fixture.
- **Expected result / pass criteria:** real circuits pass; both fixtures fail.
- **Automated:** `scripts/tests/test_docs_sim.py`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-342 Reference figures match the netlist

- **Verifies:** SYS-054
- **Level:** Test (unit)
- **Procedure:** Compare the labels of the generated test point and processor pin figures with `board.net`.
- **Expected result / pass criteria:** every TPn and every connected U9 pin has a label.
- **Automated:** `scripts/tests/test_docs_circuits.py`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-343 Each circuit experiment gives the written observation

- **Verifies:** SYS-054
- **Level:** Test (browser)
- **Procedure:** Run each experiment on the built site in headless Chromium. Before each observation check labels, element types and a known 5 V rail. Run a deliberately broken circuit.
- **Expected result / pass criteria:** observations of plan 28 sections 4.2 and 4.3; the broken circuit fails.
- **Automated:** `docs/site/browser_tests/test_experiments.py`
- **Evidence:** pass, headless Chromium (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-344 Site builds and its links resolve

- **Verifies:** SYS-054
- **Level:** Test
- **Procedure:** Build with `sphinx-build -W`; check links, anchors and repository targets.
- **Expected result / pass criteria:** exit 0.
- **Automated:** `scripts/build_site.sh`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-345 Built site carries the required content

- **Verifies:** SYS-054
- **Level:** Test
- **Procedure:** Scan the built site: four parts, banner, not-evidence text, licences, source and patch, commit in footer, content security policy, no external resource URL.
- **Expected result / pass criteria:** all checks pass.
- **Automated:** `docs/site/browser_tests/test_built_site.py`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-346 The site makes no request to a foreign origin

- **Verifies:** SYS-054
- **Level:** Test (browser)
- **Procedure:** Serve the site under a sub-path, run the experiments, record all requests.
- **Expected result / pass criteria:** 0 foreign requests.
- **Automated:** `docs/site/browser_tests/test_experiments.py`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-347 Stored netlist equals the netlist of the stored schematic

- **Verifies:** SYS-054
- **Level:** Test (CI)
- **Procedure:** Export the netlist with kicad-cli and compare references, values, MPNs and net pins with `board.net`.
- **Expected result / pass criteria:** no difference; a failed export fails the job.
- **Automated:** `.github/workflows/ci.yml`, hardware job; `scripts/tests/test_docs_netlist_compare.py`
- **Evidence:** compare of a fresh export with board.net: no difference (local, 2026-12-17); CI step not run

### TC-348 Tutorials can be followed verbatim

- **Verifies:** SYS-054
- **Level:** Demonstration
- **Procedure:** The owner or another person who did not write them follows each tutorial on a clean clone. Repeat when a step changes.
- **Expected result / pass criteria:** pass; findings recorded.
- **Automated:** no
- **Evidence:** not run

### TC-349 Every component is explained

- **Verifies:** SYS-054
- **Level:** Test (unit)
- **Procedure:** Run the coverage test on `board.net` and the block file, with fixtures for a missing, an unknown and a doubled reference and an empty text.
- **Expected result / pass criteria:** every reference is in exactly one block with a purpose and a text; each fixture fails.
- **Automated:** `scripts/tests/test_docs_circuits.py`
- **Evidence:** pass (local run 2026-12-17, branch docs-diataxis; not run in CI)

### TC-350 Teams availability reaches the ring

- **Verifies:** SYS-055
- **Level:** Test (host, with a simulated sign-in and presence service) and Demonstration (real account and device)
- **Procedure:** Sign in against the simulated service and feed each availability value. Refuse and expire the sign-in. Factory reset. Push each state without a sign-in. Then change the status of a real account.
- **Expected result / pass criteria:** the documented state for each value; the indication of SYS-010 when the sign-in ends; no token after the reset; the ring changes within the time of SYS-055.
- **Automated:** no (the function does not exist)
- **Evidence:** not run

### TC-351 Flow engine nodes, effects and composition

- **Verifies:** SYS-056
- **Level:** Unit and property on the host (`native_sim`)
- **Procedure:** Suites `flow_engine`, `flow_fx` (plan 30 T3, T4, T5, T7): each node for normal, edge and invalid inputs; effect arithmetic of annex section 9; lifetime rules 1 to 6; priority and transparency; random valid graphs against a reference interpreter.
- **Expected result / pass criteria:** exact outputs and frames; each node once per event; no heap call after init.
- **Automated:** yes (`sw/app/tests/flow_engine`, `flow_fx`; step 2 and 3 of plan 30)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, engine, nodes and effects, host run)

### TC-354 Flash limit on the composed output

- **Verifies:** SYS-057
- **Level:** Unit on the host, and Analysis
- **Procedure:** Suite `flow_safety` (plan 30 T6): 10 Hz blink, event-driven toggling, rotation, gradient scroll, overlapping zones, red alternation, steady frames, device indications, release from a hold. Analysis: the open work of `flow-flash-safety-basis.md` section 4.
- **Expected result / pass criteria:** never more than 3 flashes per second in any region or at any LED on the output; steady frames and device indications pass unchanged.
- **Automated:** yes for the test; no for the analysis
- **Evidence:** suite `flow_safety`, 10 cases passed on `native_sim` (2026-12-24), 100 % of the lines and branches of `flow_safety.c`; analysis `docs/verification/reports/analysis-flash-limit.md`. Not run: the light after the limiter, hardware

### TC-355 Precedence of device indications and the single output point

- **Verifies:** SYS-058
- **Level:** Integration on the host
- **Procedure:** Suites `flow_mux` and `led_out` with the real limiter (plan 30 T8, T16, T24): precedence list; reference frame set and cleared; one safety call per tick; `check_led_choke_point.py` and its negative tests.
- **Expected result / pass criteria:** the order of SYS-058 in every combination; a flow without error handling still shows the error and stale indications; the choke rules fail on their fixtures.
- **Automated:** yes
- **Evidence:** suites `flow_mux` (11 cases) and `flow_thread` (4), and `scripts/tests/test_check_led_choke_point.py`, passed on `native_sim` (2026-12-24, `docs/verification/reports/sw-flow-unit-tests.md`). Not run: hardware

### TC-356 Export of a flow

- **Verifies:** SYS-059
- **Level:** Unit
- **Procedure:** Plan 30 T11: repeat export, foreign file round trip, compact form round trip and byte golden vector, search of the output for secrets.
- **Expected result / pass criteria:** byte-identical; no secret.
- **Automated:** yes (step 1)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, host run)

### TC-357 Import is disabled and summarised

- **Verifies:** SYS-060
- **Level:** Integration (increment 1b)
- **Procedure:** Plan 30 T17 (summary against a model; import never enables; long names).
- **Expected result / pass criteria:** as SYS-060.
- **Automated:** yes (plan 31)
- **Evidence:** not run

### TC-359 Predefined flows give the required behaviour

- **Verifies:** SYS-061
- **Level:** Golden frame tables on the host
- **Procedure:** Plan 30 T9: each preset against its table (annex 11a for the default appearance).
- **Expected result / pass criteria:** identical frames; first frame `unknown`.
- **Automated:** yes (step 5)
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, engine level and golden frame tables, 11 cases passed. Not run: hardware)

### TC-360 Flow fault indication and recovery

- **Verifies:** SYS-062
- **Level:** Unit, then integration (1b for the boot-loop guard)
- **Procedure:** Plan 30 T21, T22: time overrun, queue overflow, internal error; boot-loop guard; restore presets.
- **Expected result / pass criteria:** fault indication at the first fault; no stale success; other flows keep running.
- **Automated:** yes
- **Evidence:** `docs/verification/reports/sw-flow-unit-tests.md` (2026-12-24, time overrun and queue overflow, engine level; the indication and the boot-loop guard are not built)

### TC-363 Flow documentation

- **Verifies:** SYS-063
- **Level:** Inspection and Demonstration
- **Procedure:** `python3 -I scripts/check_docs_style.py`; a person builds the three example flows from the manual (plan 30 T14).
- **Expected result / pass criteria:** no style finding; no failing step; findings recorded.
- **Automated:** the style check yes; the demonstration no
- **Evidence:** not run

### TC-370 Factory reset removes flows and slots

- **Verifies:** SYS-041 (proposed amendment of plan 30)
- **Level:** Integration (increment 1b)
- **Procedure:** Plan 30 T19: create user flows and slots, factory reset.
- **Expected result / pass criteria:** user flows, slots and the host list are gone; presets stay.
- **Automated:** yes (plan 31)
- **Evidence:** not run

### TC-374 Parts page joins every source

- **Verifies:** SYS-054
- **Level:** Unit
- **Procedure:** `python3 -m pytest scripts/tests/test_docs_bom.py`.
- **Expected result / pass criteria:** every fitted part of the board is in one line; the cost follows its rules; a missing source stops the build; no candidate is called approved.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-parts-dashboard.md`

### TC-375 Market snapshot and candidates

- **Verifies:** HW-029
- **Level:** Unit
- **Procedure:** `python3 -m pytest scripts/tests/test_sourcing_market.py`, offline.
- **Expected result / pass criteria:** each part record has a candidate or a reason; each candidate has the part number that the shop shows for its order number; a page that cannot be read is written as empty and gives an error.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-parts-dashboard.md`

### TC-376 Parts dashboard in a browser

- **Verifies:** SYS-054
- **Level:** Integration
- **Procedure:** `scripts/build_site.sh` runs `docs/site/browser_tests/test_parts_dashboard.py`.
- **Expected result / pass criteria:** each part opens; the page and the generator give the same cost for 5, 10 and 30 boards; no script error; no sideways scroll at 390 px.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-parts-dashboard.md`

### TC-377 Supplier status follows its sources

- **Verifies:** HW-029
- **Level:** Unit
- **Procedure:** `python3 -m pytest scripts/tests/test_supplier_status.py`.
- **Expected result / pass criteria:** the stored list equals a new list; an old list, a statement without a source and a statement for an unused part are found.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-parts-dashboard.md`

### TC-378 Page styles use the design tokens

- **Verifies:** SYS-054
- **Level:** Unit
- **Procedure:** `python3 -m pytest scripts/tests/test_check_design_tokens.py`.
- **Expected result / pass criteria:** the stored styles have no finding; each kind of wrong value is found.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-design-guide.md`

### TC-379 Layout of the rendered pages

- **Verifies:** SYS-054
- **Level:** Integration
- **Procedure:** `scripts/build_site.sh` runs `docs/site/browser_tests/test_design_shots.py` and `scripts/design_shots.py`. Then a person or an agent looks at the pictures (`DESIGN.md` section 9).
- **Expected result / pass criteria:** no finding at 390, 700 and 1440 px, light and dark; what the pictures show is corrected.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-design-guide.md`

### TC-380 Links between a part and the project records

- **Verifies:** SYS-054, HW-008
- **Level:** Unit
- **Procedure:** `python3 -m pytest scripts/tests/test_docs_links.py`, and `test_the_records_of_a_part_open_a_real_entry` in `docs/site/browser_tests/test_parts_dashboard.py`.
- **Expected result / pass criteria:** each chip has one evidence file; each link from a part points at an entry that exists; a part without evidence stops the build.
- **Automated:** yes
- **Evidence:** test run of 2026-12-25, `docs/journal/2026-12-25-design-guide.md`

### TC-398 Jenkins shows builds on Lumnal without a change to a job

- **Verifies:** SYS-003, SYS-004, SYS-033, SYS-034
- **Level:** Integration
- **Procedure:** (1) `python3 -m pytest scripts/tests/test_lumnal_jenkins.py`. (2) Run Jenkins with the plugin Groovy Events Listener, `scripts/lumnal_jenkins.groovy` and one build agent. Run builds with each result, on the agent and on the controller. (3) The same with a Lumnal, by a person who follows `docs/site/how-to/connect-jenkins.md` without help.
- **Expected result / pass criteria:** each Lumnal shows only its own builds, with `building` and then the result. A repeat arrives at each scheduled time. A device with another fingerprint gets no token. A Lumnal that is off does not make a build longer.
- **Automated:** step 1 only
- **Evidence:** `docs/verification/reports/jenkins-plugin-script.md` (steps 1 and 2, 2026-12-31, with a server in place of Lumnal). Step 3 is not run
