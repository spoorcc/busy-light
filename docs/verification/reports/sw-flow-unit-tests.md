# Evidence: host tests of the flow format and the flow engine (plan 30 steps 1, 2 and part of 5; SW-012 to SW-015, SW-017, SW-019, SW-020, SYS-056, SYS-059, SYS-062)

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Evidence of a host run. Not a verification of the requirements: the network cases, the one-hour fuzz run and the target build are not run.
- **Basis:** annex revision 5 and detailed design revision 4. Both are Draft. The design review RV-043 gave NO-GO. A change of these documents at approval can change the code.
- **Code:** `sw/app/src/flow/flow_{desc,hosts,credentials,validate,parse,export,nodes_logic,engine}.c`, `sw/app/tools/flow_validate_cli.c`.
- **Tests:** `sw/app/tests/flow_parse/` (13 cases), `flow_validate/` (17), `flow_hosts/` (5), `flow_engine/` (28), `flow_presets/` (5), the corpus `sw/app/tests/flow_corpus/`, and `scripts/tests/test_flow_tools.py` (23 cases).

## What was run

Environment: Zephyr v4.5.0, host gcc, `native_sim/native/64`. The commands of `scripts/ci_sw.sh` were run one by one. The script itself was not run from start to end.

| Step | Result as observed |
|---|---|
| All suites with gcov, with steps 1, 2 and 5 | 174 of 174 cases passed |
| `flow_engine` with gcov | 28 of 28 cases passed |
| The three suites of step 1 with ASan, LSan and UBSan | 35 of 35 cases passed |
| `flow_presets`, the five presets on the engine | 5 of 5 cases passed |
| `flow_engine` with ASan, LSan and UBSan | 28 of 28 cases passed. The first run stopped at a fault in the test generator (an index out of range), which was corrected |
| Random graphs against the reference interpreter (T4) | 3000 graphs of 41 steps in the suite, and 3 runs of 12000 graphs with other seeds and the sanitizers: no difference |
| Heap calls in the object files (T4, D23) | none |
| Fuzz (T2), 10000 mutants, seed 0x1EAF1007, with the sanitizers | no crash and no finding |
| Corpus with the sanitized command line (T25) | 10 accept, 116 reject, 0 findings |
| Annex against the descriptor table (T31) | 0 differences |
| JSON schema (T23) | 9 accept, 25 reject, 0 findings |
| Host compile and clang-tidy of the flow files | no finding |
| Mutants (M1), 20 flow mutants | 20 of 20 killed |

## Coverage

| File | Lines | Branches | Threshold |
|---|---|---|---|
| `flow_parse.c` | 510 of 510 | 442 of 442 | 100 % and 100 %, met |
| `flow_validate.c` | 428 of 428 | 447 of 447 | 100 % and 100 %, met |
| `flow_hosts.c` | 113 of 113 | 138 of 138 | 100 % and 100 %, met |
| `flow_nodes_logic.c` | 300 of 300 | 185 of 185 | 100 % and 100 %, met |
| `flow_engine.c` | 418 of 418 | 288 of 288 | 100 % and 100 %, met |
| `flow_credentials.c` | 11 of 11 | 16 of 16 | 90 % and 80 %, met |
| `flow_desc.c` | 80 of 80 | 59 of 60 | 90 % and 80 %, met |
| `flow_export.c` | 317 of 317 | 193 of 200 | 90 % and 80 %, met |

## Size

`struct flow_engine` has 12 216 bytes on the 64-bit host. An assertion at compile time checks this size plus a reserve of 5168 bytes for the later modules against the limit of 24 576 bytes (SW-015). For the ESP32-C3 the compiler (Zephyr SDK 1.0.1, GCC 14.3.0, `-march=rv32imc_zicsr -Os`) gives 12 196 bytes. The flow modules have about 30 KB of code and tables there, without `flow_fx`, `flow_safety` and the link step. The firmware image does not contain them yet.

## What the reference interpreter does not show

The assistant wrote the engine and the reference from the same annex text. A wrong reading of the annex can be in both. Both also use the table `flow_desc.c`, which the script `check_flow_annex.py` compares with the annex.

## Not run

- The fuzz run of one hour before a release (SW-003).
- The network cases of T10 (plan 31): redirect, change of the address of a name, large answer.
- The effects, the flash safety stage and the frame multiplexer (steps 3 and 4). They are not built, so no flow lights an LED yet.
- The golden frame tables of the presets (T9).
- The target build with the flow code, and every measurement on the board.
- clang-tidy on the command line tool.
