# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (TC-343, TC-346, SYS-054): each experiment gives the written observation.

The built site is served under a sub-path, as GitHub Pages serves it.
The tests click as a reader does.
LUMNAL_CHROMIUM can name a browser; else the one of `playwright install chromium` is used.
"""

from __future__ import annotations

import functools
import os
import sys
import threading
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import docs_circuits  # noqa: E402
import docs_sim  # noqa: E402

NET = docs_circuits.read_netlist(docs_circuits.NETLIST)
PREFIX = "/repository-name/"
QUERY = "&hideMenu=true&editable=false&running=true&whiteBackground=true"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args: object) -> None:
        pass

    def translate_path(self, path: str) -> str:
        if not path.startswith(PREFIX):
            return str(ROOT / "nothing")
        return super().translate_path("/" + path[len(PREFIX) :])


@pytest.fixture(scope="module")
def origin() -> Iterator[str]:
    handler = functools.partial(Quiet, directory=str(ROOT / "build" / "site"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=os.environ.get("LUMNAL_CHROMIUM"))
        yield chromium
        chromium.close()


class Sim:
    """One circuit in the simulator. A missing label reads 0 V there, so an unknown name fails."""

    def __init__(self, page: Page, origin: str, circuit: docs_sim.Circuit, text: str | None = None):
        self.page, self.index = page, circuit.index()
        address = circuit.url() if text is None else "cct=" + quote(text, safe="")
        page.goto(f"{origin}{PREFIX}sim/circuitjs.html?{address}{QUERY}")
        page.wait_for_function(
            "() => window.CircuitJS1 && CircuitJS1.getTime() > 0.001", timeout=20000
        )
        self.labels = labels = {e.label for e in circuit.elements if e.label}
        found = page.evaluate("() => CircuitJS1.getElements().map(e => e.getType())")
        assert len(found) == len(circuit.drawn()), "the circuit did not load whole"
        assert found.count("LabeledNodeElm") >= len(labels)

    def volt(self, label: str) -> float:
        assert label in self.labels, f"the circuit has no node {label}"
        return float(self.page.evaluate("n => CircuitJS1.getNodeVoltage(n)", label))

    def current(self, element: str) -> float:
        js = "i => CircuitJS1.getElements()[i].getCurrent()"
        return abs(float(self.page.evaluate(js, self.index[element])))

    def click(self, switch: str) -> None:
        x, y = self.page.evaluate("i => CircuitJS1.getScreenPoint(i)", self.index[switch])
        box = self.page.locator("canvas").last.bounding_box()
        assert box is not None
        self.page.mouse.click(box["x"] + x, box["y"] + y, delay=40)
        self.page.wait_for_timeout(400)

    def level(self, element: str, volt: float) -> None:
        js = "([i, v]) => CircuitJS1.setMaxVoltage(i, v)"
        self.page.evaluate(js, [self.index[element], volt])
        self.page.wait_for_timeout(400)


@pytest.fixture
def page(browser: Browser, origin: str) -> Iterator[Page]:
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    tab = context.new_page()
    foreign: list[str] = []
    errors: list[str] = []
    tab.on("request", lambda r: foreign.append(r.url) if not r.url.startswith(origin) else None)
    tab.on("pageerror", lambda e: errors.append(str(e)))
    yield tab
    context.close()
    assert [u for u in foreign if not u.startswith(("data:", "blob:"))] == []
    assert errors == []


def usb(page: Page, origin: str) -> Sim:
    sim = Sim(page, origin, docs_sim.load("usb-input", NET))
    assert sim.volt("RAIL_5V") == pytest.approx(5.0, abs=0.1)
    return sim


def led(page: Page, origin: str) -> Sim:
    sim = Sim(page, origin, docs_sim.load("led-data", NET))
    assert sim.volt("THRESHOLD") == pytest.approx(2.75, abs=0.01)
    return sim


@pytest.mark.parametrize("advertised", ["default", "1.5 A"])
def test_usb_e1_the_load_switch_passes_an_overload(
    page: Page, origin: str, advertised: str
) -> None:
    sim = usb(page, origin)
    if advertised == "1.5 A":
        sim.click("SW_CC")
        assert sim.volt("CC_IO") < 0.4
    idle = sim.current("R22")
    sim.click("SW_LOAD")
    assert idle < 0.2
    assert sim.current("R22") == pytest.approx(1.35 + idle, abs=0.06)


def test_usb_e2_a_short_circuit_stops_at_the_limit(page: Page, origin: str) -> None:
    sim = usb(page, origin)
    sim.click("SW_SHORT")
    assert 1.426 <= sim.current("R22") <= 1.718  # power_budget.u7_bracket (HW-020)
    assert sim.volt("RAIL_5V") < 1.0
    sim.click("SW_SHORT")
    assert sim.volt("RAIL_5V") == pytest.approx(5.0, abs=0.1)


def test_usb_e3_what_the_processor_reads(page: Page, origin: str) -> None:
    sim = usb(page, origin)
    assert sim.volt("CC_IO") > 2.475  # active low (HW-021): high is a default source
    assert sim.volt("HOLD_OK") > 2.475
    sim.click("SW_CC")
    assert sim.volt("CC_IO") < 0.4
    sim.click("SW_SUPPLY")
    assert sim.volt("HOLD_OK") < 0.4
    assert sim.volt("CC_IO") < 0.4


def test_led_e1_and_e3_drive_the_line(page: Page, origin: str) -> None:
    sim = led(page, origin)
    assert sim.volt("LED_DATA") < 0.4  # E3: the pin starts open and R11 holds the line
    sim.click("SW_PIN")
    assert sim.volt("D17_DIN") < 0.5
    sim.click("SW_PIN")
    assert sim.volt("LED_DATA") > 3.0
    assert sim.volt("D17_DIN") > 4.5


def test_led_e2_the_margin_without_the_buffer(page: Page, origin: str) -> None:
    sim = led(page, origin)
    sim.click("SW_PIN")
    sim.click("SW_PIN")
    sim.click("SW_BYPASS")
    assert sim.volt("D17_DIN") > sim.volt("THRESHOLD")
    sim.level("V_HIGH", 2.64)
    assert sim.volt("D17_DIN") == pytest.approx(2.64, abs=0.03)
    assert sim.volt("D17_DIN") < sim.volt("THRESHOLD")
    sim.click("SW_BYPASS")
    assert sim.volt("D17_DIN") > 4.5


def test_a_broken_circuit_fails_the_experiment(page: Page, origin: str) -> None:
    """The checks must be able to fail: without its limiter the short circuit draws no current."""
    circuit = docs_sim.load("usb-input", NET)
    limiter = next(e.line for e in circuit.elements if e.name == "U7")
    broken = "\n".join(line for line in circuit.emit().splitlines() if line != limiter) + "\n"
    assert broken != circuit.emit()
    with pytest.raises(AssertionError):
        Sim(page, origin, circuit, broken)


BACKGROUND = {"light": "rgb(247, 246, 242)", "dark": "rgb(23, 26, 31)"}


def _mode_is(page: Page, mode: str) -> None:
    white = "true" if mode == "light" else "false"
    page.wait_for_function(
        "w => document.querySelector('iframe.circuit').getAttribute('src')"
        "?.includes('whiteBackground=' + w)",
        arg=white,
    )
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == BACKGROUND[mode]


@pytest.mark.parametrize("system", ["light", "dark"])
def test_page_and_simulation_follow_the_system_mode(page: Page, origin: str, system: str) -> None:
    page.emulate_media(color_scheme=system)
    page.goto(f"{origin}{PREFIX}explanation/led-data.html")
    _mode_is(page, system)


def test_the_reader_can_switch_between_light_and_dark(page: Page, origin: str) -> None:
    page.emulate_media(color_scheme="light")
    page.goto(f"{origin}{PREFIX}explanation/usb-input.html")
    _mode_is(page, "light")
    seen = []
    for _ in range(3):
        page.locator(".theme-toggle").filter(visible=True).first.click()
        chosen = page.evaluate("document.body.dataset.theme")
        seen.append(chosen)
        _mode_is(page, "light" if chosen == "auto" else chosen)
    assert sorted(seen) == ["auto", "dark", "light"]


def _panel(page: Page, origin: str, name: str) -> None:
    page.goto(f"{origin}{PREFIX}explanation/{name}.html")
    page.locator(".lab-panel button").first.wait_for()
    page.wait_for_function("() => !document.querySelector('.lab-panel button').disabled")


def _shows(page: Page, label: str, text: str) -> None:
    value = page.locator(".lab-readouts > div", has_text=label).locator("dd")
    expect(value).to_have_text(text)


def _set(page: Page, control: str, option: str) -> None:
    group = page.get_by_role("group", name=control)
    group.get_by_role("button", name=option, exact=True).click()
    expect(group.get_by_role("button", name=option, exact=True)).to_have_attribute(
        "aria-pressed", "true"
    )


def test_the_usb_panel_drives_the_circuit(page: Page, origin: str) -> None:
    _panel(page, origin, "usb-input")
    _shows(page, "CC_OK", "HIGH")
    _set(page, "Source offers", "1.5 A")
    _shows(page, "CC_OK", "LOW")
    _set(page, "Supply of U1", "Lost")
    _shows(page, "HOLD_OK", "LOW")
    _set(page, "Short circuit", "On")
    _shows(page, "Current drawn", "1.57 A")
    page.get_by_role("button", name="Reset").click()
    _shows(page, "HOLD_OK", "HIGH")


def test_the_led_panel_drives_the_circuit(page: Page, origin: str) -> None:
    _panel(page, origin, "led-data")
    _shows(page, "The first LED reads", "a zero")
    _set(page, "Processor pin", "High")
    _shows(page, "The first LED reads", "a one")
    _set(page, "Signal path", "Without buffer")
    page.locator("input[data-level]").fill("2.64")
    _shows(page, "At the first LED", "2.64 V")
    _shows(page, "The first LED reads", "nothing certain")


@pytest.mark.parametrize("width", [390, 1440])
def test_no_page_scrolls_sideways(page: Page, origin: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 900})
    for built in sorted((ROOT / "build" / "site").rglob("*.html")):
        name = built.relative_to(ROOT / "build" / "site").as_posix()
        if name.startswith(("sim/", "_")):
            continue
        page.goto(f"{origin}{PREFIX}{name}")
        over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert over <= 0, f"{name} is {over} px too wide at {width} px"


def test_the_board_map_lights_the_block_that_the_reader_points_at(page: Page, origin: str) -> None:
    page.goto(f"{origin}{PREFIX}index.html")
    page.locator('.map-link[data-block="usb-input"]').hover()
    expect(page.locator('.board-map g[data-block="usb-input"]')).to_have_css("opacity", "1")
    expect(page.locator('.board-map g[data-block="power"]')).to_have_css("opacity", "0")


@pytest.mark.parametrize("name", ["usb-input", "led-data"])
def test_all_text_in_a_circuit_uses_the_site_font(page: Page, origin: str, name: str) -> None:
    """Regression: the pin labels of a chip (V+, V-, A, C+) were drawn in a serif font."""
    page.add_init_script(
        """const draw = CanvasRenderingContext2D.prototype.fillText;
        window.__fonts = {};
        CanvasRenderingContext2D.prototype.fillText = function (text, ...rest) {
          window.__fonts[text] = this.font;
          return draw.call(this, text, ...rest);
        };"""
    )
    Sim(page, origin, docs_sim.load(name, NET))
    page.wait_for_timeout(500)
    fonts = page.evaluate("window.__fonts")
    assert "A" in fonts, "no chip pin label was drawn"
    assert {text: font for text, font in fonts.items() if "Inter" not in font} == {}
    assert page.evaluate("document.fonts.check('12px Inter')")
