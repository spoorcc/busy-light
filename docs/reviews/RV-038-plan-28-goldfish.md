# Review Record RV-038

- **Subject:** `docs/plans/28-diataxis-docs-site.md` and ADR-0038, drafts of 2026-12-17
- **Type:** Design (documentation site, circuit simulator, CI publishing)
- **Date:** 2026-12-17  **Reviewer(s):** stateless subagents: comprehension; antagonistic (technical truth and safety;
  tooling, CI, licence); readiness (two readers, the second asked twice)
- **Independent?** no for the author (the assistant wrote the plan); the reviewers had no conversation context. The
  final GO is a re-check by the reader that had answered NO-GO, not by a fresh one.

## Findings
| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Blocker | ADR-0037 and TC-330 to TC-334 are reserved by plan 26; SYS-050 is used on the branch of PR #15 | ADR-0038, SYS-054, TC-340 to TC-348 | Resolved |
| 2 | Critical | CircuitJS1 is TypeScript/Vite, not Java/GWT; loads a dropbox.com script; its JavaScript interface cannot operate a switch; a missing label reads 0 V | F1, A1 to A4, patch, S0 stop point, TC-343 pre-checks | Resolved (build not yet tried) |
| 3 | Critical | LED pilot premise wrong: the fitted V6 LED needs 0.55 x supply, so a typical 3.3 V passes | Pilot 2 teaches the margin at the datasheet minimum; HW-002 rationale raised as O4 | Resolved; O4 open for the owner |
| 4 | High | Short-circuit experiment unsafe and misleading; nothing said that hardware does not protect a default source | Warning, steady-state statement, experiment E1 rewritten | Resolved |
| 5 | High | IC behaviour is hand-written, so "values from the netlist" covered little | Values from claims and analysis; MPN check; ADR-0038 says the behaviour is our own substitute | Accepted in part: the limit of the method remains |
| 6 | High | A rewired board would keep the old drawing | Pin-level connectivity check (TC-341) | Resolved |
| 7 | High | Browser tests would break `pytest` in CI and the release workflow; publishing not gated by CI | Tests outside `testpaths`; `deploy-pages` needs every job | Resolved |
| 8 | High | No test shows that `board.net` matches the stored schematic | TC-347, blocking | Resolved |
| 9 | High | Current-limit range was for the AT/MCT class, but the fitted resistor is Yageo RT | RT class: 1466 to 1701 mA; design basis named; drift record stays an open owner item | Resolved in the plan |
| 10 | High | Publishing shows the name before clearance; a repository rename moves the site | O2, owner decides before S4 | Open |
| 11 | Medium | GPL duties, storage, CSP, name check, style and licence checks, workflow pin test, claim boundary (SYS-049) | Added to sections 4, 5 and 6 | Resolved |
| 12 | Low | The RT result (1465.8 to 1700.5 mA) rounds to 1700 or 1701 | Round the minimum down and the maximum up, as HW-020 does | Resolved |

## Outcome
Readiness verdict: **GO**, on condition that the owner first approves the plan, SYS-054 and ADR-0038 (O1). This record
is not an approval. Nothing was built or simulated in this review.
