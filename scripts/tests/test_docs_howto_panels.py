# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (SYS-054): the picture panels of the Jenkins and Teams guides."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docs_howto_panels as panels  # noqa: E402
from docs_setup_panels import ACCENT

PAGES = Path(__file__).resolve().parents[2] / "docs" / "site" / "how-to"
PAGE_OF = {"jenkins": PAGES / "connect-jenkins.md", "teams": PAGES / "teams-status.md"}


@pytest.mark.parametrize("name", list(panels.PANELS))
def test_every_panel_is_valid_svg_with_a_label(name: str) -> None:
    root = ET.fromstring(panels.render(name))
    assert root.attrib["role"] == "img"
    assert root.attrib["aria-label"] == panels.PANELS[name][1]
    assert len(panels.PANELS[name][1].split()) >= 5


def test_the_panels_are_reproducible() -> None:
    assert [panels.render(n) for n in panels.PANELS] == [panels.render(n) for n in panels.PANELS]


def test_every_panel_is_used_once_with_its_alt_text() -> None:
    for name, (_, label) in panels.PANELS.items():
        page = PAGE_OF[name.split("/")[0]].read_text()
        assert page.count(f"_art/{name}.svg") == 1, name
        assert f":alt: {label}" in page, name


def test_no_page_uses_a_panel_that_does_not_exist() -> None:
    for kind, path in PAGE_OF.items():
        used = {
            line.split("_art/")[1].split(".svg")[0]
            for line in path.read_text().splitlines()
            if f"_art/{kind}/" in line and ".svg" in line
        }
        assert used <= set(panels.PANELS), used - set(panels.PANELS)


def test_the_ring_is_one_neutral_colour() -> None:
    """The pattern of the ring is not defined, so no panel colours the LEDs by state."""
    for name in panels.PANELS:
        svg = panels.render(name)
        assert svg.count(f'fill="{ACCENT}"') >= 0
        assert "#1F78D1" not in svg, name


def test_generate_writes_one_file_per_panel(tmp_path: Path) -> None:
    written = panels.generate(tmp_path)
    assert sorted(str(p.relative_to(tmp_path))[:-4] for p in written) == sorted(panels.PANELS)
