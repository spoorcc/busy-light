# 2026-12-31 Owner approval of SW-038

Recorded by the assistant from the working session. The owner asked for "sogis recommended ciphers", with a downgrade to the allowed ones only "if required by other side". Later the owner added: "Maybe allow downgrade with explicit action by user to enable support for old instances". The assistant showed the text of SW-038 and asked for its approval. The owner answered: "yes, I approve SW-038, test if TLS 1.3 fits".

| Decision | Approved |
|---|---|
| D127 | SW-038, with the text of the question, and a test of the memory with TLS 1.3 |

The assistant described this design with the question:

- The permission is for one Jenkins connection, not for the device.
- The device never turns it on by itself. It refuses the server and gives the reason.
- Each change goes into the event list. A new Jenkins address turns the permission off.
- It never applies to messages and web pages that come in.
- TLS 1.0, TLS 1.1 and RSA below 2048 bits stay refused.

**Not covered:** the acceptance criteria of SW-038, and ADR-0051.
