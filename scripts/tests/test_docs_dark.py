# SPDX-License-Identifier: Apache-2.0
"""The dark schematic sheets (SYS-054): paper becomes the dark card, ink becomes light, hue stays."""

from __future__ import annotations

import colorsys
from pathlib import Path

import docs_dark as dark
from PIL import Image


def test_white_paper_becomes_the_dark_card() -> None:
    assert dark.dark_pixel((255, 255, 255)) == dark.PAPER


def test_black_ink_becomes_light() -> None:
    assert min(dark.dark_pixel((0, 0, 0))) > 200


def test_a_colour_keeps_its_hue() -> None:
    hue = colorsys.rgb_to_hls(0.5, 0, 0)[0]
    out = colorsys.rgb_to_hls(*(c / 255 for c in dark.dark_pixel((128, 0, 0))))
    assert abs(out[0] - hue) < 0.01
    assert out[1] > 0.5


def test_a_picture_keeps_its_size(tmp_path: Path) -> None:
    source = tmp_path / "a.png"
    Image.new("RGB", (7, 5), (255, 255, 255)).save(source)
    dark.darken(source, tmp_path / "b.png")
    out = Image.open(tmp_path / "b.png")
    assert out.size == (7, 5)
    assert out.getpixel((0, 0)) == dark.PAPER


def test_the_render_script_exports_a_dark_twin_of_each_sheet() -> None:
    script = (Path(__file__).resolve().parents[2] / "hw/kicad/gen/render_board_readme_images.sh").read_text(
        encoding="utf-8"
    )
    assert "--theme" in script
    assert script.count('"$BG" -dark') == 2  # the two halves of the sheet
    assert "gave a light page" in script  # a theme that is not dark stops the script


def test_dark_blue_text_becomes_a_light_soft_blue() -> None:
    hue, light, sat = colorsys.rgb_to_hls(*(c / 255 for c in dark.dark_pixel((0, 0, 194))))
    assert 0.55 <= hue <= 0.75
    assert light >= 0.75
    assert sat <= 0.75


def test_the_yellow_part_body_becomes_a_faint_slate() -> None:
    r, g, b = dark.dark_pixel((255, 255, 194))
    assert b >= r  # no mustard: the tint is cool
    assert max(r, g, b) < 90  # and it stays dark


def test_a_wire_takes_the_teal_of_the_live_circuits() -> None:
    assert dark.dark_pixel((0, 150, 0)) == dark.TEAL


def test_the_paper_is_the_background_of_the_live_circuits() -> None:
    lab = (Path(__file__).resolve().parents[2] / "docs/site/_static/lab.js").read_text(encoding="utf-8")
    assert "#{:02X}{:02X}{:02X}".format(*dark.PAPER) in lab
