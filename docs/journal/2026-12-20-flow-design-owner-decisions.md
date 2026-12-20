# 2026-12-20 Owner decisions on the flow design readiness review (RV-043)

- **Owner words:** "All" (chat, 2026-12-20), accepting the ten recommendations of the investigation that followed RV-043. Ben Spoor, owner.
- **Recorded by:** the assistant, from the owner's words. The assistant did not decide any item.

## Decisions

1. **Flash check after the limiter.** The flash check runs on the frame sent to the LEDs, after the limiter. Requirement: SYS-057 (amended: "send to the LEDs").
2. **Visibility at the default budget.** Measure the dark current of the LEDs on the bench (TC-219) before the indication design is frozen. Design indications to fit the measured budget. Do not bypass the limiter. Do not raise the default budget. Open until the measurement is in.
3. **One bad flow.** Load each stored flow separately. Disable the faulty one. The fault indication shows in the faulty flow's zone; other zones keep their output. Requirement: SYS-062 (amended).
4. **Load and fail-safe.** Build the new image off the lock; take the lock only for the swap. Bound the loading time (proposed 500 ms, to be confirmed by the spike). After the bound the fault indication shows. Design item, to be written into ARCH-020.
5. **Push staleness.** Stale applies to every set that has a push source. Requirement: SYS-033 (text changed: "When a push source is configured").
6. **Device indications.** Each device pattern blinks no faster than once per second and does not produce a sequence that SYS-057 forbids. Requirement: SYS-018 (text changed; still Draft). Tests use the real patterns.
7. **Flash limit.** 2 flashes per second for flow output until the photosensitivity analysis (Q-D) closes. Requirement: SYS-057 (amended, "[2]").
8. **RAM budget.** SW-015 counts the peak, including the loading path, stacks and the import buffer. Parse directly into the node pool; read imports in chunks. Requirement: SW-015 (amended).
9. **Timing.** Measured on the target in wall-clock time; a flow is faulted when a pass exceeds its limit; the worst-case cost is checked at load. Requirement: SW-015 (amended).
10. **Sticky fault.** Keep the fault until the user clears it from the web page (not by reload). Scope: one flow. Rate limits per port remain.

## Still open

- The bench measurement of dark current (decision 2). The assistant cannot take it.
- ARCH-020 must be revised to match decisions 1, 3, 4, 8, 9 and 10, and the other design findings of RV-043 (rows 6, 7, 11 to 33, see RV-043).
- Readiness pass (`egm-review`) on the revised design before any GO for steps 1 and 2.
- Q-D (photosensitivity analysis) still gates step 3.
