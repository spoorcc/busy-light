# 31 -- Jenkins build status on the ring: push and poll (design doc)

- **Status:** Draft. Design only: no code, no requirement changed, nothing approved. The owner decides the open points in section 7 and approves the requirement amendments.
- **Date:** 2026-12-19  **Owner:** Ben Spoor
- **Area:** sw (`sw/app/src`, new status core and adapters), docs (how-to `connect-jenkins.md` stays "not available yet" until approval)
- **Requirements addressed:** NEED-005, NEED-006, SYS-003, SYS-004, SYS-005, SYS-006, SYS-007, SYS-010, SYS-031, SYS-034 (SYS-003 to SYS-007 Approved 2026-12-19; SYS-010, SYS-031, SYS-034 Draft)
- **Decision records:** ADR-0002 (platform, Accepted), ADR-0005 (mapping model, Accepted, option A), ADR-0008 (transport, Accepted, option C), ADR-0041 (ports and adapters, Proposed). This plan works inside them; section 7 lists the points that would change one.
- **EGM review record:** not run. The owner did not ask for goldfish subagents in this session.
- **Deliverables on approval:** the status core and its host tests, the two adapters, the Jenkins preset, and the bench steps in section 6.

## 1. Problem definition

Lumnal shows a Jenkins build state on its ring. The first release has two ways to get the state:

- **Push:** Jenkins sends a status event to the device (SYS-003 to SYS-005). Faster; a step is added to the Jenkins job.
- **Poll:** the device asks the Jenkins JSON API at a set interval (SYS-006, SYS-007). No change to the job; the device must reach Jenkins.

Both must give the same states: running, success, unstable, failed, aborted, and the error indication when the source does not answer (SYS-010). The how-to page (`docs/site/how-to/connect-jenkins.md`) asks the user to choose one per job.

Out of scope: the setup and Wi-Fi provisioning (plan 29, ADR-0006), the web interface layout (SYS-014), the operator button (SYS-017), other sources than Jenkins, and the hardware.

## 2. Constraints and assumptions

- **Transport (ADR-0008, C):** outside the provisioning access point the device accepts push events only over TLS, with a key pair it creates itself, pinned by fingerprint (SYS-034). Plain HTTP exists only inside the access point.
- **Clock (SYS-031):** the device gets the time from a network time server and does not accept an HTTPS server certificate while it has no valid time. This is stated for outgoing connections. The device has no clock at boot.
- **Mapping (ADR-0005, A):** one pure mapper turns the received text into `{kind, state, level}`. Limits: 8 KiB per answer, nesting 32, path 64 characters, at most 16 table rows. Jenkins `building` is a boolean and `result` is null while a build runs, so the Jenkins preset uses a two-step rule (ADR-0005 item 6).
- **Platform (ADR-0002):** ESP32-C3 with Zephyr; TLS through PSA crypto (Mbed TLS 4.1.1). RAM for a TLS server and client is not measured (spike 7.1 open).
- **Ports (ADR-0041):** the core owns its ports, named by role. Adapters implement them. The core has no Zephyr header.
- **Rule 1 (CLAUDE.md):** no `sw/` change until the requirements are Approved. This plan is the design the owner reviews before that.
- **Assumption:** the Jenkins controller has the JSON API enabled and the user can create an API token. Whether the controller serves HTTPS, and with which certificate, is not known (section 7, Q1).

## 3. Alternatives considered

| Option | For | Against |
|--------|-----|---------|
| A. Push only | No outgoing TLS, so no clock and no trust of Jenkins; the device is the server, whose key is already decided (ADR-0008) | The device runs a TLS server (RAM open). A step in every job. Nothing works without a Jenkins step |
| B. Poll only | No change to Jenkins jobs; the controller's own certificate is the only trust question | The device needs a clock before the first poll (SYS-031), a trust decision for the Jenkins certificate, and a TLS client. Latency is the poll interval |
| C. Both, one core (recommended) | Both requirements are met by one mapper, one state model and one set of tests; a user picks the mode per job (how-to) | Two adapters to build and test; the order of delivery matters (section 8) |
| D. A relay (a broker or cloud service) between Jenkins and the device | Jenkins needs only a plain notification | A cloud service in the path; the device must still reach it over TLS and a clock is needed; conflicts with the local-network design. Rejected |

Recommendation: **C**, delivered in the order of section 8. The push adapter comes first because its transport is already decided (ADR-0008) and it has no clock or outgoing trust question. The poll adapter follows after the owner decides Q1 and Q2.

## 4. Technical plan

Components, in the layers of ADR-0041.

- **Status core (pure C, no OS calls):** the state model, the mapper of ADR-0005, the restricted JSON-pointer extractor, the poll scheduler and the failure counter. It runs on the PC.
- **Status ports (owned by the core):**
  - `status_input`: the core receives a push event (token, body) and a sink for the adapter to call.
  - `status_fetch`: the core asks for one source answer (URL, token, timeout) and gets text or an error.
  - `status_clock`: the core asks whether the time is valid. It is part of the device services port; whether that port splits is open in plan 30 section 7.
  - `status_store`: persisted source configuration (SYS-015, SYS-019), through the store that power cap already uses.
- **Adapters (Zephyr):** the HTTPS server for push (token check, size and rate limits before the body is parsed); the HTTPS client for poll; the SNTP client for the clock. Each is thin: it translates device calls into port calls and does no mapping.
- **Output:** the state goes to the LED output through `led_out` only, the single choke point of the light path (`scripts/check_led_choke_point.py`). The error indication (SYS-010) is a state of the same output.
- **Failure contract (as in ADR-0041 for the power cap):** a rejected or malformed push changes nothing (SYS-004, SYS-005). Three failed polls show the error indication (SYS-010). Without a valid clock, no HTTPS poll runs and the error indication shows.

## 5. Detailed implementation plan

Written after the owner's answers to section 7. Proposed paths and signatures, not yet code:

1. `sw/app/src/core/status_state.h`: `enum status_state { STATUS_RUNNING, STATUS_SUCCESS, STATUS_UNSTABLE, STATUS_FAILED, STATUS_ABORTED, STATUS_UNKNOWN, STATUS_ERROR };`
2. `sw/app/src/adapters/status_json.c/.h` (moved from `core/` on 2026-12-20: JSON is wire format, outside the hexagon core): `int status_json_extract(const char *text, size_t len, const char *pointer, struct status_value *out)`; a value is text, number, boolean or null. Limits as ADR-0005 item 3. Returns `-EINVAL` on any limit breach.
3. `sw/app/src/adapters/status_mapper.c/.h` (moved from `core/` on 2026-12-20; the mapping now runs in `adapters/status_source.c`): `int status_map(const struct status_rule *rule, const char *text, size_t len, struct status_result *out)`; `out->kind` is `STATUS_KIND_STATE`, `STATUS_KIND_LEVEL` or `STATUS_KIND_NONE`. Jenkins preset: `status_rule_jenkins(struct status_rule *out)` with the `?tree=building,result` filter.
4. `sw/app/src/core/status_poll.c/.h`: `struct status_poll`; `void status_poll_result(struct status_poll *p, bool ok)`; `bool status_poll_in_error(const struct status_poll *p)` (true after 3 failures, SYS-010).
5. `sw/app/src/ports/status_input.h`, `status_fetch.h`: port structs in the style of `supply_state.h` (function pointers with `void *user`).
6. `sw/app/src/app/status_app.c/.h`: `int status_app_init(struct status_app *a, const struct status_ports *p, const struct status_config *cfg)`; `void status_app_pass(struct status_app *a)` called from the existing loop; `int status_app_push(struct status_app *a, const char *token, const char *body, size_t len)`.
7. Adapters: `sw/app/src/status_zephyr.c` (HTTPS server, HTTPS client, SNTP), behind the ports only. Kconfig: `CONFIG_LUMNAL_STATUS_*` for the interval default (SYS-006), the timeout, and the rate limit. Candidate options in `prj.conf`: TLS, HTTP server and client, SNTP; exact set after the RAM measurement.
8. Tests (section 6): `sw/app/tests/status_core/`, `sw/app/tests/status_app/`, `sw/app/tests/status_fuzz/`.

Interfaces are not final until the adapter spike (section 8 step 0) shows the RAM and the library calls.

## 6. Test and verification plan

Each test cites the test case it implements. Existing cases: TC-003 (push input), TC-004 (push authentication), TC-005 (push robustness), TC-006 (REST polling), TC-007 (Jenkins preset) in `docs/verification/test-cases-system.md`.

| Check | Where | Covers |
|-------|-------|--------|
| Mapper: each Jenkins state, unknown value, null `result` while running, NaN, inverted range | host, `status_core` | TC-007; ADR-0005 items 4 to 6 |
| JSON limits: depth 33, path 65 characters, answer 8 KiB + 1 | host | ADR-0005 item 3; SYS-005 |
| Push: missing, wrong and short token rejected with 401, no state change | host, `status_app` (fake ports) | TC-004 |
| Push: oversize body, malformed JSON, rate above limit: no reset, no change | host, `status_fuzz` with at least 10 000 requests | TC-005 |
| Poll: interval within 10 %, configured field extracted, 3 failures show the error, recovery after one success | host, fake clock | TC-006; SYS-010 |
| No HTTPS poll without a valid clock; error shown | host, fake clock port | SYS-031 |
| Ring latency of a push: 95 % within 1 s | bench, real ring and a Jenkins host | TC-003 |
| End to end with a real Jenkins: running, success, unstable, failed, aborted within one poll interval | bench | TC-007 |
| TLS server and client RAM and flash margin | bench (spike) | SYS-026, SYS-029 |

Not verified by any host test: the real TLS handshake, the certificate pinning on the device, the RAM, the Wi-Fi link, the SNTP reply, and the Jenkins job step. These are bench steps and are reported as not run until they are.

## 7. Risks and open questions

Decided by the owner on 2026-12-19: "Accept the Q1 to Q7 recommendations". The answers below are the owner's decisions. The plan stays Draft, and no requirement changes status: the SYS-003 amendment (Q4) and the how-to wording (Q5) still need the owner's approval of the text (CLAUDE.md rule 1).

- **Q1. How does the device trust the Jenkins controller's certificate for polling?**
  (a) HTTPS with the controller's fingerprint entered by the user, compared as in ADR-0008 item 3. **Recommended.** Works with self-signed and internal CA certificates. (b) HTTPS with the public CA store only: simple, but fails for most internal Jenkins servers. (c) Plain HTTP with the SYS-007 warning: the API token crosses the LAN in clear text, which is the case ADR-0008 C rejects for the device itself. Not recommended.
  **Answer (owner accepted, 2026-12-19): (a).** The user enters the controller's SHA-256 fingerprint once in the web interface; the device pins it and shows the fingerprint on the status page so the user can compare it. A changed fingerprint stops the poll and shows the error indication (R4).
- **Q2. What happens before the device has a valid time?** (a) Poll does not run until SNTP succeeds; the error indication shows until then. **Recommended.** (b) Accept the controller certificate without a time check: contradicts SYS-031 as written.
  **Answer (owner accepted, 2026-12-19): (a).** No poll and no HTTPS connection until SNTP sets a valid time; the error indication shows meanwhile. Push still works without a clock, because the device's own certificate has fixed dates (ADR-0008 item 1).
- **Q3. Which mode is delivered first?** Push first (recommended, section 3). Or poll first, if no Jenkins job step is wanted for the first user.
  **Answer (owner accepted, 2026-12-19): push first**, then poll (section 8, steps 2 and 3).
- **Q4. SYS-003 says "HTTP POST".** ADR-0008 C requires TLS on the LAN. Proposed amendment: "HTTPS POST at the documented endpoint; plain HTTP only in the provisioning access point." The owner approves the amendment with the requirement (CLAUDE.md rule 1).
  **Answer (owner accepted, 2026-12-19): adopt the proposed wording,** and list SYS-003 as amended in the owner's approval text. Not applied to the requirement until the owner approves it.
- **Q5. The Jenkins job step for push.** The how-to already describes a step added to the job. The owner accepts a small `curl` step that sends the neutral body of ADR-0005 item 7 with the token from the job's credentials, not written into the job in clear text. Confirm the wording before the how-to is changed.
  **Answer (owner accepted, 2026-12-19): accept the step,** with the token read from the Jenkins credential store (the job's credentials binding), never typed into the job script. The how-to changes only after the owner confirms the wording.
- **Q6. Which SNTP server?** SYS-031 says "configurable". Default: the user's own router or a server the owner names. A public default is a choice of a third party; to be decided.
  **Answer (owner accepted, 2026-12-19): no built-in public server.** The setup page asks for a time server, defaulting to the router's address that the device gets by DHCP. If the router offers no time service, the user enters a server; the owner names the fallback before approval.
- **Q7. Ports and paths.** The push endpoint's TCP port and path, and whether the device answers on the access-point interface as well. Not decided here.
  **Answer (owner accepted, 2026-12-19): TCP 443 on the LAN interface only, at path `/lumnal/v1/status`** (the path is fixed, so the Jenkins step can be copied from the manual). The access-point interface serves only the setup pages on plain HTTP (ADR-0008 item 5), not the push endpoint. Port 80 on the LAN is closed or redirects without data.

Risks:

- **R1. RAM for TLS.** A TLS server and client may not fit the ESP32-C3 margin with Wi-Fi on. Mitigation: the bench spike in section 8 step 0 comes before any adapter code; if it fails, the owner chooses between a smaller stack and fewer features, as in ADR-0008's fallback D.
- **R2. Entropy for the device key.** ADR-0008 item 2 notes the generator gets extra entropy only while Wi-Fi is on. The key is created only after that is shown.
- **R3. Cheap denial of service.** An open LAN endpoint can be flooded. Mitigation: size limit, rate limit and a token check before parsing (SYS-004, SYS-005).
- **R4. Jenkins certificate changes.** A renewed controller certificate breaks a fingerprint pin. The error indication shows; the user re-enters the fingerprint. Stated in the manual.
- **R5. Two sources of the same state.** A job that pushes and a device that polls can show different states for a moment. Mitigation: the newer event wins; the poll interval bounds the delay.

## 8. Rollout / rollback and traceability

Order of delivery, each step gated by an approved requirement and a passing test:

0. **Spike (no product code):** RAM and flash of the TLS server and client on the ESP32-C3 with Wi-Fi on, written up in plan 32 (`docs/plans/32-spike-jenkins-tls-ram.md`). Result in `docs/verification/reports/spike-32-tls-ram.md`. Gate for steps 2 and 3.
1. **Status core (host only):** the state model, mapper, JSON extractor and poll interval, with the tests of section 6. Gates: SYS-006 and SYS-007 (Approved 2026-12-19) and ADR-0005 (Accepted). The failed-poll counter (SYS-010) and the unknown state (SYS-008) are not in this step: both are Draft, and CLAUDE.md rule 1 blocks coding them until they are approved. The first version of this plan named only SYS-007 and ADR-0005; that was incomplete.
2. **Push adapter (host part done 2026-12-19: `adapters/status_push` (moved from `core/` on 2026-12-20), handler and 10 000-request run; Zephyr side blocked by spike 32):** HTTPS server, token check, limits, fuzz test. Needs SYS-003 (amended, Q4), SYS-004, SYS-005 approved; ADR-0008 already Accepted.
3. **Poll adapter (host part done 2026-12-19: `app/status_app` over `ports/status_fetch.h`; Zephyr side blocked by SYS-031 and the spike):** SNTP, HTTPS client, Jenkins preset. Needs SYS-006, SYS-007, SYS-031 approved and Q1 and Q2 decided.
4. **Documentation:** the how-to loses its "Not available yet" note only after the bench end-to-end test (TC-007) has run and recorded a result.

Rollback: each adapter is a separate build option (`CONFIG_LUMNAL_STATUS_PUSH`, `CONFIG_LUMNAL_STATUS_POLL`). Turning one off leaves the core and the other adapter unchanged.

Traceability: requirements SYS-003 to SYS-007, SYS-010, SYS-031, SYS-034 (Draft); needs NEED-005, NEED-006; decisions ADR-0002, ADR-0005, ADR-0008, ADR-0041; tests TC-003 to TC-007. Run `python3 -I scripts/check_traceability.py` after this document changes.

Approval: the owner approves this plan, the requirement amendments and each step. This plan changes no requirement and no ADR status.
