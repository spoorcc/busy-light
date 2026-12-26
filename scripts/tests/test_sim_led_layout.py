# SPDX-License-Identifier: Apache-2.0
"""TC-037 (SYS-037, plan 32 section 4.1): the simulated LED layout is the layout of the PCB.

The expected values come from a second reader of the board file (regular expressions on the text),
which shares no code with sim_led_layout.py.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import pytest
import sim_led_layout as sll

BOARD = Path(__file__).resolve().parents[2] / "hw/kicad/board/lumnal.kicad_pcb"
TEXT = BOARD.read_text(encoding="utf-8")
ORDER = [f"D{i}" for i in (*range(17, 33), *range(1, 17), *range(33, 37))]
NUM = r"(-?[\d.]+)"


def blocks() -> dict[str, str]:
    """Reference -> text of the footprint, split at the footprint lines."""
    found = {}
    for part in re.split(r"\n\t\(footprint ", TEXT)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', part)
        if ref:
            found[ref.group(1)] = part.split("\n\t)\n")[0]
    return found


BLOCKS = blocks()


@pytest.fixture(scope="module")
def data() -> dict[str, object]:
    return sll.layout(TEXT, 36)


def leds(data: dict[str, object]) -> list[dict[str, Any]]:
    result = data["leds"]
    assert isinstance(result, list)
    return result


def raw_at(ref: str) -> tuple[float, float, float]:
    match = re.search(rf"\n\t\t\(at {NUM} {NUM}(?: {NUM})?\)", BLOCKS[ref])
    assert match
    return float(match[1]), float(match[2]), float(match[3] or 0)


def pad_net(ref: str, pad: str) -> str:
    match = re.search(rf'\(pad "{pad}" .*?\(net (?:\d+ )?"([^"]+)"\)', BLOCKS[ref], re.DOTALL)
    assert match
    return match[1]


def test_positions_and_angles_are_the_numbers_of_the_board_file(data: dict[str, Any]) -> None:
    assert len(leds(data)) == 36
    for led in leds(data):
        x, y, rot = raw_at(led["ref"])
        assert led["x"] == pytest.approx(x - 40, abs=1e-6)
        assert led["y"] == pytest.approx(y - 40, abs=1e-6)
        assert led["rot"] == rot


def test_the_index_follows_the_data_nets(data: dict[str, Any]) -> None:
    refs = [led["ref"] for led in leds(data)]
    assert [led["i"] for led in leds(data)] == list(range(36))
    for a, b in zip(refs, refs[1:], strict=False):
        assert pad_net(a, "1") == pad_net(b, "3"), f"{a} to {b}"
    assert refs == ORDER  # read from the board on 2026-12-24


def test_the_ring_index_runs_counter_clockwise(data: dict[str, Any]) -> None:
    angles = [math.atan2(-led["y"], led["x"]) for led in leds(data)[:32]]
    steps = [(b - a) % math.tau for a, b in zip(angles, angles[1:], strict=False)]
    assert all(0 < step < math.radians(50) for step in steps)


def test_the_body_is_the_fab_outline_with_its_chamfer_at_pad_1(data: dict[str, Any]) -> None:
    for led in leds(data):
        body = led["body"]
        assert len(body) == 5
        edges = sorted(math.dist(body[i], body[i - 1]) for i in range(5))
        # 2.2 x 2.0 mm with a 0.55 mm chamfer: sides 0.78, 1.45, 1.65, 2.0, 2.2
        assert edges == pytest.approx([0.7778, 1.45, 1.65, 2.0, 2.2], abs=1e-3)
        chamfer = min(range(5), key=lambda i: math.dist(body[i], body[i - 1]))
        middle = [(body[chamfer][k] + body[chamfer - 1][k]) / 2 for k in (0, 1)]
        assert math.dist(middle, led["pad1"]) < 0.3


def test_the_turn_has_the_right_sign(data: dict[str, Any]) -> None:
    """Every ring LED stands the same way to the centre: a wrong sign breaks this."""
    turned = set()
    for led in leds(data):
        polar = math.degrees(math.atan2(-led["y"], led["x"]))
        pad = [led["pad1"][0] - led["x"], led["pad1"][1] - led["y"]]
        turned.add(round((math.degrees(math.atan2(-pad[1], pad[0])) - polar) % 360, 1))
    assert len(turned) == 1


def test_data_goes_from_pad_1_towards_the_next_led(data: dict[str, Any]) -> None:
    chain = leds(data)
    for a, b in zip(chain[:15], chain[1:16], strict=True):
        here, there = (a["x"], a["y"]), (b["x"], b["y"])
        assert math.dist(a["pad1"], there) < math.dist(here, there)


def test_the_outline_is_the_board_edge(data: dict[str, Any]) -> None:
    arcs = re.findall(
        rf"\(gr_arc\s+\(start {NUM} {NUM}\)\s+\(mid {NUM} {NUM}\)\s+\(end {NUM} {NUM}\)"
        r'(?:(?!\(gr_).)*?\(layer "Edge.Cuts"\)',
        TEXT,
        re.DOTALL,
    )
    path = str(data["outline"])
    drawn = re.findall(rf"M{NUM} {NUM}A{NUM} {NUM} 0 (\d) (\d) {NUM} {NUM}", path)
    assert len(arcs) == len(drawn) == 3
    for arc, d in zip(arcs, drawn, strict=True):
        assert [float(d[0]) + 40, float(d[1]) + 40] == pytest.approx([float(v) for v in arc[:2]])
        assert [float(d[6]) + 40, float(d[7]) + 40] == pytest.approx([float(v) for v in arc[4:]])
    assert [round(float(d[2]), 2) for d in drawn] == [29.25, 1.5, 29.25]
    # the edge goes round the left, the notch curves into the board, then round the right
    assert [(d[4], d[5]) for d in drawn] == [("0", "1"), ("0", "1"), ("0", "1")]


def test_arc_flags() -> None:
    assert "0 1 1 " in sll._arc_path((1, 0), (-1, 0), (0, -1))  # 270 degrees clockwise
    assert "0 0 0 " in sll._arc_path((1, 0), (math.sqrt(0.5), -math.sqrt(0.5)), (0, -1))


def test_the_hash_is_the_hash_of_the_file(data: dict[str, Any], tmp_path: Path) -> None:
    out = tmp_path / "layout.json"
    assert sll.main([str(BOARD), str(out)]) == 0
    written = json.loads(out.read_text())
    assert written["board_sha256"] == hashlib.sha256(BOARD.read_bytes()).hexdigest()
    assert written["leds"][0]["ref"] == "D17"


def swap(old: str, new: str, ref: str) -> str:
    """The board text with one change inside one footprint."""
    block = BLOCKS[ref]
    assert old in block
    return TEXT.replace(block, block.replace(old, new, 1))


@pytest.mark.parametrize(
    ("text", "count", "message"),
    [
        (TEXT, 35, "36 LEDs"),
        (swap("LED_WS2812B-2020_PLCC4_2.0x2.0mm", "LED_other", "D5"), 36, "unknown footprint"),
        (swap('(layer "F.Cu")', '(layer "B.Cu")', "D5"), 36, "not on the LED side"),
        (swap("Net-(D4-DOUT)", "loose", "D5"), 36, "2 starts"),
        (swap("Net-(D4-DOUT)", "Net-(D3-DOUT)", "D5"), 36, "share one data input"),
        (swap("Net-(D5-DOUT)", "Net-(D4-DOUT)", "D5"), 36, "share one data output"),
        (swap("Net-(D17-DIN)", "unconnected-(D36-DOUT-Pad1)", "D17"), 36, "0 starts"),
        (TEXT.replace('"Edge.Cuts"', '"User.1"'), 36, "no outline"),
        (TEXT.replace('"J1"', '"J9"'), 36, "J1"),
    ],
)
def test_a_board_that_does_not_fit_stops_the_build(
    text: str, count: int, message: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(sll.LayoutError, match=re.escape(message)):
        sll.layout(text, count)
    board = tmp_path / "x.kicad_pcb"
    board.write_text(text)
    assert sll.main([str(board), str(tmp_path / "o"), "--count", str(count)]) == 1
    assert message in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


def test_open_outlines_are_errors() -> None:
    line = ((0.0, 0.0), (1.0, 0.0))
    for lines in ([], [line, ((1.0, 0.0), (1.0, 1.0))], [line, ((5.0, 5.0), (6.0, 5.0))]):
        with pytest.raises(sll.LayoutError):
            sll.polygon(lines, "D1")
