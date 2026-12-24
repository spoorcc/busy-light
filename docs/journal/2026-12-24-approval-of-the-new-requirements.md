# Owner approval of the new requirements, 2026-12-24

Recorded by the assistant from the working session. Evidence of the decisions, not of any result. The assistant asked three groups of questions, each with a recommendation. The owner, Ben Spoor, answered: "Approve new reqs, 2 yes, your recommendations ok".

| # | Decision |
|---|----------|
| D12 | **Approved:** SYS-082 (ring off by a timer) and SYS-083 (flash rate), with the values in the text |
| D13 | **One weak LED stays on** in the colour of the state when the timer turns the ring off |
| D14 | **Approved:** HW-031, SW-026, SW-027 and SYS-081 |
| D15 | **Radio:** one power setting of 14 dBm and 20 MHz channels only |
| D16 | **A disturbance never shows a false "success" for longer than 1 s** |
| D17 | **Sold units stay below 60 lm** |

**What the assistant treated as covered:** the six texts as they were in the commit before this record, and for SYS-082 also the addition of D13. Values in square brackets stay open until they are measured.

## What the assistant wrote after the answer, to confirm
- **The words for D13 in SYS-082:** the weak LED is steady and has at most [5] % of full brightness.
- **SYS-084 (Draft)** carries D17. The owner has not seen this text.
- **SYS-064 and SYS-068 stay Draft.** The owner decided the values of D15 and D16, but was not asked to approve the complete texts.

## Consequences to know
- **SW-026 asks for a review by a second person** when the flash limiter changes. The project has no second person today.
- **D17 can lower a current cap.** The estimate for the interim cap of 850 mA is 50 lm typical and 100 lm at most. SW-011 (Approved) permits this cap. A measurement decides (TC-385, TC-400).
- **Not settled:** when the user turns the ring off with the button, does the weak LED stay on, and does a new state light the ring? SYS-017 is Draft and does not say it.
- RISK-085 has a stronger control now. The owner has not accepted its residual risk.
