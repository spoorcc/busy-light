# SPDX-License-Identifier: Apache-2.0
"""The README renders show the parts for which KiCad has no model (HW-008)."""

import re
import sys
from pathlib import Path

import pytest

KICAD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KICAD / "gen"))

import render_models  # noqa: E402


@pytest.mark.parametrize(
    "name",
    [
        "LED_WS2812B-2020_PLCC4_2.0x2.0mm",
        "ESP32-C3-MINI-1",
        "X2QFN-12_RWB",
        "USON-10_DQA",
        "WSON-6_DRV",
        "Texas_R-PDSO-G5_DCK-5",
    ],
)
def test_footprint_without_library_model_gets_one(name, tmp_path):
    path = render_models.model_for(name, tmp_path)
    assert path
    if path.endswith(".wrl"):
        assert Path(path).read_text(encoding="utf-8").startswith("#VRML V2.0 utf8")


def test_other_footprints_keep_their_model(tmp_path):
    assert render_models.model_for("C_0603_1608Metric", tmp_path) is None


def test_vrml_is_in_tenths_of_an_inch_with_y_up():
    text = render_models.vrml([render_models.box(0.0, 0.0, 2.54, 5.08, 0.0, 2.54, (1, 1, 1))])
    points = re.search(r"point \[ (.*?) \]", text).group(1).split(", ")
    values = [[float(v) for v in p.split()] for p in points]
    assert [min(c) for c in zip(*values)] == [0.0, -2.0, 0.0]
    assert [max(c) for c in zip(*values)] == [1.0, 0.0, 1.0]


def test_the_render_script_uses_the_copy_for_every_view():
    text = (KICAD / "gen/render_board_readme_images.sh").read_text(encoding="utf-8")
    assert "render_models.py" in text


def test_module_marking_is_the_repository_variant():
    # ESP32-C3-MINI-1-H4X (sourcing/avl, decision D102): XXH4 (packaging PDF section 2.1).
    import make_esp32_marking

    assert make_esp32_marking.spec_from_mpn("ESP32-C3-MINI-1-H4X") == "XXH4"
    solids = render_models.module()
    discs = [s for s in solids if len(s[0]) == 32]  # the pin-1 dot is the only 32-sided solid
    assert not discs, "pin-1 dot must not be drawn on the module"



def test_module_marking_is_drawn_on_the_can_top():
    # the whole marking (logo, wordmark, CE, company line, data matrix) comes from the marking image
    marking = render_models.marking_solids()
    assert 100 < len(marking) < 8000
    assert all(s[1] == 2.40 and s[2] == 2.415 for s in marking)
    colours = {s[3] for s in marking}
    assert colours == {render_models.INK, render_models.MARK}  # light print and dark data-matrix modules
    xs = [x for s in marking for x, _ in s[0]]
    ys = [y for s in marking for _, y in s[0]]
    x0, y0, x1, y1 = render_models.MARKING_RECT
    assert min(xs) >= x0 - 1e-9 and max(xs) <= x1 + 1e-9
    assert min(ys) >= y0 - 1e-9 and max(ys) <= y1 + 1e-9
    # the module file carries the marking
    text = render_models.vrml(render_models.SOLIDS[render_models.MARKED] + marking)
    assert text.count("Shape {") == len(render_models.SOLIDS[render_models.MARKED]) + len(marking)
