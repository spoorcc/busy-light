# 2026-12-30 Owner approval of the SW-002 change

Recorded by the assistant from the working session. The assistant asked: "Do you approve the SW-002 text, and may I move that memory and flash the board once the 3-hour watch is over?" The owner answered: "Yes".

| Decision | Approved |
|---|---|
| D124 | The amendment of SW-002 of 2026-12-30: of ten requests at the same time, a board must answer at least [2] and must recover |
| D124 | Memory moves from the TLS heap to the system heap, which the Wi-Fi library uses. The development board gets the new image after the observation of the network loss |

**Not covered:** RISK-072, SYS-026 (stays a draft) and the measured values. The question did not give the size of the memory that moves. The assistant chose 8 000 bytes; the reason is in `sw/app/wifi_check.conf`.
