# SPDX-License-Identifier: Apache-2.0
"""TC-389, TC-392, TC-394 (SYS-012, SYS-042, SW-030, SW-034; plan 39 section 6.2, P1, P6, P11):
the setup of a new device in the running simulation, by a browser and by raw requests."""

from __future__ import annotations

import hashlib
import http.client
import json
import socket
import ssl
import struct
import time

import pytest
from playwright.sync_api import Page, expect, sync_playwright
from simulation import CHROMIUM, ROOT, Simulation, post, wait_wifi, wifi

HOST = "127.0.0.1"
SETUP_PORT = 8080
MEASURE = (ROOT / "scripts/design_measure.js").read_text(encoding="utf-8")
SETUP = f"http://{HOST}:{SETUP_PORT}"
GOOD = {"ssid": "Home", "password": "correct horse", "open": False, "web": "a long password"}
HEADERS = {"Origin": SETUP, "Content-Type": "application/json"}


@pytest.fixture
def new_sim():
    simulation = Simulation("--new")
    wait_wifi("setup")
    yield simulation
    simulation.stop()


@pytest.fixture
def page(new_sim):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page(viewport={"width": 360, "height": 740})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if not is_ours(r.url) else None)
        page.goto(SETUP)
        yield page
        assert not errors
        browser.close()


def is_ours(url: str) -> bool:
    return url.startswith((f"{SETUP}/", "data:"))


def ask(method: str, path: str, body: object = None, headers: dict | None = None) -> tuple:
    connection = http.client.HTTPConnection(HOST, SETUP_PORT, timeout=8)
    text = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
    connection.request(method, path, text, HEADERS if headers is None else headers)
    answer = connection.getresponse()
    data = answer.read()
    connection.close()
    return answer.status, dict(answer.getheaders()), data


def api(path: str) -> dict:
    status, _, data = ask("GET", f"/api/v1/{path}")
    assert status == 200
    return json.loads(data)


def wait_setup(state: str, limit_s: float = 25) -> dict:
    end = time.monotonic() + limit_s
    while (now := api("setup"))["state"] != state:
        assert time.monotonic() < end, now
        time.sleep(0.1)
    return now


def fits(page: Page) -> bool:
    """DESIGN.md: no sideways scroll, no small text or control, and enough contrast."""
    findings = page.evaluate(MEASURE, True)
    assert not findings, findings
    return True


def test_the_setup_in_a_browser(new_sim, page) -> None:
    buttons = page.locator("#list button")
    expect(buttons).to_have_count(4)
    assert [b.split("\n")[0] for b in buttons.all_inner_texts()] == [
        "Home",
        "<b>Cafe</b>",
        "Upstairs",
        "Office",
    ]
    assert fits(page)
    # a wrong password: the reason, and the entries stay
    buttons.nth(0).click()
    page.get_by_label("Password of Home").fill("wrong horse")
    page.get_by_role("button", name="Continue").click()
    page.get_by_label("New password").fill("a long password")
    page.get_by_role("button", name="Connect Lumnal").click()
    expect(page.locator("#why")).to_contain_text("refused the password", timeout=10000)
    assert fits(page)
    page.get_by_role("button", name="Try again").click()
    assert page.locator("#password").input_value() == "wrong horse"
    # the correct one
    page.locator("#password").fill(GOOD["password"])
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("button", name="Connect Lumnal").click()
    expect(page.locator("#host")).to_have_text("https://lumnal-514d01.local", timeout=10000)
    expect(page.locator("#address")).to_have_text(f"https://{HOST}")
    shown = page.locator("#print").inner_text().replace("\n", "")
    assert fits(page)
    page.get_by_role("button", name="Finish").click()
    expect(page.locator("#end")).to_be_visible()
    assert fits(page)
    wait_wifi("online")
    # the certificate that the network gets is the one that the page showed
    assert shown == fingerprint_served()
    new_sim.stop()
    new_sim.start()
    assert wait_wifi("online")["ssid"] == "Home"


def fingerprint_served() -> str:
    end = time.monotonic() + 5
    while True:
        try:
            pem = ssl.get_server_certificate((HOST, 8443), timeout=3)
            break
        except OSError:
            assert time.monotonic() < end
            time.sleep(0.1)
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper()
    return ":".join(digest[i : i + 2] for i in range(0, 64, 2))


def test_an_open_and_a_typed_network(new_sim, page) -> None:
    page.locator("#list button", has_text="Cafe").click()
    assert fits(page)
    expect(page.locator("#open-warn")).to_be_visible()  # no question for a Wi-Fi password
    page.locator("#web").get_by_role("button", name="Back").click()
    page.get_by_role("button", name="My network is not in the list").click()
    assert fits(page)
    page.get_by_label("Network name").fill("Nowhere")
    page.get_by_role("button", name="Continue").click()
    assert fits(page)
    page.get_by_label("Password of Nowhere").fill("some password")
    page.get_by_role("button", name="Continue").click()
    expect(page.locator("#open-warn")).to_be_hidden()
    page.get_by_label("New password").fill("short")
    page.get_by_role("button", name="Connect Lumnal").click()
    expect(page.locator("#web .error")).to_have_text("This password is too short or too long.")
    page.get_by_label("New password").fill("long enough")
    page.get_by_role("button", name="Connect Lumnal").click()
    expect(page.locator("#why")).to_contain_text("did not find the network", timeout=10000)


def test_a_new_page_shows_the_result(new_sim, page) -> None:
    """The phone lost the setup network during the join, and opens the page again."""
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 202
    page.reload()
    expect(page.locator("#host")).to_be_visible(timeout=10000)


def test_only_our_script_runs(new_sim, page) -> None:
    ran = page.evaluate(
        """() => { const s = document.createElement("script"); s.textContent = "window.bad = 1";
        document.body.appendChild(s); document.body.setAttribute("onclick", "window.bad = 2");
        document.body.click(); return window.bad; }"""
    )
    assert ran is None


def test_a_phone_finds_the_page(new_sim) -> None:
    question = (
        struct.pack(">HHHHHH", 7, 0x0100, 1, 0, 0, 0)
        + b"\x07captive\x05apple\x03com\0"
        + struct.pack(">HH", 1, 1)
    )
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.settimeout(2)
        client.sendto(question, (HOST, 5353))
        answer = client.recv(512)
    assert answer[:2] == question[:2]
    assert answer[-4:] == socket.inet_aton(HOST)
    for path, host in (("/generate_204", "connectivitycheck.gstatic.com"), ("/x", None)):
        headers = {"Host": host} if host else {}
        status, got, _ = ask("GET", path, headers=headers)
        assert (status, got["Location"]) == (302, f"{SETUP}/")


def test_requests_that_are_refused(new_sim) -> None:
    def code(body: object, **change: str) -> int:
        return ask("POST", "/api/v1/setup", body, {**HEADERS, **change})[0]

    assert code(GOOD, Origin="http://evil.example") == 403  # P6: a page of another site
    assert ask("POST", "/api/v1/setup", GOOD, {"Content-Type": "application/json"})[0] == 403
    assert code(GOOD, Host="evil.example") == 403
    assert code(GOOD, **{"Content-Type": "text/plain"}) == 415
    assert code(b"x" * 513) == 413
    for field, value in (("ssid", ""), ("password", "short"), ("open", 1), ("web", "123456789")):
        status, _, data = ask("POST", "/api/v1/setup", {**GOOD, field: value})
        assert (status, json.loads(data)) == (400, {"error": field})
    assert ask("DELETE", "/api/v1/setup")[0] == 405
    assert ask("POST", "/api/v1/push", GOOD)[0] == 404  # no push in the setup network
    assert ask("POST", "/api/v1/setup/done", {})[0] == 409
    assert api("setup")["state"] == "setup"


def test_one_form_at_a_time(new_sim) -> None:
    post("/wifi", net="Home", mode="no_address")
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 202
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 409
    assert wait_setup("joining")["ssid"] == "Home"
    assert wait_setup("setup", 30)["reason"] == "no_address"
    post("/wifi", net="Home", mode="ok")
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 202
    assert wait_setup("done")["address"] == HOST
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 409
    assert ask("POST", "/api/v1/setup/done", {})[0] == 200
    wait_wifi("online")


def test_never_http_and_https_together(new_sim) -> None:
    """ADR-0048: no port without TLS in the network of the user, and no TLS port during setup."""

    def is_open(port: int) -> bool:
        with socket.socket() as client:
            return client.connect_ex((HOST, port)) == 0

    assert (is_open(SETUP_PORT), is_open(8443)) == (True, False)
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 202
    wait_setup("done")
    assert ask("POST", "/api/v1/setup/done", {})[0] == 200
    end = time.monotonic() + 5
    while not is_open(8443):
        assert time.monotonic() < end
        time.sleep(0.05)
    assert not is_open(SETUP_PORT)
    post("/wifi", net="Home", mode="gone")
    wait_wifi("lost")
    time.sleep(0.5)
    assert (is_open(SETUP_PORT), is_open(8443)) == (False, False)


def test_search_again(new_sim) -> None:
    post("/wifi", net="Home", mode="gone")
    assert api("networks?again=1")["scanning"]
    end = time.monotonic() + 5
    while (now := api("networks"))["scanning"]:
        assert time.monotonic() < end
        time.sleep(0.05)
    assert "Home" not in [n["ssid"] for n in now["networks"]]
    assert wifi()["state"] == "setup"
