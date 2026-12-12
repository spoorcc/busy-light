# SPDX-License-Identifier: Apache-2.0
"""Tests for neck_pieces.py (plan 23): pieces of power rails, found as chains, and what rule A would accept."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import neck_pieces as n  # noqa: E402

HEAD = (
    '(kicad_pcb (version 20260206) (generator "t")\n(layers (0 "F.Cu" signal) (31 "B.Cu" signal))\n'
)


def seg(x0, y0, x1, y1, w, net="VBUS", layer="F.Cu"):
    return (
        f'(segment (start {x0} {y0}) (end {x1} {y1}) (width {w}) (layer "{layer}") (net "{net}") '
        f'(uuid "00000000-0000-0000-0000-{abs(hash((x0, y0, x1, y1, layer))) % 10**12:012d}"))\n'
    )


def board(tmp_path, *segs):
    f = tmp_path / "b.kicad_pcb"
    f.write_text(HEAD + "".join(segs) + ")\n", encoding="utf-8")
    return f


def test_class_widths_equal_the_generator_table():
    text = (n.ROOT / "hw" / "kicad" / "gen" / "pcb_rules.py").read_text(encoding="utf-8")
    m = re.search(r"^NET_WIDTH = \{(.*?)\}", text, re.M)
    gen = dict(re.findall(r'"([^"]+)": ([0-9.]+)', m.group(1)))
    assert {k: float(v) for k, v in gen.items()} == n.CLASS_WIDTH


def test_a_short_75_percent_piece_is_one_piece_with_two_findings_and_qualifies(tmp_path):
    f = board(tmp_path, seg(0, 0, 5, 0, 0.65), seg(5, 0, 5.8, 0, 0.4875), seg(5.8, 0, 10, 0, 0.65))
    r = n.analyse(f, "share")
    assert (r["findings"], r["pieces"], r["findings_left_after_A"]) == (2, 1, 0)
    assert abs(r["detail"][0]["length_mm"] - 0.8) < 1e-9


def test_a_piece_of_several_segments_is_measured_as_a_chain(tmp_path):
    f = board(
        tmp_path,
        seg(0, 0, 5, 0, 0.65),
        seg(5, 0, 5.6, 0, 0.4875),
        seg(5.6, 0, 6.2, 0, 0.4875),
        seg(6.2, 0, 10, 0, 0.65),
    )  # two 0.6 mm segments: 1.2 mm in all
    r = n.analyse(f, "share")
    assert r["pieces"] == 1 and abs(r["detail"][0]["length_mm"] - 1.2) < 1e-9
    assert r["findings_left_after_A"] == 2  # 1.2 mm is over the 1.0 mm limit of VBUS


def test_the_limit_is_inclusive_and_per_rail(tmp_path):
    ok = board(tmp_path, seg(0, 0, 5, 0, 0.65), seg(5, 0, 6, 0, 0.4875), seg(6, 0, 10, 0, 0.65))
    assert n.analyse(ok, "share")["findings_left_after_A"] == 0  # 1.0 mm on VBUS
    over = board(
        tmp_path, seg(0, 0, 5, 0, 0.65), seg(5, 0, 6.01, 0, 0.4875), seg(6.01, 0, 10, 0, 0.65)
    )
    assert n.analyse(over, "share")["findings_left_after_A"] == 2
    p5 = board(
        tmp_path,
        seg(0, 0, 5, 0, 0.6, "+5V"),
        seg(5, 0, 7, 0, 0.45, "+5V"),
        seg(7, 0, 10, 0, 0.6, "+5V"),
    )
    assert n.analyse(p5, "share")["findings_left_after_A"] == 0  # 2.0 mm on +5V


def test_a_piece_under_75_percent_or_on_an_inner_layer_does_not_qualify(tmp_path):
    thin = board(tmp_path, seg(0, 0, 5, 0, 0.65), seg(5, 0, 5.5, 0, 0.45), seg(5.5, 0, 10, 0, 0.65))
    assert n.analyse(thin, "share")["findings_left_after_A"] == 2  # 0.45 / 0.65 = 69 %
    inner = board(
        tmp_path,
        seg(0, 0, 5, 0, 0.65, layer="In1.Cu"),
        seg(5, 0, 5.5, 0, 0.4875, layer="In1.Cu"),
        seg(5.5, 0, 10, 0, 0.65, layer="In1.Cu"),
    )
    assert n.analyse(inner, "share")["findings_left_after_A"] == 2


def test_a_signal_net_is_not_looked_at(tmp_path):
    f = board(
        tmp_path,
        seg(0, 0, 5, 0, 0.3, "SIG"),
        seg(5, 0, 6, 0, 0.15, "SIG"),
        seg(6, 0, 10, 0, 0.3, "SIG"),
    )
    assert n.analyse(f, "share")["findings"] == 0


def test_the_current_variant_accepts_a_3v3_piece_by_width_and_length_and_nothing_on_other_rails(
    tmp_path,
):
    def run(net, w_narrow, w_wide, length):
        f = board(
            tmp_path,
            seg(0, 0, 5, 0, w_wide, net),
            seg(5, 0, 5 + length, 0, w_narrow, net),
            seg(5 + length, 0, 12, 0, w_wide, net),
        )
        return n.analyse(f)["findings_left_after_A"]

    assert run("+3V3", 0.225, 0.3, 2.0) == 0
    assert run("+3V3", 0.225, 0.3, 2.01) == 2  # too long
    assert run("+3V3", 0.17, 0.3, 1.0) == 2  # under 1.5 x the IPC-2221 width for 0.5 A
    assert run("+3V3", 0.173, 0.3, 1.0) == 0
    assert run("VBUS", 0.4875, 0.65, 0.5) == 2  # not accepted for VBUS
    assert run("+5V", 0.45, 0.6, 0.5) == 2  # not accepted for +5V
