# Status core and host halves of steps 2 and 3 (plan 31): unit tests on native_sim, 2026-12-19

- **Plan:** `docs/plans/31-jenkins-status-flow.md`, sections 5 and 8. Host-only; no adapter, no chip, no TLS.
- **Requirements exercised:** SYS-003, SYS-004, SYS-005 (push handler), SYS-006, SYS-007, SYS-010 (poll application),
  SYS-032. Test cases: TC-004, TC-005 (host part only), TC-006 (host part), TC-007 (host part).
- **Toolchain:** Zephyr v4.5.0, `native_sim/native/64`, the workspace of spike 32 (outside the repo).

## Results

| Run | Result |
|-----|--------|
| `west twister -T sw/sw/app/tests/status_core` | 40 of 40 test cases passed |
| `west twister -T sw/sw/app/tests` (all software suites) | 5 of 5 configurations; 149 of 149 test cases passed |
| Mutation: push handler without the token check | caught by `test_push_wrong_or_missing_token_is_refused_and_changes_nothing` |
| Mutation: push body limit 1025 bytes instead of 1024 | caught by `test_push_body_limit_is_1_KiB` |
| `scripts/check_port_boundary.py` | 23 core files include no Zephyr or adapter header |

## What is covered on the host

- Push (`core/status_push`): token compared in constant time (`token_equal` runs every position of the stored token);
  refused requests change nothing; 1 KiB body limit; the neutral body of ADR-0005 item 7 (`state` or `level`, not
  both); a rate limit per window, counted on every request before the token check; a random-request run of 10 000
  requests with a wrong token that never changes the state.
- Poll application (`app/status_app`): the interval (SYS-006), the Jenkins, table and level sources, the failed-poll
  count (SYS-010) with polling kept going, an answer larger than the buffer counted as a failure, and an unmappable
  answer counted as a failure.

## Not done (and why)

- **Push adapter (plan 31 step 2, Zephyr side):** HTTPS server, the RAM margin and the handshake are blocked by spike 32
  (M1, M4, M5), which needs a chip.
- **Poll adapter (plan 31 step 3, Zephyr side):** HTTPS client, pinned fingerprint and SNTP. SYS-031 (network time)
  and SYS-034 (transport protection) are Draft, so the clock check of Q2 is not coded.
- **Rate limit value:** SYS-005 says "rate-exceeding" without a number. The limit is a parameter of `status_push_init`;
  the owner sets its value. No default is chosen here.
- **Indication on the ring:** the app reports the error through `status_app_in_error`; how it looks (SYS-018 is Draft)
  is not decided.
- **Fuzzing of the HTTP parser:** the fuzz run covers the body handler only. The request parser is in the adapter.
