# 39 -- Wi-Fi, setup and the web interface (design doc)

- **Status:** Approved by the owner on 2026-12-26 (D123, revision 4)
- **Date:** 2026-12-26  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** sw
- **Requirements addressed:** see section 8
- **EGM review record:** RV-053. **Decision records:** ADR-0047, ADR-0048, ADR-0049, ADR-0039
- **Owner decisions:** D118 to D123 (`docs/journal/2026-12-26-wifi-plan-owner-answers.md`)

## 1. Problem definition

Lumnal can receive a status (plan 36) and ask Jenkins for it (plan 38), but only in the PC simulation. The device cannot join a network, a user cannot set it up, and there is no page to change it.

This plan gives the firmware:

1. a setup network with a setup page on a phone, and the join to the Wi-Fi network of the user;
2. a web interface with a password: status, light, messages, Jenkins, device;
3. the button: light off and on, setup again, factory reset;
4. an image for the ESP32-C3 with all of this, which CI builds and measures.

**No development board is available yet.** The owner ordered an ESP32-C3-DEVKITM-1-N4X, expected on 2026-12-31 (D122). Until it is here, all behaviour is tested in the PC simulation with a simulated radio. The Wi-Fi code for the chip is compiled and its size is measured, but it does not run anywhere. It stays off in the image of the device (section 4.10) until a board gave the measurements of section 6.4.

**Out of scope, each with its own plan:**
- User flows: store, import, export, and a change of the states and colours in a flow (plan 31). The web interface selects one of the predefined flows. So SYS-015 is met only in part.
- Firmware update through the web interface (SYS-029), secure boot and flash encryption (SYS-043).
- WPA2-Enterprise (SYS-036). A trial of 2026-12-26 found that Espressif's code for it does not compile together with our certificate dates. Not analysed.
- A device certificate of the user (SYS-035). Teams (SYS-055). The LED driver of the board (ADR-0004).

## 2. Constraints and assumptions

- C1: All flash erases happen before the main loop, and one pass writes at most 64 bytes (SW-024).
- C2: No heap in our code. The Wi-Fi library and the TLS library have their own.
- C3: One request at a time (D120). A browser must work with that.
- C4: The Wi-Fi driver of Zephyr v4.5.0 has one network interface for the station and one for the access point, accepts 5 clients, and follows the channel of the router when both run (one radio).
- C5: The random generator of the chip is good only while the radio runs (ADR-0008 item 2). The PSA library asks the generator again for each number (`MBEDTLS_PSA_CRYPTO_EXTERNAL_RNG`), so a number from before the radio has no effect on later ones.

- A1 (**not verified**): the measured static RAM is enough at run time, with the 51 200 bytes that Zephyr reserves for the Wi-Fi library.
- A2 (**not verified**): a TLS handshake on the ESP32-C3 takes at most [1] s, and the password hash of 4.6 at most [1.5] s.
- A3 (**not verified**): the station can test a join while the phone stays on the setup network. Section 4.3 works when the phone loses it.
- A4 (**not verified**): phones open the setup page without help. The address on the label is the fallback (ADR-0006).

Trials on the PC, 2026-12-26. Configurations, commands and scripts: `docs/verification/reports/wifi-size-and-browser-trial.md`.

**Static RAM.** The firmware at 2f45720 with the Wi-Fi driver, the real Espressif libraries (checksums of the Zephyr module), DHCP, name lookup and mDNS, for `esp32c3_devkitm`. The limit of the linker is 378 640 bytes, for code in RAM and data together. Nothing was run.

| Image | Bytes | Free |
|---|---|---|
| Station only | 224 496 | 154 144 |
| Station and access point | 228 384 | 150 256 |
| Station, push receiver | 322 304 | 56 336 |
| Station, push receiver, poll | 360 368 | 18 272 |
| All: also the access point and its DHCP server | 364 272 | 14 368 |
| All, with one push worker and a TLS heap of 60 000 | 342 640 | 36 000 |
| The same, with WPA3, the password hash, a dynamic host name and larger network tables | 346 448 | **32 192** |

So plan 38 was wrong: it estimated that push and poll do not fit together beside Wi-Fi. They do, with little room. Flash: 873 492 bytes with everything, of 1 376 256 (75 % of a slot).

**A browser and a server with one connection at a time.** Chromium, a certificate that signed itself, a page of 30 KB and five requests after it. The handshake had an extra delay.

| Server | Delay | Page | Five requests | Handshakes |
|---|---|---|---|---|
| Closes after each answer | 1 s | 2.0 s | 10.0 s | 12 |
| Keeps the connection for more requests | 1 s | 2.0 s | below 0.1 s | 2 |

Chromium makes one extra connection and drops it. Not tried: Safari, Firefox, a phone, a real person who accepts the warning.

## 3. Alternatives considered

**Web server (ADR-0047):** (a) our own worker of the push receiver also serves the pages; (b) the HTTP server of Zephyr beside it; (c) the HTTP server of Zephyr for everything. **Choice: a.** Option b needs a second TLS connection and stack; option c was blocked by half a request in the trial of plan 36.

**Login (ADR-0048):** (a) a session cookie after a login form; (b) HTTP Basic. **Choice: a.** With b, the browser sends the password with each request, there is no logout, and SW-018 needs a CSRF token in a session.

**Radio in the tests:** (a) our own interface `wifi_port` with a simulated radio; (b) the Wi-Fi of the PC through Zephyr's `native_sim` driver, which has no access point; (c) wait for a board. **Choice: a.**

**The unit passphrase (ADR-0049):** (a) two copies, in the areas of the identity and of the settings; (b) an area of its own, as ADR-0006 item 4 says; (c) one copy with the identity. **Choice: a.** Area b takes 32 KB of the flash that is kept for flows, and has one copy only. With c, damage of the area makes the label useless.

**Do nothing:** the device is of no use outside a PC.

## 4. Technical plan

### 4.1 Parts

```mermaid
flowchart LR
  radio[wifi_port: chip or simulation] <--> wt[wifi_thread and wifi_plan]
  btn[button] --> wt
  wt -->|online, address| srv[net_server: one worker]
  wt --> dns[captive_dns]
  srv --> push[push_http]
  srv --> web[web_api]
  web --> login[web_login]
  web --> cfg[cfg_service]
  web --> flow[flow_thread]
  web --> poll[poll_thread]
  wt -->|pattern| mux[frame_mux]
```

*Figure: the new parts and the parts that they use. Threads: the main loop, the flow thread, one server worker, the poll thread, and the new Wi-Fi thread.*

No network thread touches the LEDs or the watchdog. The Wi-Fi thread gives only the device pattern and the off state to `frame_mux`.

### 4.2 States of the Wi-Fi thread

`wifi_plan` is pure C: it takes an event and the time, and gives a new state and one action. "Configured" means that the settings have **both** a web password and a network.

| State | Ring (4.8) | Radio | Leaves when |
|---|---|---|---|
| `W_IDLE` | not set up; after a flash fault: connection lost | off | Button 5 s: `W_SETUP`. Not after a flash fault |
| `W_SETUP` | setup, or setup failed | Access point | Form: `W_TRY`. [10] min after the last form, button press or start of the state: `W_IDLE` |
| `W_TRY` | connecting | Access point and station | Address: `W_SAVE`. Refused, not found or [30] s: `W_SETUP` with the reason |
| `W_SAVE` | connecting | Access point and station | Saved: `W_DONE`, or `W_LOST` when the link was lost during the save, or `W_ONLINE` when the network has 192.168.4.x. Not saved, or [10] s: `W_SETUP` with the reason "not saved" |
| `W_DONE` | ready | Access point and station | The page says "Done", or [5] min: `W_ONLINE`. Link lost: `W_LOST` |
| `W_JOIN` | connecting; after a loss the ring of `W_LOST` | Station | Address: `W_ONLINE`. Failure or [30] s: `W_LOST` |
| `W_ONLINE` | flow | Station | Link or address lost: `W_LOST`. Change from the web interface: `W_CHANGE` |
| `W_LOST` | flow; from [30] s after the loss: connection lost | Station | The wait is over: `W_JOIN`. Waits: 1, 2, 5, 10, 30, 60 s, then each 60 s |
| `W_CHANGE` | connecting | Station | The new network gives an address: `W_CHANGE_SAVE`. Failure or [30] s: `W_JOIN` with the old network and the reason |
| `W_CHANGE_SAVE` | connecting | Station | Saved: `W_ONLINE`, or `W_LOST` when the link was lost during the save. Not saved, or [10] s: `W_JOIN` with the old network and the reason |

An input that is not in a row has no effect in that state, but the plan always remembers a lost link and a join. A join without an address in time gives the reason "no address"; no join in time gives "time over". A change of the network that arrives in another state than `W_ONLINE` gets 409. A button press of 5 s in `W_TRY`, `W_SAVE` or `W_DONE` does nothing.

- **Start:** "empty" gives `W_SETUP`, "configured" gives `W_JOIN`, "fault" gives `W_IDLE` for ever. A fault is: the settings are locked or unclean, or the record of the network or the password exists with a wrong version or length, or a reset could not finish (`reset_complete` did not give 0). Only a factory reset helps then.
- A configured device **never** opens the setup network by itself, also not after a wrong password or a flash fault: someone near could force that with a false router.
- Nothing is saved before a successful join (ADR-0039). Web password, network and key of the marks go into the settings with `cfg_service_set_all`: all or none. A change of the password and of the network use it also. After "not saved", the Wi-Fi thread puts the old records back (in setup: removes them) before it leaves the state, so that a later save cannot write a refused network. `CFG_FULL` after an accepted change counts as saved.
- `W_LOST` does not stop the light. The flow shows "stale" by its own rules (SYS-010).
- The poll thread runs only in `W_ONLINE`. The server runs in setup mode from `W_SETUP` to `W_DONE`, and in network mode in `W_ONLINE`.
- **Same addresses:** the network of the user can also use 192.168.4.x. Then the access point stops after the save, and the state is `W_ONLINE`. The page tells the user before the join what to do when the setup network disappears.

### 4.3 Setup

1. The name of the setup network is `Lumnal-XXXXXX`: the last six hex digits of the MAC address. The security is WPA2-PSK with the unit passphrase (SYS-013). The device has the address 192.168.4.1. DHCP gives one address, and names the device as the DNS server. When the client leaves, the port stops and starts the DHCP server, so that the next device gets the address. Without this, a laptop after a phone waits for a day. A second client is disconnected: the driver has a fixed limit of 5 and no `wifi_mgmt` call for this, so the port file uses `esp_wifi_deauth_sta` (ADR-0006 item 1 permits it).
2. `captive_dns` answers each question for an IPv4 address with 192.168.4.1. All other questions get an empty answer.
3. In setup mode, HTTP on port 80 serves the setup page. A `GET` for another path or host gets a 302 to `http://192.168.4.1/`, so that a phone shows the page.
4. The page has the three steps of plan 29: network, Wi-Fi password, web password. "Other network" takes a typed name, for a hidden network. A name with a zero byte is not shown. The device scans when it enters `W_SETUP`, before it starts the access point, and gives at most [16] networks, strongest first. "Search again" keeps the access point, but the phone can have no answer for some seconds.
5. The form goes to the device one time. The page asks for the state each [2] s and shows the result. When the phone lost the setup network, it joins again and sees the result, because `W_DONE` stays for 5 min, and `W_SETUP` keeps the reason. After that, the user finds the address by the name on the label.
6. The last screen shows the address `https://lumnal-xxxxxx.local`, the IP address and the fingerprint of the certificate, and tells the user to compare it with the warning of the browser (ADR-0008 item 3).

Security types: WPA2, WPA3, WPA2/WPA3 and open. The page warns for an open network. WEP and WPA (1) are shown as "not supported".

**Unit passphrase:** 16 characters of `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (32 characters without I, O, 0 and 1: 80 bits). The firmware makes it at the first start, with the device identity, and writes one line to the USB console: `label: Lumnal-XXXXXX <passphrase>`. After that it writes the line again only when the button is down for [3] s within [10] s after the start (ADR-0006 item 7). A press that begins in these 10 s never has another function, whatever its length. No other log line and no network answer has it.

### 4.4 Start

1. `app_start` loads the settings, completes a reset (4.7), and then loads the connection and the identity. It feeds the watchdog before and after each area and each step of a reset. **All erases are here**, before the main loop and before the current cap rises.
2. When one area has no passphrase and the other has it, the firmware writes it there also. When both have one and they differ, the one of the identity counts.
3. When the identity has no key or no passphrase, it starts the radio (a scan, which also fills the list of networks), waits for the end of the scan (at most [5] s, with passes of the main loop for the watchdog), and makes what is missing. The current cap stays at DEFAULT from the start of `app_start` to its end (`power_cap_zephyr_hold`): without this it rises after 0.6 s. This writes in blank flash and erases nothing.
4. Without a radio there is no new identity: no setup network, no receiver; the light works and the ring shows "connection lost". The next start tries again.
5. It starts the flows, the Wi-Fi thread, the poll thread and the server.

The certificate gets the name `lumnal-xxxxxx.local` as common name and as DNS name, from the MAC address like the setup network. Today it has a part of the key hash. An identity of an older firmware is made new: no unit exists in the field.

`CONFIG_LUMNAL_IDENTITY_ENTROPY` goes away: `identity_load` gets a function that starts the radio, and makes nothing when it fails.

### 4.5 One server worker

The worker of the push receiver becomes `net_server`. It has one connection at a time (D120). The mode decides the listener: port 80 without TLS on the address of the access point, or port 443 with TLS on the address of the station. There is never a listener without TLS on the network of the user.

**The address alone does not protect this:** Zephyr accepts a packet for each own address on each interface (`ipv4.c`), so someone in the network of the user could reach 192.168.4.1 through the station. So the sockets for port 80 and for DNS have `SO_BINDTODEVICE` with the interface of the access point, and drop a client that is not in 192.168.4.0/24. In `W_TRY`, `W_SAVE` and `W_DONE` a new form gets 409.

Only the worker opens and closes sockets. Another thread stores the wanted mode; the worker sees it at most [5] s later, after the connection of that moment.

Limits of a connection:

| Limit | Value |
|---|---|
| TLS handshake | 2 s (as now) |
| First byte of the first request | [1] s |
| All requests after the handshake | 3 s, so 5 s in total (SW-026) |
| Wait for a next request | [300] ms. Only after a page or an answer of the web interface. A push still closes |
| Headers; body of a push; body of the web interface | 2048; 1024; 4096 bytes (the certificate of plan 38) |

`http_request` reads the request line, the headers and the body for all paths. After the headers it asks the handler of the path, which refuses without reading the body. `push_http` keeps its rules and answers.

**A hash has at most [0.8] s**, because a change of the password needs two.

**What D120 costs.** A push waits for the connection before it, up to 5 s. SYS-003 promises 1 s, so it needs an amendment: 1 s when no other client is connected. A client on the network that opens connections without a request holds the worker for up to 2 s each (handshake) or 1 s (first byte), and a slow one for 5 s. With one after the other it can keep push and web away. With two workers it needed two such clients. The poll and the light are not affected. SW-002 and SW-026 change to this (section 8), and RISK-010 gets the residual risk.

### 4.6 Login

- **Stored:** 16 random bytes of salt, the number of rounds, and PBKDF2-HMAC-SHA-256 of 32 bytes. [10 000] rounds. That is far below the usual advice for servers (600 000), because the chip is slow. The hash is only readable with the device in hand (ADR-0048).
- **Password:** at least 10 characters (UTF-8), at most 64 bytes.
- **Session:** at most [2]. Id and CSRF token of 16 random bytes each, in RAM only. Ends after [15] min without a request of the user, after [8] h, at logout, at a change of the password and at a restart. A third login ends the oldest.
- **Cookies:** `__Host-s` (session) and `__Host-m` (mark, [400] days); `Secure; HttpOnly; SameSite=Strict; Path=/`.
- **Mark (SYS-039):** 8 random bytes and the first 16 bytes of HMAC-SHA-256 over them, with a key in the settings. A new password makes a new key.
- **Count:** five wrong passwords without a valid mark refuse all logins without a mark for 60 s. Each mark has its own count, in a table of [4]; a new mark replaces the oldest entry and starts at 0. Five errors of a mark refuse that mark for 60 s. The counts are in RAM. A refused login does not calculate the hash. The password checks of `POST password` and `POST reset` use the same function and the same counts.
- **Changes:** each `POST` except login needs the session, the header `X-Lumnal-Csrf`, `Content-Type: application/json`, and an `Origin` header that is `https://` and the `Host` header. Login needs the last two. In setup mode, each `POST` needs the last two also, with `http://192.168.4.1`: otherwise another web site on the phone could send the form.
- The comparison of hashes, marks, session ids and CSRF tokens reads all bytes in each case.

### 4.7 Button and resets

GPIO5, active low. Debounce [30] ms. The function starts when the user releases the button:

| Pressed for | Function | Ring during the press |
|---|---|---|
| below 1 s | Light off or on. The state is not saved: a restart gives on | - |
| 1 to 5 s | Nothing | - |
| 5 to 10 s | `W_IDLE` or `W_SETUP`: the setup network starts, or its 10 min start again. Configured: **setup again** | setup |
| 10 to 20 s | **Factory reset** | reset: "release now" |
| more than 20 s | Nothing; the button can be stuck | flow |

From 5 s on, a press switches the light on, so the user always sees the ring. The pin has the pull-up of the chip (`GPIO_PULL_UP`; the board has none, HW-007).

- **Setup again** (ADR-0039) removes the network, the web password and the key of the marks. Jenkins, the push token, the device key, the name and the flow stay.
- **Factory reset** (SYS-041) keeps only the unit passphrase.

**How a reset works.** The request is a word with a check value in the RAM that survives a restart (`.rtc_noinit`, as in `power_cap_hw.c`), and the device restarts. Nothing is written before, so a full or locked store cannot stop a reset. A power cut in these milliseconds loses the request, and nothing changed. At the start, before the main loop, `reset_hw_take` reads the word:

| Step | Setup again | Factory reset |
|---|---|---|
| 1 | Save the settings with the record `CFG_ID_RESET` | the same |
| 2 | - | Wipe the area of the connection |
| 3 | - | **Purge** the identity to: the passphrase |
| 4 | **Purge** the settings to: the records that stay, and `CFG_ID_RESET` | **Purge** the settings to: the passphrase and `CFG_ID_RESET` |
| 5 | Save the settings without `CFG_ID_RESET` | the same |

**Purge** is a new operation of the store: write the new image in a blank sector, check it, then erase all other sectors. A normal save keeps the image before it, so a Wi-Fi password or a private key would stay in the flash. A power cut repeats the steps from 1, because `CFG_ID_RESET` is there until step 5. Without a blank sector, purge first erases a sector that has neither the image in use nor the last checked one (rule 12 of plan 33).

- The new key is **not** a part of the reset: the start makes it in step 3 of 4.4. So a dead radio does not keep old secrets in the flash.
- **The word** is cleared after step 1, or after step 4 when step 1 fails. So a warm restart does not repeat a reset, and a wrong word means "no reset".
- **Step 1 fails** (locked, unclean or full settings): the factory reset does step 4 first: erase, then write the passphrase of the identity and `CFG_ID_RESET`. Then steps 2, 3 and 5. A power cut before that write can need a second press; the settings are then empty or as before. Setup again is not possible in this case and changes nothing.
- The server calls `reset_request` after it sent the answer to `POST reset`.
- The identity has its own store, so step 3 uses `identity_purge`. An image without the push receiver or the poll does the same with these areas through `cfg_store`, so that no secret of another image stays.
- **A sector that cannot be erased:** `CFG_ID_RESET` stays, each start tries again, and the ring shows "connection lost".

The web interface has the factory reset also, with the password.

### 4.8 Ring

SYS-018 has no approved frames. Proposal, each different without colour:

| Pattern | Frame |
|---|---|
| Starting | One white LED at the top |
| Not set up | One white LED at the top and one at the bottom |
| Setup | The rainbow of plan 29 on the full ring, dim and bright at 0.3 Hz |
| Setup failed | The same, with a dark gap of 8 LEDs at the bottom and a red LED in it |
| Connecting | A white arc of 8 LEDs that turns one time in 2 s |
| Ready | The full ring in steady white |
| Connection lost | Two amber LEDs at the top and two at the bottom, steady |
| Reset | Each second LED in steady red: release now to reset |

The pattern of the button goes before the pattern of the Wi-Fi thread. They go through `frame_mux` as today, so the flash limit and the current limit apply. The blind test of SYS-018 needs people and the real ring.

**Maximum brightness** (SYS-015) is a factor of 10 to 100 % in `frame_mux`, before the flash stage. It applies to all frames. It can only reduce the light: `led_out` keeps the last word on the current.

### 4.9 Web interface

One HTML file for the web interface and one for setup. `scripts/web_page.py` puts CSS and JavaScript in the file, compresses it and writes a C array with its content security policy. Limits: [20] KB each, compressed. The pages follow `DESIGN.md`, are usable at 360 px, load nothing from another server, and put all texts from the device in the page with `textContent`.

Answer headers: `Content-Security-Policy: default-src 'none'; connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` with the hashes of the script and the style; `X-Content-Type-Options: nosniff`; `Referrer-Policy: no-referrer`; `Cache-Control: no-store`.

Network mode, all under `/api/v1/`:

| Request | Body | Answer |
|---|---|---|
| `GET /` | | The page |
| `GET state` | | Without a session: 401. With: all values of the page, the CSRF token and the last events |
| `POST login` | `password` | 200 and the cookies; 401; 429 with `Retry-After` |
| `POST logout` | | 200 |
| `POST light` | `on`, `max` | Both optional |
| `POST flow` | `name` | A predefined flow |
| `POST device` | `name` | 1 to 32 bytes, `[A-Za-z0-9 _.-]`. Only shown; the address does not change |
| `POST token` | | A new push token, in this answer only. The old one ends at once |
| `POST jenkins`, `POST jenkins/remove` | as plan 38 section 4.6 | as there |
| `POST password` | `old`, `new` | Wrong `old` counts as a wrong login. All sessions end |
| `POST wifi` | `ssid`, `password`, `open` | 202; the change starts after the answer. The page tells the user to use the same address in the new network |
| `GET networks` | | The last scan. `?again=1` starts a new one |
| `POST reset` | `password` | 202, factory reset |

Setup mode: `GET /`, `GET /api/v1/setup` (state, reason, address, fingerprint), `GET /api/v1/networks`, `POST /api/v1/setup` (`ssid`, `password`, `open`, `web`), `POST /api/v1/setup/done`. The `Host` header of a `POST` must be `192.168.4.1`. There is no login: the passphrase of the network protects it.

- **Codes:** 400 wrong body, with `{"error":"<field>"}`; 401 no session; 403 CSRF or `Origin`; 404; 405; 409 a change of the network runs; 413; 415; 429; 503 the change cannot be saved before a restart.
- The page shows for each change "saved", "not yet saved" or "failed" from `store` in `state` (SYS-015).
- It asks for `state` each [10] s while it is visible. These requests do not extend the session: they have the header `X-Lumnal-Auto: 1`.
- The page shows the push token only as "make a new token". The first token of the device is never shown, so a sender needs a new token one time. Reason: SYS-012 lets no page show a stored secret.
- The page has the SHA-256 of the certificate (as a browser shows it) and the pin for `curl`.

**Push token:** the new token is a record in the settings, because the area of the identity cannot be written during operation without 4 KB of RAM. It has precedence over the token of the identity. SW-027 changes for this.

### 4.10 Image of the device

`CONFIG_LUMNAL_WIFI` selects the parts. It covers `src/wifi`, `src/web` and the setup mode. The button, the patterns, the resets and the maximum brightness are in every image; without Wi-Fi, "setup" does nothing. The option is on in the simulation, and on in a build check for the ESP32-C3. It is **off** in the image `build-c3` only until section 6.4 has results.

The owner said on 2026-12-26: "Zonder wifi is het apparaat waardeloos, moet erin" (D121). So Wi-Fi is a condition for the product: no release of the device without it. When the ESP32-C3 has too little memory, the chip changes, not the function (ADR-0002, option B). From step 7 on, the image with Wi-Fi can be put on a development board.

Kconfig changes against today: `LUMNAL_PUSH_WORKERS` goes away. `MBEDTLS_HEAP_SIZE` 60 000 (measured use with two push connections and one poll: 48 280, on the PC). `REBOOT`, `ESP32_WIFI_ENABLE_WPA3_SAE`, `PSA_WANT_ALG_PBKDF2_HMAC`, `NET_HOSTNAME_DYNAMIC` on; `WIFI_STA_AUTO_DHCPV4` off (the port starts DHCP, so that "no address" is a reason of its own); `NET_DHCPV4_SERVER_OPTION_DNS_ADDRESS="192.168.4.1"` (without it a phone never asks our DNS server); `NET_DHCPV4_SERVER_ADDR_COUNT=1`; `NET_DHCPV4_OPTION_NTP_SERVER`. `NET_MAX_CONTEXTS` [10], `NET_MAX_CONN` [10], because the listener, the connection, the poll, DHCP, DNS and mDNS each need one.

The address of the setup network is in options, because the simulation uses the sockets of the PC:

| Option | Chip | Simulation |
|---|---|---|
| `LUMNAL_SETUP_ADDRESS` | 192.168.4.1 | 127.0.0.1 |
| `LUMNAL_SETUP_MASK` | 255.255.255.0 | 255.0.0.0 |
| `LUMNAL_SETUP_PORT` | 80 | 8080 |
| `LUMNAL_SETUP_DNS_PORT` | 53 | 5353 |

`Host`, `Origin`, the 302 and the check of the client use them, with the port when it is not 80. The simulation does not use `SO_BINDTODEVICE`.

RAM limits in `sim_target.sh`: `src/web`, `src/wifi` and `src/net` together [40 960] bytes; the complete image [364 000] bytes. The estimate for the new parts is 12 to 16 KB: body and answer buffers 6 KB, Wi-Fi thread 4 KB, scan list 1 KB, sessions and marks 0.5 KB, events 0.5 KB. (The larger network tables, 3.8 KB, are in the measured 32 192 bytes.) If the limit fails, in this order: a TLS heap of 52 000, `state` in two parts, one session.

SYS-026 asks for 25 % free. That is about the lowest free heap in a stress test, so only a board can show it. After the new parts, the estimate for the static room is 16 to 20 KB, which is 4 to 5 %. The limit above lets 14 640 bytes free at least. This is a warning for the platform choice (ADR-0002), not a result.

**The Espressif libraries** are closed. They have the Apache-2.0 licence text in the Zephyr module. CI downloads them with `west blobs fetch hal_espressif`, which checks the SHA-256. They are not stored in the repository, and CI publishes no image with them.

**Time server:** the address of the user, else the one that DHCP gives (option 42), else `pool.ntp.org`. A vendor must ask for a pool name of its own before the product is sold (finding F60).

### 4.11 Supervision and events

- **Threads (SW-035):** the server worker and the Wi-Fi thread each write the time in a variable in each pass, at least each [10] s. When one is older than [60] s, the main loop restarts the device, at most one time per hour. The time since the last such restart is a word with a check value in the RAM that survives a restart; a power-on clears it. Only threads that were started are supervised. The light and its watchdog do not depend on this.
- **Events (SW-036):** a list of [32] events in RAM with the time since the start: login good or refused, password, token, network, Jenkins or reset changed, join, loss. No text from outside and no secret. The page shows it under "Device". A restart clears it. Whether the CRA needs more is *(verify)*, in the compliance matrix.

## 5. Detailed implementation plan

### 5.1 Files

| File | Content |
|---|---|
| `sw/app/src/wifi/wifi_plan.[ch]` | Pure C: 4.2 |
| `sw/app/src/wifi/wifi_port.h`, `wifi_port_zephyr.c`, `wifi_port_sim.c` | The radio. The Zephyr file uses only `wifi_mgmt`, `net_dhcpv4`, `net_dhcpv4_server` and `net_if`, and no Espressif names except `esp_wifi_deauth_sta` and `esp_wifi_ap_get_sta_aid` |
| `sw/app/src/wifi/wifi_thread.[ch]` | Thread, scan list, mDNS name, socket for `captive_dns` |
| `sw/app/src/wifi/wifi_record.[ch]` | Pure C: record of the network; check of the form |
| `sw/app/src/wifi/captive_dns.[ch]` | Pure C: one question in, one answer out |
| `sw/app/src/button/button.[ch]`, `button_zephyr.c` | Pure C: 4.7; the pin |
| `sw/app/src/device_pattern.[ch]` | Pure C: the frames of 4.8; the placeholders in `frame_mux.c` go away |
| `sw/app/src/reset.[ch]`, `reset_hw.c` | The steps at the start; the word in the RAM that survives, and the restart. In the simulation the program starts itself again with the same flash file, and the word is in a file beside it |
| `sw/app/src/cfg/cfg_store.[ch]` | `cfg_store_purge` |
| `sw/app/src/event_log.[ch]`, `supervision.[ch]` | 4.11 |
| `sw/app/src/power_cap_zephyr.[ch]` | `power_cap_zephyr_hold` |
| `sw/app/src/poll/poll_thread.[ch]`, `poll_client.c`, `connection.c` | The online switch and the time server of DHCP. An empty time server is permitted in the form; today it is refused |
| `sw/app/src/net/http_request.[ch]` | Pure C: the reader for all paths |
| `sw/app/src/net/net_server.[ch]` | Replaces `push_server.[ch]`. `net_limit.[ch]` loses `LUMNAL_PUSH_WORKERS`: one place for the worker and one for the poll. `app_start.c` borrows the stack of the worker as today |
| `sw/app/src/net/push_http.[ch]`, `identity.[ch]` | A handler of `http_request`; passphrase, token of the settings |
| `sw/app/src/web/web_login.[ch]` | Sessions, marks, counts: pure C. `web_hash.c`: PSA |
| `sw/app/src/web/web_api.[ch]`, `web_json.[ch]`, `web_page.h` | Routes and rights; texts of the answers |
| `sw/app/src/web/jenkins_api.[ch]` | Moved from `src/sim/sim_jenkins.[ch]`; the panel uses it also |
| `sw/app/web/setup.html`, `web.html`, `web.css`, `common.js`, `setup.js`, `web.js` | The pages |
| `scripts/web_page.py`, `scripts/tests/test_web_page.py` | 4.9 |
| `sw/app/src/frame_mux.[ch]`, `flow_thread.[ch]` | Maximum brightness; device state |
| `sw/app/src/cfg/cfg_records.h`, `cfg_service.[ch]` | Records; `cfg_service_erase_now` |
| `sw/app/src/app_start.[ch]`, `main.c` | 4.4 |
| `sw/app/src/sim/*` | Panel: button, simulated radio, link to the web interface |
| `sw/app/wifi_check.conf`, `boards/*`, `dts/bindings/lumnal,pins.yaml`, `Kconfig.lumnal`, `CMakeLists.txt` | Options; `button-gpios = <&gpio0 5 (GPIO_ACTIVE_LOW \| GPIO_PULL_UP)>` |
| `scripts/sim_target.sh`, `ci_sim.sh`, `ci_sw.sh` | Build with Wi-Fi, RAM limits, coverage of the pure files |
| `sw/app/sim_tests/test_setup.py`, `test_web.py`, `test_button.py` | Section 6 |
| `docs/verification/wifi-board-procedure.md` | 6.4 |
| `docs/user/`, `docs/site/` | Setup tutorial from the real pages; web interface how-to; push and Jenkins guides |

### 5.2 Records

| Number | Area | Content |
|---|---|---|
| 2 `CFG_ID_WIFI` | settings | version 1; security (0 open, 1 WPA2/WPA3); length and SSID (1 to 32); length and password (8 to 63, or 0) |
| 3 `CFG_ID_WEB_PASSWORD` | settings | version 1; rounds (4); salt (16); hash (32) |
| 4 `CFG_ID_MARK_KEY` | settings | 32 random bytes |
| 5 `CFG_ID_DEVICE_NAME` | settings | 1 to 32 |
| 6 `CFG_ID_MAX_BRIGHTNESS` | settings | 1 byte, 10 to 100 |
| 7 `CFG_ID_NEW_TOKEN` | settings | 16 random bytes |
| 9 `CFG_ID_FALLBACK_PASSPHRASE` | settings | 16 characters |
| 8 `CFG_ID_RESET` | settings | 1 byte: 1 setup again, 2 factory reset |
| 103 `CFG_ID_PASSPHRASE` | identity | 16 characters |

A record with a wrong version or length counts as absent, except records 2 and 3: a fault (4.2). Together at most 350 bytes of 1936.

### 5.3 Signatures

```c
/* wifi_port.h: one radio. Before wifi_thread_start: only on(). Then from the Wi-Fi thread only. No call blocks longer than 2 s, except on(). */
enum wifi_event { WE_NONE, WE_SCAN_DONE, WE_AP_UP, WE_JOINED, WE_REFUSED, WE_NOT_FOUND, WE_ADDRESS, WE_LOST };
enum wifi_security { WS_OPEN, WS_PERSONAL, WS_UNSUPPORTED };
struct wifi_net { char ssid[33]; int8_t rssi; uint8_t security; };
struct wifi_login { char ssid[33]; char password[64]; uint8_t security; };
struct wifi_port {
	int (*on)(void (*pass)(void));  /* starts the radio, scans, waits at most 5 s; 0 or -errno */
	int (*off)(void);
	int (*scan)(void);
	int (*ap)(const char *ssid, const char *password); /* NULL: off */
	int (*join)(const struct wifi_login *login, uint32_t attempt); /* NULL: leave */
	uint32_t (*address)(void);      /* 0: none */
	uint32_t (*time_server)(void);  /* DHCP option 42; 0: none */
	void (*mac)(uint8_t to[6]);
};
const struct wifi_port *wifi_port_get(void);
void wifi_thread_event(enum wifi_event e, uint32_t attempt); /* any thread; an old attempt is dropped; 0: no attempt */
void wifi_thread_found(const struct wifi_net *net);          /* any thread; works before wifi_thread_start */

/* wifi_plan.h */
enum wifi_state { W_IDLE, W_SETUP, W_TRY, W_SAVE, W_DONE, W_JOIN, W_ONLINE, W_LOST, W_CHANGE, W_CHANGE_SAVE };
enum wifi_start { WB_EMPTY, WB_CONFIGURED, WB_FAULT };
enum wifi_input { WI_TICK, WI_RADIO, WI_FORM, WI_DONE, WI_CHANGE, WI_BUTTON, WI_SAVED, WI_NOT_SAVED, WI_SAME_NET };
enum wifi_action { WA_NONE, WA_SETUP, WA_JOIN_NEW, WA_SAVE, WA_JOIN, WA_ONLINE, WA_OFFLINE, WA_STOP };
enum wifi_reason { WR_NONE, WR_REFUSED, WR_NOT_FOUND, WR_NO_ADDRESS, WR_TIMEOUT, WR_NOT_SAVED };
struct wifi_plan { enum wifi_state state; enum wifi_reason reason; uint32_t since_ms; uint32_t lost_ms; uint8_t tries; bool fault, was_lost, joined, link_lost, same_net; };
enum wifi_action wifi_plan_start(struct wifi_plan *p, enum wifi_start from, uint32_t now_ms);
enum wifi_action wifi_plan_step(struct wifi_plan *p, enum wifi_input in, enum wifi_event e, uint32_t now_ms);
enum device_pattern wifi_plan_pattern(const struct wifi_plan *p, uint32_t now_ms);

/* wifi_thread.h */
struct wifi_info { enum wifi_state state; enum wifi_reason reason; char ssid[33]; uint32_t address; char host[24]; };
int wifi_thread_start(void);
void wifi_thread_info(struct wifi_info *to);
size_t wifi_thread_nets(struct wifi_net *to, size_t cap);
int wifi_thread_scan(void);                                /* 0 or -EBUSY */
int wifi_thread_setup(const struct wifi_login *l, const char *web_password); /* 0, -EINVAL, -EBUSY */
int wifi_thread_setup_done(void);
int wifi_thread_change(const struct wifi_login *l);

/* wifi_record.h: the length, or 0 when it does not fit; 0 or -EINVAL; 0 or a reason for the page */
size_t wifi_record_encode(const struct wifi_login *l, uint8_t *to, size_t cap);
int wifi_record_decode(const uint8_t *from, size_t len, struct wifi_login *to);
enum wifi_form { WF_GOOD, WF_SSID, WF_PASSWORD, WF_SECURITY };
enum wifi_form wifi_record_check(const struct wifi_login *l);

/* device_pattern.h; frame_mux.h loses its own enum */
enum device_pattern { DP_NONE, DP_START, DP_NOT_SET_UP, DP_SETUP, DP_SETUP_FAILED, DP_CONNECTING, DP_READY, DP_CONN_LOST, DP_RESET, DP_COUNT };
void device_pattern_frame(struct flow_frame *f, enum device_pattern p, uint32_t elapsed_ms);

/* flow_thread.h, new: any thread */
void flow_thread_light(bool on);
void flow_thread_pattern_wifi(enum device_pattern p);
void flow_thread_pattern_button(enum device_pattern p);     /* goes first; DP_NONE: not pressed */
void flow_thread_max(uint8_t percent);

/* poll_thread.h, new: any thread; false starts no poll and drops the result of a running one */
void poll_thread_online(bool online, uint32_t dhcp_time_server);

/* power_cap_zephyr.h, new: main thread; true: the inputs count as not valid, the watchdog is fed */
void power_cap_zephyr_hold(bool hold);

/* supervision.h */
enum supervised { SV_SERVER, SV_WIFI, SV_COUNT };
void supervision_start(enum supervised who);
void supervision_alive(enum supervised who, uint32_t now_ms);
bool supervision_step(uint32_t now_ms);                    /* true: restart now */

/* captive_dns.h: the length of the answer, 0: send nothing */
size_t captive_dns_answer(uint8_t *packet, size_t len, size_t cap, uint32_t address);

/* button.h */
enum button_action { BA_NONE, BA_TOGGLE, BA_SETUP, BA_FACTORY };
struct button { bool raw, down; uint32_t edge_ms, down_ms; };
enum button_action button_step(struct button *b, bool pressed, uint32_t now_ms);
uint32_t button_held(const struct button *b, uint32_t now_ms); /* 0: not pressed */

/* reset.h */
enum reset_kind { RESET_NONE, RESET_SETUP, RESET_FACTORY };
void reset_request(enum reset_kind kind);                  /* any thread: stores the word and restarts */
int reset_complete(const struct app_flash *flash, enum reset_kind asked); /* before the loop; 0, or -ENOTEMPTY: try again at the next start */

enum reset_kind reset_hw_take(void);                       /* reads the word; a wrong one is RESET_NONE */
void reset_hw_clear(void);

/* cfg_store.h, new. 0, -ENOSPC (no blank sector could be made) or -ENOTEMPTY (a sector cannot be erased) */
int cfg_store_purge(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len);

/* event_log.h: any thread */
enum event_kind { EV_LOGIN, EV_LOGIN_WRONG, EV_LOGIN_WAIT, EV_PASSWORD, EV_TOKEN, EV_NETWORK, EV_JENKINS, EV_RESET, EV_JOINED, EV_LOST, EV_COUNT };
struct event { uint32_t at_s; enum event_kind kind; };
void event_log_add(enum event_kind kind);
size_t event_log_read(struct event *to, size_t cap);

/* http_request.h. The parts of the reader are private; the caller only gives the memory. */
struct http_answer { int code; const char *type; const uint8_t *body; size_t len; bool gzip; bool keep; uint32_t retry_s; char cookies[2][128]; };
enum http_method { HM_GET, HM_POST, HM_OTHER };
struct http_head { enum http_method method; char path[40]; char query[16]; char host[64]; char origin[72];
	char type[24]; char auth[48]; char cookie[160]; char csrf[33]; bool automatic; uint32_t length; };
struct http_handler {
	int (*head)(void *user, const struct http_head *h, struct http_answer *to); /* 0: read the body; else a code */
	int (*body)(void *user, const struct http_head *h, char *body, size_t len, struct http_answer *to); /* a code */
	size_t body_max;
	void *user;
};
enum http_step { HS_LINE, HS_HEADERS, HS_BODY, HS_DONE };
struct http_request { enum http_step step; struct http_head head; char line[256]; size_t used, total, body_len;
	uint32_t seen; const struct http_handler *handler; const struct http_handler *(*route)(const struct http_head *);
	char *body; struct http_answer answer; };
void http_request_begin(struct http_request *r, const struct http_handler *(*route)(const struct http_head *), char *body);
int http_request_feed(struct http_request *r, const uint8_t *data, size_t len, size_t *used); /* 0: more */

/* web_login.h */
#define WEB_SESSIONS 2U
#define WEB_MARKS 4U
struct web_password { uint32_t rounds; uint8_t salt[16]; uint8_t hash[32]; };
struct web_cookies { char session[33]; char mark[49]; };     /* hex */
struct web_session { bool used; uint8_t id[16], csrf[16], mark[8]; uint32_t made_ms, seen_ms; };
struct web_count { bool used; uint8_t mark[8]; uint8_t wrong; uint32_t last_ms, until_ms; };
struct web_login { struct web_session sessions[WEB_SESSIONS]; struct web_count marks[WEB_MARKS], others;
	struct web_password password; uint8_t mark_key[32]; const struct web_random *random; };
void web_login_init(struct web_login *w, const struct web_password *p, const uint8_t mark_key[32], const struct web_random *r); /* ends all sessions */
enum login_result { LOGIN_OK, LOGIN_WRONG, LOGIN_WAIT };
struct web_random { int (*get)(uint8_t *to, size_t n); };
enum login_result web_login_try(struct web_login *w, const char *password, const char *mark, uint32_t now_ms, struct web_cookies *to);
bool web_login_check(struct web_login *w, const char *password, const struct web_session *s, uint32_t now_ms, bool *wait); /* a password in a session */
struct web_session *web_login_find(struct web_login *w, const char *cookie, bool automatic, uint32_t now_ms); /* NULL: none */
void web_login_end(struct web_login *w, struct web_session *s); /* NULL: all */
int web_hash_make(const char *password, struct web_password *to);
bool web_hash_same(const char *password, const struct web_password *with);

/* web_api.h: the handler of a path in this mode; an unknown path has a handler that gives 404 */
const struct http_handler *web_api_route(const struct http_head *h);     /* NET_LAN, also the push */
const struct http_handler *web_api_setup_route(const struct http_head *h); /* NET_SETUP */

/* net_server.h */
enum net_mode { NET_OFF, NET_SETUP, NET_LAN };
int net_server_start(void);
void net_server_mode(enum net_mode mode, struct net_if *iface, uint32_t address); /* any thread; the worker does it, at most 5 s later */

/* identity.h, changed */
int identity_load(const struct cfg_flash *flash, const uint8_t mac[6], int (*radio_on)(void), k_thread_stack_t *stack, size_t size);
int identity_purge(const struct cfg_flash *flash);         /* before identity_load: keeps only the passphrase; 0, -ENOTEMPTY, -EIO */
int identity_new_token(char to[PUSH_TOKEN_LEN + 1U]);      /* any thread; saved in the settings */

/* cfg_service.h, new. One section of the lock: all records or none; from NULL removes a record */
struct cfg_change { uint16_t id; const void *from; size_t n; };
int cfg_service_set_all(enum cfg_area area, const struct cfg_change *c, size_t n); /* any thread; errors as cfg_service_set */
/* before the loop only; both erase and block */
int cfg_service_wipe_now(enum cfg_area area, const struct cfg_flash *flash);
int cfg_service_purge_now(enum cfg_area area, const struct cfg_flash *flash, const uint16_t *keep, size_t n); /* keeps the records `keep` */
```

A header that is longer than its field, or that occurs two times, counts as wrong for that field: `http_head` then has an empty text, and the check that needs it fails.

**The port on the chip.** This file never runs before a board exists, so the table fixes it. Checked in the sources of Zephyr v4.5.0, not run:

| Port | Zephyr v4.5.0 | Note |
|---|---|---|
| `on`, `scan` | `NET_REQUEST_WIFI_SCAN`; `NET_EVENT_WIFI_SCAN_RESULT`, `..._DONE` | The driver starts with mode "none"; a scan starts the radio |
| `ap(ssid)` | `NET_REQUEST_WIFI_AP_ENABLE` on the interface of the access point, address, `net_dhcpv4_server_start` | A second client: `esp_wifi_deauth_sta`. At `NET_EVENT_WIFI_AP_STA_DISCONNECTED` of the first client: DHCP server stop and start |
| `ap(NULL)` | DHCP server stop, `NET_REQUEST_WIFI_AP_DISABLE` | The station stays |
| `join` | If joined or joining: `NET_REQUEST_WIFI_DISCONNECT`, wait at most 2 s for `NET_EVENT_WIFI_DISCONNECT_RESULT`, or `..._CONNECT_RESULT` when it was still joining; then `NET_REQUEST_WIFI_CONNECT`. At `-EALREADY` again each 50 ms, at most 2 s | Neither event goes to the plan. Each `-EALREADY` also gives a connect result with `CONN_FAIL`: the port drops one for each. The driver changes its state after the event. `WS_PERSONAL` is `WIFI_SECURITY_TYPE_WPA_AUTO_PERSONAL` |
| `WE_JOINED`, `WE_REFUSED`, `WE_NOT_FOUND` | `NET_EVENT_WIFI_CONNECT_RESULT` with its status | Then `net_dhcpv4_start` |
| `WE_ADDRESS` | `NET_EVENT_IPV4_DHCP_BOUND` | |
| `WE_LOST` | `NET_EVENT_WIFI_DISCONNECT_RESULT`, or `NET_EVENT_IPV4_ADDR_DEL` of the station when the port did not cause it | The router can give another address while the link stays. Then the plan joins again and the server opens on the new address. A renewal of the same address changes nothing |
| `off` | AP disable, disconnect | The driver then stops the radio, or it stays idle: board |

The simulated radio answers `-EALREADY` and sends late events in the same cases.

Locks: `wifi_thread` has one lock for the plan, the scan list and the form. The order is: web, wifi, poll, settings, flow. The worker is the only user of `web_login`, so it has no lock. Passwords and tokens are erased from all buffers after use.

### 5.4 Order of work

The measurement of the memory on the board comes as soon as the board is here, before the other steps go on (D123). It uses the image of the trial in section 2 with push and poll.

Each step ends with all tests, and can be merged alone. Wi-Fi is off in the image of the device in all steps.

1. One worker, `http_request`, `push_http` on it. All old push tests pass; the changed limits of SW-002 and SW-026 get new values in the tests.
2. `wifi_plan`, `wifi_record`, `wifi_thread`, the simulated radio, the panel, the start (4.4), the passphrase.
3. Setup: a trial of `SO_BINDTODEVICE` with two interfaces first (N12), then `captive_dns`, setup mode, the setup page.
4. Login and the web interface without its page: `web_login`, `web_api`, new token, events. The routes `light` with `max`, and `reset`, come in step 6.
5. The page of the web interface.
6. Button, patterns, `cfg_store_purge`, both resets, maximum brightness, supervision.
7. `wifi_port_zephyr`, the ESP32-C3 build with Wi-Fi in CI, RAM and flash limits.
8. User documents, compliance matrix, technical file, software list, risk register, evidence, code review by agents, the board procedure.

## 6. Test and verification plan

### 6.1 Unit tests (ztest, `native_sim`)

| # | Subject | Cases | TC |
|---|---|---|---|
| N1 | `wifi_plan` | Each row of 4.2: each exit, each time limit one ms before and at the limit, each event in each state, time wrap at 2^32; 100 000 random events: never `W_SETUP` from a configured start or a fault, for each result of the settings store; link lost in each saving state | TC-389 |
| N2 | `wifi_record` | Lengths 0, 1, 32, 33 and 7, 8, 63, 64; wrong version; all 256 byte values in an SSID | TC-389 |
| N3 | `captive_dns` | A, AAAA, two questions, compression loop, all lengths cut from 0 to the full packet; 100 000 random packets with ASan | TC-389 |
| N4 | `http_request` | The old table of `push_http`; every cut of a request; two requests in one packet; double headers; limits one over and at the limit | TC-381, TC-392 |
| N5 | `web_login` | SYS-039, each criterion; sessions, both time limits, third login, table of marks full | TC-390 |
| N6 | `web_hash` | Known answers of RFC 7914 section 11; another password, salt, number of rounds | TC-390 |
| N7 | `web_api` | Each route without session, with session and wrong CSRF, wrong `Origin`, wrong type, wrong method; no route of the table is missing in the test | TC-390 |
| N8 | `button` | Each limit of 4.7 one ms before and at it; bounce; pressed at the start; stuck | TC-391 |
| N9 | `reset`, `cfg_store_purge` | A power cut at each write and each erase of both resets: complete at the next start, except a cut before `CFG_ID_RESET` is written in a store that was locked, unclean or full; the passphrase is the same in all cases. Full, locked and unclean store; a sector that cannot be erased. After **both** resets no byte of the Wi-Fi password, web password hash, key of the marks and (factory) private key, tokens and login of Jenkins is in the raw flash | TC-391 |
| N10 | `identity` | No radio: no identity. Passphrase: 16 permitted characters, 1000 different ones; a damaged identity area, and damaged settings: the passphrase comes from the other copy; the name in the certificate | TC-393 |
| N11 | `device_pattern`, `frame_mux` | Frames against a table; brightness 10 and 100 %; flash limit; a press of 5 s with the light off shows the ring | TC-018 |
| N14 | `poll_thread`, `connection` | No poll before online and after a loss; the three sources of the time server in their order; an empty field is saved | TC-383, TC-389 |
| N15 | `cfg_service_set_all`, `power_cap_zephyr_hold`, `app_start` | A save that is due between two records; the second record is refused; the old records after `CFG_FAILED`. No erase after `radio_on`; the cap is DEFAULT until the end of the start | TC-389, TC-393 |
| N12 | `net_server`, two interfaces of the Zephyr IP stack in a test | A client on the wrong interface gets no answer on port 80 and 53; a wrong address is dropped. If the test network of Zephyr cannot show this, it goes to 6.4 and the owner is told | TC-392 |
| N13 | Supervision, `event_log` | A worker and a Wi-Fi thread that hang: one restart, not two in an hour. Each event; the list is full; no secret | TC-395, TC-396 |

All pure files have 100 % line and branch coverage and mutants, as before. Existing suites follow their files.

### 6.2 Simulation tests (firmware on the PC, real sockets and TLS)

The simulated radio has networks with name, password and security, and can refuse, give no address, lose the link and disappear. The access point is the loopback address with ports above 1024.

| # | Test | TC |
|---|---|---|
| P1 | Setup in Chromium at 360 px: choose, wrong password, correct password, typed name, address and fingerprint (equal to the one that is served); a full store; a home network with 192.168.4.x; restart: joins by itself | TC-389 |
| P2 | Power cut at each saved write during setup: configured completely or not at all | TC-389 |
| P3 | Link lost for 5 s, and 5 min with the return just after a failed try; router with another password: the setup network does not start. The address changes while the link stays: web and push work on the new one | TC-389 |
| P4 | Change of the network from the web interface: good, wrong password (back to the old one) | TC-389 |
| P5 | Web interface in Chromium at 360 and 1100 px: login, each setting, state "saved", logout, texts with markup in SSID and job name | TC-390, TC-394 |
| P6 | Attacks: five wrong logins, with and without a mark; the same through `POST password` and `POST reset`; CSRF from another origin, in setup mode also; replay after logout; a plain HTTP request on the network port gives no data | TC-390 |
| P7 | One worker: half a request, a silent client, a client that keeps the connection, ten pushes together, a push while a browser has the page open: each answer within 5 s, and within 1 s without another client; a hash of 0.8 s in `POST password`; a change of the mode during a handshake | TC-003, TC-381, TC-102 |
| P8 | New token: the old one gets 401, the new one 200, also after a restart | TC-004 |
| P9 | Button through the panel: all rows of 4.7, also with the light off; both resets; `POST reset`. The `label:` line: one time at the first start, not at the second, and again after a press of 3 s that begins within 10 s, at both limits; that press has no other function | TC-391, TC-393 |
| P10 | A search of the log, all answers and the flash after both resets for: setup passphrase (except the `label:` line), Wi-Fi password, web password, tokens, session ids | TC-390, TC-041 |
| P11 | The setup page of the firmware, the web interface and the panel against `DESIGN.md` (`design_shots.py`), looked at by the assistant; with the Internet blocked; a script that the test adds does not run | TC-394 |

### 6.3 Build checks

`sim_target.sh` builds the image with Wi-Fi, and checks the RAM limits of 4.10, the size against 75 % of a slot, that the image has no simulated radio, that `build-c3` has no Wi-Fi, that the pin of the button has the pull-up, and each option of 4.10. The version of each library goes to the software list.

### 6.4 Not covered without a board

`docs/verification/wifi-board-procedure.md` gives the steps, commands and result fields for: join, range, setup with one iPhone and one Android phone (A3, A4), radio capture (SYS-013), a network with WPA3 only, a client of the home network that tries 192.168.4.1, the second client, setup with a second device after the first one left, the name in the network after a new address (SYS-042), the opening of the setup page by itself, a search of the console and the flash for secrets with the real Wi-Fi library, lowest free heap (A1, SYS-026), times of handshake and hash (A2), stack use, LED frames during a handshake and during a flash write (SW-002), random numbers, flood of TLS alerts, poll and push together (RV-052 finding 1), power cuts. **Until then, no document says that Wi-Fi works on the device.**

### 6.5 System requirements and their tests

| Requirement | On the PC | Only with a board or people |
|---|---|---|
| SYS-012 | N1, P1, P2, P3 | Second client, phones |
| SYS-013 | N10 | Radio capture |
| SYS-014, SYS-016 | N7, P5, P6 | - |
| SYS-015 | P5 (without editing of flows) | - |
| SYS-017, SYS-041 | N8, N9, P9 | The button itself |
| SYS-018 | N11 | Blind test with people |
| SYS-034, SYS-039 | N5, P1, P6 | - |
| SYS-042 | P1 (the name that the firmware asks for) | Name in a real network within 5 s |
| SYS-003 | P7 | At the light |
| SYS-026 | Not shown | Lowest free heap |

Each step of 5.4 writes the procedures of its test cases before its code.

## 7. Risks and open questions

- **The largest risk is A1.** If the heap is too small, the choices are: no poll and push at the same time, no push during the setup of the web interface, or a chip with more memory (ADR-0002). A board of about EUR 10 to 15 (estimate, no quote) answers this in one session. The assistant advises to buy one before the main board is ordered, because a change of the chip changes the board.
- Much code without a run on the chip. The thin file `wifi_port_zephyr.c` limits this: all decisions are in tested code.
- One worker can be blocked by a client on the network (4.5).
- Browsers show a warning for the certificate (accepted, NEED-018). Some phones refuse `.local` names; the page also shows the IP address.
- Whoever holds the device can take it over with the button (ADR-0039).
- The DHCP, DNS and mDNS code of Zephyr and the Wi-Fi library of Espressif read data from the air. We do not test them with random input (RISK-075).
- The number of rounds of the hash is low.

**Questions for the owner, with the recommendation of the assistant. Answer of 2026-12-26 (D123): yes to all four.**
- **Q1:** Flows of the user stay out of this plan; the page selects a predefined flow. Recommended: yes, plan 31 comes next.
- **Q2:** The button: 5 s for "setup again" and 10 s for a factory reset, on release. Recommended: yes. It replaces the 3 s of SYS-017.
- **Q4:** SYS-026 wants 25 % of the heap free. The build suggests that this fails. Recommended: decide with the results of a board, and order no main board before that.
- **Q3:** Wi-Fi must be in the product (D121). It goes on in the image of the device when a board gave results. An ESP32-C3-DEVKITM-1-N4X (the module family of our board) is ordered (D122). An ESP32-C6-DevKitC-1 (512 KB of RAM in place of 400 KB) is the way out when the memory is too small.

## 8. Rollout, rollback and traceability

**New, approved with this plan:** SW-030 to SW-036; TC-389 to TC-396; ADR-0047, ADR-0048, ADR-0049; RISK-072 to RISK-075.

**Drafts that were approved with this plan:** SYS-012, SYS-013, SYS-014, SYS-016, SYS-017, SYS-018, SYS-041, SYS-042; ADR-0039.

**Approved amendments** (the texts are in the requirement files as "Approved amendment"): SYS-003, SYS-012, SYS-016, SYS-017, SYS-018, SYS-039, SYS-041, SW-002, SW-025, SW-026, SW-027. ADR-0049 replaces items 1, 4, 7 and 10 of ADR-0006. ADR-0047 replaces the number of workers in ADR-0044.

**Not asked for approval:** SYS-026 stays a draft (Q4).

**Approved and used without a change:** SYS-004, SYS-015 (in part), SYS-019, SYS-034, SYS-057, SYS-058, SW-014, SW-018, SW-023, SW-024, SW-029.

## 9. Differences found during the implementation

These do not change a requirement. The reason stands beside each.

| Plan | Built | Reason |
|---|---|---|
| `captive_dns_answer(packet, len, cap, address)` | `captive_dns_answer(address, packet[CAPTIVE_DNS_MAX], len)` | The size is in the type; two numbers beside each other can change places |
| `net_server_start` with one set of routes | `net_server_start` with routes for setup and for the network, and `net_server_mode` | One worker serves both (ADR-0047), never at the same time (ADR-0048) |
| Setup routes in `web_api` | `src/web/web_setup.[ch]` | The setup has no login; its routes stay apart from those with a login |
| Texts of the answers in `web_json` | `src/net/text_out.[ch]`; `web_json` reads the forms | Push and web use the same code |
| Address and sockets of the setup network in `wifi_thread` | `src/net/setup_net.[ch]` | A test with two real interfaces of the IP stack (N12) needs them apart |
| `common.js`, `web.css` | `device.css` for both pages; `common.js` and `web.css` came with step 5 | They were not needed before it |
| mDNS name with step 2 | Step 7 | It needs the real network interface |
| `web_login` with `uint32_t` times and its own source of random numbers | `int64_t` times; the numbers come from `web_hash_random`; `web_login_try` takes password, cookies and time in `struct web_try` | 32 bits start again after 49.7 days, and a very old session could then count as new. One type for the three values that belong together |
| `web_login_check` | `web_login_again` | It gives the same results as a login |
| `sim_jenkins` moved without a change | `jenkins_api.[ch]` writes and reads with `text_out` and `web_json` | One reader and one writer of JSON for all pages |
| `web_api_setup_route` | `web_setup_route` in `web_setup.[ch]`; what both need is in `web_answer.[ch]` | See the row about the setup routes |
| `identity_new_token(to)` | `identity_new_token()`; the token is in `identity_get()` | One place has the token |
| A change of the network during the answer | `http_answer.then`: the server runs it after the end of the connection | The browser must get the answer before the network goes away |
| The settings call `web_login` after a change | `web_api` compares the records of the password and the key at each request | A setup or a reset cannot forget to end the sessions |
| An event for each wrong password | The same event again raises the number of the newest one | A stranger cannot push the other events out of the list |
| One script for each page | `web_page.py` joins the scripts of a page to one | Two pages share the list of networks and the requests |
| The prototype has a tile for each source, colours of a state, Teams and a certificate of the device | One list of settings; colours and Teams are not there | These parts have no approved requirement, or the firmware does not have them. |
| A taken port ends the simulation | The server tries again each second and logs the reason | A closed connection can hold a port for some time. The device must not stay without its server |
| `reset_hw.c`, with a file beside the flash in the simulation | `restart_hw.[ch]`; an environment variable, which the new start of the program gets | It also has the time of the supervision. No file stays when a test stops |
| `identity_purge` | `reset_complete` opens each area with `cfg_store` | One code for the three areas, also in an image without push or poll |
| Step 1 of a reset saves `CFG_ID_RESET` | It also saves the passphrase of the identity in the settings | A power cut in step 3 could lose the only passphrase |
| `cfg_store_purge` only | Also `cfg_store_format` | A locked or full store must be erased before it takes a new image |
| The LEDs are dark until the first flow | The pattern "starting" | SYS-018 names this state |
| After a reset the simulation joins "Home" | It opens the setup network, as a new device does | The setup after a reset must be visible on the PC |
| `wifi_port` has functions for the thread and events from the driver | Also `pass`, which the Wi-Fi thread calls two times in a second | The driver tells some things too early or not at all. The port must wait and try again, and the events of the network thread must not wait |
| One file for the chip | Also `wifi_radio_esp.c` with two calls of the Espressif library | `wifi_mgmt` can switch off the radio and send away one client only in part. The other code can then be tested on the PC |
| The tables of AES in RAM | In flash (`MBEDTLS_AES_ROM_TABLES`) | It saves 8 KB of RAM. With the tables in RAM the image was over its limit |
| The main thread loads the stored connection | The poll thread does it, and the start waits | The certificate needs more stack than the main thread has (RV-054) |
| `POST /api/v1/setup/done` stops the setup network | The answer goes out first, then the network stops | The phone must get the answer (RV-054) |
| `WE_NOT_FOUND` at the first failure | After three | One lost beacon is no answer (RV-054) |
| One image for the development board | `build-c3-measure`, with `measure.[ch]` and `dev_board.overlay` | It writes the free memory. The USB connector of the board goes to other pins than ours |
| The console of the image for our board on UART0 | On the USB of the chip | Our board does not connect UART0, so nobody could read the label line (SW-033) |

The code review is [RV-054](../reviews/RV-054-wifi-and-web-code.md).

Rollback: each step is one group of commits. No unit exists in the field, so there is no data to convert. `CONFIG_LUMNAL_WIFI=n` gives the firmware of today with one worker.
