# SPDX-License-Identifier: Apache-2.0
"""Tests for parasitics.py (HW-003, HW-018): copper R and L of the board. The ngspice case is skipped when ngspice is missing."""

from __future__ import annotations

import math
import shutil

import esd_usb
import parasitics as p
import pytest

needs_ngspice = pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice not installed")
# Lines where a protection part sits on a side branch of more than 1 nH. A layout change that removes one must remove it here.
KNOWN_BRANCHES = {("U16", "CC1"), ("TVS2", "BUTTON")}


def footprint(ref: str, x: float, pads: str) -> str:
    return f'\n\t(footprint "x"\n\t\t(at {x} 0)\n\t\t(property "Reference" "{ref}")\n\t\t(property "Value" "v"){pads}\n\t)'


def pad(num: str, net: str) -> str:
    return f'\n\t\t(pad "{num}" smd rect\n\t\t\t(at 0 0)\n\t\t\t(size 0.4 0.4)\n\t\t\t(net "{net}")\n\t\t)'


@pytest.fixture(scope="module")
def board():
    return p.Board()


def test_via_inductance_formula():
    assert p.via_nh(1.0, 0.3) == pytest.approx(0.2 * (math.log(4 / 0.3) + 1))


def test_microstrip_inductance_near_50_ohm_and_trend():
    # A 0.4 mm track 0.21 mm over its plane is close to 50 ohm, so about 0.3 nH/mm.
    assert 0.27 < p.microstrip_nh_per_mm(0.4, 0.2104) < 0.34
    assert p.microstrip_nh_per_mm(0.2, 0.2104) > p.microstrip_nh_per_mm(0.4, 0.2104)
    assert p.microstrip_nh_per_mm(0.4, 1.29) > p.microstrip_nh_per_mm(0.4, 0.2104)


def test_inside_polygon():
    square = [(0, 0), (2, 0), (2, 2), (0, 2)]
    assert p.inside((1, 1), square)
    assert not p.inside((3, 1), square)


def test_one_track_between_two_pads(tmp_path):
    text = "(kicad_pcb" + footprint("R1", 0, pad("1", "A")) + footprint("R2", 10, pad("1", "A"))
    text += '\n\t(segment\n\t\t(start 0 0)\n\t\t(end 10 0)\n\t\t(width 0.2)\n\t\t(layer "F.Cu")\n\t\t(net "A")\n\t)\n)'
    file = tmp_path / "b.kicad_pcb"
    file.write_text(text, encoding="utf-8")
    path = p.Board(file).between("A", "R1", "R2")
    assert path.length == pytest.approx(10)
    assert path.r_mohm == pytest.approx(p.RHO * 10 / (0.2 * 0.035) * 1e6)  # 24.6 mohm
    assert path.far == pytest.approx(10)  # no plane in this board
    assert path.l_nh == pytest.approx(10 * p.microstrip_nh_per_mm(0.2, p.H_FAR_MM))


def test_usb_legs_match(board):
    for a, b in (("J1", "U16"), ("U16", "U9")):
        dp = board.between(p.net_name(board, "/USB_DP"), a, b)
        dn = board.between(p.net_name(board, "/USB_DN"), a, b)
        assert abs(dp.l_nh - dn.l_nh) < 0.5
        assert abs(dp.r_mohm - dn.r_mohm) < 5


def test_protection_branches(board):
    long_branches = set()
    for part, net, a, b, _ in p.SHUNTS:
        stub, ground = p.shunt(board, part, p.net_name(board, net), a, b)
        assert ground < 1.0, part
        if stub > 1.0:
            long_branches.add((part, net.lstrip("/")))
    assert long_branches == KNOWN_BRANCHES


def test_every_led_has_a_capacitor_loop(board):
    loops = [p.decoupling(board, f"D{i}", "+5V") for i in range(1, 37)]
    assert all(loops)
    assert max(d[1] + d[2] for d in loops) < 8


def test_unfitted_capacitors_are_not_used(board):
    for part, net in p.SUPPLIES:
        assert p.decoupling(board, part, p.net_name(board, net))[0] not in board.unfitted


@needs_ngspice
def test_extracted_inductance_does_not_change_the_esd_result(board):
    line = board.between(p.net_name(board, "/USB_DP"), "U16", "U9")
    ground = board.to_ground_plane("U16")
    assumed = esd_usb.run(esd_usb.Case(8.0, 22.0))
    stored = esd_usb.run(esd_usb.Case(8.0, 22.0, trace_nh=line.l_nh, ground_nh=ground.l_nh))
    assert stored.peak_a == pytest.approx(assumed.peak_a, rel=0.15)
    assert stored.at_30ns_a == pytest.approx(assumed.at_30ns_a, rel=0.05)


def test_report_tables_print(capsys):
    assert p.main() == 0
    assert "LED supply loops: 36 of 36" in capsys.readouterr().out
