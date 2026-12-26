# SPDX-License-Identifier: Apache-2.0
"""TC-017, TC-041, TC-391, TC-393 (SYS-017, SYS-041, SW-033; plan 39 section 6.2, P9 and P10): the
button and the resets in the running simulation. A reset starts the program again."""

from __future__ import annotations

import json
import re
import socket
import time
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright
from simulation import (
    CHROMIUM,
    DARK,
    HIGH_UA,
    PATTERN,
    URL,
    Simulation,
    frame,
    post,
    request,
    ring,
    wait_for,
    wait_wifi,
    wifi,
)
from test_setup import GOOD, ask, wait_setup
from test_web import PASSWORD, Browser, push

START_S = 10  # a press before it has no function


@pytest.fixture
def ready(sim) -> Simulation:
    post("/inputs", cc_ok_1a5=True)  # enough current to see the colours
    time.sleep(START_S)
    assert frame()["budget_ua"] == HIGH_UA
    return sim


def hold(seconds: float) -> None:
    post("/inputs", button=True)
    time.sleep(seconds)
    post("/inputs", button=False)


PORTS = {"setup": 8080, "online": 8443}


def wait_new_start(state: str, limit_s: float = 20) -> dict:
    """Also until the port of this state is open."""
    end = time.monotonic() + limit_s
    while True:
        try:
            if (now := wifi())["state"] == state:
                socket.create_connection(("127.0.0.1", PORTS[state]), 1).close()
                return now
        except (OSError, AssertionError):
            pass  # the program starts again
        assert time.monotonic() < end, f"no {state}"
        time.sleep(0.05)


def in_flash(sim: Simulation, *texts: str) -> list[str]:
    data = (Path(sim.folder.name) / "flash.bin").read_bytes()
    return [t for t in texts if t.encode() in data]


def label(sim: Simulation) -> str:
    return re.search(r"label: (\S+ \S+)", sim.stop())[1]


def test_a_short_press_switches_the_light(ready) -> None:
    lit = wait_for(lambda s: s["f"][0] != DARK)
    hold(0.3)
    wait_for(ring(DARK))
    hold(0.3)
    assert wait_for(lambda s: s["f"][0] != DARK)["f"] == lit["f"]


def test_setup_again(ready) -> None:
    """The page of the setup is there, and the token and the name of the device stay."""
    web = Browser()
    assert web.login() == 200
    assert web.change("device", name="Desk 2")[0] == 200
    token = web.change("token")[1]["token"]
    assert push(token) == 200
    before = wifi()
    assert before["ssid"] == "Home"
    post("/inputs", button=True)
    time.sleep(5.5)
    state = wait_for(lambda s: s["rank"] == PATTERN)
    assert len(set(state["f"][:32])) > 12, "all colours"
    assert wifi()["state"] == "online", "the function starts at the release"
    post("/inputs", button=False)
    wait_new_start("setup")
    assert not in_flash(ready, "correct horse", "Home")
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 202
    wait_setup("done")
    ask("POST", "/api/v1/setup/done", {})
    wait_new_start("online")
    web = Browser()
    assert web.login() != 200, "the old password"
    assert web.login(GOOD["web"]) == 200
    assert web.state()["name"] == "Desk 2"
    assert push(token) == 200


def test_the_factory_reset_by_the_button(ready) -> None:
    old = json.loads(request("GET", "/push-info")[1])
    post("/inputs", button=True)
    time.sleep(10.5)
    state = wait_for(lambda s: s["rank"] == PATTERN and s["f"][1] == DARK)
    red = state["f"][0]
    assert red[:2] != "00" and red[2:] == "0000"
    assert state["f"] == [red, DARK] * 16 + [DARK] * 4
    post("/inputs", button=False)
    wait_new_start("setup")
    assert not in_flash(ready, "correct horse", "Home", old["token"])
    new = json.loads(request("GET", "/push-info")[1])
    assert new["token"] != old["token"]
    assert new["pin"] != old["pin"]
    # also after a start without a reset
    ready.args.append("--new")
    first = label(ready)
    ready.start()
    wait_wifi("setup")
    time.sleep(1)
    hold(3.5)
    second = label(ready)
    assert first.split()[0] == second.split()[0]


def test_the_factory_reset_by_the_web_interface(sim) -> None:
    web = Browser()
    assert web.login() == 200
    assert web.change("light", max=50)[0] == 200
    assert web.change("reset", password="wrong horse")[0] == 400
    assert wifi()["state"] == "online"
    assert web.change("reset", password=PASSWORD)[0] == 202
    wait_new_start("setup")
    assert ask("POST", "/api/v1/setup", GOOD)[0] == 202
    wait_setup("done")
    ask("POST", "/api/v1/setup/done", {})
    wait_new_start("online")
    web = Browser()
    assert web.login(GOOD["web"]) == 200
    state = web.state()
    assert (state["max"], state["name"]) == (100, "Lumnal-514D01")


def test_the_label_in_the_first_seconds(sim) -> None:
    hold(3.5)
    assert wifi()["state"] == "online"
    output = sim.stop()
    labels = re.findall(r"label: (\S+) (\S+)", output)
    assert len(labels) == 2, "at the first start, and by the button"
    assert labels[0] == labels[1]


def test_the_button_of_the_panel(ready) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page()
        page.goto(URL)
        button = page.locator("#press")
        button.dispatch_event("pointerdown", {"pointerId": 1, "button": 0})
        wait_for(lambda s: s["button"])
        page.mouse.move(*centre(button))
        button.dispatch_event("pointerup")
        wait_for(lambda s: not s["button"])
        wait_for(ring(DARK))
        button.focus()
        page.keyboard.press("Space", delay=300)
        wait_for(lambda s: s["f"][0] != DARK)
        expect(page.locator("#holding")).to_have_text("")
        browser.close()


def centre(element) -> tuple[float, float]:
    box = element.bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
