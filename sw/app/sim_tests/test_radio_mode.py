# SPDX-License-Identifier: Apache-2.0
"""TC-407, rows U6, U7 and U12 of plan 41 (SW-045, ADR-0054): the charger gets weaker while a
person uses the page, during the setup, during an update and during a trial. The simulation has no
radio: the log tells the mode. After the restart it has the strong charger again, so the limited
mode there comes from the word that survives the restart."""

from __future__ import annotations

import http.client
import threading
import time
from collections.abc import Callable, Iterator

import pytest
from firmware import BLOCK, firmware
from simulation import DARK, DEFAULT_UA, HIGH_UA, Simulation, frame, post, wait_for, wait_wifi
from test_setup import api
from test_update import Uploader, log_in_again, wait_restart

FULL, LIMITED, WEAKER = "radio mode: full", "radio mode: limited", "the source is weaker"


def order(output: str) -> list[str]:
    """The lines of the log about the mode, in their order."""
    lines = output.splitlines()
    return [text for line in lines for text in (FULL, LIMITED, WEAKER) if text in line]


@pytest.fixture
def strong() -> Iterator[Simulation]:
    simulation = Simulation("--strong-charger")
    yield simulation
    simulation.kill()


def weaker() -> None:
    post("/inputs", cc_ok_1a5=False)
    wait_for(lambda s: s["budget_ua"] == 0 and set(s["f"]) == {DARK}, 0.5)


def until(check: Callable[[], bool], limit_s: float = 15) -> None:
    end = time.monotonic() + limit_s
    while True:
        try:
            if check():
                return
        except (OSError, http.client.HTTPException, AssertionError):
            pass
        assert time.monotonic() < end, "not reached"
        time.sleep(0.05)


def test_the_page_comes_back(strong) -> None:
    up = log_in_again()
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    # a loose cable
    weaker()
    time.sleep(0.5)
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == DEFAULT_UA, 0.5)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    assert up.ask("GET", "update")[0] == 200, "no restart"
    weaker()
    wait_restart(up)
    up = log_in_again()
    wait_wifi("online", 10)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    # the limited mode stays, and a weak charger gives no second restart
    post("/inputs", cc_ok_1a5=False)
    wait_for(lambda s: s["budget_ua"] == DEFAULT_UA)
    time.sleep(2)
    assert up.ask("GET", "update")[0] == 200
    assert order(strong.stop()) == [FULL, WEAKER, LIMITED]


def test_a_weak_charger_from_the_start(sim) -> None:
    assert frame()["budget_ua"] == DEFAULT_UA
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    post("/inputs", cc_ok_1a5=False)
    time.sleep(1.5)
    assert frame()["budget_ua"] == DEFAULT_UA
    assert order(sim.stop()) == [LIMITED]


def test_the_setup_page_comes_back() -> None:
    simulation = Simulation("--new", "--strong-charger")
    try:
        wait_wifi("setup")
        assert api("setup")["state"] == "setup"
        weaker()
        until(lambda: frame()["budget_ua"] > 0)  # the restart is done
        until(lambda: api("setup")["state"] == "setup")
        assert order(simulation.stop()) == [FULL, WEAKER, LIMITED]
    finally:
        simulation.kill()


def test_an_upload_ends_and_the_old_firmware_runs(strong) -> None:
    up = log_in_again()
    running = up.update()["running"]
    file = firmware(100000)
    up.begin(len(file))
    lit = frame()
    assert lit["budget_ua"] == DEFAULT_UA
    assert set(lit["f"]) != {DARK}, "the picture of the update"
    for at in range(0, 5 * BLOCK, BLOCK):
        assert up.piece(at, file[at : at + BLOCK])[0] == 200
    lit = frame()
    assert lit["budget_ua"] == DEFAULT_UA
    weaker()
    wait_restart(up)
    up = log_in_again()
    now = up.update()
    assert (now["running"], now["confirmed"], now["state"]) == (running, True, "none")
    assert up.upload(firmware())["state"] == "restart", "the user starts again"


def test_dark_also_during_an_erase(strong) -> None:
    """U7: an erase can stop the processor, and the LEDs are dark at most 600 ms after the fall."""
    up = log_in_again()
    file = firmware(100000)
    failed: list[BaseException] = []

    def send() -> None:
        try:
            up.upload(file)
        except (OSError, http.client.HTTPException, AssertionError) as e:
            failed.append(e)  # the restart

    thread = threading.Thread(target=send)
    thread.start()
    time.sleep(0.3)
    post("/inputs", cc_ok_1a5=False)
    start = time.monotonic()
    while frame()["budget_ua"] != 0:
        assert time.monotonic() < start + 0.6
    thread.join()
    assert failed


def test_a_trial_ends_and_the_old_firmware_runs(strong) -> None:
    up = log_in_again()
    running = up.update()["running"]
    assert up.upload(firmware())["state"] == "restart"
    wait_restart(up)
    up = log_in_again()
    now = up.update()
    assert not now["confirmed"]
    assert now["running"] != running
    assert frame()["budget_ua"] == DEFAULT_UA
    weaker()
    wait_restart(up)
    up = log_in_again()
    now = up.update()
    assert now["confirmed"]
    assert (now["running"]["hash"], now["last"]["result"]) == (running["hash"], "back")
    assert isinstance(up, Uploader)
    assert order(strong.stop()) == [FULL, FULL, WEAKER, LIMITED]
