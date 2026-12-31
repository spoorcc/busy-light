# Wi-Fi firmware on a development board, 2026-12-30

- **Status:** Draft (record of the assistant, no review). **Procedure:** [wifi-board-procedure](../wifi-board-procedure.md), section 1, steps M1 to M5, M8, T1, T2 and T4.
- **Traces:** plan 39 section 6.4, D123, SYS-013, SYS-026 (Draft), SW-033, RISK-072, ADR-0002.
- **Result:** the firmware starts on the chip and opens the setup network. The Wi-Fi heap has 16 % free before a phone connects. That is below the working value of 25 %. The first phone found two stacks that were too small, which stopped the device. Then the Wi-Fi heap was too small for the setup page, and the options for the time limits of a connection were off. After these corrections the setup with an Android phone works, with 22 % of the Wi-Fi heap free. With the final memory split and buffers it has 33 % free. A run of 12 h under load had no restart and no sign of a leak, with 29 % free at the lowest.

## Board and image

| Item | Value | Source |
|---|---|---|
| Chip | ESP32-C3 (QFN32), revision v1.1, 4 MB flash in the package | `esptool flash-id` |
| USB | CP2102N bridge | `lsusb` |
| Secure boot, flash encryption, key blocks | Off, off, all empty | `esptool get-security-info`, before the first write |
| Source | `e47e687`; second image with the larger log stack of this change | git |
| Tools | Zephyr v4.5.0, SDK 1.0.1, esptool 5.7.0 | |
| Static RAM, image for the board | First 363 472, second 363 728 of 378 640 bytes | `check_wifi_image.py` |

The text on the module was not read, so the order number of the board is not confirmed.
No eFuse was written. The images have no call of the ROM functions `ets_efuse_program` and `ets_efuse_write_key`.

## Observations

| # | Observation |
|---|---|
| 1 | First start after a complete erase: the label line comes after about 3 s, one time. After later starts it does not come again, and the fingerprint is the same (SW-033) |
| 2 | A computer sees the network `Lumnal-B0077C` on channel 1 with WPA2, in 3 of 4 scans. The first scan, a short time after a start, did not show it. This is not the radio capture of R4 |
| 3 | No restart by itself in the runs, the longest about 2 min. That is too short for a statement about stability |
| 4 | The board restarts when a program opens the serial port |
| 5 | The boot ROM writes "SHA-256 comparison failed" and starts the image. The build tool says that it adds no checksum to this type of image |

## Lowest free memory (M1)

| Start | System heap | TLS heap |
|---|---|---|
| First, makes the key and the certificate | 8 968 of 55 240 (16 %) | 58 776 of 60 000 (98 %) |
| Second | 9 292 of 55 236 (17 %) | 59 216 of 60 000 (99 %) |
| Third, larger log stack | 9 092 of 55 236 (16 %) | 59 208 of 60 000 (99 %) |

Before the setup network opens, the lowest free value of the system heap is 17 160 bytes.
A connection, TLS and the poll were not active. So these numbers do not answer if the ESP32-C3 is enough.

## Stacks, 30 s after the start

| Thread | Used | Free |
|---|---|---|
| `logging`, first image | 756 of 768 | 2 % |
| `logging`, second image | 772 of 1 024 | 25 % |
| `sysworkq` | 724 of 1 024 | 29 % |
| `main`, first start | 1 308 of 2 048 | 36 % |
| `esp32_wifi_event_tid` | 1 076 of 2 048 | 47 % |

The log thread needs more than the default of 768 bytes. The image has no stack guard (`CONFIG_RISCV_PMP` is off), so an overflow gives no message.
The change sets 1 024 bytes, and `check_wifi_image.py` refuses less. The check failed on the first image and passes on the second.

## First tries of M2 with an Android phone

| Time | Image | Result |
|---|---|---|
| 10:16 | Work queue 1 024 bytes | CPU exception in `main` when the phone joined. The watchdog restarted the device after 16 s |
| 10:26, two times | Work queue 2 048 bytes, stack check on | "Stack overflow" in `net_socket_service`, which has 2 400 bytes |
| 10:28 and 10:44 | Socket service 4 096 bytes | No packet from the phone. The setup network closed after 10 min, as planned |
| 11:02 | The same | The phone gets an address and opens a connection. The browser shows `ERR_EMPTY_RESPONSE` |
| 11:06 | Fewer Wi-Fi buffers | The same error. No failed allocation; one packet not sent (-105) |
| 11:10 | Time limits on | The setup is complete: 8.5 s from the form to the address |

**The stacks.** The DHCP server sends its offer from the system work queue, and its other answers from the socket service. `dhcpv4_send_offer` takes 640 bytes, and `dhcpv4_server_cb` with `dhcpv4_send_ack` 1 344 bytes. The Wi-Fi driver runs below them on the same stack.
The first fault showed in `main`, because its stack is below that of the work queue. The PC simulation has no DHCP server of Zephyr, so it cannot show this (RV-054, T15).

| Thread, 11:03 | Used | Free |
|---|---|---|
| `sysworkq` | 1 640 of 2 048 | 20 % |
| `net_socket_service` | 2 464 of 4 096 | 40 % |
| `rx_q[0]` | 1 228 of 3 072 (2 048 in the device) | 60 % |

**The heap.** While the phone loaded the page, the lowest free value of the system heap was 1 572 of 55 188 bytes. The Wi-Fi library reported more than 40 failed allocations. This is the third result in the table of section 2 of the procedure.

**Fewer buffers.** 4 fixed receive buffers in place of 10, at most 8 more in each direction in place of 32, and no groups of frames (AMPDU). The speed of the radio was not measured.

| Lowest free, system heap | Before | After |
|---|---|---|
| No phone | 9 092 of 55 236 (16 %) | 19 600 of 55 264 (35 %) |
| Phone, setup page | 1 572 of 55 188 (3 %) | 12 180 of 55 204 (22 %) |

**The empty answer.** `net_server.c` sets `SO_RCVTIMEO` and `SO_SNDTIMEO` before it reads. Without `CONFIG_NET_CONTEXT_RCVTIMEO` and `CONFIG_NET_CONTEXT_SNDTIMEO` Zephyr refuses this, and the server closed each connection. The simulation uses the sockets of the PC, so it did not show this.

## Web interface and push (M3, M4, T1, T2, T4)

A script on a computer in the same network, 11:16 to 11:17. It compared the key of the certificate with the fingerprint on the console before it sent the password. A second thread asked for the state each 5 s, in place of an open page. No browser was used.

| Step | Result |
|---|---|
| M3 | 10 of 10 logins |
| M4 | 100 of 100 messages, one after the other: 0.53 s each (median), 0.94 s at most. All 10 requests of the "page" had an answer |
| T1 | Handshake: 0.49 s (median), 0.91 s at most, n = 100. The highest values can have a wait for the other thread in them |
| T2 | Answer of a login without the handshake: 2.03 to 2.05 s, n = 10. The working limit is 2 s |
| T4 | 10 messages at the same time: 3 answers in 2.84 to 3.72 s, 5 connections refused, 2 ended in the handshake |

Lowest free after M4 and T4: system heap 12 208 of 55 232 bytes (22 %), TLS heap 45 588 of 60 000 bytes (76 %). No restart.

**T4 does not agree with the PC**, where all ten get an answer (SW-002). The log has 15 lines "Failed to allocate net buffer" in 2 s. The queue of the server holds 4 connections, and one message takes 0.5 s, so ten need more than 5 s in each case. After it the device worked as before: 5 of 5 pages in 0.7 s.

## Jenkins and push together (M5)

11:30 to 11:40, 10 min. A false Jenkins ran on a computer in the network (`fake_jenkins.py`, TLS, its certificate stored in the device). Flow `meeting-and-build`. Two differences from the procedure: the flow asks each 30 s, not each 10 s, and the ten messages at the same time came one time each minute, with single messages about each 2 s between them.

| Measure | Result |
|---|---|
| Single messages | 284 of 284: 0.55 s (median), 1.47 s at most |
| Polls | 15 of 21 good. 6 ended in the TLS handshake (`tls`) |
| Ten at the same time, 9 times | 26 of 90 had an answer |
| Lowest free, system heap | 17 224 of 55 316 bytes (31 %) |
| Lowest free, TLS heap | 29 828 of 60 000 bytes (50 %) |
| Restarts, failed allocations of the Wi-Fi library | None |

Five of the failed polls were at most 3 s after a group of ten messages. The first one was at the start, together with a login and a new flow; its cause was not examined. After each one, the next poll was good, at most 30 s later.
The log has about 190 lines of packets that were dropped, all in the seconds of the groups.
An earlier run at 11:24 does not count: the device refused the connection data (`wiped`), because it had no restart after the removal, as planned.

The heap has more room than in M2, because the setup network is off. **So the setup with a phone is the worst case that was measured: 22 % free.**

## The device left the network without a message

**Open fault, cause not known.** The device was online from 11:29:40 and took its last message at 11:40. At 12:38 it did not answer any more.

| Observation, 12:38 to 12:40 | Result |
|---|---|
| Ping | 25 of 25 lost. The router answered |
| Ports 443 and 80 | No answer in the time limit |
| Address resolution (ARP) on the computer | The entry of the device was valid |
| Threads of the device for received packets | They used time when the computer sent packets |
| Log | No error, no change of the Wi-Fi state, no restart. The heaps did not change |

So the device received packets, but its answers did not arrive. The time of the start of the fault is not known: between 11:40 and 12:38. A restart with a new image at 12:41 made it work again.
The measurement image now also prints the free network packets and the known neighbours each 10 s. After the restart all packets were free.

**Second time, with a new image at 12:41.** Five minutes of messages, then almost no traffic. At 13:02:41 the device answered, at 13:07:45 it did not.

| Observation, 13:08 to 13:13 | Result |
|---|---|
| Free network packets | 14 of 14 for receive, 14 of 14 for send. The computer was in the list of neighbours |
| 100 pings in 20 s | No answer. The device received them: the time of the receive thread went up |
| Log during these pings | "Failed to send packet: -105": the Wi-Fi library has no send buffer |
| 200 pings in 51 s, with a long wait | 29 answers, 46 s to 57 s late. They came almost at the same moment |
| Ping to the router from the same computer | 40 of 40, 2 ms |

So the device does not lose its answers. The Wi-Fi library holds them and sends them much later.

**First idea: the power saving of the radio. It was not the complete cause.** With the power saving off, the board ran from 13:14 to 16:14 without a fault: 36 of 36 checks, one each 5 min. That was almost without traffic. At 16:18 a scan of all UDP ports started, and the same fault came in the first minute, also with the power saving off.

**Trigger.** The scan makes the fault in seconds. The table uses datagrams to closed UDP ports, 500 each second: "short" is 5 000, "long" is 20 000, "scan" is all UDP ports after a long one. Each run starts after a restart. "Reduced" is 8 send buffers and no groups of frames (AMPDU), the setting of `3ad12e3`.

| Setting | Power saving | Run | Failed sends | Pings just after the load |
|---|---|---|---|---|
| Reduced | Off | Short, two times | 348 and 17 | 0 of 10, and 10 of 10 |
| Reduced | Off | Long | 872 | 0 of 10 |
| All defaults of the library | Off | Short | 0 | 10 of 10, but only 240 bytes of the system heap were free |
| AMPDU on | Off | Short, and long two times | 0 | 10 of 10 |
| 32 send buffers | Off | Short, long two times, and scan | 0 | 10 of 10 |
| Both | Off | Long, two times | 0 | 10 of 10 |
| AMPDU on | On | Scan | 7 736 | 0 of 10, and no answer until the end |
| 32 send buffers | On | Scan, two times | 838 and 733 | 0 of 10, good again 15 s later |
| **Both** | **On** | **Scan** | **0** | **10 of 10** |

**Correction:** 32 send buffers and AMPDU, with the power saving on. The receive buffers stay reduced. `check_wifi_image.py` refuses an image without them. The lowest free value of the system heap was 18 576 of 63 284 bytes (29 %) in this run, without a phone setup.

**Not known:** why the library holds the frames; its source is closed. The correction has one run with the scan. The setup with a phone came later on the same day. The run of 12 h (M8) came after it, without a stall.

## Open ports

`nmap` (TCP) and a script (UDP) on all 65 535 ports, on the home network. Closed ports answered, so the scans are valid.

| Port | Use |
|---|---|
| TCP 443 | Web interface and messages. All other TCP ports are closed, also port 80 |
| UDP 68 | DHCP client |
| One UDP port that changes at each start (33308, 58549, 56993, 35469) | Probably the DNS client, which takes a random port |

UDP 5353 (mDNS) answered "closed" to a direct packet; the name uses a multicast address. The setup network was not scanned.

## Load and leak test (S5), short trial

17:16 to 17:22, image of `5604e965`, 15 s for each round, then a rest of 25 s. The script compares the memory that is free before the round and after the rest.

| Round | Tries | Good message after it | Change of free memory (system, TLS) |
|---|---|---|---|
| Connections that stop in the middle | 21 | 0.5 s | 0, 0 bytes |
| Broken TLS | 112 | 0.5 s | 0, 0 bytes |
| Broken requests | 30 | 0.5 s | 0, 0 bytes |
| Broken messages, with a good token | 19 | 0.5 s | 0, 0 bytes |
| 20 clients at the same time | 755, of which 732 refused | 0.6 s | 0, 0 bytes |

No restart, no failed send, no open connection left. "Failed to allocate net buffer" came 32 times: the device dropped packets that it received. The lowest free value of the system heap was 20 272 of 63 292 bytes (32 %).
A trial of 15 s does not show a slow leak, so the complete run came after it.

## Load and leak test (S5), complete run

17:25 to 18:28, the same image without a restart after the trial. 10 min for each round, then a rest of 2 min.

| Round | Tries | Good message after it | Change of free memory (system, TLS) |
|---|---|---|---|
| Connections that stop in the middle | 1 112 | 0.5 s | 0, 0 bytes |
| Broken TLS | 2 956 | 0.7 s | 0, 0 bytes |
| Broken requests | 1 131 | 0.5 s | -196, 0 bytes |
| Broken messages, with a good token | 959 | 0.5 s | 0, 0 bytes |
| 20 clients at the same time | 20 362, of which 19 434 refused | 0.6 s | 0, 0 bytes |

No restart, no failed send, no change of the Wi-Fi state, no open connection left. The lowest free value was 18 296 of 63 284 bytes (29 %) for the system heap and 37 592 of 52 000 bytes (72 %) for TLS. The device dropped received packets 1 833 times for lack of a buffer.
The 196 bytes went one time and the value stayed the same in the two rounds after it. A run of another start of the board had the same value, 33 972 bytes free, without this round. So it is probably a block that the Wi-Fi library keeps. The round of broken requests ran again from 18:31 to 18:43, with 1 126 tries: 0, 0 bytes. So the requests do not leak memory each time.
The test did not send to the paths for Wi-Fi, reset, login, password and Jenkins.

## Setup with a phone again (M2), final memory split and buffers

21:33 to 21:36, image of commit `5604e965`. The owner approved the factory reset, and did the setup with a phone.

| Measure | Result |
|---|---|
| Lowest free, system heap, until the device was connected | 20 816 of 63 168 bytes (33 %) |
| Lowest free, TLS heap, until the device was connected | 50 776 of 52 000 bytes (98 %) |
| Lowest free, TLS heap, with the web interface open after it | 37 600 of 52 000 bytes (72 %) |
| Failed allocations, failed sends, restarts | None in the log |

The value is above the working value of 25 %. It is one setup with one phone. The owner then changed the flow in the web interface three times.

**The answer to the factory reset did not arrive.** The section "Corrections" has the correction, which is not tested on the board. A script sent the request at 21:33. The device did the reset, but the script had no answer and stopped at its time limit of 15 s. One try was made.
Probable cause, from the code and not tested: `serve()` closes the connection and calls `begin_reset()` immediately, so the chip can restart before the radio sends the answer. The web page can then show an error after a good reset. The change of the network (`change_network`) uses the same order and was not tried.

## Run of 12 hours (M8)

2026-12-30 21:43 to 2026-12-31 09:43, image of commit `5604e965`, no restart after the setup with the phone. A script on a computer in the same network did the load of M4 and M5 together:

- single messages, about each 2.6 s, and ten messages at the same time each minute
- a false Jenkins (TLS), flow `meeting-and-build`
- a request for the state each 5 s, in place of an open page.

One difference from the procedure: the flow asks Jenkins each 30 s, not each 10 s.

| Measure | Result |
|---|---|
| Restarts, changes of the Wi-Fi state | None |
| Single messages | 19 722 of 19 722 accepted: 0.55 s (median), 2.29 s at most |
| Ten at the same time | 2 178 of 7 190 accepted (30 %). SW-002 permits a refusal |
| Requests of the "page" | 6 803 of 7 326 answered (93 %). One answer was 401, and the login after it was good |
| Polls of Jenkins | 1 302 good. 138 failed: 69 in the connection, 69 in the TLS handshake. Never two in a row: the longest time between two good polls was 60 s |
| Lowest free, system heap | 18 684 of 63 252 bytes (29 %) |
| Lowest free, TLS heap | 21 896 of 52 000 bytes (42 %) |
| Free between two loads | System 33 736 bytes at 22:18 and at the end; TLS 51 968 bytes at both |
| Ping, 3 packets each 5 min | An answer each time. 5 packets lost, in 4 of the groups |

**No sign of a leak:** between the loads the free memory came back to about the same value during the run.

**The failed polls come from the groups of ten.** 131 of the 138 failed polls were at most 4 s from a line about dropped packets, and these lines come with the groups. The other 7 were about 60 s from the nearest line, so probably beside a group that dropped no packet: 8 of the 718 groups have no such line. In 7 of the 12 hours no poll failed. The time of the failed page requests was not recorded.

The log has about 13 000 lines "Failed to allocate net buffer", about 18 in each group. They are received packets that the device dropped, not a failed allocation of a heap. The table of section 2 of the procedure asks for "no failed allocation"; the owner decides if this result is good enough.

## More tests without a person, 2026-12-31

Image of commit `5604e965`. Scripts on a computer in the same network; the firmware did not change.

| Test | Result |
|---|---|
| 30 restarts, 20 of them 0.5 to 1.3 s after a request to save a setting (part of S4) | 30 of 30 starts good. The setting had the new value 11 times and the old value 9 times, and never another one. The reset came over the USB port; the power was not cut |
| Reset to an open port 443 (T3) | 5.6 to 5.7 s, n = 33. The limit is 30 s |
| False Jenkins with 29 kinds of behaviour, two series | No restart, and the memory came back. The certificate faults gave the correct reason. See the first fault below |
| 375 broken requests in a session | No restart, 0 bytes lost, and no setting changed. Not tried: reset, Wi-Fi, a new token and valid changes |
| Wrong passwords | The sixth try and the correct password from a new browser get 429. A known browser can log in, and messages work. After 63 s a new browser can log in |
| A change without the token of the session, from another origin or for another host | 403. Without a session: 401 |
| The old push token after a new one, and a session after the logout | 401 |
| Log search for the Lumnal password, two push tokens and the cookies (part of S1) | Not found in 8.4 million characters. The Wi-Fi password was not searched |
| Encryption | TLS 1.2 with `ECDHE-ECDSA-AES128-GCM-SHA256` is accepted. SSL 3.0, TLS 1.0, 1.1 and 1.3, ten groups of other suites and SHA-1 are refused |
| Name `lumnal-b0077c.local` (part of R9) | An IPv4 address in 0.25 s at most, 20 of 20. See the second fault below |

On the PC, a one-time fuzz run gave about 927 million inputs to the code for requests, JSON, Jenkins answers, names and logins, with ASan and UBSan. No memory error and no hang. It is not a part of the project (SW-003 is a draft). `clang-tidy` ran on the three new C files: five messages, none of them a fault.

**Faults from these tests.** The next section has the corrections.

1. **The secure connection to Jenkins often fails when the device is busy.** The poll then gives `tls` 2 to 3 s after the start.
2. **The page by its name opens after 5 s on a Linux computer.** The page took 5.7 s; the limit of R9 is 5 s.
3. **The answer to a rare request depends on how the network cuts it.** A request in chunks with `Content-Length` behind its end gave 400 or 200.

## Corrections, 2026-12-31

Image with the corrections of this section, written without an erase. The settings stayed. The image has no secure boot, no flash encryption and no call that writes an eFuse.

| Fault | Correction | Result on the board |
|---|---|---|
| Jenkins connection (SW-028) | The limit of the handshake for the poll is 4.5 s; it was 2 s. The server keeps 2 s, because one client blocks the others (SW-026) | See the table below |
| Chunked request (SW-032) | `next_piece()` reads a chunked body byte by byte | Three requests, each in pieces of 10 000, 40 and 7 bytes: the same answer for each cut |
| No answer to a factory reset (section M2) | The server waits 500 ms after it closes the connection, then the chip restarts. The same wait is before a change of the network and before the end of the setup | **Not run.** It needs a factory reset |
| Name in the network (SYS-042) | None in the firmware. See below | - |

The simulation test of the page found a side effect of the wait: after a change of the network, the page asked for the state, and this request got lost, so the next screen came 3 s late. The page does not ask at that moment now. The measurements below are from the image before this change of the page.

**The connection to Jenkins.** A false Jenkins on a computer. During each poll, a page asked for the state all the time and a script sent one message each second.

| Image | Polls | Good | Handshake at the Jenkins side |
|---|---|---|---|
| Before, two runs | 28 | 0 | 2.2 to 3.6 s for most |
| With the limit of 4.5 s | 14 | 14 | 0.98 to 3.82 s |

So the cause is shown: the limit was shorter than the handshake of a busy device. The margin is 0.7 s in this short run. This load is higher than that of the 12 h run.

A client that is silent in the handshake delayed a message to 2.6 to 2.8 s, n = 3. The limit is 5 s (SW-026).

**A Jenkins that floods the device.** The longer limit gives such a server 4.5 s in each poll. A false Jenkins sent alerts without a pause, 7 times: 63 of 63 messages arrived, the slowest in 0.81 s. One read of the TLS library took 89 to 145 us. The simulation used 20 us, a guess, and now uses 90 us. With 20 us, a test in the simulation failed on a slow computer.

**The name in the network.** The wait comes from a setting of the computer, together with the missing answer for IPv6.

| Question on the Linux computer | Time, n = 3 |
|---|---|
| IPv4 and IPv6 (`mdns_minimal` in `/etc/nsswitch.conf`, the setting of this computer) | 5.0 to 5.3 s |
| IPv4 only (`mdns4_minimal`) | 0.01 to 0.06 s |

A script on the computer gave the answer "no IPv6 address" of RFC 6762 (NSEC) for a test name. The computer still waited 5.0 s, so this answer in the firmware does not help here. A build with IPv6 needs 4 KB more static RAM and 66 KB more flash; it did not run. Windows, macOS and phones were not measured. R9 stays open for a computer with the setting `mdns_minimal`.

## RGB LED

From 12:42 the computer sent `meeting` and `free` one after the other. The owner saw the LED change between red and green. The brightness was not measured.

## Not run

M6, M7, R1 to R8, R10 to R12, S2, S3 and S6. S1, S4 and R9 are run in part. Most of them need a phone and the password of a home network.
