# 38 -- Lumnal asks Jenkins for the status (design doc)

- **Status:** Approved by the owner on 2026-12-25 (D117, revision 2). Revision 3 has the corrections of the readiness check (RV-051, findings 22 to 29)
- **Date:** 2026-12-25  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** SYS-037 (Approved); SYS-006, SYS-007, SYS-010, SYS-030, SYS-031, SW-014, SW-024, SW-025 (Approved, with an amendment); SW-028, SW-029 (Approved)
- **EGM review record:** RV-051. **Decision record:** ADR-0046 (Accepted)
- **Owner decisions:** D114 to D117 (D113 set the order of work)

## 1. Problem definition

Today a server must send each status to Lumnal (plan 36). Many users cannot change their Jenkins server, or the server cannot reach the light. Then Lumnal must ask.

This plan lets the firmware ask Jenkins for the last build of one job, over HTTPS, with a login and a certificate that the user enters. It works completely in the PC simulation, with the real network code.

**Out of scope, each with its own plan:**
- Wi-Fi, the name lookup of Zephyr itself, and the measurement of memory and time on the ESP32-C3. The poll is not in the image of the device until then.
- The web interface with its password. The page of the simulation takes its place. It is for the PC of the developer only.
- `src.poll` with a free JSON path (SW-001, SYS-008) and more than one server.
- Built-in public certificates (D116) and certificates of the user as a client.
- Factory reset (SYS-041).
- The choice of the newest of push and poll (SYS-009).

## 2. Constraints and assumptions

- C1: Only `https` (D115). The login goes only to the scheme, host and port of its record, and never after a redirect (SW-014).
- C2: Network threads only give values to the flow engine. No erase during operation, and at most one write of 64 bytes in a pass (SW-024).
- C3: No heap in our code. The TLS library has a heap of fixed size, which the push receiver shares.
- C4: Zephyr has one time limit for all TLS handshakes, 2 s. SW-026 needs this value for the push receiver.
- C5: The flows of the user have no store yet (plan 31). Only presets run, and the address in a preset is an example.

Trials on the PC on 2026-12-25 (Zephyr v4.5.0, OpenSSL 3 as the server; a program outside the repository):

| # | Trial | Result |
|---|---|---|
| T1 | Authority with RSA 4096, server with RSA 2048 or 4096 | Connects. Highest use of the TLS heap: 22 448 bytes |
| T2 | Authority and server with P-256 | Connects. 14 144 bytes |
| T3 | A server certificate that signed itself, and is not an authority | Connects when that certificate is the trusted one |
| T4 | Another authority, a wrong name, an expired certificate, or no time set | Refused, all with the same `errno` (113), and Zephyr does not give the reason |
| T5 | An IP address in the certificate | Connects to the IP address |
| T6 | A chain of 5.4 KB (server and three certificates with RSA 4096) | Refused with an input buffer of 4096 bytes. Connects with 6144 bytes; highest use of the heap: 29 552 bytes |
| T7 | An answer of 30 KB, buffer 4096 bytes | Arrives, because OpenSSL accepts the shorter records that Lumnal asks for |
| T8 | A server that accepts and is silent | Ends after 2.0 s |
| T9 | SNTP with a small server | Works. The clock is 0 at the start |
| T10 | P-384 with SHA-384; RSA 4096 with SHA-512; a server with AES-256 only | Connect after SHA-384, SHA-512, P-384 and two AES-256 suites are on. At most 25 720 bytes of heap |
| T11 | The callback for the certificate check | Gives the flags: 0x08 authority, 0x04 name, 0x01 expired, 0x200 not yet valid. Expired and wrong name together: 0x05 |
| T12 | A server that does not answer the first packet of TCP | The offloaded socket of the simulation has no limit of its own. With `SO_SNDTIMEO` on the inner socket, set in a wrapper of `zsock_connect`, it ends after 3.0 s, but it reports success. The wrapper must look at the time |

Trials with a real server, Jenkins 2.580.3 (the official image, without plug-ins), on the same day. The request is `<job>/api/json?tree=lastBuild[building,result]`:

| # | Case | Answer |
|---|---|---|
| J1 | Good, failed, unstable and stopped build | 200, about 131 bytes: `{"_class":"...","lastBuild":{"_class":"...","building":false,"result":"SUCCESS"}}`, and `FAILURE`, `UNSTABLE`, `ABORTED` |
| J2 | A build that runs | `"building":true,"result":null` |
| J3 | A job without a build | 200 and `"lastBuild":null`. The address `<job>/lastBuild/api/json` gives 404 with a page of 85 KB |
| J4 | The start page of Jenkins, or the address of one build | 200 and no member `lastBuild` |
| J5 | A job that does not exist | 404 with a page of 85 KB |
| J6 | A wrong token; no login | 401; 403 |
| J7 | Headers of a good answer | 518 bytes, with `Content-Length` |

- A1 (**not verified**): 2 s is enough for the handshake with a busy Jenkins server, and on the ESP32-C3. If not, the poll fails and the reason shows. The Wi-Fi plan measures it.
- A2 (**not verified**): a TLS heap of [72000] bytes is enough for two push connections and one poll. The trials give about 63 000 bytes with the larger input buffer. Step 4 measures it.
- A3 (**not verified**): folders, multibranch jobs, pipelines and a proxy with single sign-on behave as the documents of Jenkins say. They need plug-ins, which cannot be downloaded here.
- A4: The users have a Jenkins with TLS 1.2. A server with only TLS 1.3 is refused.
- A5: In the simulation, the PC looks up names. The complete simulation stops during a slow lookup. This is an effect of the simulation only.

## 3. Alternatives considered

**Storage:** ADR-0046.

**HTTP client:** (a) `http_client` of Zephyr: less code, but one buffer for the complete answer, and its time limit is a work item that closes the socket from another thread. (b) Own code with the `http_parser` of Zephyr, as in the push receiver: reads piece by piece, and uses the time limit of RV-050. **Choice: b**, because we already have and test its parts. It is about 200 lines.

**Address:** (a) a flow file of the user has the address; it needs plan 31. (b) The stored connection has the address, and the preset uses it. **Choice: b.** When plan 31 comes, the address of the flow counts, and `flow_cred_match` protects the login.

**Reason of a refused certificate:** (a) one general message. (b) The callback of Zephyr for the check of a certificate, which records the reason and changes nothing. **Choice: b.** "Wrong certificate" is the most probable error of a user, and T4 shows that they cannot see which one.

**Do nothing:** push only. Then a user without access to the Jenkins configuration cannot use Lumnal.

## 4. Technical plan

```mermaid
flowchart LR
  P[Page of the simulation] -->|address, login, certificate| C[connection<br/>one record]
  C --> A[(conn_partition)]
  C --> T[poll thread]
  N[Time server] -->|SNTP| K[poll_clock]
  K --> T
  T -->|HTTPS GET| J[Jenkins]
  J --> R[poll_http<br/>jenkins_body]
  R -->|state or error| F[flow_thread]
  F --> E[Flow engine]
```

*Figure: the path of a poll.*

### 4.1 The connection

One record with a version number has all fields. It changes as one (SW-029). The largest record has 1919 bytes; the store takes 1936.

| Field | Rule |
|---|---|
| Address of the job | `https://`, at most [240] characters `!` to `~`. No user information, `?` or `#`. All `/` at the end are removed. The path is not empty. `flow_url_split` checks the host and the port |
| User | 0 to [64] characters, space to `~`, no `:` |
| Token | 0 to [64] characters `!` to `~`. User and token are both empty or both present |
| Certificate | X.509, DER, 1 to [1480] bytes. It is an authority (`CA:TRUE`), or its issuer is its subject (T3) |
| Time server | host or host:port, 1 to [64] characters |

- No field can have `"` or `\`. So no text needs an escape in JSON.
- When the user leaves the token field empty, the old token stays, **only if** host, port, user **and certificate** are the same. Otherwise a user without a token is refused: "enter the token again". So nobody can send the stored token to their own server, also not with a new authority.
- User and token both empty means: no login. Then the old token is dropped.
- An empty certificate field keeps the stored certificate.
- No interface gives the token back. The log has no field of the record except the host.
- The store refuses the text `LMN1` at some positions (plan 33). Then the page says that this certificate cannot be stored.

**A change** replaces the record in RAM, sets the Jenkins sources to `unknown`, and makes the running poll worthless (4.5), all before the answer to the page. When the store refuses the record (`full`, `wiped`, `locked`, `cert_text`), nothing changes: the old connection stays in use.

**Remove** wipes the area (SW-025). The polls stop at once. The erase itself happens at the next start, and a new connection is possible only after that start. A wipe has a reserved place, so it also works when the area is full.

**What stays in the flash:** after a change, the old record stays in another sector until the store needs that sector. A person with the device in hand can read it. The guide says: withdraw the old token in Jenkins (RISK-070).

### 4.2 One poll

One thread does all polls. A poll ends at most [20] s after its start. Each step has the smaller of its own limit and the rest. The first step that fails gives the reason.

| Step | Own limit | Reason codes |
|---|---|---|
| Time (4.4), with the lookup of the time server | [7] s | `time` |
| Look up the host; check the address with `flow_ipv4_refused`; use exactly this address | [5] s | `name`, `address` |
| TCP | [3] s | `connect` |
| TLS with host name and authority | [2] s (C4) | `authority`, `cert_name`, `cert_date`, `tls`, in this order when there are several |
| Request and answer | [5] s | `login` (401), `permission` (403), `not_found` (404), `redirect` (3xx), `http` (others, with the code), `not_a_job` (J4), `answer`, `timeout` |

- **Limits below TLS.** `push_limit` becomes `net_limit` and gets a place for this thread. It has the wrapper of `zsock_recvfrom` (RV-050) and a new one of `zsock_connect`. In a poll, the inner call sets `SO_SNDTIMEO`, records if TCP connected, and gives `ETIMEDOUT` when its time is over (T12). This gives the limit and also separates `connect` from `tls`.
- The code in the status line decides before the body is read, so an error page of 85 KB is never read (J5).
- The lookup of the PC in the simulation has no limit of its own (A5). The device has one, in the Wi-Fi plan.
- **Addresses.** The rules of SW-014 apply to Jenkins and to the time server. `own_ipv4` comes from the network interface in the Wi-Fi plan; in the simulation it is 0 (not known). `CONFIG_LUMNAL_POLL_LOOPBACK`, only with `LUMNAL_SIM_PANEL`, permits `127.0.0.1` and `localhost`, because the test servers and many developers have the server on the PC.
- The first IPv4 address of the lookup counts.
- Just before it sends the login, the thread checks that the connection is still the same (4.5). If not, the poll ends as `abandoned`: no login, no post, no count, and the page keeps the last reason.

### 4.3 Request and answer

```
GET <path>/api/json?tree=lastBuild%5Bbuilding,result%5D HTTP/1.1
Host: <host>[:<port>]
Authorization: Basic <base64 of user:token>
Accept: application/json
User-Agent: lumnal
Connection: close
```

The `Authorization` line is absent when there is no user. The port is in `Host` only when it is not 443.

The answer: at most [8] KiB that is not body (headers, 1xx answers, lengths and trailers of chunks), at most [1024] bytes of body, with a length, in chunks, or until the end of the connection. The body is one JSON object. Members that we do not know are skipped, to a depth of [8].

| `lastBuild` | `building` | `result` | Result of the poll |
|---|---|---|---|
| `null` | - | - | `unknown` (no build yet, J3) |
| absent | - | - | fails: `not_a_job` |
| object | `true` | any | `building` |
| object | `false` | `"SUCCESS"`, `"UNSTABLE"`, `"FAILURE"`, `"ABORTED"` | `success`, `unstable`, `failure`, `aborted` |
| object | `false` | `"NOT_BUILT"`, `null` or absent | `unknown` |
| all others | | | fails: `answer` |

The time of the state is the start of the request (SYS-009).

### 4.4 The time

- Before a poll, `poll_clock` asks the time server if there is no time yet, if the time is more than [24] h old, or if the last poll failed with `cert_date`. At most one question in [10] min when there is a time already. A failure with an old time does not stop the poll.
- The question uses `sntp_init` and `sntp_query`, not `sntp_simple`, because the lookup needs our address check. At most [3] questions, each with [2] s to wait. After a wrong answer or no answer comes the next question. All together stay in the [7] s of 4.2.
- A saved connection forgets the time: the next poll asks for it, because the time server can be another one (RV-052).
- A time before the date of the build, or more than [20] years after it, is refused. The date of the build comes from the last commit, so that a build can be repeated.
- The firmware does not see if the server says that it has no time itself (leap 3, stratum 16). Zephyr does not give these fields (RV-052).
- SNTP has no protection. A person on the network can give a wrong time after the build date. Then an expired certificate can pass, or a good one fails. This is a known limit of SYS-031.
- The default time server is `pool.ntp.org` in the simulation. The rules of the pool ask makers of products for an own name (**verify** before a product uses it).

### 4.5 When to poll, and which result counts

- `flow_thread_poll` gives the shortest interval of the `src.jenkins` nodes in the running flow, [10] s to [3600] s, and the number of the last load.
- The connection has a **generation**. Each change and each removal gives a new one. A result with an old generation is thrown away and does not count. The check and the post are in one section of the lock of `poll_thread.c`.
- A result that arrives after a load of another flow is still good, because there is only one address. It goes to the new flow, and a refused login always counts. When the load is not complete, the thread tries the post again for at most [1] s.
- Next poll = start of the last poll + interval. After a failure: the smaller of the interval and [300] s (SYS-006).
- **After `login` or `permission`:** the next try is after [240] s. This is shorter than the 300 s after which "stale" shows, so there is no false "stale". After [3] of them without a good poll between them, the polls **stop** until the user saves the connection again or Lumnal starts again. The ring stays on "source error": at the stop and after each load of a flow, the thread puts the Jenkins sources in error at once (`flow_thread_poll_failed`). A change of the flow does not shorten the wait or start the count again. Reason: many companies lock an account after wrong logins (RISK-071). SYS-006 needs an amendment for this.
- **A login without a readable answer after a refused one** also waits at least [240] s, because the server can count it as wrong. It does not count as refused (RV-052).
- A change of the flow (with no refused login) or of the connection: the first poll at once, but at least [2] s after the start of the last one.
- After three failures the engine shows the source error (exists, SYS-010). With no connection stored, there is no poll and no failure. Then the ring shows "stale" after 5 min (exists).

### 4.6 The page of the simulation

A new section "Ask Jenkins" with the fields of 4.1, a file field for the certificate (PEM or DER), "Save" and "Remove". Below it: the last result in plain words with a remedy, its age, the state of the storage, and the certificate (name and last day). The page takes the certificate out of the PEM file. It refuses a file with a private key, or with more than one certificate, before it sends anything.

`GET /jenkins`: `{"url","user","token":true,"time","cert":{"name","until"},"reason","http","state","age_s","tries_left","store"}`. `store` has the names of `cfg_service_state`. Without a connection, `url` is empty.

`POST /jenkins`: `{"url","user","token","time","cert"}`, at most [4096] bytes. `cert` is base64 of the DER form. `POST /jenkins/remove` has an empty object. A refusal has the code 400 and `{"error":"<code>"}` with the code of `enum connection_error`. The resource has its own buffer, which is erased after each request. The host check and the content type check of the panel apply.

The page shows for the storage: saved; being saved; not saved, the old connection comes back at the next start; full, start again and then save; wiped, start again before you enter a new one; cannot be read.

The buttons for a Jenkins state stay. The page says that the next poll replaces their value.

### 4.7 Failure behaviour

| Event | Behaviour |
|---|---|
| Jenkins is down | Third failure: source error on the ring. First good poll: the state again |
| Damaged record | Ignored, as if there is no connection. The page says "not set" |
| Power cut during a save | The old or the new connection |
| The area is full | The change is refused. The old connection stays. The page says "start again, then save" |
| A write to the flash fails later | Lumnal uses the new connection until the next start. The page says it (4.6) |
| No free TLS context or heap | The poll fails with `tls`. The push receiver goes on |
| Poll thread stops | "Stale" after the larger of 3 intervals and 5 min (exists) |

### 4.8 Resources

RAM for the poll: thread [8] KiB, second area 4 KB, two records of 2 KB (one for the thread, one in use), buffers about 1 KB, TLS session up to 30 KB from the shared heap. The larger input buffer also costs 2 KB for each push connection. The build check for the ESP32-C3 gets a limit of [20480] bytes of static RAM for `src/poll/` and the second area. The total with Wi-Fi is not known: the push receiver alone leaves about 30 KB after the values of spike 7.1, so **both together probably do not fit beside Wi-Fi**. The Wi-Fi plan must decide: one push worker, no push during a poll, or a smaller buffer. *(Note of 2026-12-26: this estimate was wrong. A build with the Wi-Fi libraries has room for both, see `docs/verification/reports/wifi-size-and-browser-trial.md`. The use at run time is still not known.)*

### 4.9 Start

`app_start` loads the settings, the identity and then the connection. Each area can need 4.8 s of erases, and the watchdog waits 8 s. So there is a pass of the main loop, which feeds the watchdog, before and after each area, as for the identity today.

## 5. Detailed implementation plan

### 5.1 Files

| File | Content |
|---|---|
| `sw/app/src/cfg/cfg_service.[ch]` | The first parameter of `init`, `get`, `set`, `wipe` and `state` becomes `enum cfg_area {CFG_SETTINGS, CFG_CONNECTION}`. All static data becomes an array. `cfg_service_step(now)` serves one area in each pass, in turn, so there is at most one write in a pass for both together. The second area exists only with `CONFIG_LUMNAL_POLL` |
| `sw/app/src/cfg/cfg_records.h` | `CFG_ID_CONNECTION = 200` |
| `sw/app/src/cfg/cfg_flash_zephyr.[ch]` | `cfg_flash_zephyr_open_connection` |
| `sw/app/src/poll/connection.[ch]` | Pure C: the record and its rules |
| `sw/app/src/poll/jenkins_body.[ch]` | Pure C: 4.3, the table |
| `sw/app/src/poll/poll_http.[ch]` | The request text, and the answer with `http_parser` |
| `sw/app/src/poll/poll_plan.[ch]` | Pure C: the times of 4.5 |
| `sw/app/src/poll/poll_clock.[ch]` | 4.4 |
| `sw/app/src/poll/poll_cert.[ch]` | Check of a certificate, name and last day, and the reason callback |
| `sw/app/src/poll/poll_client.[ch]` | One poll: lookup, sockets, TLS |
| `sw/app/src/poll/poll_thread.[ch]` | The thread, the stored connection, the last result |
| `sw/app/src/net/push_limit.[ch]` | Renamed to `net_limit.[ch]`, with one more place and the wrapper for `zsock_connect`. The suite, the mutant and `ci_sw.sh` follow the name |
| `sw/app/src/flow_thread.[ch]` | `flow_thread_poll`, `flow_thread_poll_result`, `flow_thread_poll_failed` |
| `sw/app/src/app_start.[ch]`, `main.c` | 4.9; start the thread |
| `sw/app/src/sim/sim_panel.c`, `sim_state.[ch]`, `panel.html` | 4.6 |
| `sw/app/Kconfig.lumnal`, `CMakeLists.txt`, `boards/*`, `poll_check.conf` | Options, partitions, build date |
| `sw/app/tests/`: `connection`, `jenkins_body`, `poll_http`, `poll_plan`, `poll_clock`, `poll_cert`, `poll_client`, `poll_thread`; changed: `cfg_service`, `cfg_flash`, `flow_thread`, `net_limit`, `app_start`, `sim_state` | Suites of section 6 |
| `sw/app/sim_tests/test_poll.py`, `fake_jenkins.py` | M8 to M16. The certificates are made by `openssl` in each run |
| `scripts/ci_sw.sh`, `ci_sim.sh`, `sim_target.sh` | Pure files at 100 % coverage; the RAM limit |

Partitions, ESP32-C3: `conn_partition` at `0x3c0000`, 32 KB; `flow_partition` moves to `0x3c8000`, 96 KB. No unit has data there. Simulation: `conn_partition` at `0x110000`, 32 KB.

### 5.2 Signatures

```c
/* connection.h */
struct connection {
	char url[241];      /* without '/' at the end */
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
	uint16_t path;      /* where the path starts in url */
	char user[65];
	char token[65];
	char time_server[65];
	uint16_t cert_len;
	uint8_t cert[1480];
};
/* 0, or a negative enum connection_error that names the field. Fills host, port and path. */
int connection_check(struct connection *c);
/* Fields that the user left empty: takes certificate and token from old by the rule of 4.1, or
 * gives -CONNECTION_TOKEN_AGAIN. */
int connection_keep(struct connection *c, const struct connection *old);
size_t connection_encode(const struct connection *c, uint8_t *to, size_t cap); /* 0: no room */
int connection_decode(struct connection *c, const uint8_t *from, size_t len);  /* 0, -EBADMSG */

/* jenkins_body.h: 0 and the name of the state, or -POLL_ANSWER or -POLL_NOT_A_JOB */
int jenkins_body_state(const char *body, size_t len, const char **state);

/* poll_http.h */
int poll_http_request(const struct connection *c, char *to, size_t cap); /* length or -ENOSPC */
void poll_http_begin(struct poll_http *p);
/* 0: more; 1: complete; a negative enum poll_reason. len 0: the server closed the connection. */
int poll_http_feed(struct poll_http *p, const uint8_t *data, size_t len);

/* poll_plan.h */
struct poll_plan {
	uint32_t start_ms;  /* of the last poll */
	uint32_t wait_ms;   /* after start_ms */
	uint8_t refused;    /* logins refused one after the other */
	bool polled;        /* start_ms is valid */
};
void poll_plan_connection(struct poll_plan *p, uint32_t now_ms); /* clears refused */
void poll_plan_flow(struct poll_plan *p, uint32_t now_ms);       /* does not */
void poll_plan_done(struct poll_plan *p, uint32_t start_ms, uint32_t interval_ms, enum poll_reason r);
/* 0: poll now; UINT32_MAX: stopped. */
uint32_t poll_plan_wait(const struct poll_plan *p, uint32_t now_ms);

/* poll_clock.h: 0 when there is a good time, or -POLL_TIME. again: the last poll had cert_date. */
int poll_clock_ready(const char *server, bool again, uint32_t limit_ms);

/* poll_cert.h */
struct poll_cert_info {
	char name[65];  /* common name, else the subject; only ' ' to '~', no '"' and '\\' */
	char until[11]; /* 2027-03-25 */
};
int poll_cert_check(const uint8_t *der, size_t len, struct poll_cert_info *to); /* 0, -EBADMSG */
enum poll_reason poll_cert_reason(uint32_t flags); /* order of 4.2 */

/* poll_client.h: one poll with the snapshot c. Only the poll thread. Zephyr keeps a pointer to the
 * certificate, so the function adds the credential CONFIG_LUMNAL_POLL_SEC_TAG at its start and
 * deletes it at its end. c must not change in that time. same: false ends the poll before the
 * login, with POLL_ABANDONED. again: the last poll had cert_date. */
struct poll_answer {
	const char *state;
	uint16_t http; /* 0: no status line */
};
enum poll_reason poll_client_run(const struct connection *c, bool again, bool (*same)(void),
				 struct poll_answer *to);

/* net_limit.h: as push_limit.h, and */
void net_limit_connect(uint32_t ms); /* for the next inner zsock_connect of this thread */
bool net_limit_connected(void);      /* that call succeeded */

/* poll_thread.h */
struct poll_info {
	char url[241], user[65], time_server[65];
	bool token;
	struct poll_cert_info cert;
	enum poll_reason reason;
	uint16_t http;
	char state[FLOW_TEXT_MAX + 1U];
	uint32_t age_ms;
	uint8_t tries_left;
};
int poll_thread_start(void);
int poll_thread_set(struct connection *c);   /* any thread: checks, keeps, stores. 0 or -enum */
int poll_thread_remove(void);                /* any thread: 0 or the error of cfg_service_wipe */
void poll_thread_info(struct poll_info *to);

/* flow_thread.h: the shortest interval of the src.jenkins nodes, 0: none; load: number of loads */
uint32_t flow_thread_poll(uint32_t *load);
/* To all src.jenkins nodes. state NULL: one failure. -EAGAIN: a load runs. -ENOENT: no node. */
int flow_thread_poll_result(const char *state, uint32_t start_ms);
/* All src.jenkins nodes show the source error at once. The same results. */
int flow_thread_poll_failed(void);

/* app_start.h */
struct app_flash {
	const struct cfg_flash *settings, *identity, *connection; /* NULL: not there */
};
int app_start(const struct app_flash *flash, bool watchdog, int *identity);
```

`enum poll_reason`: `POLL_NEVER` (0: no poll yet), `POLL_OK`, then the codes of 4.2 in the order of the table, and `POLL_ABANDONED`. `enum connection_error` from 1: `url`, `user`, `token`, `cert`, `time`, `token_again`, `cert_text` (`LMN1`), `full`, `wiped`, `locked`.

**Changes in the build of step 2** (no rule of section 4 changed): `jenkins_body_state` takes `const uint8_t *body`, as `poll_http` gives it. `poll_plan_connection` and `poll_plan_flow` have no `now_ms`, because all waits count from the start of the last poll. The largest record is 1919 bytes, not 1924. `enum connection_error` has the codes of the store at its end.

**Changes in the build of step 3** (no rule of section 4 changed):

- `poll_lookup.[ch]` is new. The time server and Jenkins use it for the lookup and for the check of the address.
- `sw/app/build_date.cmake` is new. It gives the date of the last commit, or `SOURCE_DATE_EPOCH`.
- Each question to the time server has its own socket. `sntp_simple_addr` is not used: a server that sends false answers without end holds it for ever.
- When the time limit below TLS ends a read, the TLS socket of Zephyr reports `EIO`. So the client looks at the time, not only at `errno`. A trial with a silent server found this.
- The TCP of Zephyr has the fixed limit `NET_SOCKETS_CONNECT_TIMEOUT` (3 s). It does not use `SO_SNDTIMEO`. A build check keeps it at 3 s or less.
- A certificate without any name is refused by Mbed TLS, so it cannot be stored.

Trial of step 3 on the PC, 2026-12-25: the files of the firmware in a small program, against TLS servers with OpenSSL 3. All 24 cases gave the expected reason, two polls each: six kinds of certificate and cipher; another authority, wrong name, expired; five kinds of time server; codes 401, 404 and 302; no answer at each step; alerts without end, slow answer, headers without end, cut answer. In the wrong certificate cases, the server got no byte of the request. The server behind the redirect got no connection. The simulation tests M8 to M15 repeat this in step 4.

**Changes in the build of step 4** (no rule of section 4 changed):

- `GET /jenkins`, `POST /jenkins` and `POST /jenkins/remove` (4.6) come in this step, not in step 5, because the simulation tests need them. Their JSON is in `sim_jenkins.[ch]`, not in `sim_state.[ch]`. The form on the page stays in step 5. One more code of refusal, `body`: the text is not the expected JSON.
- `poll_thread_start` has no result, because nothing in it can fail. It starts before the panel.
- The thread looks for another connection or flow each 200 ms.
- `cert_text` can also come from the mark `LMN1` in another field of the record.

Measurement for A2, 2026-12-25, on the PC: a poll of a server with RSA 4096 and the chain of 5.4 KB, while two push connections were open or made again and again. The highest use of the TLS heap was 48 280 of 72 000 bytes (`MBEDTLS_MEMORY_DEBUG`, 4 runs with 10 to 13 polls each). The build for the measurement is not in the repository. The code takes no time in the simulation, so handshakes that overlap on the device can use more. The estimate of about 63 000 bytes stays the value for the design.

M8 to M15 pass in the simulation with these limits:
- M8: the time of a change was measured one time, with an interval of 30 s.
- M11: the time servers of M9 also have the wrong answers without end.
- M12: the refused logins run 20 times faster, not 5 times.
- M15: eight polls together with messages from two senders.

**Changes in the build of step 5** (no rule of section 4 changed):

- The page asks for `/jenkins` one time per second, in turn with the frames. The panel has 8 connections, and a loop of its own for `/jenkins` used too many of them when three pages were open.
- "Remove" asks one more time, because a new connection is possible only after a new start.
- The page also refuses a file that is not one certificate, or that has more than 1480 bytes, before it sends anything.
- M16 takes the reasons and most states of the storage from the test, not from the firmware. A test compares their names with `sim_jenkins.c`.

**Result of step 6** (M17, Zephyr SDK 1.0.1, 2026-12-26):

| Static RAM on the ESP32-C3 | Bytes |
|---|---|
| `src/poll/`, with the stack of 8192 | 16 313 |
| The second area of the store | 4 036 |
| Together, of the limit of 20 480 | 20 349 |
| The complete image with the push receiver, `build-c3-push` | 213 296 |
| The complete image with the push receiver and the poll, `build-c3-poll` | 251 328 |

- The poll is in its limit, with 131 bytes left. A larger buffer needs a new decision about the limit.
- The poll adds 38 032 bytes to the image. That is more than the limit counts: 12 000 bytes are the larger TLS heap, and 5 568 bytes are larger TLS contexts of Zephyr.
- Section 4.8 estimates that the push receiver leaves about 30 KB beside Wi-Fi. So the poll and the push receiver do **not** fit together beside Wi-Fi with these sizes. This is a calculation: no image with Wi-Fi was built. The Wi-Fi plan must take one of the measures of section 4.8. *(Note of 2026-12-26: this estimate was wrong. A build with the Wi-Fi libraries has room for both, see `docs/verification/reports/wifi-size-and-browser-trial.md`. The use at run time is still not known.)*
- One time by hand, the image with the poll ran for 40 s in QEMU. It started one time and read the empty areas for the settings and the connection. QEMU has no network, so it made no poll. The use of the stack and the time of a handshake on the ESP32-C3 are not measured.
- `poll_check.conf` is used together with `push_check.conf`.

**Result of step 7** (2026-12-26). Evidence: `docs/verification/reports/sw-poll-unit-and-simulation-tests.md`.

- M18 passed with Jenkins 2.580.3. Folders, pipelines and single sign-on were not run.
- Two agents reviewed the code (RV-052). Changed: locks for the TLS library, three points in the reading of the answer, the time after a change, the wait after a lost login, and tests.
- The locks add 240 bytes to the image with the push receiver and 256 bytes to the image with both: 213 536 and 251 584 bytes. `src/poll/` stays at 16 313 bytes.

**Threads:** the record in RAM has one lock in `poll_thread.c`. The poll thread takes a copy at the start of a poll. `poll_thread_set` holds the lock while it replaces the record, gives it to `cfg_service_set`, and posts `unknown` to the Jenkins sources. A post that meets a load is not necessary, because a load starts with `unknown`. Order of locks: poll, then settings or flow. All buffers with the token or the `Authorization` line are erased after use.

Kconfig: `LUMNAL_POLL` (needs sockets with TLS, SNTP and `LUMNAL_PUSH` for `net_limit`), `LUMNAL_POLL_LOOPBACK`, `LUMNAL_POLL_SEC_TAG` [2], `LUMNAL_POLL_STACK` [8192], `LUMNAL_POLL_PRIORITY` (one below the push workers). TLS additions: `ECDHE_RSA_WITH_AES_128_GCM_SHA256`, `MBEDTLS_HAVE_TIME_DATE`, `MBEDTLS_SSL_SERVER_NAME_INDICATION`, `MBEDTLS_SSL_MAX_FRAGMENT_LENGTH`, `NET_SOCKETS_TLS_CERT_VERIFY_CALLBACK`, `SNTP`. `PSA_WANT_ALG_SHA_384`, `PSA_WANT_ALG_SHA_512`, `PSA_WANT_ECC_SECP_R1_384` and the AES-256 suites for RSA and ECDSA (T10). `MBEDTLS_SSL_IN_CONTENT_LEN` [6144], TLS heap [72000]. The listener of the push receiver gets `TLS_CIPHERSUITE_LIST` with its one suite, so it does not change.

### 5.3 Order of work

1. `cfg_service` with two areas; all its old tests pass without a change of their expectations.
2. The pure files, each with its suite.
3. `net_limit`, `poll_clock`, `poll_cert`, `poll_client`.
4. `flow_thread`, `poll_thread`, start; measure the TLS heap (A2).
5. The page. Render it at 1100, 390 and 320 px and look at it.
6. ESP32-C3 build check with the RAM limit.
7. The real Jenkins of the trials against the finished firmware, documents, evidence, compliance.

## 6. Test and verification plan

| # | Level | Test | Pass |
|---|---|---|---|
| M1 | Unit | `cfg_service`: old suite; two areas that change in the same pass; a cut at each write | One write in a pass; each area old or new |
| M2 | Unit + fuzz | `connection`: each rule at and over its limit; token rule for host, port, user and certificate; damaged records; `%252F` stays; 10 000 changed inputs | As 4.1; no sanitizer report |
| M3 | Unit + fuzz | `jenkins_body`: the answers J1 to J4 word for word; the table; depth; missing and double members; 10 000 changed inputs | As 4.3 |
| M4 | Unit + fuzz | `poll_http`: three kinds of length, one byte at a time, limits, 1xx, 3xx, 401, 403, 404 with 85 KB, 503 | As 4.2 and 4.3 |
| M5 | Unit | `poll_plan`: intervals 10 s, 30 s and 3600 s; failures; three refused logins; a change of flow and of connection in that time; clock near 2^32 ms | Third failure at most 11 min after the first. No fourth login |
| M6 | Unit | `poll_clock` with a false SNTP: old, too new, no answer, one lost answer, only wrong answers; again after 24 h and after `cert_date` | As 4.4 |
| M6b | Unit | `poll_cert`: authority, self-issued, neither, not a certificate, all flags | As 4.1 and 4.2 |
| M6c | Unit | `net_limit`: connect without an answer, refused, good; other threads have no limit | As 4.2 |
| M6d | Unit | Refused addresses: own address with `own_ipv4` set, loopback with the option off, link-local, multicast | As SW-014 |
| M7 | Unit | `flow_thread`: result, failure and error at once: with no node, two nodes, during a load, after a load | As 5.2; the error shows directly after a load |
| M7a | Unit | `poll_thread` with a false client: change, removal and load of a flow during a poll; 401 after each of them; full, wiped and locked store; start with a stored record | An old result is thrown away and does not count; a 401 after a load counts; refused records change nothing |
| M7c | Unit | `poll_client` with false sockets: two certificates of different length after each other; a change just before the login; an error at each step; all buffers after the end | Right credential each time; no byte of the login is sent; credential deleted; buffers are zero |
| M7d | Unit | `sim_state`: the JSON of 4.6 with the longest fields; each error code; bodies that are too long or not JSON | As 4.6; the buffer is zero |
| M7b | Unit | `app_start`: one, two and three areas that need an erase | The watchdog is fed before and after each |
| M8 | Simulation | All results of Jenkins against an own TLS server with the answers of J1 to J6 | Right colour within the interval + [20] s (SYS-007) |
| M9 | Simulation | RSA and P-256, P-384, SHA-512, self-signed, IP address, chain of 5.4 KB; and each wrong case of T4 and T11, no time, a chain that is too long | Connects, or the reason of 4.2. No login leaves Lumnal in a wrong case: the server records what it gets |
| M10 | Simulation | A redirect to another server; `169.254.1.1` | No connection to it, no login sent |
| M11 | Simulation | No answer to TCP; server silent at each step, slow answer, endless answer, flood of alerts; endless wrong time answers | Poll ends within 20 s; pushes arrive within 1 s at the same time |
| M12 | Simulation | Three failures and a return, 5 times faster; three refused logins, also with a change of the flow after the first, second and third | Source error, then the state (SYS-010). No "stale" between, and exactly three logins at the server |
| M13 | Simulation | New start with the same flash file; remove; change and remove during each step of a slow poll, and during a late 401 | The connection stays; is gone; no result and no login of the old one after the change |
| M14 | Simulation | Search for the token in the log and in all answers of the panel. Search in the flash file after remove and one new start | Never found |
| M15 | Simulation | Two push connections and one poll with RSA 4096 at the same time, again and again | All succeed; highest use of the TLS heap in the report |
| M16 | Browser | The page: save, wrong file, file with a private key, each reason text, storage states, no token in the page after a new load | As 4.6 |
| M17 | Target | Both ESP32-C3 builds | RAM limit; no poll code in the image of the device; `CONFIG_LUMNAL_POLL_LOOPBACK` is not in any of them |
| M18 | By hand | Jenkins 2.580.3: J1 to J6 with the finished firmware | Report. Folders, pipelines and single sign-on: not run (A3) |

Mutants (each must be killed): token kept for another host, or another certificate; no check of the address; result of an old connection accepted; no error after a load while the polls are stopped; fourth login after three refusals; time before the build accepted; redirect followed as a good answer.

## 7. Risks and open questions

- RISK-070: the login goes to a wrong server. RISK-071: polls lock the account of the user. Both are drafts in the risk register.
- RV-052: a flow of the user with four Jenkins nodes can fill the queue of the flow engine when the polls stop. Plan 31 must solve this. A change in the microseconds between the last check and the send does not stop the login.
- The simulation cannot show time, memory and lookup of the ESP32-C3 (A1, A2, 4.8).
- `MBEDTLS_HAVE_TIME_DATE` is for the complete library. The push receiver does not check client certificates, so it does not change. M15 and the old tests show it.

The owner answered "Jenkins plan ok" (D117). So the recommendations apply:
- Q1: After three refused logins, Lumnal stops until you save again. Recommendation: yes. It changes the approved text of SYS-006.
- Q2: First version: one job, one certificate of at most [1480] bytes. Recommendation: yes. The authority with RSA 4096 of the trial has 1373 bytes.
- Q3: After "Remove", a new connection is possible only after a new start. Recommendation: yes. The other way is an erase during operation, which SW-024 forbids.
- Q4: The guide tells the user to make a Jenkins user that can only read. Lumnal cannot check it.

## 8. Rollout / rollback and traceability

New: SW-028, SW-029, ADR-0046, RISK-070, RISK-071, TC-387, TC-388. Changed: SYS-006, SYS-007, SYS-030, SYS-031, SW-014, SW-024, SW-025 (amendments), TC-006, TC-007, TC-010, TC-030, TC-031, TC-358. Rollback: `CONFIG_LUMNAL_POLL=n` removes the poll. The layout of the flash can stay.
