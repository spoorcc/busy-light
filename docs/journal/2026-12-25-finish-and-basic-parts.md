# 2026-12-25 Owner decisions: surface finish and two capacitors

Recorded by the assistant from the working session. The assistant asked numbered questions. The owner answered: "1 iets mooier nog meer rondingen, 2 enig, 3 ja!"

| Decision | No | Question | Treated as decided |
|---|---|---|---|
| D107 | 2 | Surface finish ENIG? | Yes. ENIG replaces HASL lead-free of 2026-11-17 for the order of P1. U1 has a pitch of 0.4 mm, and ENIG is flat |
| D108 | 3 | The 36 LED capacitors change to C14663? | Yes. C8 to C23 and C35 to C54: Yageo CC0603KRX7R9BB104 in place of Samsung CL10B104KB8NNNC |
| D109 | 3 | C34 changes to C1523? | Yes. FH 0402B102K500NT in place of Samsung CL05B102KB5NNNC |

Answer 1 is a request for the shape of the monitor mount (plan 37). It is not an approval of a plan.

**Reason of D108 and D109:** both parts are basic parts at JLCPCB. Each change saves one feeder fee of $3.07 per order.

**Checked in the data sheets on the pages of LCSC:** the value, the size, X7R, 50 V and 10 % are the same as before. The body of each part has the size of the present land pattern (Yageo: 1.6 x 0.8 mm, code DA; FH: 1.0 x 0.5 mm, code CA).

**Not known:**

- The Yageo data sheet has no curve of the capacitance against the voltage. The analysis now uses an assumed value of 0.90 at 5.5 V; the Samsung curve gave 0.998. The measurement of HW-014 stays open.
- LCSC shows no RoHS mark for the FH part. Its data sheet names lead-free soldering, but it has no RoHS statement. The gap is in the list of supplier declarations.

**Not covered:** the order itself, the stackup, and the network and housing plans.
