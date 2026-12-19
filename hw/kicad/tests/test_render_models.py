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
    # ESP32-C3-MINI-1-H4X (sourcing/avl, decision D102): mass production (XX), 105 degC (H), 4 MB flash (4).
    # Packaging PDF section 2.1: XXH4 is the module specification identifier; the module has no pin-1 mark.
    assert render_models.MODULE_SPEC == "XXH4"
    assert all(ch in render_models._GLYPHS for ch in render_models.MODULE_SPEC)
    colours = {solid[3] for solid in render_models.module()}
    assert render_models.MARK in colours  # the printed marking is still drawn
    assert not any(solid[0] and len(solid[0]) == 32 and solid[3] == render_models.MARK and solid[1] == 2.40
                   for solid in render_models.module()), "pin-1 dot (a 32-sided disc) must not be drawn"
