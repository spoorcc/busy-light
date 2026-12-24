# SPDX-License-Identifier: Apache-2.0
"""TC-037 (SYS-037, plan 32 section 6): the running simulation, by HTTP and in a browser.

Each test starts its own process, because the back-off and the lock of SW-007 are state. Expected
LED positions come from the text of the board file, not from the code of the simulation.
Build first: scripts/sim_run.sh --check --build-only (or set SIM_EXE).
SIM_CHROMIUM names another Chromium than the one Playwright installs.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import math
import os
import re
import socket
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
EXE = Path(os.environ.get("SIM_EXE", ROOT / "build-sim-check/zephyr/zephyr.exe"))
CHROMIUM = os.environ.get("SIM_CHROMIUM")  # default: the browser of this Playwright release
BOARD = ROOT / "hw/kicad/board/lumnal.kicad_pcb"
PORT = 8081
URL = f"http://127.0.0.1:{PORT}/"
JSON_TYPE = {"Content-Type": "application/json"}
# the data chain on the board, checked against the nets in scripts/tests/test_sim_led_layout.py
CHAIN = [f"D{i}" for i in (*range(17, 33), *range(1, 17), *range(33, 37))]
DEFAULT_UA, HIGH_UA = 46400, 396400  # docs/verification/power-budgets.json
# body corners of the LED footprint (F.Fab), mm; the chamfer is at pad 1
BODY = [(-0.55, -1.0), (1.1, -1.0), (1.1, 1.0), (-1.1, 1.0), (-1.1, -0.45)]
PAD1 = (-0.915, -0.55)
DARK = "000000"
FAULT, ERROR, STALE, FLOW, IDLE = 2, 3, 4, 5, 6  # enum frame_mux_rank
PRESETS = sorted(path.stem for path in (ROOT / "sw/app/src/flow/presets").glob("*.json"))


def request(method: str, path: str, body: bytes = b"", headers: dict | None = None) -> tuple:
    client = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    try:
        client.request(method, path, body or None, headers or {})
        answer = client.getresponse()
        return answer.status, answer.read()
    finally:
        client.close()


def post(path: str, **values: object) -> dict:
    status, text = request("POST", path, json.dumps(values).encode(), JSON_TYPE)
    assert status == 200, text
    return json.loads(text)


def frame() -> dict:
    for _ in range(20):  # 409: the page polls the same address
        status, text = request("GET", "/frame")
        if status == 200:
            return json.loads(text)
        assert status == 409
        time.sleep(0.02)
    raise AssertionError("/frame is always busy")


def wait_for(check: Callable[[dict], bool], limit_s: float = 5) -> dict:
    end = time.monotonic() + limit_s
    while True:
        state = frame()
        if check(state):
            return state
        assert time.monotonic() < end, f"not reached in {limit_s} s: {state}"
        time.sleep(0.02)


def show(led: int, rgb: str) -> dict:
    seq = post("/test", led=led, rgb=rgb)["seq"]
    return wait_for(lambda s: s["seq"] == seq)


class Simulation:
    """Each simulation has its own flash file, so the settings of a test stay in that test."""

    def __init__(self, *args: str) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.args = [EXE, f"--flash={self.folder.name}/flash.bin", *args]
        self.start()

    def start(self) -> None:
        """Also after stop or kill: a new start of the device with the same flash."""
        self.process = subprocess.Popen(
            self.args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        end = time.monotonic() + 10
        while True:
            assert self.process.poll() is None, self.process.communicate()[0]
            try:
                wait_for(lambda s: s["budget_ua"] > 0)  # the first pass of the main loop is done
                return
            except OSError:
                assert time.monotonic() < end, "the simulation does not answer"
                time.sleep(0.05)

    def stop(self) -> None:
        self.process.terminate()
        output = self.process.communicate(timeout=20)[0]
        assert "ERROR: AddressSanitizer" not in output, output
        assert "runtime error" not in output, output


@pytest.fixture
def sim() -> Iterator[Simulation]:
    simulation = Simulation()
    yield simulation
    simulation.stop()


@pytest.fixture
def fast_sim() -> Iterator[Simulation]:
    """Simulated time runs 30 times faster than real time."""
    simulation = Simulation("-rt-ratio=30")
    yield simulation
    simulation.stop()


@pytest.fixture
def page(sim: Simulation) -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page(viewport={"width": 1100, "height": 760})
        page.goto(URL)
        page.wait_for_function("shapes.length === 36 && last !== null")
        yield page
        browser.close()


# ---- the frames of the firmware ----


def test_start_state(sim) -> None:
    state = frame()
    assert (state["level"], state["budget_ua"], state["locked"]) == (0, DEFAULT_UA, False)
    assert (state["cc_ok_1a5"], state["hold_ok"], state["fault_n"]) == (False, True, True)
    assert (state["preset"], state["rank"], state["test"]) == ("default-status", FLOW, False)
    # the flow shows "unknown" (#333333), and the default source has too little current for it
    assert state["f"] == [DARK] * 36


@pytest.mark.parametrize(
    ("source_1a5", "rgb", "sent"),
    # hand calculation in plan 32 section 2: 36 LEDs, 14.4 mA per channel, 1.2 mA dark current
    [
        (False, "ff0000", "010000"),
        (False, "ffffff", DARK),
        (True, "ff0000", "ad0000"),
        (True, "00ff00", "00ad00"),
        (True, "ffffff", "393939"),
        (True, "102030", "102030"),
    ],
)
def test_the_limiter_of_the_firmware_is_in_the_path(sim, source_1a5, rgb, sent) -> None:
    if source_1a5:
        post("/inputs", cc_ok_1a5=True)
        wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    assert show(-1, rgb)["f"] == [sent] * 36


def test_a_held_frame_follows_the_budget(sim) -> None:
    assert show(-1, "ff0000")["f"][0] == "010000"
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["f"] == ["ad0000"] * 36)
    post("/inputs", cc_ok_1a5=False)
    wait_for(lambda s: s["f"] == ["010000"] * 36)


def test_back_off_and_lock_show_and_end_with_a_new_start(fast_sim) -> None:
    for event in range(1, 4):  # SW-007: 60 s back-off after each event, locked after 3
        post("/inputs", cc_ok_1a5=True, hold_ok=True)
        wait_for(lambda s: s["level"] == 1, 10)
        post("/inputs", hold_ok=False)
        state = wait_for(lambda s: s["level"] == 0)
        assert state["budget_ua"] == DEFAULT_UA
        assert state["locked"] == (event == 3)
        assert state["backoff_s"] > 0 or state["locked"]
    fast_sim.stop()
    fast_sim.start()
    state = frame()
    assert (state["locked"], state["backoff_s"]) == (False, 0)


# ---- flows (plan 30; TC-355, TC-359): engine, effects, choice, flash limit and limiter ----


def ring(rgb: str) -> Callable[[dict], bool]:
    return lambda s: s["f"] == [rgb] * 32 + [DARK] * 4


@pytest.fixture
def bright(sim) -> Simulation:
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    return sim


def test_a_pushed_state_lights_the_ring(bright) -> None:
    wait_for(ring("333333"))
    post("/push", source="push", state="success")
    wait_for(ring("00c300"))
    post("/push", source="push", state="failure")
    wait_for(ring("c30000"))
    wait_for(ring(DARK))
    wait_for(ring("c30000"))
    post("/push", source="push", state="no-such-state")
    wait_for(ring("333333"))


def test_building_runs_around_in_the_data_order(bright) -> None:
    post("/push", source="push", state="building")
    heads = set()
    end = time.monotonic() + 5
    while len(heads) < 24 and time.monotonic() < end:
        lit = [i for i, value in enumerate(frame()["f"]) if value != DARK]
        if len(lit) == 4:
            head = max(lit) if max(lit) - min(lit) == 3 else max(i for i in lit if i < 16)
            assert {(head - k) % 32 for k in range(4)} == set(lit)
            heads.add(head)
    assert len(heads) >= 24


def test_every_preset_runs_and_starts_with_unknown(bright) -> None:
    for name in PRESETS:
        post("/flow", preset=name)
        wait_for(lambda s, name=name: s["preset"] == name and ring("333333")(s))


def test_level_gauge(bright) -> None:
    post("/flow", preset="level-gauge")
    wait_for(lambda s: s["preset"] == "level-gauge")
    post("/push", source="push", state="success")
    for level, lit in ((25, 8), (50, 16), (100, 32), (0, 0)):
        post("/push", source="push", level=level)
        want = ["00c300"] * lit + [DARK] * (36 - lit)
        wait_for(lambda s, want=want: s["f"] == want)


def test_a_failed_source_shows_and_recovers(bright) -> None:
    post("/flow", preset="jenkins-build")
    wait_for(lambda s: s["preset"] == "jenkins-build")
    post("/push", source="jenkins", state="success")
    wait_for(ring("00c300"))
    for _ in range(3):
        assert frame()["rank"] == FLOW
        post("/push", source="jenkins", error=True)
        time.sleep(0.1)
    wait_for(lambda s: s["rank"] == ERROR and s["f"][0] != DARK)
    post("/push", source="jenkins", state="success")
    wait_for(lambda s: s["rank"] == FLOW and ring("00c300")(s))


def test_a_silent_source_shows(fast_sim) -> None:
    post("/inputs", cc_ok_1a5=True)
    post("/push", source="push", state="success")
    wait_for(ring("00c300"))
    wait_for(lambda s: s["rank"] == STALE, 20)  # 5 minutes of the device
    post("/push", source="push", state="success")
    wait_for(ring("00c300"))


def test_the_flash_limit_holds_fast_changes(bright) -> None:
    seen = []
    end = time.monotonic() + 4
    number = 0
    while time.monotonic() < end:
        number += 1
        post("/push", source="push", state="success" if number % 2 else "aborted")
        state = frame()
        seen.append(state["f"][0])
    assert frame()["held"] > 0
    changes = sum(a != b for a, b in zip(seen, seen[1:], strict=False))
    assert 6 <= changes <= 7 * 5  # at most 6 in each second; 7 allows for the edges of the count


@pytest.mark.parametrize(
    ("path", "values"),
    [
        ("/flow", {"preset": "no-such-flow"}),
        ("/flow", {"preset": 5}),
        ("/push", {"source": "jenkins", "state": "success"}),  # not in this flow
        ("/push", {"source": "push", "error": True}),
        ("/push", {"source": "push", "state": "a-name-of-17-chars" * 2}),
        ("/push", {"state": "success"}),
    ],
)
def test_refused_values(sim, path, values) -> None:
    assert request("POST", path, json.dumps(values).encode(), JSON_TYPE)[0] == 400
    assert frame()["preset"] == "default-status"


# ---- settings (plan 33; TC-371, TC-373): the choice of a flow stays in the flash ----

SAVED, PENDING, FULL = 0, 1, 3  # enum cfg_service_state


def test_the_chosen_flow_is_there_after_a_power_cut(sim) -> None:
    assert frame()["store"] == SAVED
    post("/flow", preset="level-gauge")
    wait_for(lambda s: s["store"] == PENDING)
    wait_for(lambda s: s["store"] == SAVED)
    sim.process.kill()
    sim.process.wait()
    sim.start()
    wait_for(lambda s: s["preset"] == "level-gauge")
    assert request("POST", "/flow", b'{"preset":"no-such-flow"}', JSON_TYPE)[0] == 400
    time.sleep(0.5)
    assert frame()["store"] == SAVED
    sim.stop()
    sim.start()
    wait_for(lambda s: s["preset"] == "level-gauge")


def test_a_full_store_still_changes_the_light(fast_sim) -> None:
    for number in range(400):
        name = PRESETS[number % 2]
        post("/flow", preset=name)
        # the state is that of the last pass: wait for one after the choice
        state = wait_for(lambda s, name=name: s["preset"] == name and s["store"] != PENDING)
        if state["store"] == FULL:
            break
    assert 50 <= number < 399  # plan 33 section 4.3: small settings
    post("/flow", preset=PRESETS[2])  # HTTP 200
    wait_for(lambda s: s["preset"] == PRESETS[2])
    assert frame()["store"] == FULL
    fast_sim.stop()
    fast_sim.start()
    wait_for(lambda s: s["preset"] == PRESETS[number % 2] and s["store"] == SAVED)


def test_a_flash_file_with_other_bytes_does_not_stop_the_start(sim) -> None:
    sim.stop()
    path = Path(sim.folder.name) / "flash.bin"
    flash = bytearray(path.read_bytes())
    flash[0x100000:0x108000] = bytes(range(256)) * 128
    path.write_bytes(flash)
    sim.start()
    state = wait_for(lambda s: s["preset"] == "default-status")
    assert state["store"] == SAVED
    post("/flow", preset="level-gauge")
    wait_for(lambda s: s["preset"] == "level-gauge" and s["store"] == SAVED)


def test_a_test_frame_takes_the_place_of_the_flow(bright) -> None:
    post("/push", source="push", state="success")
    wait_for(ring("00c300"))
    assert show(35, "0000ff")["f"] == [DARK] * 35 + ["0000ff"]
    post("/test/end")
    wait_for(ring("00c300"))
    show(35, "0000ff")
    post("/push", source="push", state="unstable")
    wait_for(lambda s: not s["test"] and s["f"][0] == "6b5700")


# ---- the HTTP rules ----


def test_a_second_simulation_stops_with_an_error(sim, tmp_path) -> None:
    second = subprocess.run(
        [EXE, f"--flash={tmp_path}/flash.bin"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert second.returncode == 1
    assert "port 8081 is not free" in second.stdout + second.stderr


def test_only_this_computer_can_connect(sim) -> None:
    listening = [
        line.split()[1]
        for line in Path("/proc/net/tcp").read_text().splitlines()[1:]
        if line.split()[1].endswith(f":{PORT:04X}") and line.split()[3] == "0A"
    ]
    assert listening == [f"0100007F:{PORT:04X}"]


@pytest.mark.parametrize(
    ("method", "path", "body", "headers", "status"),
    [
        ("GET", "/", b"", {}, 200),
        ("GET", "/", b"", {"Host": f"localhost:{PORT}"}, 200),
        ("GET", "/", b"", {"Host": "example.org"}, 403),
        ("GET", "/frame", b"", {"Host": f"example.org:{PORT}"}, 403),
        ("POST", "/test", b'{"led":0,"rgb":"ff0000"}', {"Host": "example.org", **JSON_TYPE}, 403),
        ("POST", "/test", b'{"led":0,"rgb":"ff0000"}', {"Content-Type": "text/plain"}, 415),
        ("POST", "/inputs", b"{}", {}, 415),
        ("POST", "/inputs", b"{}", JSON_TYPE, 400),
        ("POST", "/inputs", b"", JSON_TYPE, 400),
        ("POST", "/test", b'{"led":36,"rgb":"ff0000"}', JSON_TYPE, 400),
        ("POST", "/test", b'{"led":0,"rgb":"ff0000"}'.ljust(128), JSON_TYPE, 200),
        ("POST", "/test", b'{"led":0,"rgb":"ff0000"}'.ljust(129), JSON_TYPE, 413),
        ("POST", "/test", b"x" * 3000, JSON_TYPE, 413),
        ("GET", "/other", b"", {}, 404),
    ],
)
def test_status_codes(sim, method, path, body, headers, status) -> None:
    before = frame()
    assert request(method, path, body, headers)[0] == status
    if status != 200:
        after = frame()
        assert (after["seq"], after["f"]) == (before["seq"], before["f"])
    assert request("GET", "/")[0] == 200  # still alive


def raw_post(body: bytes, length: int) -> socket.socket:
    client = socket.create_connection(("127.0.0.1", PORT), timeout=5)
    client.sendall(
        f"POST /test HTTP/1.1\r\nHost: 127.0.0.1:{PORT}\r\nContent-Type: application/json\r\n"
        f"Content-Length: {length}\r\n\r\n".encode()
        + body
    )
    return client


def test_a_body_in_parts_and_an_aborted_body(sim) -> None:
    body = b'{"led":3,"rgb":"0000ff"}'
    with raw_post(body[:10], len(body)):
        time.sleep(0.2)
    # the aborted half must not be put before the next body
    end = time.monotonic() + 5
    while request("POST", "/test", b"{}", JSON_TYPE)[0] == 409:
        assert time.monotonic() < end, "the address stays busy after an abort"
        time.sleep(0.05)
    with raw_post(body[:10], len(body)) as client:
        time.sleep(0.2)
        client.sendall(body[10:])
        assert client.recv(200).startswith(b"HTTP/1.1 200")
    state = wait_for(lambda s: s["seq"] == 1)
    assert [i for i, value in enumerate(state["f"]) if value != DARK] == [3]


# ---- the layout on the screen is the layout of the PCB ----


def board_leds() -> dict[str, tuple[float, float, float]]:
    """Reference -> x, y in mm from the board centre and angle, from the text of the board file."""
    found = {}
    for part in re.split(r"\n\t\(footprint ", BOARD.read_text(encoding="utf-8"))[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', part)
        at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", part)
        if ref and at and ref[1] in CHAIN:
            found[ref[1]] = (float(at[1]) - 40, float(at[2]) - 40, float(at[3] or 0))
    return found


def on_board(local: tuple[float, float], led: tuple[float, float, float]) -> tuple[float, float]:
    """KiCad: a positive angle turns counter-clockwise on the screen, y points down."""
    angle = -math.radians(led[2])
    x, y = local
    return (
        led[0] + x * math.cos(angle) - y * math.sin(angle),
        led[1] + x * math.sin(angle) + y * math.cos(angle),
    )


def test_the_drawn_leds_are_within_0_01_mm_of_the_board_file(page) -> None:
    drawn = page.evaluate(
        """() => [...document.querySelectorAll(".led")].map((led) => {
          const m = led.getScreenCTM(), mark = led.nextElementSibling;
          const put = (x, y) => {
            const p = new DOMPoint(x, y).matrixTransform(m);
            return [p.x, p.y];
          };
          return { ref: led.dataset.ref, body: [...led.points].map((p) => put(p.x, p.y)),
                   pad1: put(mark.cx.baseVal.value, mark.cy.baseVal.value) };
        })"""
    )
    leds = board_leds()
    assert [led["ref"] for led in drawn] == CHAIN
    pixels, expected = [], []
    for led in drawn:
        place = leds[led["ref"]]
        pixels.append(led["pad1"])
        expected.append(on_board(PAD1, place))
        corners = [on_board(corner, place) for corner in BODY]
        # the page may start at any corner and go either way round: pair each with the nearest
        assert len(led["body"]) == len(corners)
        pixels.extend(led["body"])
        expected.append(None)
        expected.extend([None] * 4)
    # one scale for x and y and one offset, from two pad marks far apart
    a, b = 0, 6 * CHAIN.index("D1")
    scale = math.dist(pixels[a], pixels[b]) / math.dist(expected[a], expected[b])
    offset = [pixels[a][k] - scale * expected[a][k] for k in (0, 1)]
    millimetres = [[(p[k] - offset[k]) / scale for k in (0, 1)] for p in pixels]
    for number, ref in enumerate(CHAIN):
        points = millimetres[6 * number : 6 * number + 6]
        assert math.dist(points[0], on_board(PAD1, leds[ref])) < 0.01, ref
        for corner in BODY:
            nearest = min(math.dist(point, on_board(corner, leds[ref])) for point in points[1:])
            assert nearest < 0.01, f"{ref} {corner}"


def test_the_layout_is_made_from_the_current_board_file(sim) -> None:
    layout = json.loads(request("GET", "/layout.json")[1])
    assert layout["board_sha256"] == hashlib.sha256(BOARD.read_bytes()).hexdigest()


def test_each_frame_index_lights_the_led_of_the_data_chain(page) -> None:
    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    for index, ref in enumerate(CHAIN):
        show(index, "00ff00")
        page.wait_for_function("(i) => last.f[i] === '00ff00'", arg=index)
        lit = page.evaluate(
            """() => [...document.querySelectorAll(".led")]
                 .filter((l) => getComputedStyle(l).fill !== "rgb(0, 0, 0)")
                 .map((l) => l.dataset.ref)"""
        )
        assert lit == [ref]


# ---- the controls of the page ----


def test_the_flow_controls(page) -> None:
    options = page.evaluate("[...document.querySelectorAll('#preset option')].map((o) => o.value)")
    assert sorted(options) == PRESETS
    page.click("#cc_ok_1a5")
    page.click("[data-state=success]")
    page.wait_for_function("last.f[0] === '00c300'")
    assert page.inner_text("#rank") == "Flow"
    page.select_option("#preset", "jenkins-build")
    page.wait_for_function("last.preset === 'jenkins-build'")
    page.click("[data-state=success]")
    page.wait_for_function("document.getElementById('refused').textContent !== ''")
    page.select_option("#source", "jenkins")
    page.click("#error")
    page.wait_for_function("document.getElementById('rank').textContent === 'Source error'")
    page.click("#all")
    page.wait_for_function("document.getElementById('rank').textContent === 'Test frame'")
    page.click("#end")
    page.wait_for_function("document.getElementById('rank').textContent === 'Source error'")
    page.select_option("#preset", "level-gauge")
    page.wait_for_function("last.preset === 'level-gauge'")
    page.wait_for_function("document.getElementById('store').textContent === 'Saved'")
    page.select_option("#source", "push")
    page.click("[data-state=success]")  # without a state, the grey below the bar dims it
    page.fill("#slider", "75")
    page.dispatch_event("#slider", "change")
    page.wait_for_function("last.f.filter((v) => v === '00c300').length === 24")


def test_the_controls(page) -> None:
    page.click("#all")
    page.wait_for_function("last.f[0] === '000100'")
    fill = "getComputedStyle(document.querySelector('[data-ref=D17]')).fill"
    assert page.evaluate(fill) == "rgb(0, 1, 0)"
    page.check("#brighten")
    assert page.evaluate(fill) == "rgb(0, 255, 0)"
    page.uncheck("#brighten")

    page.click("#cc_ok_1a5")
    page.wait_for_function("last.f[0] === '00ad00'")
    page.wait_for_function("document.getElementById('budget').textContent === '396.4 mA'")
    page.click("[data-ref=D36]")
    assert (page.inner_text("#ref"), page.inner_text("#index")) == ("D36", "35")
    assert page.inner_text("#value") == "red 0, green 173, blue 0 of 255"
    page.click("#one")
    page.wait_for_function("last.f[35] === '00ff00' && last.f[34] === '000000'")
    page.click("#off")
    page.wait_for_function("last.f.every((v) => v === '000000')")

    page.click("#fault_n")
    page.wait_for_function("last.level === 0 && last.backoff_s > 0")
    page.wait_for_function("document.getElementById('blocked').textContent.endsWith(' s')")


def test_a_stopped_simulation_shows(page, sim) -> None:
    assert not page.is_visible("#lost")
    sim.process.terminate()
    page.wait_for_selector("#lost", state="visible")


def test_no_sideways_scroll_on_a_phone(page) -> None:
    page.set_viewport_size({"width": 360, "height": 740})
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
