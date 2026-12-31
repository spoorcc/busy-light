# Owner answers for the update plan, 2026-12-31

Answers of the owner in the working session, for plan 40.

- **D130, light:** During an update the ring shows one steady dim picture at the lowest power level. SW-024 needs an amendment for this. The text of the amendment is not approved yet.
- **D131, permission:** A user with a session enters the web password again to start an update.
- **D132, key:** "Untill going to market use default mcuboot key for testing". The private part of this key is public. So the signature protects nobody against foreign firmware until a private key replaces it. The accepted algorithm of ADR-0007 is ECDSA P-256, so the key is `root-ec-p256.pem` of MCUboot.
- **D133, power cuts:** First the simulation on the PC and automatic resets of the board. The 100 real power cuts of SYS-029 follow when the owner has a switch for the power.
- **Question of the owner, no decision:** "In light of recent post quantum issues,.could we become agile and make bootloader remote.updatable.as well?" The answer is ADR-0052.
- **D134, ADR-0052 accepted:** The owner answered "yes" to: a second, post-quantum signature checked by the firmware before going to market, flash space kept free for a replaceable bootloader, and never overwriting the only bootloader copy. Not decided by this: which post-quantum mechanism, and the design of the replaceable bootloader.
