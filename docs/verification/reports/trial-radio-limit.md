# Trial of the radio limits on the C3 kit

- **Date:** 2027-01-01
- **For:** plan 41, step 1 (section 6.3), SW-045
- **Board:** ESP32-C3 development kit. Nothing in this report ran on an ESP32-C6
- **Firmware:** branch `spike/radio-limit`, commits 1c4fc9c0 and 2e7d9e3a, not for a merge. No eFuse write
- **State:** T3 does not pass as it is written. A measurement on the air shows that the limit works. The owner decides if the plan goes on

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
- The list shows what the access point offers. It does not show the speed of the frames that the board sends.

## Speed on the air
**Method:** the PC joined the access point of the board. The board sent messages of 1400 bytes to everyone, with a full send queue, in groups of 0.3 s. Such messages go at the lowest speed in use. At 1 Mbit/s one message takes about 12 ms. Three joins of 7 s in each mode, in turn.

| Mode | Messages in 7 s | Time between two messages (median) |
|---|---|---|
| Full | 308, 308, 313 | 12.3 ms |
| Limited | 1126, 1143, 1104 | 0.01 ms: they come in groups, so only the number counts |

- **Full mode sends at 1 Mbit/s.**
- **Limited mode does not.** At 1 Mbit/s at most about 570 messages fit in 7 s, without any pause. About 1120 came. So the setting has effect on what the board sends, although the list does not change.

**Not shown by this:** the speed of the station interface, of search requests and of the beacons themselves; the speeds 5.5 and 11 Mbit/s are not excluded by the number alone. The first key messages after a join came at 6 Mbit/s in both modes, so they say nothing. The current of the C6 in section 6.5 of the plan stays the real proof.

**Proposal for T3:** "Messages to everyone do not go at 1 Mbit/s", in the place of the list of speeds.

## Found: the server loops when the radio stops
- When the radio stops while port 443 is open, `zsock_poll()` reports an error at once and `zsock_accept()` gives error 115. `is_fault()` in `net_server.c` does not know this number, so the thread has no wait: about 37 000 tries in a second. Other threads get no time. After 60 s the supervision restarts the board.
- The present firmware stops the radio only from the setup network, when this port is not open. No way to this fault is known in normal use.
- Plan 41 adds such a way: a limit that cannot be set stops the radio. So step 5 must close the port first, and the server must wait after each failed accept. The fix needs a test that fails first.

## A fault of the trial itself
The first update was cut off: the tool opens the serial port, which restarts the board, and the trial began its 50 stops again. It was repeated with an image without these stops.
