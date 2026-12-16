---
name: design-review
description: Perform a critical, adversarial review of requirements, architecture, an ADR, a schematic/PCB, a mechanical design, or code against this project's process. Use when asked to review or before approving anything.
---

# Design review

Your job is to find problems, not to confirm. Review against `docs/process/README.md` and the PR checklist.

Check: traceability (parent/verification present), requirement quality (ambiguous, untestable, compound),
missing NFRs, failure modes and fail-safe state, single points of failure, unstated assumptions,
interface mismatches (voltage levels, pinouts, tolerances, protocol versions), margins (power, RAM/flash,
thermal, timing), testability/test access, auditability (versioning, reproducibility, logs),
security, manufacturability and supply chain, strawman alternatives, scope creep.

For domain reviews also apply the checklist in `docs/standards/` (coding-sw s.3-5, design-hw s.8, design-mech s.8).

For a schematic or PCB review also run the quality gate (`python3 scripts/hwq/gate.py`, the call is in `scripts/ci_hw.sh`) and
read the output, then render the blocks and layers and read them as pictures: the gate checks proxies, not the picture. Apply
the review items of `docs/standards/hw-quality-rules.md` section 5. Ask for each part: why is it here? A part with no stated
`Function` and no reason you can find is a finding. A passing gate does not replace this review.

For a schematic or PCB review also ask the questions that the gate cannot (RV-037, `design-hw.md` section 7a):
- What did the last decisions remove, and what is left over that only served it (parts, pins, inverters, "not fitted" choices)?
- Who consumes each signal? Could the MCU read the source directly?
- Is each vendor reference circuit and layout followed (every capacitor, ESD pass-through, pair rules)?
- Is any value at the minimum only because the tool defaulted to it?
- Does a part exist in the copper but not where the reader looks for it on the sheet, or the reverse?
- Could a check have passed by gaming its proxy (length tuning, distance without order)?

Output a findings table (severity Critical/High/Medium/Low, finding, evidence, recommendation) and an
outcome. For formal reviews write it to `docs/reviews/` from `docs/templates/review-record.md`.
Do not soften findings; do not approve on behalf of the user.
