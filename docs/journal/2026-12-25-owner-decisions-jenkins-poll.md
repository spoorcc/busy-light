# 2026-12-25 Owner decisions for the poll of Jenkins

Recorded by the assistant from the working session. The assistant asked three numbered questions, each with a recommendation. The owner answered: "Ja op alle drie" (Yes to all three).

| Decision | Question | Treated as decided |
|---|---|---|
| D114 | Enter the address, the user and the API token on the page of the simulation, and keep them in the device? | Yes. The web interface can use the same storage later |
| D115 | Permit only `https`, so that the token never crosses the network in clear text? | Yes. The draft of SYS-007 permitted `http` with a warning, so it needs an amendment |
| D116 | First support only servers whose certificate the user uploads? The question had one exception: a Jenkins of the owner with a public certificate | Yes. The owner named no public certificate. Built-in public certificates come later |

**Not covered:** the plan, the ADR and the requirement texts that follow from these decisions. The owner gets them for approval.
