# 2026-12-31 Owner approval of SW-037

Recorded by the assistant from the working session. The owner asked for the missing hardening, and then: "Add zephyr support for hardware version of not physically impossible". The assistant showed a trial and asked: "Do you approve SW-037 with this text, so I can add both protections to the Lumnal firmware?" The owner answered: "yes, I approve SW-037, add both protections".

| Decision | Approved |
|---|---|
| D125 | SW-037, with the text of the question. The guard in hardware and the software checks go into the firmware |

Later on the same day the assistant showed the results on the board and asked: "Do you accept ADR-0050 and these pass criteria for SW-037, and may I merge pull request 77 once all its checks pass?" The owner answered: "yes, accept ADR-0050 and merge #77 once checks pass".

| Decision | Approved |
|---|---|
| D126 | ADR-0050, and the acceptance criteria of SW-037: each overflow case, a restart within [10] s, and no false detection under load |

**Not covered:** the note of SW-037 about the closed Wi-Fi library, which the question did not name.
