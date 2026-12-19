# 2026-12-19 Owner answers after the readiness review of plan 30 (RV-041)

Recorded by the assistant from the working session. Evidence of the decisions, not of any result. Each answer chose an option put to the owner with a recommendation.

| Question | Owner answer |
|---|---|
| Poll error output (plan 4.7 says a failed source shows unknown; `src.poll` has no state port) | **Add a derived `state` output** to `src.poll`: valid `unknown` after the failure rule of annex 6.7; it follows the value otherwise |
| Flash limit reading (paired or literal) | **Paired**: at most 6 changes per 1000 ms, i.e. 3 flashes per second. The validator minimum `on_ms + off_ms` and `period_ms` of 334 ms stays. Confirmed by the Q-D analysis before the numbers are final |
| Commit memory (a second image of about 15.5 KB is needed while the old one runs) | **Build in place from the stored compact form.** The old image is stopped; the new one is built from the compact form in the store; on failure no flow runs, `load_failed` is set and the fault indication shows. One image in RAM |
| Stale rule for a mixed set (push endpoint plus poll) | **Apply push staleness in every set**, whatever the other sources are. SYS-033's wording changes from "push is the only source" to "any push source" |

**Not covered by these answers:** the other blockers of RV-041 (the arena layout per node type, the evaluator return type, the missing `flow_status` and descriptor fields, the post-error data race, the `fx.level` field map, the RAM assert placement, the rate-limit return codes and the error precedence). Those are design and annex text, which will be revised next and re-reviewed. Nothing here is approved text; annex and design remain Draft; no GO for steps 1 and 2 exists.
