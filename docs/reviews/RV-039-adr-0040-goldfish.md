# Review Record RV-039

- **Subject:** ADR-0040 (firmware ports and adapters in C) and plan 30 (design and record), branch `claude/gracious-meitner-nlywab`, HEAD f2ed752 plus uncommitted doc edits
- **Type:** Design (goldfish protocol, `egm-review`)
- **Date:** 2026-12-19  **Reviewer(s):** stateless goldfish subagents (comprehension check, three antagonistic reviewers with safety, testability and dependency lenses, one implementation-readiness check). The Elephant (author) resolved the findings.
- **Independent?** yes (stateless reviewers, no shared context with the author); the owner has not yet reviewed

## Findings

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Process | Comprehension check: ADR text said the code still had the single table and did not name the two open deviations | ADR context and consequences corrected to the role ports on the branch; deviations named as open owner decisions | Resolved |
| 2 | High | A failed start after `arm` leaves the edges armed (`power_cap_app.c:93-99`, `return rc` at 99 with no disarm). The same order exists before the split (`git show e5306b8^`), so it is pre-existing. The test does not assert `armed` | Recorded in plan 30 section 7. Owner decision on the fail-safe state; a test to add once decided | Open (owner decision) |
| 3 | High | A failed init after `wdt_start` leaves the watchdog running (reset about 8 s later); the reset is a WATCHDOG cause, which SW-007 counts toward the lock. The comment in `sw/app/src/main.c` says the watchdog is not fed, which is only true if `wdt_start` failed | Recorded in plan 30 section 7 and in ADR-0040 consequences as a required failure contract. Owner decision; comment fix and test after the decision | Open (owner decision) |
| 4 | High | The edge ISR calls `store_save` (`power_cap.c:175-180`), but `ports/supply_events.h` and plan 30 section 6 say it "only latches" | Recorded in plan 30 section 7. The contract (ISR duration against the SW-009 latency budget, or defer the write) is an owner decision. Header comment to be corrected with that decision | Open (owner decision) |
| 5 | High | The structural check is a denylist over a fixed list of 11 files; it misses legacy names such as `<zephyr.h>`, new core files, and does not follow includes | ADR-0040 consequences now state these limits. Allowlist and glob scan to be added in a follow-up change with pytest cases | Partly resolved (doc); code open |
| 6 | High | Verification claims stronger than the evidence: the Zephyr build and twister have not run; the 12/12 result used a ztest shim that exists only in the scratchpad | Plan 30 section 5 and 7 state this; ADR-0040 states the host-only status. Twister run required before merge | Open (verification) |
| 7 | High (plan text) | Plan 30 said `power_cap_app.c` is under the 100 % gate; `ci_sw.sh` puts it under 90 % lines and 80 % branches | Plan 30 section 5 corrected; our 100 % measurement stands | Resolved |
| 8 | Medium | Possible lost update of `supply_flag` between the loop's read and clear and the ISR's set (`power_cap.c:296-297`, `:175`); unconfirmed by test | Recorded in plan 30 section 7 as unconfirmed. Atomic check-and-clear or sequence number, and a host test firing an edge between snapshot and clear, to be decided | Open (unconfirmed) |
| 9 | Medium | `reset_cause` clears hardware state on every call (`power_cap_hw.c:50`), but the port header reads as a query | Recorded as an owner decision (plan 30 section 7). Rename or document the clear-once behaviour | Open (owner decision) |
| 10 | Medium | Timing tick listed as an inbound port in the ADR table but is not a port (plan 30 says so) | ADR-0040 row changed to "not a port yet" | Resolved |
| 11 | Medium | The ADR's "supply restored" event does not exist in the code (`power_cap_zephyr.c:77` configures falling edge only) or the requirements | ADR-0040 row corrected | Resolved |
| 12 | Medium | Planned inbound ports cite ARCH-004 (HW block "Button and test points") instead of SYS-017; payload, auth and parsing are undecided (SYS-004, SYS-005, SYS-025 are draft) | ADR-0040 citation fixed to SYS-017 and marked provisional. Payload and placement of auth and parsing are open before acceptance | Partly resolved; open |
| 13 | Medium | Ports do not have a single criterion: `wdt_start` and `reset_cause` are not named in the ADR table; logging, time and the port rule conflict (ADR:37, ADR:94 vs device services) | Open. Owner to pick one criterion and apply it to every port | Open |
| 14 | Medium | Loop period (`CONFIG_LUMNAL_LOOP_MS`) is unchecked against `FRAME_MS`; SW-011 "at least every frame_ms" is not guaranteed if a pass blocks | Open. Pass-spacing contract to the ADR and a BUILD_ASSERT or recorded maximum gap | Open |
| 15 | Medium | Requirement-level verification of the adapter: `power_cap_zephyr.c` and `power_cap_hw.c` have never been compiled | Same as finding 6 | Open (verification) |
| 16 | Medium | Process: the design was not reviewed when code was committed (steps 7 to 9 landed on the branch while ADR-0040 is Proposed) | This record. Owner decides whether to keep the code on the branch pending acceptance | Open (owner) |
| 17 | Low | LED-frame port is a link-time function outside `ports/`, not covered by the structural check | ADR-0040 wording to say it is a link-time seam owned by the driver | Open (doc) |
| 18 | Low | Retained record has no layout version beyond the magic words | Open. Add a version or CRC, and static asserts | Open |
| 19 | Low | Stale comments citing GATE_OK_RB as GPIO6 only (`power_cap.h:41,74`); the gate is GPIO6 AND GPIO10 (ADR-0036) | Open. Comment fix | Open |
| 20 | Low | Decision scores are the author's own judgement; alternative A is the first draft's single table, not its best form | ADR-0040 wording to say scores are judgement. Fair version of A to be considered by the owner | Open |
| 21 | Low | Dead denylist entry `led_driver_stub.h` in `check_port_boundary.py` (no such header) | Open. Remove entry or add the header | Open |
| 22 | Low | Glue suite README count stale (15 stated; 18 `ZTEST` cases in the file) | Open. Regenerate with `readme_facts.py` | Open |
| 23 | Low | Risk-register entry named in the ADR does not exist in `docs/risk/risk-register.md` | Open | Open |
| 24 | Low | Diagram check (`build_diagrams.sh --check`) not run | Open | Open |
| 25 | Low | Uncommitted doc edits; ADR named the branch, which is not a durable reference | ADR now cites plan 30 step 7, not the branch | Partly resolved; commit pending owner go-ahead |

## Implementation readiness (goldfish)

Verdict of the readiness goldfish: **NO-GO**. It confirmed that the committed code matches the ADR's signatures, file paths, and line references, and that the structural check and traceability check pass. It found the open items above (findings 2 to 6, 8, 9, 13, 16, 23) to be blocking for acceptance and merge.

## Outcome

**Approved with actions? No. Not approved.** The design needs owner decisions on findings 2, 3, 4, 9, 13 and 16, the twister run (6, 15), and a second draft of ADR-0040 consequences and the port table. Readiness check: NO-GO. Next step is the owner's decision list in plan 30 section 7, then a redraft and a new goldfish round.
