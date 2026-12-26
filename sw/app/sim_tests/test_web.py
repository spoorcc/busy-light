# SPDX-License-Identifier: Apache-2.0
"""TC-004, TC-016, TC-039, TC-381, TC-389, TC-390, TC-396 (plan 39 section 6.2, P4, P6 to P8, P10):
the requests of the web interface over TLS to the running simulation, without its page."""

from __future__ import annotations

import http.client
import json
import re
import ssl
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fake_jenkins import Certificates
from simulation import ROOT, request, wait_wifi
from simulation import post as panel

HOST, PORT = "127.0.0.1", 8443
ORIGIN = f"https://{HOST}:{PORT}"
PASSWORD, NEW_PASSWORD = "simulation", "another horse"  # SIM_WIFI_WEB_PASSWORD
STATE, HEARTBEAT = {"state": "success"}, {"heartbeat": True}
KINDS = re.findall(
    r"^\s*EV_(\w+) =", (ROOT / "sw/app/src/event_log.h").read_text(encoding="utf-8"), re.M
)
UNKNOWN = ssl._create_unverified_context()  # the certificate has its own test in test_push.py


def ask(method: str, path: str, body: object = None, headers: dict | None = None) -> tuple:
    connection = http.client.HTTPSConnection(HOST, PORT, timeout=12, context=UNKNOWN)
    text = None if body is None else json.dumps(body)
    connection.request(method, f"/api/v1/{path}", text, headers or {})
    answer = connection.getresponse()
    data = answer.read()
    connection.close()
    return answer.status, answer.headers, json.loads(data) if data else {}


class Browser:
    """What a browser with the page open does: cookies, origin and the token against CSRF."""

    def __init__(self) -> None:
        self.cookies: dict[str, str] = {}
        self.csrf = ""

    def headers(self) -> dict:
        cookies = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        return {
            "Origin": ORIGIN,
            "Content-Type": "application/json",
            "Cookie": cookies,
            "X-Lumnal-Csrf": self.csrf,
        }

    def ask(self, method: str, path: str, body: object = None) -> tuple[int, dict]:
        status, headers, data = ask(method, path, body, self.headers())
        for line in headers.get_all("Set-Cookie") or []:
            name, value = re.match(r"([^=]+)=([^;]*)", line).groups()
            assert re.search("; Secure; HttpOnly; SameSite=Strict$", line)
            self.cookies[name] = value
        return status, data

    def state(self) -> dict:
        status, data = self.ask("GET", "state")
        assert status == 200
        self.csrf = data["csrf"]
        return data

    def login(self, password: str = PASSWORD) -> int:
        status, _ = self.ask("POST", "login", {"password": password})
        if status == 200:
            self.state()
        return status

    def change(self, path: str, **values: object) -> tuple[int, dict]:
        return self.ask("POST", path, values)


@pytest.fixture
def web(sim) -> Browser:
    browser = Browser()
    assert browser.login() == 200
    return browser


def push(token: str, body: object = STATE) -> int:
    return ask("POST", "push", body, {"Authorization": f"Bearer {token}"})[0]


def first_token() -> str:
    return json.loads(request("GET", "/push-info")[1])["token"]


def kinds(state: dict) -> list[str]:
    return [KINDS[kind] for _, kind, _ in state["events"]]


def wait_saved(web: Browser) -> None:
    end = time.monotonic() + 5
    while (state := web.state())["store"] != "saved" or state["jenkins"]["store"] != "saved":
        assert time.monotonic() < end
        time.sleep(0.1)


def test_the_settings_stay_after_a_restart(sim, web, tmp_path) -> None:
    state = web.state()
    assert (state["name"], state["ssid"], state["store"]) == ("Lumnal-514D01", "Home", "saved")
    assert state["pin"] == json.loads(request("GET", "/push-info")[1])["pin"]
    flow = next(f for f in state["flows"] if f != state["flow"])
    assert web.change("flow", name=flow)[0] == 200
    assert web.change("device", name="Desk 2")[0] == 200
    assert web.change("flow", name="none") == (400, {"error": "name"})
    job = {
        "url": "https://ci.example/job/a",
        "user": "u",
        "token": "secret-of-ci",
        "time": "time.example",
        "cert": Certificates(tmp_path).der("ec"),
    }
    assert web.change("jenkins", **job)[0] == 200
    wait_saved(web)
    sim.stop()
    sim.start()
    assert web.ask("GET", "state")[0] == 401  # the sessions are in the RAM
    assert web.login() == 200
    state = web.state()
    assert (state["flow"], state["name"]) == (flow, "Desk 2")
    assert (state["jenkins"]["url"], state["jenkins"]["token"]) == (job["url"], True)
    assert web.change("jenkins/remove")[0] == 200
    assert web.state()["jenkins"]["url"] == ""
    output = sim.stop()
    for secret in (job["token"], web.csrf, *web.cookies.values()):
        assert secret not in output


def test_a_new_token(sim, web) -> None:
    old = first_token()
    assert push(old) == 200
    assert web.state()["push"]["state"] == "success"
    status, answer = web.change("token")
    assert status == 200
    new = answer["token"]
    assert re.fullmatch("[0-9a-f]{32}", new)
    assert (push(old), push(new, HEARTBEAT)) == (401, 200)
    assert new not in json.dumps(web.state())
    wait_saved(web)
    output = sim.stop()
    assert new not in output
    sim.start()
    assert (push(old), push(new)) == (401, 200)


def test_a_new_password(sim, web) -> None:
    other = Browser()
    assert other.login() == 200
    assert web.change("password", old="wrong", new=NEW_PASSWORD) == (400, {"error": "old"})
    assert web.change("password", old=PASSWORD, new="short") == (400, {"error": "new"})
    assert web.change("password", old=PASSWORD, new=NEW_PASSWORD)[0] == 200
    assert (web.ask("GET", "state")[0], other.ask("GET", "state")[0]) == (401, 401)
    assert (web.login(), web.login(NEW_PASSWORD)) == (401, 200)
    assert "PASSWORD" in kinds(web.state())
    wait_saved(web)
    assert NEW_PASSWORD not in sim.stop()
    sim.start()
    assert (web.login(), web.login(NEW_PASSWORD)) == (401, 200)


def test_attacks(sim, web) -> None:
    good = web.headers()
    flow = {"name": web.state()["flow"]}
    # another site: a wrong origin, or without the token
    for wrong in ({"Origin": "https://evil.example"}, {"X-Lumnal-Csrf": "0" * 32}):
        assert ask("POST", "flow", flow, good | wrong)[0] == 403
    assert ask("POST", "flow", flow, good | {"Content-Type": "text/plain"})[0] == 415
    assert ask("POST", "flow", flow, good)[0] == 200
    # the cookies of before the logout
    assert web.change("logout")[0] == 200
    assert ask("GET", "state", None, good)[0] == 401
    assert ask("POST", "flow", flow, good)[0] == 401
    # plain HTTP on the network port
    plain = http.client.HTTPConnection(HOST, PORT, timeout=8)
    with pytest.raises((OSError, http.client.HTTPException)):
        plain.request("GET", "/api/v1/state")
        plain.getresponse()
    plain.close()


def test_the_cookies_of_another_device(sim, web) -> None:
    """Another device had this address before. Its cookies must not lock the owner out."""
    other = {f"session{i}": "x" * 100 for i in range(4)}
    web.cookies = {"a": "x" * 300, **web.cookies, **other}
    assert web.ask("GET", "state")[0] == 200
    # the mark of the browser counts too, when a stranger blocks the login
    stranger = Browser()
    assert [stranger.login("wrong horse") for _ in range(5)] == [401] * 5
    assert (stranger.login(), web.login()) == (429, 200)


def test_five_wrong_passwords(sim, web) -> None:
    stranger = Browser()
    assert [stranger.login("wrong horse") for _ in range(5)] == [401] * 5
    status, headers, _ = ask("POST", "login", {"password": PASSWORD}, stranger.headers())
    assert (status, headers["Retry-After"]) == (429, "60")
    # the browser of the owner has a mark, also after a restart of the device
    assert web.login() == 200
    assert kinds(web.state())[:2] == ["LOGIN", "LOGIN_WAIT"]
    sim.stop()
    sim.start()
    assert [stranger.login("wrong horse") for _ in range(5)] == [401] * 5
    assert (stranger.login(), web.login()) == (429, 200)
    # its own count, also for the password again
    old = [web.change("password", old="x", new=NEW_PASSWORD)[0] for _ in range(6)]
    assert old == [400] * 5 + [429]
    assert web.login() == 429


def test_another_network(sim, web) -> None:
    # a wrong password: back to the network of before
    assert web.change("wifi", ssid="Upstairs", password="wrong horse", open=False)[0] == 202
    wait_wifi("change")
    assert wait_wifi("online", 40)["ssid"] == "Home"
    state = web.state()  # the same session
    assert (state["ssid"], state["reason"]) == ("Home", "refused")
    assert web.change("wifi", ssid="Upstairs", password="another horse", open=False)[0] == 202
    end = time.monotonic() + 10
    while panel_wifi()["ssid"] != "Upstairs" or panel_wifi()["state"] != "online":
        assert time.monotonic() < end
        time.sleep(0.05)
    assert web.state()["ssid"] == "Upstairs"
    assert kinds(web.state())[:2] == ["JOINED", "NETWORK"]
    assert web.change("wifi", ssid="x", password="short", open=False)[0] == 400


def panel_wifi() -> dict:
    return json.loads(request("GET", "/wifi")[1])


def timed(function, *args) -> tuple[object, float]:
    start = time.monotonic()
    return function(*args), time.monotonic() - start


def test_an_open_page_and_pushes(sim, web) -> None:
    """SW-034: a page that asks each second and ten pushes together."""
    token = first_token()
    with ThreadPoolExecutor(12) as pool:
        for _ in range(2):
            page = http.client.HTTPSConnection(HOST, PORT, timeout=12, context=UNKNOWN)
            for _ in range(2):  # in one connection, which stays open
                page.request("GET", "/api/v1/state", None, web.headers())
                page.getresponse().read()
            many = [pool.submit(timed, push, token) for _ in range(10)]
            state, took = timed(web.state)
            answers = [m.result() for m in many]
            assert took < 5 and max(t for _, t in answers) < 5
            assert {c for c, _ in answers} <= {200, 429}
            page.close()
            time.sleep(1.1)
    status, took = timed(push, token)
    assert status == 200 and took < 1


@pytest.mark.parametrize("rest", ["", "GET /api/v1/sta"], ids=["silent", "half"])
def test_a_client_that_stops(sim, web, rest) -> None:
    """A silent client and half a request: the next one gets its answer within 5 s."""
    client = http.client.HTTPSConnection(HOST, PORT, timeout=12, context=UNKNOWN)
    client.connect()
    client.sock.send(rest.encode())
    status, took = timed(push, first_token())
    client.close()
    assert status == 200 and took < 5.7


def test_a_lost_network(sim, web) -> None:
    panel("/wifi", net="Home", mode="gone")
    wait_wifi("lost")
    panel("/wifi", net="Home", mode="ok")
    wait_wifi("online", 40)
    assert kinds(web.state())[:2] == ["JOINED", "LOST"]
    assert ask("GET", "state")[0] == 401
