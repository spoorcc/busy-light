# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (SYS-054): the picture panels of the setup tutorial."""

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docs_setup_panels as panels  # noqa: E402

PAGE = Path(__file__).resolve().parents[2] / "docs" / "site" / "tutorials" / "set-up-lumnal.md"


def test_the_ring_has_36_leds_as_in_sys_001() -> None:
    assert panels.RING_LEDS + panels.CENTRE_LEDS == 36
    assert panels.ring(0, 0, 2.5).count("<circle") == 36


def test_no_panel_shows_a_ring_pattern_of_the_device() -> None:
    """The pattern of the ring on Lumnal is not defined: the panels use one neutral colour."""
    for name in panels.PANELS:
        svg = panels.render(name)
        assert panels.WARN not in svg.replace(f'stroke="{panels.WARN}"', "") or name == "x1-failed", name
    svg = panels.device(100, 100, 2.5)
    assert svg.count(f'fill="{panels.ACCENT}"') == panels.RING_LEDS


@pytest.mark.parametrize("name", list(panels.PANELS))
def test_every_panel_is_valid_svg_with_a_title_that_states_its_message(name: str) -> None:
    root = ET.fromstring(panels.render(name))
    assert root.tag.endswith("svg")
    assert root.attrib["role"] == "img"
    assert root.attrib["aria-label"] == panels.PANELS[name][1]
    assert len(panels.PANELS[name][1].split()) >= 5


def test_the_panels_are_reproducible() -> None:
    assert [panels.render(n) for n in panels.PANELS] == [panels.render(n) for n in panels.PANELS]


def test_the_setup_screens_come_from_the_prototype_files() -> None:
    for screen in re.findall(r'"(\d\d-[a-z-]+\.png)"', Path(panels.__file__).read_text()):
        assert (panels.SCREENS / screen).is_file(), screen


def test_generate_writes_one_file_per_panel(tmp_path: Path) -> None:
    written = panels.generate(tmp_path)
    assert sorted(p.stem for p in written) == sorted(panels.PANELS)


def test_the_tutorial_uses_every_panel_with_the_alt_text_of_the_panel() -> None:
    page = PAGE.read_text()
    for name, (_, label) in panels.PANELS.items():
        assert f"_art/setup/{name}.svg" in page, name
        assert f":alt: {label}" in page, name
