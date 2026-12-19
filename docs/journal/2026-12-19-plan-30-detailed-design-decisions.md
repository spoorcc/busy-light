# 2026-12-19 Owner answers on the detailed design of plan 30 (RV-040)

Recorded by the assistant from the working session. Evidence of the decisions, not of any result. Each answer chose an option put to the owner with a recommendation.

| Question (finding of `docs/architecture/flow-engine-detailed-design.md`) | Owner answer |
|---|---|
| F2 flash count rule | **Defer until the Q-D analysis.** The stage keeps the count as a parameter; both readings (6 changes paired, 3 literal) are tested; step 3 stays blocked |
| F3 device frames and the flash stage | **Observe all frames, hold only flow frames** (`holdable` flag) |
| Plan 5.2 and 5.3 changes (incremental load API; render in the flow thread with a fail-closed heartbeat) | **Approve both** |
| Annex revision 4 (F4, F5, F7, F17, F18) | **Yes, draft all as listed** (the draft is Draft; the owner approves its text) |
| F13 and F14 (luminance on gamma-coded codes; region averages) | **Linearise plus per-LED check**, as working design; numbers stay with the Q-D analysis |
| F15 (staleness of poll and Jenkins sources) | **Yes, all sources**; the SYS-033 amendment is drafted as a proposal |

**Not covered:** the text of annex revision 4 and of the SYS-033 amendment (drafted after these answers, still Draft); the Q-D analysis and the standard (open); the detailed design document itself (Draft, revision 2 not re-reviewed); no GO for steps 1 and 2 exists.
