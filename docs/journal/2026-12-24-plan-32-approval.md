# 2026-12-24 Owner approval of plan 32 (PC simulation)

Recorded by the assistant from the working session. Evidence of the decisions, not of any result.

The assistant asked four questions (plan 32 section 7). The owner answered: "Approve ensure the layout of LEDs exactly match the pcb".

| Question | Treated as decided |
|---|---|
| Q1 Simulator | `native_sim` with Espressif QEMU for the ESP32-C3, not Renode |
| Q2 SYS-037 | Approved with 36 LEDs, and the power-cut criterion waits for the settings store |
| Q3 Order after the simulator | Settings store, then the web server with login |
| Q4 QEMU check in CI | Yes, as a separate job |
| New condition | The LED layout in the simulation matches the PCB exactly (plan 32 section 4.1, SYS-037) |

**Not covered:** the requirements SYS-014 to SYS-016 and SYS-025 (still Draft), and revision 2 of the plan, which the owner has not read.
**Found while preparing the layout:** the LED data chain on the board runs D17 to D32, D1 to D16, D33 to D36. It does not start at D1.
**If the owner meant less than this**, the statuses are changed back in the next change.
