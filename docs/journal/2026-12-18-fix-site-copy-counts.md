# Fix site-copy test counts after plan 26 S0a

- `scripts/tests/test_docs_requirements.py` pinned 124 requirements and 116 test cases.
- Sources now hold 128 requirement IDs and 121 test case links. The difference is HW-026 to HW-029 (4) and TC-330 to TC-334 (5), added in `277196d`.
- Updated the three pinned counts to 128, 128 and 121. No code change.
- Result: `test_docs_requirements.py` 6 passed (run with scratch deps via PYTHONPATH). `check_traceability.py`: 362 items, 0 errors, 0 warnings.
- Not committed.
