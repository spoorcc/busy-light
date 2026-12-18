# SPDX-License-Identifier: Apache-2.0
"""Site colours of the schematic sheets (SYS-054): each kind of KiCad ink takes the colour that the
site uses."""

from __future__ import annotations

from pathlib import Path

import docs_dark as pal
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
KICAD = {  # the colours of the KiCad default theme in the stored export
    "text": (0, 0, 0),
    "label": (0, 100, 100),
    "wire": (0, 132, 0),
    "part": (132, 0, 0),
    "note": (132, 0, 132),
    "heading": (0, 0, 194),
}


@pytest.mark.parametrize("palette", [pal.LIGHT, pal.DARK])
def test_white_paper_becomes_the_paper_of_the_site(palette: pal.Palette) -> None:
    assert pal.recolour_pixel((255, 255, 255), palette) == palette.paper


@pytest.mark.parametrize("palette", [pal.LIGHT, pal.DARK])
@pytest.mark.parametrize("kind", list(KICAD))
def test_each_kind_of_ink_takes_its_colour(palette: pal.Palette, kind: str) -> None:
    assert pal.recolour_pixel(KICAD[kind], palette) == getattr(palette, kind)


@pytest.mark.parametrize("palette", [pal.LIGHT, pal.DARK])
def test_the_pale_yellow_body_takes_the_body_colour(palette: pal.Palette) -> None:
    assert pal.recolour_pixel((255, 255, 194), palette) == palette.body


def test_half_covered_ink_is_half_way_to_the_paper() -> None:
    out = pal.recolour_pixel((255, 127, 127), pal.DARK)  # half of the part red on white
    for got, paper, ink in zip(out, pal.DARK.paper, pal.DARK.part, strict=True):
        assert abs(got - (paper + ink) / 2) <= 3


def test_dark_text_is_light_and_light_text_is_dark() -> None:
    assert min(pal.DARK.text) > 200
    assert max(pal.LIGHT.text) < 60


def test_a_picture_keeps_its_size(tmp_path: Path) -> None:
    source = tmp_path / "a.png"
    Image.new("RGB", (7, 5), (255, 255, 255)).save(source)
    pal.recolour(source, tmp_path / "b.png", pal.DARK)
    out = Image.open(tmp_path / "b.png")
    assert out.size == (7, 5)
    assert out.getpixel((0, 0)) == pal.DARK.paper


def test_the_dark_paper_and_wire_are_those_of_the_live_circuits() -> None:
    lab = (ROOT / "docs/site/_static/lab.js").read_text(encoding="utf-8")
    assert "#{:02X}{:02X}{:02X}".format(*pal.DARK.paper) in lab
    assert "#{:02X}{:02X}{:02X}".format(*pal.DARK.wire) in lab
    assert "#{:02X}{:02X}{:02X}".format(*pal.LIGHT.wire) in lab


def test_the_render_script_exports_a_dark_twin_of_each_sheet() -> None:
    script = (ROOT / "hw/kicad/gen/render_board_readme_images.sh").read_text(encoding="utf-8")
    assert "--theme" in script
    assert script.count('"$BG" -dark') == 2  # the two halves of the sheet
    assert "gave a light page" in script  # a theme that is not dark stops the script
