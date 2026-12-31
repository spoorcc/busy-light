# SPDX-License-Identifier: Apache-2.0
"""TC-387, TC-388, TC-006, TC-007, TC-010, TC-030, TC-031, TC-358 (plan 38 M8 to M16): the running
simulation asks servers of this test for the state of a job. See fake_jenkins.py.

The names are looked up by the PC, and the code of the firmware takes no time here. So these tests
show the order and the limits, not the speed or the memory of the device (plan 38 A1, A2).
"""

from __future__ import annotations

import base64
import json
import re
import ssl
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor

import fake_jenkins as fake
import pytest
from fake_jenkins import Certificates, Jenkins, TimeServer, answer, body
from playwright.sync_api import Page, expect, sync_playwright
from simulation import (
    CHROMIUM,
    DARK,
    ERROR,
    FLOW,
    HIGH_UA,
    JSON_TYPE,
    ROOT,
    STALE,
    URL,
    Simulation,
    frame,
    post,
    request,
    ring,
    wait_for,
)
from test_push import info, send, send_later

USER, TOKEN = "robot", "Tok3nOfTheRobot"
LOGIN = base64.b64encode(f"{USER}:{TOKEN}".encode())
GREEN, RED, PURPLE, YELLOW, GREY = "00c300", "c30000", "4b0078", "6b5700", "333333"
POLL_S = 20.0  # SW-028
SLACK_S = 1.0  # the PC


def jenkins() -> dict:
    for _ in range(20):  # 409: another request to the same address
        status, text = request("GET", "/jenkins")
        if status == 200:
            return json.loads(text)
        assert status == 409
        time.sleep(0.02)
    raise AssertionError("/jenkins is always busy")


def save(**fields: object) -> tuple[int, dict]:
    status, text = request("POST", "/jenkins", json.dumps(fields).encode(), JSON_TYPE)
    return status, json.loads(text)


def until(check: Callable[[dict], bool], limit_s: float = POLL_S + 3) -> dict:
    end = time.monotonic() + limit_s
    while True:
        now = jenkins()
        if check(now):
            return now
        assert time.monotonic() < end, f"not reached in {limit_s} s: {now}"
        time.sleep(0.05)


def polled(now: dict) -> bool:
    return now["reason"] != "never"


@pytest.fixture(scope="session")
def certificates(tmp_path_factory) -> Certificates:
    return Certificates(tmp_path_factory.mktemp("certificates"))


@pytest.fixture
def servers(certificates) -> Iterator[Callable[..., Jenkins]]:
    made = []

    def make(name: str = "ec", reply: object = fake.GOOD, **more: object) -> Jenkins:
        made.append(Jenkins(certificates, name, reply, **more))
        return made[-1]

    yield make
    for server in made:
        server.close()


@pytest.fixture
def clock() -> Iterator[TimeServer]:
    server = TimeServer()
    yield server
    server.close()


class Use:
    """Saves a connection to a server, and waits for the first result."""

    def __init__(self, certificates: Certificates, clock: TimeServer) -> None:
        self.certificates, self.clock = certificates, clock

    def save(self, url: str, authority: str = "ec", clock: TimeServer | None = None) -> None:
        time_server = f"localhost:{(clock or self.clock).port}"
        cert = self.certificates.der(authority)
        got = save(url=url, user=USER, token=TOKEN, time=time_server, cert=cert)
        assert got == (200, {"seq": 0})

    def poll(self, url: str, authority: str = "ec", clock: TimeServer | None = None) -> dict:
        self.save(url, authority, clock)
        return until(polled)


@pytest.fixture
def use(certificates, clock) -> Use:
    return Use(certificates, clock)


def light(preset: str = "jenkins-build") -> None:
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    post("/flow", preset=preset)
    wait_for(lambda s: s["preset"] == preset)


@pytest.fixture
def lit(sim) -> Simulation:
    light()
    return sim


# ---- M8: the results of Jenkins ----


def test_each_result_shows_its_colour(lit, use, servers) -> None:
    server = servers()
    for name, text, colour in [
        ("success", body("SUCCESS"), GREEN),
        ("unstable", body("UNSTABLE"), YELLOW),
        ("failure", body("FAILURE"), RED),  # it blinks
        ("aborted", body("ABORTED"), PURPLE),
        ("unknown", fake.NO_BUILD, GREY),
    ]:
        server.reply = answer(200, text)
        assert use.poll(server.url)["state"] == name
        wait_for(ring(colour))
    server.reply = answer(200, body(None, building=True))
    assert use.poll(server.url)["state"] == "building"
    wait_for(lambda s: "0000c3" in s["f"][:32] and DARK in s["f"][:32])  # blue goes round


def test_the_request_and_a_change_of_the_job(lit, use, servers) -> None:
    """The change shows within the interval of the flow (30 s) and one poll (SYS-007)."""
    server = servers()
    now = use.poll(server.url)
    assert (now["reason"], now["http"], now["tries_left"]) == ("ok", 200, 3)
    lines = server.requests[0].decode().split("\r\n")
    assert lines[0] == "GET /job/app/api/json?tree=lastBuild%5Bbuilding,result%5D HTTP/1.1"
    assert f"Host: localhost:{server.port}" in lines
    assert f"Authorization: Basic {LOGIN.decode()}" in lines
    start = time.monotonic()
    server.reply = answer(200, body("ABORTED"))
    until(lambda s: s["state"] == "aborted", 30 + POLL_S)
    assert 25 < time.monotonic() - start < 32
    assert len(server.requests) == 2


@pytest.mark.parametrize("login", [True, False])
def test_answers_that_are_no_state(lit, use, servers, login) -> None:
    """J4 to J6, 503 and a body that is not JSON."""
    server = servers()
    cases = {
        "not_a_job": answer(200, fake.START_PAGE),
        "not_found": answer(404, b"x" * 5000),
        "http": answer(503, b"busy"),
        "answer": answer(200, b"<html>"),
    }
    cases = {"login": answer(401), "permission": answer(403)} if login else cases
    for reason, text in cases.items():
        server.reply = text
        now = use.poll(server.url)
        assert (now["reason"], now["state"]) == (reason, "")
        assert now["http"] == int(text.split(b" ", 2)[1])
        assert now["tries_left"] == (2 if login else 3)


# ---- M9: certificates ----


@pytest.mark.parametrize(
    ("name", "authority", "ciphers"),
    [
        ("rsa", "rsa", None),
        ("rsa", "rsa", "ECDHE-RSA-AES256-GCM-SHA384"),
        ("ec", "ec", "ECDHE-ECDSA-AES256-GCM-SHA384"),
        ("p384", "p384", None),
        ("sha512", "rsa", None),
        ("self", "self_cert", None),
        ("chain", "rsa", None),
    ],
)
def test_a_good_certificate(lit, use, servers, name, authority, ciphers) -> None:
    assert use.poll(servers(name, ciphers=ciphers).url, authority)["reason"] == "ok"


# ---- TC-400: the mechanisms (SW-038) ----

NO_EMS = 1  # SSL_OP_NO_EXTENDED_MASTER_SECRET of OpenSSL; Python has no name for it


def only(server: Jenkins, version: ssl.TLSVersion, options: int = 0) -> Jenkins:
    server.context.minimum_version = server.context.maximum_version = version
    server.context.options |= options
    return server


def permit(use: Use, url: str, authority: str = "ec", old: bool = True) -> dict:
    """The user ticks the box for the stored server."""
    cert = use.certificates.der(authority)
    clock = f"localhost:{use.clock.port}"
    assert save(url=url, user=USER, token=TOKEN, time=clock, cert=cert, old=old)[0] == 200
    now = until(polled)
    assert now["old"] is old
    return now


def test_the_best_mechanism_of_each_server(lit, use, servers) -> None:
    server = servers()
    assert use.poll(server.url)["reason"] == "ok"
    assert server.seen[-1] == ("TLSv1.3", "TLS_AES_256_GCM_SHA384")
    server = only(servers(), ssl.TLSVersion.TLSv1_2)
    assert use.poll(server.url)["reason"] == "ok"
    assert server.seen[-1] == ("TLSv1.2", "ECDHE-ECDSA-AES256-GCM-SHA384")
    server = only(servers(ciphers="ECDHE-ECDSA-AES128-GCM-SHA256"), ssl.TLSVersion.TLSv1_2)
    assert use.poll(server.url)["reason"] == "ok"


@pytest.mark.parametrize("version", [ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3])
def test_short_rsa_keys(lit, use, servers, version) -> None:
    server = only(servers("rsa2048"), version)
    assert use.poll(server.url, "rsa")["reason"] == "old"
    assert server.requests == [], "no login"
    assert permit(use, server.url, "rsa")["reason"] == "ok"
    count = len(server.requests)
    assert permit(use, server.url, "rsa", old=False)["reason"] == "old"
    assert len(server.requests) == count
    server = only(servers("rsa1024", ciphers="DEFAULT@SECLEVEL=0"), version)
    assert use.poll(server.url, "rsa")["reason"] == "weak"
    assert permit(use, server.url, "rsa")["reason"] == "weak"
    assert server.requests == []


def test_tls_1_2_without_extended_master_secret(lit, use, servers) -> None:
    server = only(servers(), ssl.TLSVersion.TLSv1_2, NO_EMS)
    assert use.poll(server.url)["reason"] == "old"
    assert server.requests == [], "no login"
    assert permit(use, server.url)["reason"] == "ok"


def test_tls_1_1_is_never_permitted(lit, use, servers) -> None:
    server = only(servers(ciphers="ALL@SECLEVEL=0"), ssl.TLSVersion.TLSv1_1)
    assert use.poll(server.url)["reason"] == "tls"
    assert permit(use, server.url)["reason"] == "tls"
    assert server.requests == []


def test_a_new_server_has_no_permission(lit, use, servers) -> None:
    first, second = (only(servers(), ssl.TLSVersion.TLSv1_2, NO_EMS) for _ in range(2))
    use.poll(first.url)
    assert permit(use, first.url)["reason"] == "ok"
    clock = f"localhost:{use.clock.port}"
    cert = use.certificates.der("ec")
    assert save(url=second.url, user=USER, token=TOKEN, time=clock, cert=cert, old=True)[0] == 200
    now = until(polled)
    assert (now["old"], now["reason"]) == (False, "old")
    assert second.requests == []


def test_an_ip_address(lit, use, servers) -> None:
    server = servers("ip")
    assert use.poll(server.url.replace("localhost", "127.0.0.1"))["reason"] == "ok"


def test_a_wrong_certificate_gets_no_login(lit, use, servers) -> None:
    for name, authority, reason in [
        ("ec", "other", "authority"),
        ("self", "ec", "authority"),
        ("wrong_name", "ec", "cert_name"),
        ("future", "ec", "cert_date"),
        ("past", "ec", "cert_name"),  # and expired: a new time does not help
        ("long", "rsa", "tls"),
    ]:
        server = servers(name)
        assert use.poll(server.url, authority)["reason"] == reason, name
        assert server.connections == 1
        assert server.requests == [], "not one byte of the request"


@pytest.mark.parametrize(
    ("kind", "reason", "limit_s"),
    [
        ("late", "cert_date", 3),
        ("one_lost", "ok", 5),
        ("old", "time", 8),
        ("silent", "time", 8),
        ("false", "time", 8),
    ],
)
def test_the_time(lit, use, servers, kind, reason, limit_s) -> None:
    server, clock = servers(), TimeServer(kind)
    start = time.monotonic()
    assert use.poll(server.url, clock=clock)["reason"] == reason
    assert time.monotonic() - start < limit_s
    assert clock.questions >= 1
    clock.close()
    if reason != "ok":
        assert server.requests == []


# ---- M10: other servers ----


def test_a_redirect_gets_no_login(lit, use, servers) -> None:
    other = servers()
    server = servers(reply=answer(302, b"", f"Location: {other.url}"))
    now = use.poll(server.url)
    assert (now["reason"], now["http"]) == ("redirect", 302)
    time.sleep(3)
    assert (len(server.requests), other.connections) == (1, 0)


def test_a_refused_address(lit, use) -> None:
    assert use.poll("https://169.254.1.1/job/app")["reason"] == "address"


# ---- M11: servers that hold the poll ----


def test_a_slow_handshake(lit, use, servers) -> None:
    """A busy board needs 2 to 4 s for it (measured 2026-12-31), and the limit was 2 s."""
    assert use.poll(servers(wait_s=3.0).url)["reason"] == "ok"


def test_slow_servers_and_messages_at_the_same_time(sim, use, servers) -> None:
    light("meeting-and-build")
    token = info()["token"]
    full = fake.FullPort()
    cases = [
        (full, "connect"),
        (servers(raw=fake.silent), "tls"),
        (servers(raw=fake.alerts), "tls"),
        (servers(reply=fake.silent), "timeout"),
        (servers(reply=fake.slow), "timeout"),
        (servers(reply=fake.endless), "answer"),
        (servers(reply=fake.trailers), "answer"),
        (servers(reply=fake.cut), "answer"),
    ]
    for server, reason in cases:
        use.save(server.url)
        start = time.monotonic()
        for i in range(1000):
            state, colour = (("free", GREEN), ("meeting", RED))[i % 2]
            sent = time.monotonic()
            assert send(token, state=state) == 200
            wait_for(ring(colour), 1)
            assert time.monotonic() - sent < 1, "a message arrives in 1 s during a poll"
            time.sleep(0.3)
            if polled(now := jenkins()):
                break
        assert now["reason"] == reason
        assert time.monotonic() - start < POLL_S + SLACK_S
    full.close()


# ---- M12: failures one after the other ----


@pytest.fixture
def quick() -> Iterator[Simulation]:
    """Simulated time runs 5 times faster."""
    simulation = Simulation("-rt-ratio=5")
    light()
    yield simulation
    simulation.stop()


def test_three_failures_and_a_return(quick, use, servers) -> None:
    server = servers()
    use.poll(server.url)
    wait_for(ring(GREEN))
    server.reply = answer(503)
    until(lambda s: s["reason"] == "http")
    assert frame()["f"][:32] == [GREEN] * 32, "the last state stays after one failure (SYS-010)"
    wait_for(lambda s: s["rank"] == ERROR, 20)
    assert sum(b"GET" in r for r in server.requests) == 4
    server.reply = fake.GOOD
    wait_for(lambda s: s["rank"] == FLOW, 10)
    wait_for(ring(GREEN))


@pytest.mark.parametrize("change_after", [None, 1, 2, 3])
def test_three_refused_logins(use, servers, change_after) -> None:
    """20 times faster. Not one "stale" on the way, and never a fourth login (RISK-071)."""
    simulation = Simulation("-rt-ratio=20")
    light()
    server = servers(reply=answer(401))
    use.save(server.url)
    ranks: list[int] = []

    def refused(n: int) -> Callable[[dict], bool]:
        def check(now: dict) -> bool:
            ranks.append(frame()["rank"])
            return now["tries_left"] == 3 - n

        return check

    for n in (1, 2, 3):
        until(refused(n), 20)
        if n == change_after:
            post("/flow", preset="jenkins-build")  # a new load, with "unknown"
    wait_for(lambda s: s["rank"] == ERROR)
    assert STALE not in ranks
    post("/flow", preset="meeting-and-build")
    wait_for(lambda s: s["preset"] == "meeting-and-build")
    wait_for(lambda s: s["rank"] == ERROR, 1)
    time.sleep(18)  # 6 min
    assert len(server.requests) == 3
    assert frame()["rank"] == ERROR
    server.reply = fake.GOOD
    assert use.poll(server.url)["reason"] == "ok", "a new save starts the polls again"
    simulation.stop()


# ---- M13: the stored connection, and changes during a poll ----


def test_the_connection_stays_until_it_is_removed(lit, use, servers) -> None:
    server = servers()
    use.poll(server.url)
    until(lambda s: s["store"] == "saved")
    assert TOKEN.encode() in flash(lit), "so the search at the end can find it"
    lit.stop()
    lit.start()
    post("/flow", preset="jenkins-build")
    now = until(polled)
    assert (now["url"], now["user"], now["token"], now["reason"]) == (server.url, USER, True, "ok")
    assert now["cert"]["name"] == "Test ec"
    polls = len(server.requests)
    assert request("POST", "/jenkins/remove", b"{}", JSON_TYPE)[0] == 200
    assert not (now := jenkins())["url"] and not now["user"] and not now["token"]
    until(lambda s: s["store"] == "wiped")
    assert save(url=server.url)[1]["error"] in ("cert", "time"), "nothing of the old one is kept"
    time.sleep(3)
    assert len(server.requests) == polls
    lit.stop()
    lit.start()
    assert jenkins()["url"] == ""
    assert LOGIN not in flash(lit) and TOKEN.encode() not in flash(lit)
    use.poll(server.url)


def flash(simulation: Simulation) -> bytes:
    with open(f"{simulation.folder.name}/flash.bin", "rb") as file:
        return file.read()


@pytest.mark.parametrize("step", ["tls", "answer", "late_401"])
@pytest.mark.parametrize("remove", [False, True])
def test_a_change_during_a_poll(lit, use, servers, step, remove) -> None:
    old = {
        "tls": lambda: servers(raw=fake.silent),
        "answer": lambda: servers(reply=fake.after(2, answer(200, body("ABORTED")))),
        "late_401": lambda: servers(reply=fake.after(2, answer(401))),
    }[step]()
    new = servers()
    use.save(old.url)
    end = time.monotonic() + 5
    while (old.connections if step == "tls" else len(old.requests)) == 0:
        assert time.monotonic() < end
        time.sleep(0.02)
    if remove:
        assert request("POST", "/jenkins/remove", b"{}", JSON_TYPE)[0] == 200
        time.sleep(4)
        now = jenkins()
        assert (now["url"], now["reason"], now["state"]) == ("", "never", "")
        assert frame()["f"][:32] == [GREY] * 32
    else:
        now = use.poll(new.url)
        assert (now["reason"], now["state"], now["tries_left"]) == ("ok", "success", 3)
        wait_for(ring(GREEN))
        time.sleep(2)
        assert jenkins()["state"] == "success"
        assert len(new.requests) == 1
    assert old.connections == 1


@pytest.mark.parametrize("step", ["time", "tcp"])
@pytest.mark.parametrize("remove", [False, True])
def test_a_change_before_tls(lit, use, servers, step, remove) -> None:
    """The change comes when the poll waits for the time, or for the answer of TCP."""
    old, full, silent = servers(), fake.FullPort(), TimeServer("silent")
    if step == "time":
        use.save(old.url, clock=silent)
    else:
        use.save(full.url)
    time.sleep(1)
    assert not polled(jenkins())
    if remove:
        assert request("POST", "/jenkins/remove", b"{}", JSON_TYPE)[0] == 200
        time.sleep(8)
        assert (jenkins()["url"], jenkins()["reason"]) == ("", "never")
    else:
        assert use.poll(servers().url)["reason"] == "ok", "it asks the new time server"
    assert old.requests == []
    if step == "time":
        assert silent.questions >= 1
    silent.close()
    full.close()


def test_a_change_before_the_login_sends_no_login(lit, use, servers) -> None:
    """The handshake of the old server ends after the change."""
    held = servers()

    def late(client) -> None:
        time.sleep(1)
        held.raw = None
        held.serve(client)

    held.raw = late
    use.save(held.url)
    end = time.monotonic() + 5
    while held.connections == 0:
        assert time.monotonic() < end
        time.sleep(0.02)
    assert use.poll(servers().url)["reason"] == "ok"
    assert held.requests == []


def test_the_token_goes_to_no_other_server(lit, use, servers, certificates) -> None:
    server, clock = servers(), f"localhost:{use.clock.port}"
    use.poll(server.url)
    other = {"url": servers().url, "user": USER, "time": clock}
    assert save(**other) == (400, {"error": "token_again"})
    new_authority = {**other, "url": server.url, "cert": certificates.der("other")}
    assert save(**new_authority) == (400, {"error": "token_again"})
    assert jenkins()["url"] == server.url
    same_server = {**other, "url": server.url + "2"}
    assert save(**same_server) == (200, {"seq": 0})
    until(polled)
    assert LOGIN in server.requests[-1]


# ---- M14: the token ----


def test_the_token_is_nowhere_to_read(lit, use, servers) -> None:
    server = servers()
    use.poll(server.url)
    server.reply = answer(401, TOKEN.encode())
    use.poll(server.url)
    answers = [request("GET", path)[1] for path in ("/jenkins", "/frame", "/push-info", "/")]
    answers.append(json.dumps(save(url="http://x", token=TOKEN)).encode())
    log = lit.stop().encode()
    assert b"localhost" in log
    for text in (*answers, log):
        assert TOKEN.encode() not in text and LOGIN not in text


# ---- M15: all TLS connections at the same time ----


def test_messages_and_polls_with_large_keys_together(sim, use, servers) -> None:
    light("meeting-and-build")
    token, server = info()["token"], servers("chain")
    done = False

    def messages(state: str) -> list[int]:
        codes = []
        while not done:
            codes.append(send_later(token, state=state))
        return codes

    with ThreadPoolExecutor(2) as pool:
        senders = [pool.submit(messages, state) for state in ("free", "meeting")]
        try:
            for _ in range(8):
                assert use.poll(server.url, "rsa")["reason"] == "ok"
        finally:
            done = True
        for sender in senders:
            codes = sender.result()
            assert len(codes) > 20 and set(codes) == {200}


# ---- M16: the section "Ask Jenkins" of the page ----

PANEL = (ROOT / "sw/app/src/sim/panel.html").read_text()
NAMES = (ROOT / "sw/app/src/web/jenkins_api.c").read_text()


@pytest.fixture
def page(sim) -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page(viewport={"width": 1100, "height": 1000})
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL)
        page.wait_for_function("last !== null && connection !== null")
        yield page
        browser.close()
        assert errors == []


def pem(der: str) -> bytes:
    return f"-----BEGIN CERTIFICATE-----\n{der}\n-----END CERTIFICATE-----\n".encode()


def choose(page: Page, content: bytes) -> None:
    file = {"name": "ca.pem", "mimeType": "application/x-pem-file", "buffer": content}
    page.set_input_files("#jenkins-in-cert", file)


def enter(page: Page, url: str, clock: TimeServer) -> None:
    page.fill("#jenkins-in-url", url)
    page.fill("#jenkins-in-user", USER)
    page.fill("#jenkins-in-token", TOKEN)
    page.fill("#jenkins-in-time", f"localhost:{clock.port}")


SAVE = "#jenkins-form button"


def test_the_page_saves_changes_and_removes(page, clock, certificates, servers) -> None:
    server = servers()
    result, error = page.locator("#jenkins-result"), page.locator("#jenkins-error")
    enter(page, server.url, clock)
    choose(page, pem(certificates.der("ec")))
    page.click(SAVE)
    expect(result).to_have_text("Not asked")
    expect(page.locator("#jenkins-remedy")).to_contain_text("does not use Jenkins")
    expect(page.locator("#jenkins-saved")).to_have_text("Saved")
    page.select_option("#preset", "jenkins-build")
    expect(result).to_have_text("success", timeout=25000)
    expect(page.locator("#jenkins-cert")).to_contain_text(", until 20")

    # the token is not in the page, now and after a new load
    assert page.input_value("#jenkins-in-token") == ""
    page.reload()
    expect(result).to_have_text("success")
    assert TOKEN not in page.content() + page.evaluate("JSON.stringify(connection)")
    assert page.input_value("#jenkins-in-token") == ""
    assert page.input_value("#jenkins-in-url") == server.url

    # another server needs the token again; the same server does not, and DER is good also
    page.click("#jenkins-title")
    page.fill("#jenkins-in-url", "https://other.example/job/app")
    page.click(SAVE)
    expect(error).to_contain_text("Enter the token again")
    expect(page.locator("#jenkins-in-token")).to_have_attribute("aria-invalid", "true")
    page.wait_for_timeout(1500)  # a new state does not take away what a person typed
    assert page.input_value("#jenkins-in-url") == "https://other.example/job/app"
    server.reply = answer(401)
    page.fill("#jenkins-in-url", server.url)
    choose(page, base64.b64decode(certificates.der("ec")))
    page.click(SAVE)
    expect(result).to_have_text("Login refused", timeout=25000)
    expect(page.locator("#jenkins-remedy")).to_contain_text("Tries before Lumnal stops: 2.")

    page.click("#remove")
    page.click("#remove-no")
    assert jenkins()["url"] == server.url
    page.click("#remove")
    page.click("#remove-yes")
    expect(page.locator("#jenkins-store")).to_contain_text("The connection is removed.")
    expect(page.locator("#jenkins-form")).to_be_hidden()
    assert jenkins()["url"] == ""


def test_the_page_refuses_a_wrong_file_before_it_sends(page, clock, certificates) -> None:
    sent: list[str] = []
    page.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
    error, good = page.locator("#jenkins-error"), certificates.der("ec")
    enter(page, "https://localhost:9/job/app", clock)
    page.click(SAVE)
    expect(error).to_have_text("Choose the certificate file of the authority.")
    der = base64.b64decode(good)
    key = b"-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n"
    for content, text in [
        (pem(good) + key, "private key"),
        (pem(good) * 2, "more than one certificate"),
        (b"-----BEGIN CERTIFICATE-----\n", "no certificate"),
        (b"hello", "not one certificate"),
        (der + b"x", "not one certificate"),
        (b"", "not one certificate"),
        (bytes.fromhex("308207003082068fa003") + bytes(1786), "maximum is 1480"),
        (bytes(70000), "too large"),
    ]:
        choose(page, content)
        page.click(SAVE)
        expect(error).to_contain_text(text)
    assert sent == []


def test_each_refusal_of_the_firmware_has_a_text(page, clock, certificates) -> None:
    names = set(re.findall(r'return "(\w+)";', NAMES))
    assert set(page.evaluate("Object.keys(REFUSALS)")) == names
    error = page.locator("#jenkins-error")
    choose(page, pem(certificates.der("ec")))
    for field, value, text in [
        ("url", "http://localhost/job/app", "https://"),
        ("user", "a:b", "colon"),
        ("token", "a b", "space"),
        ("time", "a b", "time server"),
    ]:
        enter(page, "https://localhost:9/job/app", clock)
        page.fill(f"#jenkins-in-{field}", value)
        page.click(SAVE)
        expect(error).to_contain_text(text)
        expect(page.locator(f"#jenkins-in-{field}")).to_have_attribute("aria-invalid", "true")
    assert jenkins()["url"] == ""


def test_each_reason_and_storage_state_has_a_text(page) -> None:
    """The states come from this test, not from the firmware."""
    reasons = set(re.findall(r'\[POLL_\w+\]\s*=\s*"(\w+)"', NAMES))
    stores = set(re.findall(r'\[CFG_\w+\]\s*=\s*"(\w+)"', NAMES))
    assert set(page.evaluate("Object.keys(REASONS)")) == reasons - {"never", "ok"}
    assert set(page.evaluate("Object.keys({...STORAGE, ...CLOSED})")) == stores
    state = {
        "url": "https://localhost/job/app",
        "user": USER,
        "token": True,
        "old": False,
        "time": "localhost",
        "cert": {"name": "Test", "until": "2036-01-01"},
        "reason": "ok",
        "http": 503,
        "state": "success",
        "age_s": 125,
        "tries_left": 3,
        "store": "saved",
    }

    def shown(**changes: object) -> str:
        text = json.dumps(state | changes)
        page.route("**/jenkins", lambda route: route.fulfill(json=json.loads(text)))
        page.evaluate("readJenkins()")
        return page.locator("#jenkins").inner_text()

    assert "success, 2 min ago" in shown()
    for reason, (what, remedy) in page.evaluate("REASONS").items():
        text = shown(reason=reason)
        assert what in text and remedy in text, reason
    assert "Error from the server (code 503)" in shown(reason="http")
    assert "does not ask again until you save" in shown(reason="login", tries_left=0)
    for store, text in page.evaluate("({...STORAGE, ...CLOSED})").items():
        assert text in shown(store=store), store
    text = shown(url="", store="pending")
    assert "being removed" in text and "Enter a connection" not in text
    text = shown(url="", store="failed")
    assert "comes back at the next start" in text and "Enter a connection" in text


def test_the_page_says_when_the_simulation_stopped_during_a_save(
    page, sim, clock, certificates
) -> None:
    enter(page, "https://localhost:9/job/app", clock)
    choose(page, pem(certificates.der("ec")))
    sim.stop()
    page.click(SAVE)
    expect(page.locator("#jenkins-error")).to_contain_text("Nothing was saved")


@pytest.mark.parametrize("width", [390, 320])
def test_the_form_fits_on_a_phone(page, width) -> None:
    page.set_viewport_size({"width": width, "height": 800})
    expect(page.locator(SAVE)).to_be_visible()
    for font in ("", "DejaVu Sans"):  # the second one is wide
        page.evaluate("font => { document.body.style.fontFamily = font; }", font)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), font
