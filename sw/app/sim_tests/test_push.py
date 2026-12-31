# SPDX-License-Identifier: Apache-2.0
"""TC-381, TC-382 (plan 36 N4 to N13, N16): messages over TLS to the running simulation.

The clients are curl, openssl and Python, not the code of the firmware. In the simulation the code
of the firmware takes no time, so these tests show the order and the limits, not the speed (SW-002).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import random
import re
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright
from simulation import (
    CHROMIUM,
    DARK,
    FLOW,
    HIGH_UA,
    ROOT,
    STALE,
    URL,
    Simulation,
    frame,
    post,
    request,
    ring,
    show,
    wait_for,
)

HOST, PORT = "127.0.0.1", 8443
PUSH_URL = f"https://{HOST}:{PORT}/api/v1/push"
GREEN, GREY = "00c300", "333333"
LIMIT_S = 5.0  # SW-026
SLACK_S = 0.7  # the PC and the sockets, on top of a limit of the firmware


def info() -> dict:
    status, text = request("GET", "/push-info")
    assert status == 200
    return json.loads(text)


def tls(timeout: float = 6) -> ssl.SSLSocket:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    raw = socket.create_connection((HOST, PORT), timeout=timeout)
    # as curl does; else the request waits 40 ms for the last part of a TLS 1.3 handshake
    raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return context.wrap_socket(raw)


def text_of(
    body: bytes, token: str | None, path: str = "/api/v1/push", method: str = "POST"
) -> bytes:
    auth = f"Authorization: Bearer {token}\r\n" if token is not None else ""
    head = f"{method} {path} HTTP/1.1\r\nHost: x\r\n{auth}Content-Length: {len(body)}\r\n\r\n"
    return head.encode() + body


def answer(client: socket.socket) -> bytes:
    data = b""
    try:
        while part := client.recv(4096):
            data += part
    except (ConnectionError, ssl.SSLError):
        pass
    return data


def code_of(data: bytes) -> int:
    match = re.match(rb"HTTP/1\.1 (\d{3}) ", data)
    return int(match[1]) if match else 0


def exchange(data: bytes) -> int:
    with tls() as client:
        client.sendall(data)
        return code_of(answer(client))


def send(token: str | None, **message: object) -> int:
    return exchange(text_of(json.dumps(message).encode(), token))


def send_later(token: str, **message: object) -> int:
    """After 429, as a real sender does: the limit is 10 requests in a second."""
    for _ in range(30):
        code = send(token, **message)
        if code != 429:
            return code
        time.sleep(0.1)
    return code


def ends_in(client: socket.socket, since: float) -> float:
    """The time until the other side ends the connection, without a word from here."""
    client.settimeout(10)
    try:
        while client.recv(4096):
            pass
    except TimeoutError:
        return float("inf")
    except OSError:
        pass
    return time.monotonic() - since


@pytest.fixture
def token(sim) -> str:
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    return info()["token"]


# ---- the identity (N4, N11) ----


def certificate() -> bytes:
    with tls() as client:
        return client.getpeercert(binary_form=True)


def test_the_identity_stays_after_a_new_start_and_is_not_in_the_log() -> None:
    first = Simulation("-seed=1")
    before, cert = info(), certificate()
    output = [first.stop()]
    first.args[-1] = "-seed=2"  # other random numbers: a new key would be another one
    first.start()
    after = info()
    assert send(after["token"], state="success") == 200
    assert certificate() == cert
    assert after == before
    output.append(first.stop())
    assert "new identity" in output[0]
    assert "new identity" not in output[1]
    for text in output:
        assert text.count(before["pin"]) == 1, "the start gives the fingerprint one time"
        assert before["token"] not in text
    other = Simulation("-seed=3")
    assert info()["token"] != before["token"]
    assert info()["pin"] != before["pin"]
    other.stop()


def test_openssl_and_curl_accept_the_certificate(sim, tmp_path) -> None:
    (tmp_path / "c.der").write_bytes(certificate())

    def openssl(*args: str, data: bytes | None = None) -> bytes:
        return subprocess.run(
            ["openssl", *args], input=data, cwd=tmp_path, check=True, capture_output=True
        ).stdout

    text = openssl("x509", "-inform", "DER", "-in", "c.der", "-noout", "-text").decode()
    assert "ASN1 OID: prime256v1" in text
    assert "ecdsa-with-SHA256" in text
    assert "Version: 3" in text
    assert re.search(r"Not Before: Jan +1 00:00:00 2000 GMT", text)
    assert re.search(r"Not After : Dec 31 23:59:59 2049 GMT", text)
    pem = openssl("x509", "-inform", "DER", "-in", "c.der", "-pubkey")
    key = openssl("pkey", "-pubin", "-outform", "DER", data=pem)
    values = info()
    assert values["pin"] == base64.b64encode(hashlib.sha256(key).digest()).decode()
    # the name that a browser needs; from the MAC address of the simulated radio (plan 39)
    assert re.search(r"Subject: CN ?= ?lumnal-514d01\.local", text)
    assert "DNS:lumnal-514d01.local" in text
    (tmp_path / "self.pem").write_bytes(pem)
    openssl("verify", "-CAfile", "self.pem", "self.pem")  # signed with its own key

    def curl(pin: str) -> subprocess.CompletedProcess:
        command = ["curl", "-sk", "--noproxy", "*", "-m", "5", "-w", "%{http_code}"]
        command += [
            "--pinnedpubkey",
            f"sha256//{pin}",
            "-H",
            f"Authorization: Bearer {values['token']}",
        ]
        command += ["-d", '{"state":"success"}', PUSH_URL]
        return subprocess.run(command, capture_output=True, text=True, check=False)

    assert curl(values["pin"]).stdout == "200"
    assert (
        curl(base64.b64encode(bytes(32)).decode()).returncode == 90
    )  # CURLE_SSL_PINNEDPUBKEYNOTMATCH


# ---- TC-400: the mechanisms (SW-038) ----


def handshake(version: ssl.TLSVersion, ciphers: str = "", options: int = 0) -> tuple:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    if ciphers:
        context.set_ciphers(ciphers)
    context.minimum_version = context.maximum_version = version
    context.options |= options
    with (
        socket.create_connection((HOST, PORT), timeout=6) as raw,
        context.wrap_socket(raw) as client,
    ):
        return client.version(), client.cipher()[0]


def test_the_mechanisms_of_the_receiver(sim) -> None:
    v1_1, v1_2, v1_3 = ssl.TLSVersion.TLSv1_1, ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3
    assert handshake(v1_3) == ("TLSv1.3", "TLS_AES_256_GCM_SHA384")
    assert handshake(v1_2) == ("TLSv1.2", "ECDHE-ECDSA-AES256-GCM-SHA384")
    small = "ECDHE-ECDSA-AES128-GCM-SHA256"
    assert handshake(v1_2, small) == ("TLSv1.2", small)
    for version, ciphers, options in [
        (v1_2, "", 1),  # SSL_OP_NO_EXTENDED_MASTER_SECRET: no permission exists here
        (v1_2, "ECDHE-ECDSA-CHACHA20-POLY1305", 0),
        (v1_1, "ALL@SECLEVEL=0", 0),
    ]:
        with pytest.raises((ssl.SSLError, ConnectionError)):
            handshake(version, ciphers, options)
    assert handshake(v1_3)[0] == "TLSv1.3", "it still answers"


def test_a_browser_that_wants_aes_128_first(sim) -> None:
    """Many browsers do; TLS 1.3 takes the order of the client."""
    done = subprocess.run(
        ["openssl", "s_client", "-connect", f"{HOST}:{PORT}", "-tls1_3", "-ciphersuites"]
        + ["TLS_AES_128_GCM_SHA256:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_256_GCM_SHA384"],
        input=b"", capture_output=True, check=False,
    )  # fmt: skip
    assert b"Cipher is TLS_AES_256_GCM_SHA384" in done.stdout


def test_a_damaged_identity_gives_a_new_one(sim) -> None:
    before = info()
    sim.stop()
    file = Path(sim.folder.name) / "flash.bin"
    data = bytearray(file.read_bytes())
    start = 0x108000  # id_partition in native_sim_native_64.overlay
    area = data[start : start + 0x8000]
    data[start : start + 0x8000] = bytes(b ^ 0x10 if b != 0xFF else b for b in area)
    file.write_bytes(data)
    sim.args.append("-seed=7")  # else the random numbers repeat, and the identity too
    sim.start()
    after = info()
    assert after["token"] != before["token"]
    assert after["pin"] != before["pin"]
    assert send(after["token"], state="success") == 200


# ---- the messages (N5, N6) ----


def test_100_messages_change_the_light_in_time(token) -> None:
    """SYS-003: within 1 s, 95 of 100 or more. SYS-009 holds changes faster than 0.35 s."""
    wanted = {"success": GREEN, "unstable": None}
    late = []
    for i in range(100):
        state = list(wanted)[i % 2]
        begin = time.monotonic()
        assert send_later(token, state=state) == 200
        try:
            wait_for(
                lambda s, green=state == "success": (
                    (s["f"][0] == GREEN) == green and s["f"][0] not in (GREY, DARK)
                ),
                1.0,
            )
        except AssertionError:
            late.append(i)
        time.sleep(max(0.0, 0.35 - (time.monotonic() - begin)))
    assert len(late) <= 5, late


def test_http_without_tls_changes_nothing(token) -> None:
    before = wait_for(ring(GREY))
    with socket.create_connection((HOST, PORT), timeout=6) as client:
        client.sendall(text_of(b'{"state":"success"}', token))
        data = answer(client)
    assert b"HTTP" not in data
    assert len(data) <= 7, "at most the alert of TLS"
    time.sleep(0.5)
    assert frame()["f"] == before["f"]


BIG = b'{"state":"' + b"a" * 1100 + b'"}'
GOOD = b'{"state":"success"}'


@pytest.mark.parametrize(
    ("make", "code"),
    [
        (lambda t: text_of(GOOD, t, path="/other"), 404),
        (lambda t: text_of(GOOD, t, path="/"), 405),  # the page
        (lambda t: text_of(GOOD, t, method="PUT"), 405),
        (lambda t: text_of(GOOD, None), 401),
        (lambda t: text_of(GOOD, "0" * 32), 401),
        (lambda t: text_of(GOOD, t[:-1]), 401),
        (lambda t: text_of(BIG, t), 413),
        (lambda t: text_of(BIG, None), 401),
        (lambda t: text_of(b"success", t), 400),
        (lambda t: text_of(b'{"state":"no-such-state"}', t), 400),
        (lambda t: text_of(b'{"state":"success","level":1}', t), 400),
        (lambda t: text_of(b'{"level":1000001}', t), 400),
        (lambda t: b"nonsense\r\n\r\n", 400),
        (lambda t: b"GET / HTTP/1.1\r\nX: " + b"a" * 3000 + b"\r\n\r\n", 400),
    ],
)
def test_a_refused_message_changes_no_led(token, make, code) -> None:
    before = wait_for(ring(GREY))
    assert exchange(make(token)) == code
    time.sleep(0.2)
    assert frame()["f"] == before["f"]
    assert send(token, state="success") == 200
    wait_for(ring(GREEN))


def test_a_flow_without_a_push_input(token) -> None:
    post("/flow", preset="jenkins-build")
    wait_for(lambda s: s["preset"] == "jenkins-build")
    before = frame()
    assert send(token, state="success") == 409
    assert send(token, heartbeat=True) == 409
    time.sleep(0.2)
    assert frame()["f"] == before["f"]


def test_a_level(token) -> None:
    post("/flow", preset="level-gauge")
    wait_for(lambda s: s["preset"] == "level-gauge")
    assert send(token, level=50) == 200
    wait_for(lambda s: 0 < sum(led != DARK for led in s["f"]) < 32)


def test_more_than_10_messages_in_a_second(sim) -> None:
    """The clock of the simulation has half the speed: a slow PC cannot do 11 handshakes in 1 s."""
    sim.stop()
    sim.args.append("-rt-ratio=0.5")
    sim.start()
    token = info()["token"]
    codes = [send(token, state="success") for _ in range(12)]
    assert codes[:10] == [200] * 10
    assert 429 in codes[10:]
    # requests without the token do not take a place
    time.sleep(2.2)
    assert [send("0" * 32, state="success") for _ in range(12)] == [401] * 12
    assert send(token, state="success") == 200
    log = sim.stop()
    assert log.count("requests refused") == 1, "one line in 10 s"
    assert token not in log
    sim.start()


# ---- clients that stop or send nonsense (N7 to N10, N13) ----


def test_a_client_with_half_a_request(token) -> None:
    """SW-026, D120: it holds the only connection until its limit."""
    client = tls()
    begin = time.monotonic()
    client.sendall(text_of(GOOD, token)[:-3])
    assert send(token, state="success") == 200
    assert 2.0 < time.monotonic() - begin < 3.0 + SLACK_S
    assert ends_in(client, begin) < LIMIT_S + SLACK_S
    client.close()


def test_a_silent_client(token) -> None:
    """The first byte must come within 1 s after the handshake."""
    client = tls()
    begin = time.monotonic()
    assert send(token, state="success") == 200
    assert time.monotonic() - begin < 1.0 + SLACK_S
    assert ends_in(client, begin) < 1.0 + SLACK_S
    client.close()


def test_a_client_that_stops_in_the_handshake(token) -> None:
    client = socket.create_connection((HOST, PORT), timeout=6)
    begin = time.monotonic()
    client.sendall(b"\x16")
    time.sleep(0.1)
    assert send(token, state="success") == 200
    assert time.monotonic() - begin < 2.0 + SLACK_S
    assert ends_in(client, begin) < LIMIT_S + SLACK_S
    client.close()


def test_five_stopped_clients(token, record_property) -> None:
    """Measured, without a limit of its own (plan 36 section 7)."""
    begin = time.monotonic()
    stopped = [socket.create_connection((HOST, PORT), timeout=6) for _ in range(5)]
    for client in stopped:
        client.sendall(b"\x16")
    time.sleep(0.1)
    with ThreadPoolExecutor(1) as pool:
        sending = pool.submit(lambda: [send_patient(token)])
        assert sending.result(30) == [200]
    delay = time.monotonic() - begin
    record_property("delay_s", round(delay, 1))
    print(f"with 5 stopped clients the message took {delay:.1f} s")
    for client in stopped:
        client.close()


def send_patient(token: str) -> int:
    with tls(timeout=25) as client:
        client.sendall(text_of(GOOD, token))
        return code_of(answer(client))


def test_50_failed_handshakes(token) -> None:
    """One after the other. Many at once fill the queue of the port, and the next client tries again
    after 1 s (its TCP does that)."""
    for _ in range(50):
        with socket.create_connection((HOST, PORT), timeout=6) as client:
            client.sendall(b"this is not TLS\r\n\r\n")
            answer(client)
    begin = time.monotonic()
    assert send(token, state="success") == 200
    assert time.monotonic() - begin < 1.0


def test_a_client_that_floods_the_handshake(token) -> None:
    """Mbed TLS reads warning alerts in a loop of its own, without a look at the time (RV-050)."""
    alerts = bytes.fromhex("150303000201 5a") * 2000
    begin = time.monotonic()
    ended = begin
    with socket.create_connection((HOST, PORT), timeout=2) as client:
        try:
            while ended - begin < 3 * LIMIT_S:
                client.sendall(alerts)
                ended = time.monotonic()
        except OSError:
            ended = time.monotonic()
    assert ended - begin < LIMIT_S + SLACK_S
    assert send(token, state="success") == 200


def test_a_client_that_never_reads(token) -> None:
    """The answer fits in the buffers of the socket, so this does not block the send."""
    client = socket.socket()
    client.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1)
    client.settimeout(6)
    client.connect((HOST, PORT))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    with context.wrap_socket(client) as wrapped:
        begin = time.monotonic()
        wrapped.sendall(text_of(BIG, token))
        time.sleep(LIMIT_S)
        assert ends_in(wrapped, begin) < LIMIT_S + SLACK_S
    assert send(token, state="success") == 200


def test_10_messages_at_the_same_time(token) -> None:
    frames = []
    stop = threading.Event()

    def watch() -> None:
        while not stop.is_set():
            frames.append((time.monotonic(), frame()["n"]))
            time.sleep(0.05)

    watcher = threading.Thread(target=watch)
    assert send(token, state="building") == 200  # moves, so there are frames
    watcher.start()
    begin = time.monotonic()
    with ThreadPoolExecutor(10) as pool:
        codes = list(pool.map(lambda _: send(token, state="building"), range(10)))
    assert time.monotonic() - begin < LIMIT_S
    stop.set()
    watcher.join()
    assert set(codes) <= {200, 429}
    assert codes.count(200) >= 9  # the first message was one of the 10
    assert all(b[1] > a[1] for a, b in zip(frames, frames[4:], strict=False)), "the frames go on"


def random_connection(seed: int) -> bool:
    """False: the queue of the port was full until the time limit of the client."""
    numbers = random.Random(seed)
    data = numbers.randbytes(numbers.randrange(1, 3000))
    try:
        if seed % 2 == 0:  # behind the handshake
            head = b"" if seed % 4 == 0 else b"POST /api/v1/push HTTP/1.1\r\n"
            with tls(timeout=20) as client:
                client.sendall(head + data)
                assert code_of(answer(client)) in (0, 400, 401)
        else:
            with socket.create_connection((HOST, PORT), timeout=20) as client:
                client.sendall(data)
    except TimeoutError:
        return False
    except (ConnectionError, ssl.SSLError):
        pass  # the receiver may end the connection at any moment
    return True


def test_500_random_connections(token) -> None:
    before = wait_for(ring(GREY))
    with ThreadPoolExecutor(20) as pool:
        arrived = sum(pool.map(random_connection, range(500)))
    assert arrived >= 450
    assert frame()["f"] == before["f"]
    assert send(token, state="success") == 200


# ---- old states (N12) ----


def test_repeated_states_and_silence() -> None:
    """SYS-033. Five times faster than real time; faster makes the limits of TLS too short."""
    simulation = Simulation("-rt-ratio=5")
    try:
        post("/inputs", cc_ok_1a5=True)
        wait_for(lambda s: s["budget_ua"] == HIGH_UA, 10)
        token = info()["token"]
        # only a sign of life: no state is made up
        assert send_later(token, heartbeat=True) == 200
        time.sleep(0.5)
        assert frame()["f"][0] == GREY
        for _ in range(3):  # each 2 min, for 6 min
            assert send_later(token, state="success") == 200
            end = time.monotonic() + 24
            while time.monotonic() < end:
                assert frame()["rank"] == FLOW
                time.sleep(0.5)
        # 5 min after the last message; 2 of them are over
        begin = time.monotonic()
        wait_for(lambda s: s["rank"] == STALE, 45)
        assert 30 < time.monotonic() - begin < 42
        assert send_later(token, state="success") == 200
        wait_for(lambda s: s["rank"] == FLOW and s["f"][0] == GREEN, 3)
    finally:
        simulation.stop()


# ---- the panel (N16) ----


@pytest.fixture
def page(token) -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page(viewport={"width": 1100, "height": 1000})
        page.goto(URL)
        page.wait_for_function("shapes.length === 36 && last !== null")
        page.wait_for_function("document.getElementById('push-token').textContent !== ''")
        yield page
        browser.close()


def test_the_command_of_the_panel_makes_the_ring_green(page, token) -> None:
    values = info()
    assert values["url"] == PUSH_URL
    assert page.inner_text("#push-url") == PUSH_URL
    assert page.inner_text("#push-token") == token
    assert page.inner_text("#push-pin") == values["pin"]
    assert page.is_hidden("#no-receiver")
    page.click("#copy")
    page.wait_for_function("document.getElementById('copied').textContent !== ''")
    command = page.inner_text("#command")
    env = {**os.environ, "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"}
    subprocess.run(command, shell=True, cwd=ROOT, env=env, check=True, timeout=20)  # noqa: S602
    wait_for(ring(GREEN))


def test_a_message_during_a_test_frame_shows_after_it(token) -> None:
    show(-1, "0000ff")
    assert send(token, state="success") == 200
    time.sleep(0.5)
    assert frame()["test"]
    assert frame()["f"][0].startswith("0000")
    post("/test/end")
    wait_for(ring(GREEN))


def test_the_token_is_only_for_this_computer(sim) -> None:
    status, text = request("GET", "/push-info", headers={"Host": "evil.example:8081"})
    assert (status, text) == (403, b"")


def test_the_receiver_is_only_on_the_loopback(sim) -> None:
    listening = set()
    for line in Path("/proc/net/tcp").read_text(encoding="ascii").splitlines()[1:]:
        address, state = line.split()[1], line.split()[3]
        host, port = address.split(":")
        if state == "0A" and int(port, 16) == PORT:
            listening.add(socket.inet_ntoa(struct.pack("<I", int(host, 16))))
    assert listening == {HOST}


def test_a_taken_port_is_tried_again() -> None:
    with socket.create_server((HOST, PORT)):
        simulation = Simulation()
        time.sleep(1.5)
    try:
        end = time.monotonic() + 5
        while True:
            try:
                certificate()
                break
            except OSError:
                assert time.monotonic() < end
                time.sleep(0.2)
    finally:
        output = simulation.stop()
    assert f"port {PORT} does not open" in output
