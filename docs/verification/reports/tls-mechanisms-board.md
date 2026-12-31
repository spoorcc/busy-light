# Encryption mechanisms on a development board and in the simulation

- **Status:** Draft (record of the assistant, no review)
- **Date:** 2026-12-31
- **Traces:** SW-038, SYS-034, SW-002, SW-028, TC-400, ADR-0051, RISK-010, RISK-072
- **Board:** ESP32-C3 revision v1.1, the one of [wifi-board-2026-12-30](wifi-board-2026-12-30.md). No eFuse was written. The image has no reference to the ROM functions that write eFuses, searched by address.

## Mechanisms on the board

False Jenkins servers on a PC (Python with OpenSSL). "Logins" is the number of requests that the server received.

| Server | Permission | Result | Logins |
|---|---|---|---|
| Elliptic curve, TLS 1.3 | Off | Good, `TLS_AES_256_GCM_SHA384` | 1 |
| Elliptic curve, TLS 1.2 | Off | Good, `ECDHE-ECDSA-AES256-GCM-SHA384` | 1 |
| RSA 3072, TLS 1.3 | Off | Good, `TLS_AES_256_GCM_SHA384` | 1 |
| RSA 3072, TLS 1.2 | Off | Good, `ECDHE-RSA-AES256-GCM-SHA384` | 1 |
| RSA 2048, TLS 1.3 | Off | Refused: old encryption | 0 |
| The same server | On | Good | 1 |
| TLS 1.2 without Extended Master Secret, a new address saved with the box selected | Off, the device ended it | Refused: old encryption | 0 |
| The same server | On | Good | 1 |
| The same server | Off again | Refused: old encryption | 1, no new one |

The event list had each of the four changes of the permission.

## Memory and load on the board

TLS heap: 52 000 bytes. One message each second, and a page that asks for the state each second.

| Case | Good polls | Longest handshake | Lowest free TLS heap | Lowest free Wi-Fi heap |
|---|---|---|---|---|
| The table above, without messages | 9 of 9 as expected | not measured | 17 396 | 26 996 |
| Elliptic curve | 8 of 8 | 2.7 s | 21 576 | 26 944 |
| RSA 4096 | 8 of 8 | 2.3 s | 18 260 | 27 260 |

With a server that sends alerts without end, 68 of 68 messages were accepted, the slowest in 0.59 s.
The Wi-Fi image uses 362 672 bytes of static RAM (limit 364 000) and 966 708 bytes of flash (limit 1 376 256).

## On the PC

- Simulation with the real TLS library: 196 of 196 tests passed in one run. TLS 1.1, TLS 1.2 without Extended Master Secret, ChaCha20 and an RSA key of 1024 bits are refused.
- Unit tests: 699 of 699 cases passed. Five mutants of the connection and the poll were found.

## Findings

1. TLS 1.3 failed with each server that has an RSA key, until `CONFIG_MBEDTLS_X509_RSASSA_PSS_SUPPORT` was on. The trial of the same day had only elliptic curves.
2. A large error page of a server gives "answer not understood", because the library cannot ask for small records with TLS 1.3.

## Not done

- A real Jenkins server, browsers on a phone, and a run of hours.
- The mechanisms of the web server of the device were tested on the PC only, except TLS 1.3.
