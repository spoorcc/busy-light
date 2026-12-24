# Owner approval of the EMC, radio and light limits, 2026-12-24

Recorded by the assistant from the working session. Evidence of the decisions, not of any result. The assistant asked three questions. The owner, Ben Spoor, answered: "Approve all three drafts, 5% ok, button fully dark".

| # | Decision |
|---|----------|
| D18 | **Approved:** SYS-064 (electromagnetic compatibility), SYS-068 (EU radio limits) and SYS-084 (less than 60 lm), as they were in commit 412fdf0 |
| D19 | **The weak LED of SYS-082 has at most 5 % of full brightness.** A test must show that it is visible in a bright room |
| D20 | **The button turns the ring fully dark**, without the weak LED, until the next press. A new failure does not light the ring then. The assistant named this effect in the question |

## What the assistant wrote after the answer, to confirm
- **SYS-082 (Approved):** one sentence was added. It limits the weak LED and the lighting by a new state to a ring that the timer turned off. Without it the text contradicts D20.
- **SYS-017 (stays Draft):** the text of D20, and two details that the owner has not decided. A long press lights the ring for its pattern, because a factory reset must never start without a visible confirmation. After a restart the ring is on.
