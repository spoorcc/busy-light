# SPDX-License-Identifier: Apache-2.0
"""TC-389, TC-393 (SW-030, SW-033, SYS-012; plan 39 section 6.2): the Wi-Fi thread in the running
simulation, with the simulated radio. The setup page comes with a later step of the plan."""

from __future__ import annotations

import re
import time
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright
from simulation import (
    CHROMIUM,
    JSON_TYPE,
    PATTERN,
    URL,
    Simulation,
    frame,
    post,
    request,
    wait_for,
    wait_wifi,
    wifi,
)

LABEL = re.compile(r"^label: (Lumnal-[0-9A-F]{6}) ([A-HJ-NP-Z2-9]{16})$", re.M)


@pytest.fixture
def new_sim():
    simulation = Simulation("--new")
    yield simulation
    simulation.stop()


def radio(mode: str, net: str = "Home") -> None:
    post("/wifi", net=net, mode=mode)


def test_the_simulation_starts_with_a_network(sim) -> None:
    now = wifi()
    assert (now["state"], now["reason"], now["ssid"]) == ("online", "none", "Home")
    assert [n["ssid"] for n in now["nets"]] == ["Home", "<b>Cafe</b>", "Upstairs", "Office"]
    wait_for(lambda s: s["rank"] != PATTERN)
    # the stored network, without the radio of the first start
    sim.stop()
    sim.start()
    assert wifi()["ssid"] == "Home"


def test_a_loss_of_5_s(sim) -> None:
    radio("gone")
    wait_wifi("lost", 1)
    time.sleep(1)
    assert frame()["rank"] != PATTERN  # the flow goes on for 30 s
    time.sleep(4)
    assert wifi()["reason"] == "not_found"
    radio("ok")
    # the longest wait after 5 s is 5 s
    assert wait_wifi("online", 8)["ssid"] == "Home"


@pytest.mark.parametrize("mode", ["gone", "refuses", "no_address"])
def test_a_long_loss_never_opens_the_setup(fast_sim, mode) -> None:
    """SW-030: 5 min without the network, 30 times faster."""
    radio(mode)
    end = time.monotonic() + 10
    pattern = False
    while time.monotonic() < end:
        assert wifi()["state"] in ("lost", "join")
        pattern = pattern or frame()["rank"] == PATTERN
        time.sleep(0.05)
    assert pattern, "the ring shows the loss"
    radio("ok")
    wait_wifi("online", 95 / 30 + 1)
    wait_for(lambda s: s["rank"] != PATTERN)
    assert "setup network" not in fast_sim.stop()
    fast_sim.start()


def test_a_new_device(new_sim) -> None:
    now = wait_wifi("setup")
    assert now["ssid"] == ""
    wait_for(lambda s: s["rank"] == PATTERN and s["store"] == 0)  # both copies are saved
    output = new_sim.stop()
    ((ssid, passphrase),) = LABEL.findall(output)
    assert f"setup network: {ssid}" in output
    assert output.count(passphrase) == 1  # only on the label line (SW-033)
    # the second start: the same device, and no second line
    new_sim.start()
    wait_wifi("setup")
    assert passphrase not in new_sim.stop()
    flash = Path(new_sim.folder.name, "flash.bin").read_bytes()
    assert flash.count(passphrase.encode()) >= 2  # the identity and the settings (ADR-0049)
    new_sim.start()


def test_the_panel(sim) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page(viewport={"width": 360, "height": 760})
        page.goto(URL)
        state, reason = page.locator("#wifi-state"), page.locator("#wifi-reason")
        expect(state).to_have_text("Connected: Home")
        expect(reason).to_have_text("None")
        page.get_by_label("Network Home").select_option("Refuses the password")
        expect(state).to_have_text("Connection lost, tries again: Home")
        expect(reason).to_have_text("Password refused")
        page.get_by_label("Network Home").select_option("Works")
        expect(state).to_have_text("Connected: Home", timeout=10000)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        link = page.get_by_role("link", name="Open the web interface")
        assert link.get_attribute("href") == "https://127.0.0.1:8443/"
        browser.close()


def test_wrong_requests(sim) -> None:
    for body in (
        b"",
        b"{}",
        b'{"net":"Home"}',
        b'{"net":"Home","mode":"x"}',
        b'{"net":"x","mode":"ok"}',
    ):
        assert request("POST", "/wifi", body, JSON_TYPE)[0] == 400, body
    assert wifi()["state"] == "online"
