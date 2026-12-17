# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (SYS-054): the graphics of the site take every part and position from the board file."""

import re
from pathlib import Path

import docs_art as art
import docs_circuits as dc
import pytest

FOUND = art.positions()
NET = dc.read_netlist(dc.NETLIST)
BLOCKS = {b.key: [r for refs, _ in b.groups for r in refs] for b in dc.load_blocks()}


def test_every_part_of_every_block_has_a_position() -> None:
    assert [r for refs in BLOCKS.values() for r in refs if r not in FOUND] == []


def test_the_render_mapping_places_the_centre_and_mirrors_the_bottom() -> None:
    assert art.pixel((40.0, 40.0, "F.Cu")) == (699.5, 699.0)
    assert art.pixel((50.0, 40.0, "F.Cu"))[0] == pytest.approx(699.5 + 228.5)
    assert art.pixel((50.0, 40.0, "B.Cu"))[0] == pytest.approx(699.5 - 228.5)


def test_the_ring_shows_every_led_once() -> None:
    assert art.ring_svg(FOUND).count('class="led"') == len(art.RING + art.CENTRE_LEDS) == 36


def test_a_spotlight_marks_each_part_of_its_side() -> None:
    page = art.spotlight("test-and-assembly", BLOCKS["test-and-assembly"], FOUND, "")
    assert "board-bottom.png" in page
    assert page.count('class="mark"') == len(BLOCKS["test-and-assembly"])
    top = art.spotlight("button", BLOCKS["button"], FOUND, "")
    assert "board-top.png" in top


def test_every_highlighted_part_carries_its_designator() -> None:
    # The designator sits next to the circle of its part: each circle gets one label with its name.
    for key, refs in BLOCKS.items():
        page = art.spotlight(key, refs, FOUND, "")
        labels = re.findall(r'class="designator"[^>]*>([^<]+)</text>', page)
        assert sorted(labels) == sorted(refs), key


def test_designators_do_not_overlap_each_other() -> None:
    # Labels never sit on one another. A label can still touch a neighbouring circle when the
    # block is too crowded for a free place (the supply detection cluster); that is not tested here.
    for key, refs in BLOCKS.items():
        page = art.spotlight(key, refs, FOUND, "")
        texts = re.findall(r'<text class="designator" x="([\d.]+)" y="([\d.]+)"', page)
        boxes = [
            (
                float(x) - art.CHAR_WIDTH * art.DESIGNATOR_SIZE * len(r) / 2,
                float(y) - art.DESIGNATOR_SIZE / 2,
                float(x) + art.CHAR_WIDTH * art.DESIGNATOR_SIZE * len(r) / 2,
                float(y) + art.DESIGNATOR_SIZE / 2,
            )
            for (x, y), r in zip(texts, refs, strict=True)
        ]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1 :]:
                assert not art._rect_hit(a, b), (key, a, b)


def test_the_board_map_links_every_block() -> None:
    page = art.board_map(BLOCKS, FOUND, "", "explanation/")
    for key in BLOCKS:
        assert f'href="explanation/{key}.html"' in page


def test_generate_writes_every_graphic(tmp_path: Path) -> None:
    art.generate(tmp_path / "pages", tmp_path / "art")
    assert (tmp_path / "art" / "logo.svg").read_text(encoding="utf-8").startswith("<svg")
    assert (tmp_path / "art" / "board-top.png").stat().st_size > 0
    assert len(list((tmp_path / "pages").glob("where-*.md"))) == len(BLOCKS)


def test_the_tracked_logo_is_the_one_the_generator_writes() -> None:
    # The README shows the logo from the repository, so the committed file must match the generator.
    tracked = Path(__file__).resolve().parents[2] / "docs" / "site" / "_art" / "logo.svg"
    assert tracked.read_text(encoding="utf-8") == art.logo_svg()
