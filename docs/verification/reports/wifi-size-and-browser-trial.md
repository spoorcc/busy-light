# Trial: size of the image with Wi-Fi, and a browser with one connection (plan 39)

- **Date:** 2026-12-26. **Author:** assistant. **Status:** Trial results for a decision. **No image ran on hardware or in an emulator.**
- **Basis:** firmware at `2f45720`, Zephyr v4.5.0, Zephyr SDK 1.0.1, board `esp32c3_devkitm`.

## 1. Size
A copy of `sw/app` outside the repository got one more file, which used the scan, the join, the access point, the DHCP server and mDNS, so that the linker keeps them.
The libraries of Espressif came by git at the commits of the Zephyr module. The SHA-256 of the 8 libraries for Wi-Fi was equal to that in `module.yml`.
The Bluetooth library was not there, so the check of Zephyr for all libraries was switched off for the trial. CI must download all of them.

`dram0` has 378 640 bytes for data and code in RAM together. Command: `west build -b esp32c3_devkitm app -- -DEXTRA_CONF_FILE=<files>`.

| Image | Extra configuration | dram0 | Flash |
|---|---|---|---|
| Station | A | 224 496 | 657 572 |
| Station, access point | A, B | 228 384 | 657 652 |
| Station, push | A, `push_check.conf` | 322 304 | 800 116 |
| Station, push, poll | A, `push_check.conf`, `poll_check.conf` | 360 368 | 807 252 |
| All | A, B, `push_check.conf`, `poll_check.conf` | 364 272 | 807 348 |
| All, one worker, TLS heap of 60 000 | the same, C | 342 640 | 807 348 |
| The same, with all options of plan 39 but the larger tables | the same, D without its last two lines | 342 656 | 873 492 |
| The same, with larger tables | the same, D | 346 448 | 873 492 |
| All, with `CONFIG_ESP32_WIFI_ENTERPRISE` | - | does not compile: `__errno_t` is not known in `time.h`, from `tls_mbedtls.c` | - |

D switches on options. It does not add code that calls PBKDF2, so the linker can have left some of it out.

A:

```
CONFIG_WIFI=y
CONFIG_NETWORKING=y
CONFIG_NET_L2_ETHERNET=y
CONFIG_NET_L2_WIFI_MGMT=y
CONFIG_NET_IPV4=y
CONFIG_NET_IPV6=n
CONFIG_NET_TCP=y
CONFIG_NET_UDP=y
CONFIG_NET_SOCKETS=y
CONFIG_NET_DHCPV4=y
CONFIG_NET_LOOPBACK=n
CONFIG_NET_MGMT=y
CONFIG_NET_MGMT_EVENT=y
CONFIG_NET_MGMT_EVENT_INFO=y
CONFIG_ENTROPY_GENERATOR=y
CONFIG_LUMNAL_IDENTITY_ENTROPY=y
CONFIG_DNS_RESOLVER=y
CONFIG_NET_HOSTNAME_ENABLE=y
CONFIG_MDNS_RESPONDER=y
```

B:

```
CONFIG_WIFI_NM=y
CONFIG_WIFI_USAGE_MODE_STA_AP=y
CONFIG_NET_DHCPV4_SERVER=y
CONFIG_NET_IF_MAX_IPV4_COUNT=2
```

C:

```
CONFIG_LUMNAL_PUSH_WORKERS=1
CONFIG_MBEDTLS_HEAP_SIZE=60000
CONFIG_ESP32_WIFI_IRAM_OPT=n
CONFIG_ESP32_WIFI_RX_IRAM_OPT=n
```

D:

```
CONFIG_LUMNAL_PUSH_WORKERS=1
CONFIG_MBEDTLS_HEAP_SIZE=60000
CONFIG_ESP32_WIFI_ENABLE_WPA3_SAE=y
CONFIG_PSA_WANT_ALG_PBKDF2_HMAC=y
CONFIG_NET_HOSTNAME_DYNAMIC=y
CONFIG_NET_DHCPV4_SERVER_OPTION_DNS_ADDRESS="192.168.4.1"
CONFIG_WIFI_STA_AUTO_DHCPV4=n
CONFIG_NET_DHCPV4_SERVER_ADDR_COUNT=1
CONFIG_NET_DHCPV4_OPTION_NTP_SERVER=y
CONFIG_REBOOT=y
CONFIG_NET_MAX_CONTEXTS=10
CONFIG_NET_MAX_CONN=10
```

## 2. A browser and one connection at a time
Chromium (Playwright) against a Python server with TLS 1.2, one thread, a certificate that signed itself, and a delay in each handshake to copy a slow chip. A page of 30 KB, then five requests with `fetch`.

| Server | Handshakes | Page | Five requests |
|---|---|---|---|
| Closes after each answer, 1 s delay | 12 | 2.0 s | 10.0 s |
| Keeps the connection for 300 ms, 1 s delay | 2 | 2.0 s | below 0.1 s |

The test accepted the certificate with an option of Playwright. Not tried: a person who accepts the warning, Safari, Firefox, a phone.

The server with the open connection:

```python
import socket,ssl,sys,threading,time,json
# one connection at a time; hs = extra time of a handshake; idle = limit for the first byte
def serve(port,hs,idle,log):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain('c.pem','k.pem'); ctx.maximum_version=ssl.TLSVersion.TLSv1_2
    ctx.options|=ssl.OP_NO_TICKET
    l=socket.socket(); l.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); l.bind(('127.0.0.1',port)); l.listen(4)
    page=b'<!doctype html><meta charset=utf-8><link rel=icon href="data:,"><body>x<script>window.n=0;async function g(){try{let r=await fetch("/api/state");await r.json();window.n++}catch(e){window.err=(window.err||0)+1}}(async()=>{for(let i=0;i<5;i++)await g();window.done=1})()</script>'+b' '*30000
    t0=time.time()
    while True:
        c,_=l.accept(); a=time.time(); c.settimeout(2)
        try:
            time.sleep(hs); s=ctx.wrap_socket(c,server_side=True)
        except Exception as e: log.append((round(a-t0,2),round(time.time()-a,2),'handshake '+type(e).__name__)); c.close(); continue
        try:
            r=''; end=time.time()+3; first=True
            while True:
                s.settimeout(max(.01,min(idle if first else .3,end-time.time())))
                try: d=s.recv(4096)
                except Exception:
                    if first: raise
                    break
                if not d: break
                first=False
                p=d.split()[1]; b=page if p==b'/' else b'{"a":1}'
                s.settimeout(3); s.sendall(b'HTTP/1.1 200 OK\r\nConnection: keep-alive\r\nContent-Type: '+(b'text/html' if p==b'/' else b'application/json')+b'\r\nContent-Length: '+str(len(b)).encode()+b'\r\n\r\n'+b); r+=p.decode()+' '
        except Exception as e: r='idle '+type(e).__name__
        log.append((round(a-t0,2),round(time.time()-a,2),r))
        try: s.close()
        except Exception: pass
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for i,(hs,idle) in enumerate([(0,.5),(.5,.5),(1,.5),(1,.3)]):
        log=[]; threading.Thread(target=serve,args=(9460+i,hs,idle,log),daemon=True).start(); time.sleep(.2)
        x=b.new_context(ignore_https_errors=True); g=x.new_page(); t=time.time()
        try:
            g.goto(f'https://127.0.0.1:{9460+i}/',timeout=20000); a=time.time()-t; g.wait_for_function('window.done',timeout=30000); print(f'hs {hs} idle {idle}: page {a:.1f}s, 5 calls {time.time()-t-a:.1f}s, errors {g.evaluate("window.err||0")}')
        except Exception as e: print(hs,idle,'FAIL',str(e)[:80])
        print('  ',log); x.close()
```
