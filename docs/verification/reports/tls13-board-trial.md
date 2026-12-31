# Trial of TLS 1.3 on a development board

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2026-12-31
- **Traces:** SW-038, SW-002, SW-028, TC-400, ADR-0051, RISK-010, RISK-072
- **Board:** ESP32-C3 revision v1.1, the one of [wifi-board-2026-12-30](wifi-board-2026-12-30.md). No eFuse was written. The images have no reference to the ROM functions that write eFuses, searched by address.

Trial builds, not in the repository. "TLS 1.3" is the firmware of `567f01ae` with TLS 1.3, TLS 1.2, Extended Master Secret and `TLS_AES_256_GCM_SHA384` first. Nothing refused a weak peer in this trial.

## Size of the Wi-Fi image

| Build | Static RAM (limit 364 000) | Flash (limit 1 376 256) |
|---|---|---|
| TLS 1.2, as now | 362 608 | 899 860 |
| With Extended Master Secret | 362 640 | 899 892 |
| With TLS 1.3 also | 362 640 | 966 180 |

## On the board

| Measurement | TLS 1.2, as now | TLS 1.3 |
|---|---|---|
| Message on a new connection, median of 12, radio sleep on | 651 ms | 540 ms |
| The same, radio sleep off | 540 ms | 481 ms |
| Answer on an open connection, radio sleep off | 16 ms | 22 ms |
| Lowest free TLS heap of 52 000 bytes, polls and messages | 22 764 | 21 468 |
| Lowest free Wi-Fi heap, polls and messages | 27 064 | 25 992 |
| Handshake of a poll without other load, one run | 1.1 s | 1.1 s |
| Certificates of the server, 5.4 KB | accepted | accepted |
| Certificates of the server, 7.9 KB | refused | refused |

The 651 ms, 540 ms and 16 ms for TLS 1.2 are from an earlier run of the same day with the same tool. The sizes of the certificates are calculated from the files.

## Polls while other clients use the device

One message each second, and a page that asks for the state.

| Firmware | The page asks | Good polls | Handshake |
|---|---|---|---|
| TLS 1.2 | Without a pause | 8 of 8 | 2.5 s to 3.2 s |
| TLS 1.3 | Without a pause | **3 of 12** | 4.5 s to 6.6 s |
| TLS 1.3, page and messages with TLS 1.2 and AES-128 | Without a pause | 7 of 7 | 2.4 s to 3.6 s |
| TLS 1.3 | Each second | 7 of 7 | 2.3 s to 2.4 s |

**Finding:** the limit for the handshake is 4.5 s (`CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT`). A client that asks without a pause takes more processor time with TLS 1.3 and AES-256, and then most polls fail. The third row shows that the poll itself is not the cause. The page of the device waits at least 1 s between two requests.

With a server that sends alerts without end, 64 of 64 messages were accepted, the slowest in 0.71 s.

## Not done
- Runs of hours, more than one page at the same time, and a real Jenkins server.
- The setup on a phone, and browsers.
