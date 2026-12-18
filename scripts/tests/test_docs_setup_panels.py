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
        assert (
            panels.WARN not in svg.replace(f'stroke="{panels.WARN}"', "") or name == "x1-failed"
        ), name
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


def test_every_full_size_phone_has_the_same_size() -> None:
    """The phone is one size in all panels; only the parts panel shows it smaller."""
    sizes = set()
    for name in panels.PANELS:
        if name == "00-parts":
            continue
        for match in re.finditer(
            r'<rect x="[\d.]+" y="[\d.]+" width="([\d.]+)" height="([\d.]+)" '
            r'rx="[\d.]+" fill="#1B1E23"',
            panels.render(name),
        ):
            if float(match.group(2)) > 200:  # a phone; the other dark rectangles are small
                sizes.add((match.group(1), match.group(2)))
    assert sizes == {(f"{panels.PHONE_W:.1f}", f"{panels.PHONE_H:.1f}")}


def test_the_phone_screen_keeps_the_ratio_of_the_prototype_pictures() -> None:
    screen = (panels.PHONE_W - 14) / (panels.PHONE_H - 28)
    assert screen == pytest.approx(390 / 844, abs=0.01)


def test_the_qr_picture_has_the_structure_of_a_qr_symbol() -> None:
    matrix = panels.qr_matrix()
    n = panels.QR_MODULES
    assert len(matrix) == n and all(len(row) == n for row in matrix)
    for row0, col0 in (
        (0, 0),
        (0, n - 7),
        (n - 7, 0),
    ):  # finder: dark ring, white ring, dark 3 x 3 centre
        assert all(matrix[row0][col0 + c] and matrix[row0 + 6][col0 + c] for c in range(7))
        assert all(not matrix[row0 + 1][col0 + c] for c in range(1, 6))
        assert all(matrix[row0 + r][col0 + c] for r in (2, 3, 4) for c in (2, 3, 4))
    assert [matrix[6][i] for i in range(8, 17)] == [
        i % 2 == 0 for i in range(8, 17)
    ]  # the timing pattern


def test_the_qr_picture_is_about_half_dark_and_does_not_change() -> None:
    matrix = panels.qr_matrix()
    dark = sum(cell for row in matrix for cell in row) / panels.QR_MODULES**2
    assert 0.4 < dark < 0.6
    assert matrix == panels.qr_matrix()
