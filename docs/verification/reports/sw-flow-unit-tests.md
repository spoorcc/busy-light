# Evidence: host tests of the flow format (plan 30 steps 1 and 5; SW-012, SW-013, SW-014, SW-017, SYS-059)

- **Date:** 2026-12-24. **Author:** assistant. **Status:** Evidence of a host run. Not a verification of the requirements: the network cases, the one-hour fuzz run and the target build are not run.
- **Basis:** annex revision 5 and detailed design revision 4. Both are Draft. The design review RV-043 gave NO-GO. A change of these documents at approval can change the code.
- **Code:** `sw/app/src/flow/flow_{desc,hosts,credentials,validate,parse,export}.c`, `sw/app/tools/flow_validate_cli.c`.
- **Tests:** `sw/app/tests/flow_parse/` (13 cases), `flow_validate/` (17), `flow_hosts/` (5), the corpus `sw/app/tests/flow_corpus/`, and `scripts/tests/test_flow_tools.py` (16 cases).

## What was run

Environment: Zephyr v4.5.0, host gcc, `native_sim/native/64`. The commands of `scripts/ci_sw.sh` were run one by one. The script itself was not run from start to end.

| Step | Result as observed |
|---|---|
| All suites with gcov | 141 of 141 cases passed |
| The three flow suites with ASan, LSan and UBSan | 35 of 35 cases passed |
| Fuzz (T2), 10000 mutants, seed 0x1EAF1007, with the sanitizers | no crash and no finding |
| Corpus with the sanitized command line (T25) | 10 accept, 116 reject, 0 findings |
| Annex against the descriptor table (T31) | 0 differences |
| JSON schema (T23) | 9 accept, 25 reject, 0 findings |
| Host compile and clang-tidy of the flow files | no finding |
| Mutants (M1), 10 flow mutants | 10 of 10 killed |

## Coverage

| File | Lines | Branches | Threshold |
|---|---|---|---|
| `flow_parse.c` | 510 of 510 | 442 of 442 | 100 % and 100 %, met |
| `flow_validate.c` | 428 of 428 | 447 of 447 | 100 % and 100 %, met |
| `flow_hosts.c` | 113 of 113 | 138 of 138 | 100 % and 100 %, met |
| `flow_credentials.c` | 11 of 11 | 16 of 16 | 90 % and 80 %, met |
| `flow_desc.c` | 80 of 80 | 59 of 60 | 90 % and 80 %, met |
| `flow_export.c` | 317 of 317 | 193 of 200 | 90 % and 80 %, met |

## Not run

- The fuzz run of one hour before a release (SW-003).
- The network cases of T10 (plan 31): redirect, change of the address of a name, large answer.
- The target build with the flow code, and every measurement on the board.
- clang-tidy on the command line tool.
