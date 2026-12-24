# Evidence: host tests of the flow format and the flow engine (plan 30 steps 1 to 5; SW-012 to SW-015, SW-017, SW-019 to SW-021, SYS-056 to SYS-059, SYS-061, SYS-062)

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Evidence of a host run. Not a verification of the requirements: the network cases and the one-hour fuzz run are not run, and nothing ran on hardware.
- **Basis:** annex revision 5 (steps 3 and 4: revision 6) and detailed design revision 4. The owner approved both on 2026-12-24, after this code was written. The design review RV-043 gave NO-GO.
- **Code:** `sw/app/src/flow/flow_{desc,hosts,credentials,validate,parse,export,nodes_logic,engine,fx,safety}.c`, `sw/app/src/{frame_mux,flow_thread}.c`, `sw/app/tools/flow_validate_cli.c`.
- **Tests:** `sw/app/tests/flow_parse/` (13 cases), `flow_validate/` (17), `flow_hosts/` (5), `flow_engine/` (28), `flow_presets/` (11), `flow_fx/` (13), `flow_safety/` (10), `flow_mux/` (11), `flow_thread/` (4), the corpus `sw/app/tests/flow_corpus/`, and `scripts/tests/test_flow_tools.py` (23 cases).

## What was run

Environment: Zephyr v4.5.0, host gcc, `native_sim/native/64`. The commands of `scripts/ci_sw.sh` were run one by one. The script itself was not run from start to end.

| Step | Result as observed |
|---|---|
| All suites with gcov, with steps 1, 2 and 5 | 174 of 174 cases passed |
| `flow_engine` with gcov | 28 of 28 cases passed |
| The three suites of step 1 with ASan, LSan and UBSan | 35 of 35 cases passed |
| All 13 suites with gcov, with steps 1 to 5 | 221 of 221 cases passed |
| `flow_presets`: the presets on the engine, and their golden frames (T9) | 11 of 11 cases passed |
| `flow_fx`, `flow_safety`, `flow_mux`, `flow_presets`, `flow_engine` and `sim_state` with ASan, LSan and UBSan | 84 of 84 cases passed. `flow_thread` was not in this run |
| The simulation with ASan, UBSan and gcov, by HTTP and in a browser | 47 of 47 cases passed |
| ESP32-C3 image with the flows (`scripts/sim_target.sh`) | Builds: flash 147 300 bytes, data RAM 85 408 bytes. Starts once in QEMU, loads `default-status` and runs 20 s without a reset |
| Stack of the flow thread in QEMU, state `unknown` | 1036 of 3072 bytes |
| `flow_engine` with ASan, LSan and UBSan | 28 of 28 cases passed. The first run stopped at a fault in the test generator (an index out of range), which was corrected |
| Random graphs against the reference interpreter (T4) | 3000 graphs of 41 steps in the suite, and 3 runs of 12000 graphs with other seeds and the sanitizers: no difference |
| Heap calls in the object files (T4, D23) | none |
| Fuzz (T2), 10000 mutants, seed 0x1EAF1007, with the sanitizers | no crash and no finding |
| Corpus with the sanitized command line (T25) | 10 accept, 116 reject, 0 findings |
| Annex against the descriptor table (T31) | 0 differences |
| JSON schema (T23) | 9 accept, 25 reject, 0 findings |
| Host compile and clang-tidy of the flow files | no finding |
| Mutants (M1), 20 flow mutants of steps 1 and 2 | 20 of 20 killed |
| Mutants (M1), 15 mutants of steps 3 and 4 | 15 of 15 killed |

## Coverage

| File | Lines | Branches | Threshold |
|---|---|---|---|
| `flow_parse.c` | 510 of 510 | 442 of 442 | 100 % and 100 %, met |
| `flow_validate.c` | 428 of 428 | 447 of 447 | 100 % and 100 %, met |
| `flow_hosts.c` | 113 of 113 | 138 of 138 | 100 % and 100 %, met |
| `flow_nodes_logic.c` | 300 of 300 | 185 of 185 | 100 % and 100 %, met |
| `flow_engine.c` | 418 of 418 | 288 of 288 | 100 % and 100 %, met |
| `flow_fx.c` | 232 of 232 | 141 of 141 | 100 % and 100 %, met |
| `flow_safety.c` | 67 of 67 | 66 of 66 | 100 % and 100 %, met |
| `frame_mux.c` | 102 of 102 | 81 of 81 | 100 % and 100 %, met |
| `flow_thread.c` | 106 of 110 | 31 of 38 | 90 % and 80 %, met |
| `flow_credentials.c` | 11 of 11 | 16 of 16 | 90 % and 80 %, met |
| `flow_desc.c` | 80 of 80 | 59 of 60 | 90 % and 80 %, met |
| `flow_export.c` | 317 of 317 | 193 of 200 | 90 % and 80 %, met |

## Size

`struct flow_engine` has 12 216 bytes on the 64-bit host. An assertion at compile time checks this size plus a reserve of 5168 bytes for the later modules against the limit of 24 576 bytes (SW-015). For the ESP32-C3 the compiler (Zephyr SDK 1.0.1, GCC 14.3.0, `-march=rv32imc_zicsr -Os`) gives 12 196 bytes. The flow modules have about 30 KB of code and tables there, without `flow_fx`, `flow_safety` and the link step. The firmware image does not contain them yet.

## What the reference interpreter does not show

The assistant wrote the engine and the reference from the same annex text. A wrong reading of the annex can be in both. Both also use the table `flow_desc.c`, which the script `check_flow_annex.py` compares with the annex.

## Finding: indications on the default USB source

With the default source, the budget is 46.4 mA and the LEDs need 43.2 mA when they are dark. The first step of a ring in two colours needs 3.6 mA, and 3.2 mA are left. So these frames are dark: fault, stale, `unknown`, `unstable`, `aborted`. `success`, `failure` and the source error have the value 1 of 255. The currents are the working values of the power analysis, with their margin; nothing was measured. The owner decides.

## Not run

- The fuzz run of one hour before a release (SW-003).
- The network cases of T10 (plan 31): redirect, change of the address of a name, large answer.
- Every measurement on the board: time of a run, stack with a large flow, light.
- `scripts/ci_sw.sh` and `scripts/ci_sim.sh` from start to end.
- clang-tidy on the command line tool.
