# Trial of the radio limits on the C3 kit

- **Date:** 2027-01-01
- **For:** plan 41, step 1 (section 6.3), SW-045
- **Board:** ESP32-C3 development kit. Nothing in this report ran on an ESP32-C6
- **Firmware:** branch `spike/radio-limit`, commit 1c4fc9c0, not for a merge. No eFuse write
- **State:** not complete. T3 does not pass, and a measurement on the air is open

## Results
| Check | Result | Status |
|---|---|---|
| T1 Calls of section 4.3, station and access point | Each call gives 0 | Pass |
| T2 Power read back | 72 (18 dBm) after the start, the join, access point on and off, and 50 times stop and start. The driver never raised it. Without the limit: 80 (20 dBm). Not done: a scan, and an access point without a station | Pass, not complete |
| T3 Speeds of the setup network, seen from the PC | The list still has 1, 2, 5.5 and 11 Mbit/s, the same as without the limit | **Does not pass** |
| T4 50 times stop, start and join | 50 joins, no error, at most 3992 ms each, with a wait of 0.5 s in it | Pass |
| T5 Page and update | Page: 0.68 s, the same as without the limit. One update installed and confirmed; upload 49.6 s. Two more files came over completely and were refused as "same", which is correct. A push with a wrong token gives 401; a push with a valid token was not tried | Pass, not complete |
| T6 Signal at the PC, about the same place | -27 to -28 dBm limited. -25 to -26 dBm full, and two readings of -36 | Recorded |

## T3: what is known
- The order of the calls makes no difference: the same list with the access point enabled before the call.
- `esp_wifi_set_protocol()` without 802.11b gives error 258 (not a valid argument). The header says the same.
- The list shows what the access point offers. It does not show the speed of the frames that the board sends. Only a receiver in monitor mode can show that.

## Found: the server loops when the radio stops
- When the radio stops while port 443 is open, `zsock_poll()` reports an error at once and `zsock_accept()` gives error 115. `is_fault()` in `net_server.c` does not know this number, so the thread has no wait: about 37 000 tries in a second. Other threads get no time. After 60 s the supervision restarts the board.
- The present firmware stops the radio only from the setup network, when this port is not open. No way to this fault is known in normal use.
- Plan 41 adds such a way: a limit that cannot be set stops the radio. So step 5 must close the port first, and the server must wait after each failed accept. The fix needs a test that fails first.

## A fault of the trial itself
The first update was cut off: the tool opens the serial port, which restarts the board, and the trial began its 50 stops again. It was repeated with an image without these stops.
