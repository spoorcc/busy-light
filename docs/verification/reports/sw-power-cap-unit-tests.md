# Evidence: host tests of the power cap, the LED limiter and the Zephyr glue (plan 13 S2; SW-005 to SW-011)

- **Date:** 2026-12-05. **Author:** assistant. **Status:** Evidence of a host run. Not a verification of the requirements: the bench parts of the test cases are not run, and the target build was not made (see `sw-target-build-2026-12-05.md`). Successor of `sw-gate-unit-tests.md` (the old `gate` code and its 20 tests are deleted).
- **Code:** `sw/app/src/power_cap.{c,h}`, `led_out.{c,h}`, `power_cap_zephyr.{c,h}`, `power_cap_hw.{c,h}`, `app_config.{c,h}`, `led_driver.h`, `led_driver_stub.c`, `sw/app/Kconfig`, `Kconfig.busy_light`, `sw/app/boards/*.overlay`, `sw/app/dts/bindings/`.
- **Tests:** `sw/app/tests/power_cap/` (59 cases), `led_out/` (20), `power_cap_zephyr/` (15), the mutant patches in `sw/app/tests/mutants/`, and the check scripts `scripts/check_led_choke_point.py`, `scripts/check_power_budgets.py`, `scripts/run_mutants.sh` with their pytest files.
- **Nothing is committed** at the time of writing. Base commit `aea65f7`; the working tree holds the change set.

## What was run
Environment: Zephyr v4.5.0 (`west list`), west 1.5.0, Python 3.13.18 in a venv (the `west packages pip --install` step of `ci_sw.sh` could not run here: the `reuse` archive returns 403, so the base and build-test requirements and `natsort` were installed by hand), host gcc 13.3.0, clang-tidy 18.1.3, gcovr 8.9, board `native_sim/native/64`, `ZEPHYR_TOOLCHAIN_VARIANT=host`. `scripts/ci_sw.sh` as a whole was **not** run here; each of its steps was run on its own with the same arguments.

| Step | Command | Result as observed |
|---|---|---|
| Unit tests, plain (the final run) | `west twister -T sw/app/tests -p native_sim/native/64 --inline-logs` | 3 of 3 configurations passed, **94 of 94 cases passed**, 49 s |
| Unit tests with gcov | `west twister -T sw/app/tests -p native_sim/native/64 --inline-logs --enable-coverage` | 3 of 3 configurations passed, **94 of 94 cases passed**, 91 s. `led_out` 75 s, the other two under 0.1 s |
| Unit tests, sanitizers | the same with `--enable-asan --enable-lsan --enable-ubsan` (flags seen in `build.ninja`: `-fsanitize=address,undefined`) | 3 of 3 passed, **94 of 94 cases passed**, 533 s; `led_out` 511 s (the CI script passes `--timeout-multiplier 4`) |
| `led_out` timeout | plain run measured before the coverage run | about 44 s; `testcase.yaml` keeps `timeout: 600` (13 times the plain run, 8 times the coverage run) |
| Mutation check | `scripts/run_mutants.sh` | **10 of 10 mutants killed**, baseline of both suites passed, 4 min 44 s (table below) |
| Host compile | `gcc -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only` on `power_cap.c` and `led_out.c` | no warning |
| clang-tidy | `clang-tidy --config-file=sw/.clang-tidy` on the same two files | no finding in user code (276 warnings in system headers suppressed). The glue is **not** covered by clang-tidy (it needs the Zephyr compile flags) |
| Structural checks | `check_led_choke_point.py`, `check_power_budgets.py` | pass on the repository tree. `check_power_budgets.py` prints a note: the S1 JSON has no `report_sha256`, so the report is not pinned by a hash |
| Python checks | `pytest scripts` (includes `test_check_led_choke_point.py` 16 cases, `test_check_power_budgets.py` 30, `test_run_mutants.py` 23 and 2 new cases in `test_ci_workflow.py`); `ruff check .`; `ruff format --check .`; `mypy scripts` | **550 passed**; ruff and mypy clean (60 files). The venv got `pint`, `jsonschema` and the type stubs by hand |
| App build | `west build -b native_sim/native/64 sw/app --pristine` without `gate.c` | built without warning; run with `-no-rt` for 4 s, it logs "busy-light starting", the no-watchdog warning and "power cap started: reset cause 0, locked 0" |

### Tests per suite
| Suite | Cases | By test case |
|---|---|---|
| `power_cap` | 59 | TC-105 14, TC-106 3, TC-107 26, TC-108 4, TC-109 3, TC-110 3, other 6 (init, store validity, saturation, unknown edge) |
| `led_out` | 20 | TC-111 18 ((a) one LED exhaustive and a coarse grid, (b) edge frames and 10 million random frames with a fixed seed, which also check (c) and (d), (e), (f), (g), (h), (i), (j), (k) hue report and tripwire), TC-106 2 (the chain from the edge to the frame) |
| `power_cap_zephyr` | 15 | Kconfig values equal the S1 table, pin flags (GPIO0 and GPIO6 input only, no pull on GPIO0, four unused pins pulled down), call order and inputs-valid, init errors, reset cause and store through the fakes, edge to store write, watchdog feed only from the pass, `led_out` follows the cap |

### Coverage (gcov, gcovr 8.9; `LOG_*` macro lines excluded from branches)
| File | Lines | Branches | Threshold | Result |
|---|---|---|---|---|
| `led_out.c` | 101 of 101 | 74 of 74 | 100 % / 100 % | met |
| `power_cap.c` | 186 of 186 | 108 of 108 | 100 % / 100 % | met |
| `power_cap_zephyr.c` | 85 of 87 (97 %) | 31 of 34 (91 %) | 90 % / 80 % | met |
| `app_config.c` | 6 of 6 | none | 90 % / 80 % | met |

Gaps, one by one: `power_cap_zephyr.c` lines 88 and 179 and branches at 87, 175 and 178 are the failure returns of `gpio_add_callback` and `gpio_pin_interrupt_configure_dt`; the GPIO emulator has no fault injection, so these paths are **not tested**. `power_cap_zephyr_run` is excluded in the source (`GCOVR_EXCL_START`): the loop never returns; the native_sim app build runs it, and the pass inside it is tested. `power_cap_hw.c` is not built by any suite (the glue suite links `fakes.c` instead), so it has **no** unit coverage. The hit counts of the `led_out` loops exceed the gcovr default bound for "suspicious" hits (2^31); gcovr was run with a higher bound because the counters are 64 bit.

### Mutants (each patch applied to a scratch copy; the suite must fail)
| Mutant | Suite | Result |
|---|---|---|
| floor-to-round | `led_out` | killed |
| fits-le-to-lt | `led_out` | killed |
| estimate-ceil-to-floor | `led_out` | killed |
| reads-raise-at-5 | `power_cap` | killed |
| reads-raise-at-7 | `power_cap` | killed |
| edge-counter-ignored | `power_cap` | killed |
| shed-event-not-counted | `power_cap` | killed |
| budget-ignores-pending-edge (extra) | `power_cap` | killed |
| raise-ignores-pending-edge (extra) | `power_cap` | killed |
| shed-event-not-counted-at-boot (extra) | `power_cap` | killed |

The first seven are the named mutants of plan 13 section 6 ("off-by-one at 5 and 6 reads" is the pair raise at 5 and raise at 7). The last three are extras. A mutant that does not build counts as **not** killed, and the harness test (`test_run_mutants.py`) shows this with a fake Twister. Only the ten listed mutants were tried: a surviving fault of another kind is possible.

## Findings of this step
1. **Emulator callbacks.** The native_sim GPIO emulator calls every registered callback of a pin when the pin is configured. A second start of the glue in the same process latched a supply fall that never happened. `power_cap_zephyr_init` now removes its callbacks first; the glue test depends on it. On the target the first start finds nothing to remove.
2. **Scale rule.** `led_out` sends the largest scale s in 0..255 that fits (the S1 report's rule). Plan 13 section 4 wrote a proportional `floor(256 x avail / est)`. The two differ by about one scale step and the budget bound holds for both. The owner should confirm the rule (open design flag).
3. **S1 table schema.** `docs/verification/power-budgets.json` (written by S1) has no `report_sha256`, `approval_note`, `high_unlocked`, `led_count`, `led_i_ch_ua` or `led_i_dark_ua` key; the plan's schema list does. `check_power_budgets.py` reads the file that exists (`budget_ua`, `led_model`, a `status` that begins with "Approved") and checks the optional keys when present. Until the hash is added, a change of the S1 report is not detected.

## Limits of this evidence
- **Not run:** the target build (no RISC-V toolchain here), anything on a board, the bench steps of TC-105 to TC-111, `ci_sw.sh` as one script, the `.github/workflows` job, `west packages pip --install`.
- **Not shown:** retention of the store over a forced brown-out and over a power-on reset; the real watchdog (native_sim has no watchdog node, the feed is a counted no-op there, the glue test counts the feeds through a fake); the reset-cause mapping on the ESP32-C3 (`power_cap_hw.c` is compiled for native_sim only; native_sim hwinfo gives power-on and software causes only); the interrupt context (the emulator calls the callback from the thread that sets the input); the real LED driver (SW-011 criterion 8: `led_driver_stub.c` is a logged no-op and each test has a recording stub).
- Timing: all times are an explicit fake clock; `k_msleep` in the glue test is real time on native_sim and is not a latency measurement.
- No MISRA report exists, so no MISRA claim is made (`docs/standards/coding-sw.md`).
- Values in brackets in the requirements stay open until measured; the budgets, the channel current and the dark current stay assumptions until TC-213 and TC-219.
