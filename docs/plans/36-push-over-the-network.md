# 36 -- Push events over the network (design doc)

- **Status:** Approved (owner, 2026-12-25, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`), revision 3 (after the reviews of RV-048).
- **Date:** 2026-12-25  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-003, SYS-037, SYS-040 (Approved); SYS-004, SYS-005, SYS-033, SYS-034, SW-002, SW-026, SW-027 (Draft, for approval with this plan)
- **EGM review record:** RV-048. **Decision record:** ADR-0044 (Proposed)

## 1. Problem definition

The firmware cannot receive messages from a network. In the PC simulation, buttons on the panel take the place of the messages. The owner asked on 2026-12-25 to implement the real messages.

This plan gives the firmware its **push receiver**: a build server sends `{"state": "success"}` over HTTPS, and the ring becomes green. It works completely in the PC simulation, with the real network code.

**Out of scope, each with its own plan:**
- Wi-Fi and the setup network (plan 29). No simulator models the radio of the ESP32-C3, so this needs a development board. Until then the receiver is not in the image of the device.
- Polls of Jenkins (SYS-006). They need a store for logins, certificates of servers and the time (SYS-030, SYS-031), and a page to enter them. This is the next plan.
- The web interface (SYS-014 to SYS-016), and with it the button to replace the token (last part of SYS-004) and the factory reset (SYS-041).
- Certificates of the user (SYS-035).

## 2. Constraints and assumptions

- C1: Accepted decisions: TLS 1.2, key P-256 of the device, certificate valid from 2000-01-01 to 2049-12-31, the PSA API (ADR-0008); neutral body (ADR-0005); key in a partition of its own (ADR-0007 item 6).
- C2: Network threads only give values to the flow engine. They never touch the LEDs (plan 30). The main loop alone feeds the watchdog (SW-010).
- C3: No erase of the flash during operation (SW-024). No heap in our code. The TLS library has its own heap of fixed size.
- C4: The simulation listens only on `127.0.0.1` (plan 32).
- A1 (tried on the PC): a key that stays inside PSA works for the TLS server (`TLS_CREDENTIAL_PRIVATE_KEY_PSA`), and Mbed TLS writes the certificate with it.
- A2 (tried on the PC): the TLS stack of Zephyr v4.5.0 accepts curl 8.5.0 and OpenSSL 3.0. With option A of the ADR and the same TLS settings, Chromium opened a page. The trial used 4096 bytes for the output and 6 contexts. The smaller values of 5.3 are not tried yet; step 5 checks them.
- A3 (**not verified**): two threads with [8] KiB stack and the TLS heap of [60000] bytes fit beside Wi-Fi in the ESP32-C3. Spike 7.1 measured 285 056 of 360 208 bytes of static RAM with Wi-Fi, one TLS server and its heap, so 75 KB were free. This receiver adds a second worker stack, the buffers of 4.8 and the application itself. The fallback is one worker, which gives up the second and third limit of SW-026. The Wi-Fi plan must measure this.
- A4 (**not verified**): the time of a handshake on the ESP32-C3. If it is above [1] s, SYS-003 fails on the board, and the sender must keep the connection open. The Wi-Fi plan measures it.
- A5: The test random generator of the simulation gives no secret. A key or a token of the simulation protects nothing.

Finding of the trial: Zephyr v4.5.0 builds the certificate writer only if `CONFIG_MBEDTLS_X509_CSR_WRITE_C=y` is also set.

## 3. Alternatives considered

ADR-0044 compares the HTTP server of Zephyr, an own receiver, a corrected Zephyr server and doing nothing, with measurements. This plan uses the own receiver.

For the identity: a record in the settings store is simpler, but ADR-0007 item 6 asks for a separate area. A new key at each start breaks the pin. So the identity gets its own partition, and the code of the settings store (`cfg_store`) finds, checks and orders its images. `cfg_store` itself does not write a save: its caller does. That code is private in `cfg_service.c`, in steps of the main loop. So the plan adds a small function that writes one complete slot before the main loop starts (4.3).

## 4. Technical plan

```mermaid
flowchart LR
  J[Build server] -->|HTTPS POST| W[Two workers<br/>push_server]
  W --> P[push_http<br/>token, limits, answer]
  P --> B[push_body<br/>three body forms]
  P -->|value| F[flow_thread_push]
  F --> E[Flow engine]
  I[(id_partition)] -->|key, certificate, token| N[identity]
  N --> W
```

*Figure: the path of a push event.*

### 4.1 A request

`POST /api/v1/push` with the header `Authorization: Bearer <token>`. The port is [443] on the device and [8443] in the simulation. Each connection has one request; the answer has `Connection: close` and an empty body. The texts of the headers are in the table.

The first row that applies gives the answer:

| Row | Condition | Answer |
|---|---|---|
| 1 | The time limit of [3] s for the request ends, or the client closes | none, close |
| 2 | Not HTTP/1.0 or 1.1, or the headers together have more than [2048] bytes | 400 |
| 3 | The path is not `/api/v1/push` | 404 |
| 4 | The method is known to `http_parser` and is not POST. An unknown method is row 2 | 405, with `Allow: POST` |
| 5 | The token is missing or wrong, or there are two `Authorization` headers | 401, with `WWW-Authenticate: Bearer` |
| 6 | More than [10] requests with a valid token in the same window of [1] s. A window starts with the first request after the last one ended. Each request with a valid token counts, also when a later row refuses it | 429, with `Retry-After: 1` |
| 7 | `Content-Length` or the received body is above [1024] bytes | 413 |
| 8 | The body is not one of the three forms of 4.2 | 400 |
| 9 | A flow loads at this moment, or a change of flow waits | 503, with `Retry-After: 1` |
| 10 | The running flow has no push input | 409 |
| 11 | No flow with a push input knows the state | 400 |
| 12 | The device received the event | 200 |

- Rows 2 to 6 are decided when the headers are complete, before the body. So a sender without a token cannot send a body.
- Rows 9 to 11 come from one call that holds the lock of the engine, so the flow cannot change between the check and the value.
- A 200 means "received". When the queue of the engine is full, the engine drops the value and shows its fault indication.
- `http_parser` refuses a bad `Content-Length` and a request with both length headers while it reads the headers. That is row 2, also without a token: such a request is not HTTP, and it changes nothing. `CONNECT` is row 4. A request with `Upgrade` is handled as if the header were not there.
- After an answer before the end of the body, the worker reads and drops data for at most [200] ms, inside the time limit. Without this, some clients see a reset in place of the answer.
- `Transfer-Encoding: chunked` is accepted; the limit of row 7 counts the received bytes. `Expect: 100-continue` gets no interim answer; curl sends the body after 1 s, inside the limit.
- `Content-Type` is not checked. The token already stops pages of other sites, and a browser cannot send this header to another site without a permission that the receiver never gives.

### 4.2 The body

One JSON object with exactly one member. Spaces, tabs and line ends are allowed where JSON allows them.

| Member | Value | Given to the engine |
|---|---|---|
| `state` | A string of 1 to 32 **bytes** of UTF-8. No backslash, no control character. So `\u00e9` is refused and `é` is accepted, the same as in the flow files. The example script and the guide send UTF-8 | port 0, `FLOW_T_TEXT` |
| `level` | A number: optional `-`, 1 to 7 digits without a leading zero, optional `.` and one or more digits. No exponent. The limits -1000000 and 1000000 apply **before** the rounding | port 1, `FLOW_T_NUMBER`, rounded to the nearest whole number, half away from zero |
| `heartbeat` | `true` | port 2, `FLOW_T_EVENT` |

A second member, a duplicate, an unknown name, text after the object or an empty body gives row 8.

### 4.3 Identity

- **Content:** the private key (32 bytes), the certificate in DER form (at most [512] bytes; 295 bytes in the trial) and the token (16 random bytes, shown as 32 hexadecimal digits). They are three records of `cfg_records` in one image of `cfg_store`, so a power cut leaves the complete image or nothing. `cfg_records` refuses data with the mark `LMN1` at certain places; then `identity_make` starts again with a new key, at most 3 times.
- **Write:** `cfg_store_put` (new, in `cfg_store.c`) does the order of `cfg_store.h` for one slot: first part, rest, compare, last part, compare. It tries again once in another sector. It blocks, so only the start calls it. SW-024 stays as it is: no erase after the start.
- **Start:** `identity_load` runs in `app_start` after `cfg_service_init`, while the LEDs are dark. It reads the area. The result `-ENOENT` (empty, or no undamaged image) means: make a new identity. `-EIO` and `-ENOTEMPTY` are faults: no new identity, no receiver. If there is no complete identity, `identity_make` makes one and writes it. A change after the start does not exist in this plan.
- **Time of the start:** between `cfg_service_init` and `identity_load` the start calls `power_cap_zephyr_pass`, which feeds the watchdog. It calls it again after `identity_load`. Each of the two areas erases at most 8 sectors, [4.8] s with assumption A1 of plan 33. The time of the key and the signature on the ESP32-C3 is not known; the Wi-Fi plan measures it.
- **Stack:** the key and the signature run on a thread with the stack of worker 1, before the workers start. The main stack of the ESP32-C3 has 2048 bytes and stays as it is. `identity_load` joins its thread and erases the stack before it returns.
- **Pin:** the base64 of the SHA-256 of the DER `SubjectPublicKeyInfo` (91 bytes for P-256), as `curl --pinnedpubkey` takes it. The name in the certificate uses the same hash.
- **Key:** PSA makes the key with permission to export, the code copies it for the store, destroys it and imports it again **without** permission to export. All copies in RAM (payload, slot, stack) are erased with `mbedtls_platform_zeroize`, at each start and also after an error. At later starts only the import runs.
- **Certificate:** version 3, subject and issuer `CN=lumnal-<6 hexadecimal digits of the hash in the pin>`, serial number of 16 random bytes with the first bit 0, SHA-256.
- **Fault:** a flash error, or no working random generator, gives an error. Then the receiver does not start, a log line tells it, and the light works.
- **Random generator on the device:** ADR-0008 item 2 asks that the radio runs before the key is made. So the device image does not make an identity before the Wi-Fi plan decides the moment. `CONFIG_LUMNAL_PUSH` is off there, and `identity_make` returns `-ENOTSUP` unless `CONFIG_LUMNAL_IDENTITY_ENTROPY` is set. That option has the default yes for `ARCH_POSIX` and no elsewhere, so the build check of the ESP32-C3 cannot make a weak key if someone flashes it.
- **Damaged area:** a new identity means a new pin and a new token, so all senders get 401 until a person reads the new values. The light shows the stale indication after 5 min. One image, not two: a damaged flash is rare, and this is a visible fault. Accepted by this plan.
- **Reset:** SYS-041 asks for a new key and token. The plan for the reset adds the wipe of this area. It must also decide the order of the two areas, because one power cut can come between them. Nothing in this plan calls a wipe.

### 4.4 The receiver

- One listening socket (TLS 1.2, not blocking) and [2] workers. A worker takes the turn (mutex), waits with `poll` for a connection, gives the turn back and accepts. The trial showed that two workers must not wait in `accept` at the same time. The other worker can see the same connection and gets `EAGAIN`; it then takes the turn again at once.
- The listening socket has `SO_REUSEADDR`, so a restart does not wait for old connections, and a backlog of [4]. More connections wait in the client, which sends its request again after 1 s.
- `accept` includes the handshake: at most [2] s (`CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT`). Then the worker has one deadline of [3] s for all the rest: read, value, answer, dropped data and close. Before each call it sets `SO_RCVTIMEO` and `SO_SNDTIMEO` to the time that remains; without them Zephyr waits for ever. The sum is the [5] s of SW-026.
- **Limit that stays:** handshakes run one at a time. With N stopped clients in front, a correct request waits about N x 2 s. A client on the network that makes such connections all the time can block **all** events. The device does not prevent this; the stale indication shows it (RISK-068, Q4).
- The workers have a lower priority than the main loop and the flow thread ([5]; the flow thread has 2).
- The comparison of the token always reads all 32 characters and takes the same time for each wrong token. After a wrong token there is no waiting time: 128 random bits cannot be guessed, and a waiting time would let an unknown sender block a good one.
- A failed handshake also comes back as an error of `accept`. The worker then continues at once. Only for an error of the socket or of the memory (`EBADF`, `ENOMEM`, `ENOBUFS`, `ENFILE`, `EMFILE`) it waits [100] ms. If the socket cannot be made at the start, `push_server_start` returns the error; the simulation then ends with exit code 1, as for the panel.

### 4.5 Liveness

The engine already has the rule of SYS-033: it shows the stale indication 5 min after the last push. Each request that reaches row 12 counts, also the heartbeat. Nothing changes in the engine.

A lost push is the weak point: if `failure` does not arrive and a heartbeat does, the light stays green and looks alive. So the example script and the guide do **not** use the bare heartbeat as the periodic message. A sender repeats its **current state** every [2] min, and it sends an event again after 429, 503 or no answer. The heartbeat stays for senders that have only a level or no state. A heartbeat before any state does not make up a state: the flow then shows its own value for "no state yet".

### 4.6 The simulation

- The panel gets a section **Push from the network** with the address, the token, the fingerprint and a command to copy: `LUMNAL_TOKEN=<token> python3 scripts/push_state.py success --pin <fingerprint>`. It comes from `GET /push-info` of the panel. The panel keeps its rules (loopback, `Host`), and `/push-info` is part of the panel code, which no device image has. An LED test of the panel stays on the light until the person ends it; a network push reaches the flow and shows after the test, and the panel says this. The simulation starts the panel first and then the receiver, so a second simulation still stops with the message about port 8081.
- The text "These buttons stand for messages from the network, which the firmware does not have yet" becomes "These buttons give a value directly to the flow. To send a real message, use the command below." The buttons stay, because Jenkins has no network input yet.
- `sw/app/boards/native_sim_native_64.conf` turns `CONFIG_LUMNAL_PUSH` on.

### 4.7 The example script

`scripts/push_state.py`, Python without other packages: `push_state.py STATE | --level N | --heartbeat`, with `--url` (default `https://127.0.0.1:8443/api/v1/push`), `--pin` and the token in the variable `LUMNAL_TOKEN` or in a file (`--token-file`). The pin is accepted with and without `sha256//`. The script takes the public key from the certificate with a small DER reader, because Python has no function for it. There is no option with the token itself, because other users can see the command line. `--every SECONDS` repeats the message. After 429, 503 or no answer the script tries [3] times, with 1 s between them. It compares the SHA-256 of the public key with the pin **before** it sends the token, on the same connection. Without a pin it stops with an error. It ends with 0 only for HTTP 200.

### 4.8 Non-functional

- **Security:** one log line at the start gives the fingerprint (`push_server_start`); the log never has the token, the key or the body of a request without a valid token. It has at most [1] line in [10] s about refused requests, with a count. The regulatory check (skill `regulatory-check`) runs at the end.
- **RAM, planned:** two stacks of 8192 bytes, two requests of about 3.3 KB each, one slot buffer of 2016 bytes (shared with the start only), TLS heap 60 000 bytes. The build check adds the `.bss`, `.data` and `.noinit` symbols of `src/net/` from the map file and stops above [28 672] bytes. It prints the RAM of the complete image without a limit.
- **RAM on the PC build is no evidence** for the device. A build for the ESP32-C3 with the receiver on, without Wi-Fi, runs in CI, so that the code compiles for it and its size is known.
- **Testability:** `push_body` is pure C without Zephyr. `push_http` needs only `http_parser` of Zephyr, so its strict compile check runs after `west update` with those include paths. The deadline is a part of `push_http` (it has the time as an input), so a unit test covers it.

## 5. Detailed implementation plan

### 5.1 Files

| File | Change |
|---|---|
| `sw/app/src/net/push_body.[ch]` | The parser of 4.2. Pure C |
| `sw/app/src/net/push_http.[ch]` | The decisions of 4.1: a state machine around `http_parser`, with a port for the value and the time. Pure C apart from `http_parser` |
| `sw/app/src/net/identity.[ch]` | 4.3 |
| `sw/app/src/net/push_server.[ch]` | 4.4: sockets and threads |
| `sw/app/src/flow_thread.[ch]` | `flow_thread_push` |
| `sw/app/src/cfg/cfg_flash_zephyr.[ch]` | `cfg_flash_zephyr_open_identity`; the size checks apply to both partitions |
| `sw/app/src/cfg/cfg_store.[ch]` | `cfg_store_put` of 4.3 |
| `sw/app/src/cfg/cfg_records.h` | Record numbers of the identity: 100 key, 101 certificate, 102 token |
| `sw/app/src/app_start.[ch]`, `main.c` | `app_start` gets the flash of the identity; `main` starts the receiver after the flows |
| `sw/app/src/sim/sim_panel.c`, `sim_state.[ch]`, `panel.html` | 4.6 |
| `sw/app/boards/native_sim_native_64.conf`, `.overlay`, `esp32c3_devkitm.overlay` | TLS settings; `id_partition` 32 KiB. PC: at `0x108000`. ESP32-C3: at `0x3b8000`; `flow_partition` moves to `0x3c0000` with 128 KiB (nothing uses it yet) |
| `sw/app/Kconfig.lumnal` | 5.3 |
| `sw/app/push_check.conf` | The receiver on, for the build check of the ESP32-C3 |
| `sw/app/tests/push_body/`, `push_http/`, `identity/` | New suites |
| `sw/app/tests/flow_thread/`, `cfg_store/`, `cfg_flash/`, `app_start/`, `sw/app/tests/mutants/`, `sw/app/tests/README.md`, `sw/app/CMakeLists.txt` | More tests, the new argument of `app_start`, the mutants, the new files |
| `sw/app/sim_tests/test_push.py` | Tests over the real socket |
| `scripts/push_state.py`, `scripts/tests/test_push_state.py` | 4.7 |
| `scripts/ci_sw.sh`, `ci_sim.sh`, `sim_target.sh` | Pure C list, 100 % coverage for `push_body` and `push_http`, the new files, the build check |
| `scripts/docs_howto_panels.py` (the panels show the repeated state in place of the heartbeat), `docs/site/how-to/teams-status.md` | The advice of 4.5 |
| `docs/verification/test-cases-system.md`, `test-cases-sw.md`, `docs/verification/reports/sw-push-unit-and-simulation-tests.md`, `docs/regulatory/compliance-matrix.md` | The procedures N1 to N17 in the test cases, the report, the regulatory check |
| `docs/contributing/simulation.md`, `docs/site/tutorials/run-the-firmware.md`, `docs/site/how-to/connect-jenkins.md`, `CHANGELOG.md` | Send a real message |

### 5.2 Signatures

```c
/* push_body.h */
enum push_kind { PUSH_STATE, PUSH_LEVEL, PUSH_HEARTBEAT };
struct push_event {
	enum push_kind kind;
	int32_t level;
	char state[FLOW_TEXT_MAX + 1U]; /* ends with a zero */
};
/* 0, or -EINVAL; then *out is not valid. */
int push_body_parse(const uint8_t *body, size_t len, struct push_event *out);

/* push_http.h: one request */
#define PUSH_BODY_MAX 1024U
#define PUSH_HEAD_MAX 2048U
#define PUSH_TOKEN_LEN 32U
struct push_http_port {
	uint32_t (*now_ms)(void *user);
	/* 0; -EINVAL unknown state; -ENOENT no push input; -EAGAIN a flow loads */
	int (*push)(void *user, const struct push_event *event);
	/* Held only around the rate counter of the gate, never during push. NULL in a test. */
	void (*lock)(void *user);
	void (*unlock)(void *user);
	void *user;
};
/* Shared by the workers. */
struct push_gate {
	char token[PUSH_TOKEN_LEN + 1U];
	uint32_t window_ms; /* start of the window */
	uint32_t count;
};
struct push_http {
	struct http_parser parser;
	struct push_gate *gate;
	const struct push_http_port *port;
	uint32_t begin_ms;
	uint16_t head_len; /* bytes of the headers up to now */
	uint16_t body_len;
	uint16_t code; /* 0: not complete */
	uint8_t auth_count;
	uint8_t field; /* which header the parser reads */
	char path[24]; /* longer: 404 */
	uint8_t path_len;
	char name[16]; /* of the present header; longer: not interesting */
	uint8_t name_len;
	char auth[48]; /* longer: 401 */
	uint8_t auth_len;
	uint8_t body[PUSH_BODY_MAX];
};
void push_gate_init(struct push_gate *g, const char token[PUSH_TOKEN_LEN + 1U]);
void push_http_begin(struct push_http *r, struct push_gate *g, const struct push_http_port *port);
/* Gives received bytes. 0: more is needed. Else the HTTP code of the answer, and *r is complete. */
int push_http_feed(struct push_http *r, const uint8_t *data, size_t len);
/* Milliseconds to the deadline, 0 when it is over. */
uint32_t push_http_left(const struct push_http *r);
/* The text of the answer for a code of 4.1, a constant. */
const char *push_http_answer(int code);

/* cfg_store.h: writes one complete slot and checks it; the payload is at slot + CFG_HEAD. Blocks:
 * only before the main loop. 0 or a negative errno. */
int cfg_store_put(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len);

/* app_start.h: *identity gets the result of identity_load, or -ENOTSUP without CONFIG_LUMNAL_PUSH.
 * It does not change the return value: the light works without an identity. */
int app_start(const struct cfg_flash *flash, const struct cfg_flash *id_flash, bool watchdog,
	      int *identity);

/* identity.h */
struct identity_public {
	char token[PUSH_TOKEN_LEN + 1U];
	char pin[45]; /* base64 of the SHA-256 of the public key */
};
/* Before the main loop. flash NULL: -EIO. Loads or makes the identity and registers it as the TLS
 * credential CONFIG_LUMNAL_PUSH_SEC_TAG. 0 or a negative errno. */
int identity_load(const struct cfg_flash *flash, k_thread_stack_t *stack, size_t stack_size);
/* After identity_load gave 0. The caller must not write the token to the log. */
const struct identity_public *identity_get(void);

/* push_server.h */
k_thread_stack_t *push_server_stack(size_t *size); /* only before push_server_start */
int push_server_start(void); /* after identity_load gave 0; 0 or a negative errno */

/* flow_thread.h: from any thread; one lock for the check and the value.
 * 0, -EINVAL the running flow does not know the state, -ENOENT it has no push input,
 * -EAGAIN a load runs. A flow fault does not change the answer: the engine shows it. */
int flow_thread_push(const struct push_event *event);
```

`run()` in `flow_thread.c` clears `wanted` today before `load()` sets `loading`, so there is a moment without either. A new static function `take_wanted()` does both in one lock section, and `load()` no longer sets `loading` at its start.

`flow_thread_push`: a load, or a flow that `flow_thread_select` asked for and that is not loaded yet, gives `-EAGAIN`. Then it looks for the source `FLOW_N_SRC_PUSH`; none gives `-ENOENT`. For a state, `flow_image_state_id(img, flow, text)` must find the name in at least one flow that has the source, or the text is `unknown`; else `-EINVAL`. Then `flow_engine_post`. The engine keeps one value for each source node; a flow that does not know the name shows its own `unknown` value, as with the panel buttons. Its `-EAGAIN` (too many heartbeats) counts as 0, because the sign of life was already taken; `-ENOSPC` raises the flow fault and also counts as 0.

### 5.3 Kconfig

`LUMNAL_PUSH` (bool, default n, depends on `NET_SOCKETS_SOCKOPT_TLS` and `HTTP_PARSER`), `LUMNAL_IDENTITY_ENTROPY` (bool, default y for `ARCH_POSIX`, else n), `LUMNAL_PUSH_PORT` (443; 8443 for `ARCH_POSIX`), `LUMNAL_PUSH_ADDRESS` (`0.0.0.0`; `127.0.0.1` for `ARCH_POSIX`), `LUMNAL_PUSH_WORKERS` (2), `LUMNAL_PUSH_REQUEST_MS` (3000), `LUMNAL_PUSH_RATE` (10), `LUMNAL_PUSH_STACK` (8192), `LUMNAL_PUSH_PRIORITY` (5), `LUMNAL_PUSH_SEC_TAG` (1).

These lines are in `native_sim_native_64.conf` and in `push_check.conf`:

```
CONFIG_LUMNAL_PUSH=y
CONFIG_HTTP_PARSER=y
CONFIG_NET_SOCKETS_SOCKOPT_TLS=y
CONFIG_NET_SOCKETS_TLS_MAX_CONTEXTS=4
CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT=2000
CONFIG_TLS_CREDENTIALS=y
CONFIG_MBEDTLS=y
CONFIG_MBEDTLS_ENABLE_HEAP=y
CONFIG_MBEDTLS_HEAP_SIZE=60000
CONFIG_MBEDTLS_SSL_IN_CONTENT_LEN=4096
CONFIG_MBEDTLS_SSL_OUT_CONTENT_LEN=2048
CONFIG_MBEDTLS_PK_WRITE_C=y
CONFIG_MBEDTLS_X509_CRT_WRITE_C=y
CONFIG_MBEDTLS_X509_CSR_WRITE_C=y
CONFIG_PSA_WANT_KEY_TYPE_ECC_KEY_PAIR_GENERATE=y
CONFIG_PSA_WANT_KEY_TYPE_ECC_KEY_PAIR_IMPORT=y
CONFIG_PSA_WANT_KEY_TYPE_ECC_KEY_PAIR_EXPORT=y
```

The one cipher suite is `ECDHE_ECDSA_WITH_AES_128_GCM_SHA256`. `push_check.conf` adds the network without Wi-Fi: `CONFIG_NETWORKING`, `NET_IPV4`, `NET_TCP`, `NET_SOCKETS`, `NET_L2_DUMMY` or the loopback, whichever builds for the ESP32-C3; step 1 of the build check fixes this line. If an option of these lists does not exist in Zephyr v4.5.0, the build stops, because the project treats Kconfig warnings as errors.

### 5.4 Order of work

1. `push_body` with its suite. 2. `push_http` with its suite. 3. `flow_thread_push`. 4. Partition and `identity`. 5. `push_server`, simulation tests. 6. Panel, script, documents. 7. Regulatory check, evidence report, independent review. Each step ends with passing tests.

## 6. Test and verification plan

| ID | Level | Test | Requirement |
|---|---|---|---|
| N1 | Unit | `push_body`: each form; each rule of 4.2 with a value at the limit and one above; every cut of each valid body | SYS-040 |
| N2 | Unit | `push_http`: each row of 4.1; each request in pieces of 1 byte and as one piece; two tokens; the order of the rows | SYS-004, 005, 040 |
| N3 | Unit | `identity` with the fake flash and a fake random source that never repeats: first start, second start gives the same, a cut at each write, damaged area, `-EIO`, incomplete wipe, no random numbers, `LMN1` in the data, no entropy option; after each path the buffers hold no key. The suite has its own entropy driver, which counts, can fail and can give a chosen token; the slot buffer is visible under `CONFIG_ZTEST`; a second variant has the entropy option off | SW-027 |
| N3a | Unit | `flow_thread_push`: during a load, with a waiting change, no push input, a state known in one of two flows, `unknown`, the 11th heartbeat, a full queue, a faulted flow | SYS-040 |
| N3b | Unit | `cfg_store_put`: a cut and an error at each step; the second try goes to another sector | SW-027 |
| N4 | Simulation | Two starts with one flash file and **different** `--seed` values: same certificate and token. Two flash files with different seeds: different identities (without this the test proves nothing, because the random source of the simulation repeats itself). A push and a restart at once: the port opens. OpenSSL reads the certificate and gives the same pin, and `curl --pinnedpubkey` accepts it: P-256, SHA-256, dates of ADR-0008. The log has no token | SW-027, SYS-034 |
| N5 | Simulation | A push over TLS changes the LEDs within 1 s, 100 times, 95 or more; HTTP without TLS changes nothing and gets no data | SYS-003, SYS-034 |
| N6 | Simulation | Each code of 4.1 except 503 (a load takes no time in the simulation; N2 and N3a cover it) over the socket, with the flow `jenkins-build` for 409, and no LED changes for codes other than 200 | SYS-004, SYS-040 |
| N7 | Simulation | One client with half a request, then two; a correct request | SW-026 |
| N8 | Simulation | A client that stops in the handshake; a correct request. Then 5 stopped clients: the delay is measured and recorded, no limit. 50 failed handshakes in a row: a correct request within 1 s | SW-026 |
| N9 | Simulation | These clients, and one that never reads its answer, lose their connection within 5 s. The deadline itself is a unit test in N2, because the buffers of the PC can hide the last case | SW-026 |
| N10 | Simulation | 10 requests at the same time; each gets an answer within 5 s, and the frames continue. This shows only that nothing blocks: in the simulation, code takes no time | SW-002 |
| N11 | Simulation | A flash file with a damaged identity: new identity, one log line | SW-027 |
| N12 | Simulation, time 5 times faster (faster makes the limits of TLS shorter than a real handshake) | 5 min without a push: stale; the state repeated every 2 min: not stale; the next push restores the state. Heartbeats only, from the start: no state shown | SYS-033 |
| N13 | Unit | `push_body` and `push_http`: 10 000 changed inputs each, with ASan and UBSan, in the way of `tests/flow_parse`. In the simulation: 500 random connections without a token, 20 at a time. The 10 000 requests of SYS-005 over the socket: once by hand, recorded in the report | SYS-005, SW-003 |
| N14 | Unit | `push_state.py` against a small TLS server: wrong pin or no pin sends no token; tries again after 429, 503 and no answer; `--every`, `--token-file`, exit codes. The test makes its certificate with `openssl` | SYS-040 |
| N15 | Build | ESP32-C3 with the receiver on: it compiles, and the static RAM limit of 4.8 holds | SYS-026 (information only) |
| N16 | Simulation | `/push-info` gives address, token and pin; a wrong `Host` gets 403; the copied command makes the ring green; a push during an LED test shows after it; the panel is rendered and looked at (`DESIGN.md`) | SYS-040, SW-027 |
| N17 | Unit | `app_start`: a slow erase of both areas with the feeds of the watchdog; an identity error does not stop the flows; the option off | SW-010, SW-027 |

Mutants (each must fail a test): token compared only to the first difference is not testable by result, so it gets a review point; the other mutants are: rate counted before the token, body limit off by one, deadline ignored (all three in the suite `push_http`), state check left out (`flow_thread`), identity made again at each start, new identity after `-EIO` (`identity`), compare left out (`cfg_store`). `main` starts the receiver only when `identity_load` gave 0. No test reaches that line, so it is a review point.

`take_wanted()` split again (flag cleared before the lock) is a review point too, because no test can hit the moment.

**Not covered:** the radio, the frame rate of SW-002 during a handshake (TC-102 stays open until a board runs it; it is an entry condition of the Wi-Fi plan), RAM and time on the ESP32-C3, real random numbers, a Jenkins server.

## 7. Risks and open questions

- RISK-010 (RAM), RISK-013 (key readable on prototypes), RISK-018 (hostile input), RISK-068 (blocked receiver).
- The device that answers can be another one. The script stops without the right pin; a sender that ignores the certificate loses the token. The how-to guide must say this.
- **Q1:** approve ADR-0044 (own receiver)? Recommended.
- **Q2:** approve the Draft requirements of the list above, with their amendments? Without them, the token and TLS have no approved basis.
- **Q4:** a client on the own network can block all push events (4.4). Accept this for the prototype, with the stale indication as the sign? Recommended.
- **Q3:** the Jenkins polls next, or Wi-Fi on a development board first? Recommended: the polls, because they can be tested without hardware.

## 8. Rollout / rollback and traceability

New: ADR-0044, SW-026, SW-027, RISK-068, TC-381, TC-382. Amended: SYS-005, SYS-034, SYS-040, SW-002. `CONFIG_LUMNAL_PUSH=n` gives the firmware of today. The device image does not change, apart from the reserved partition for flows, which nobody uses.

## 9. As implemented (2026-12-25)

- **More tests than planned:** `sw/app/tests/push_server/` runs the sockets and threads with sockets that fail or are slow. The simulation cannot cause those errors.
- **`app_start`** takes the frame hook away while the identity loads. With the hook, the light would show a fault, because the flow thread does not run yet.
- **`push_http`** reads the headers byte by byte, so the limit of 2048 bytes is exact.
- **The build check** needs `CONFIG_NET_DRIVERS` and `CONFIG_NET_LOOPBACK`.
- **`push_state.py --every`** goes on after "busy" and "no answer". It stops when Lumnal refuses the message.
- **Test N8:** the 50 failed handshakes come one after the other. Many at once fill the queue of the port, and the next client waits 1 s or more.
- **`push_limit.c` is new** (RV-050): the time limit also holds for a client that sends without a pause. The linker puts it below the TLS code of Zephyr. A changed copy of Zephyr or Mbed TLS was the alternative, but each update of Zephyr would need that change again.
- **Results:** `docs/verification/reports/sw-push-unit-and-simulation-tests.md`.
