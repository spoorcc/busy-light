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
    # each part is a hole in the dim layer: the mask cuts one out for every highlighted part
    assert page.count('fill="black"') == len(BLOCKS["test-and-assembly"])
    top = art.spotlight("button", BLOCKS["button"], FOUND, "")
    assert "board-top.png" in top


NET = dc.read_netlist(dc.NETLIST)
PICTURE = art.Picture({ref: part.value for ref, part in NET.parts.items()}, NET, art.board_tracks())


def test_every_highlighted_part_has_a_text_block_with_its_designator() -> None:
    for key, refs in BLOCKS.items():
        page = art.spotlight(key, refs, FOUND, "", PICTURE)
        labels = re.findall(r"<text [^>]*><tspan>([^<]+)</tspan>", page)
        labels += re.findall(
            r"<li[^>]*><strong>([^<]+)</strong>", page
        )  # the key of a numbered block
        assert sorted(labels) == sorted(refs), key


def test_the_text_blocks_of_one_column_do_not_overlap() -> None:
    # A column keeps at least one row of distance between two text blocks.
    for key, refs in BLOCKS.items():
        page = art.spotlight(key, refs, FOUND, "", PICTURE)
        places = re.findall(r'<text x="[-\d.]+" y="([\d.]+)" text-anchor="(\w+)"', page)
        if 'class="part-key"' in page:  # a numbered block has no text blocks
            continue
        for anchor in ("start", "end"):
            ys = sorted(float(y) for y, a in places if a == anchor)
            assert ys, key
            assert all(b - a >= art.ROW - 1 for a, b in zip(ys, ys[1:], strict=False)), key


def test_the_net_names_of_one_block_do_not_overlap() -> None:
    for key, refs in BLOCKS.items():
        page = art.spotlight(key, refs, FOUND, "", PICTURE)
        names = re.findall(r'<text class="net" x="([-\d.]+)" y="([-\d.]+)"[^>]*>([^<]+)<', page)
        boxes = [art._box(float(x), float(y), text) for x, y, text in names]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1 :]:
                assert art._overlap(a, b) == 0, key


def test_the_block_traces_are_the_signal_nets_of_the_block_without_rails() -> None:
    for key, refs in BLOCKS.items():
        nets = art.block_nets(refs, NET)
        assert not any(art._is_rail(n) for n in nets), key
        for n in nets:
            assert n in NET.nets


def test_a_block_with_signal_traces_highlights_them() -> None:
    page = art.spotlight("processor", BLOCKS["processor"], FOUND, "", PICTURE)
    assert page.count('class="trace"') > 0
    assert 'class="schematic-figure' in page


def test_each_block_has_a_schematic_sheet() -> None:
    for key in BLOCKS:
        assert art.SHEET_OF_BLOCK[key], key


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


def test_a_net_reads_by_its_name_or_by_the_pin_it_joins() -> None:
    assert art.net_name("/LED_BUF") == "LED_BUF"
    assert art.net_name("Net-(D17-DIN)") == "D17 DIN"
    assert art.net_name("Net-(U9-GPIO8_(strap))") == "U9 GPIO8"


def test_every_lit_net_with_a_track_on_the_side_is_named() -> None:
    refs = BLOCKS["processor"]
    side = art.block_side(refs, FOUND)
    layer = "B.Cu" if side == "B.Cu" else "F.Cu"
    on_side = {s[1] for s in PICTURE.tracks[0] if s[0] == layer}
    expected = sorted(art.net_name(n) for n in art.block_nets(refs, NET) & on_side)
    page = art.spotlight("processor", refs, FOUND, "", PICTURE)
    assert sorted(re.findall(r'class="net"[^>]*>([^<]+)</text>', page)) == expected


def test_an_arrow_marks_only_a_net_with_one_output_and_an_input() -> None:
    for key, refs in BLOCKS.items():
        page = art.spotlight(key, refs, FOUND, "", PICTURE)
        eligible = [
            n
            for n in art.block_nets(refs, NET)
            if [x for x in NET.nets[n] if x.pintype.removesuffix("+no_connect") in art.DRIVERS]
            and len(
                [x for x in NET.nets[n] if x.pintype.removesuffix("+no_connect") in art.DRIVERS]
            )
            == 1
            and any(x.pintype.removesuffix("+no_connect") in art.SINKS for x in NET.nets[n])
        ]
        assert page.count('class="flow"') <= len(eligible), key


def test_the_ring_numbers_follow_the_designators_arc_by_arc() -> None:
    # Each arc (D1 to D16, D17 to D32) and the four centre LEDs (D33 to D36) count on unbroken.
    page = art.spotlight("led-ring", BLOCKS["led-ring"], FOUND, "", PICTURE)
    keys = re.findall(r'<li value="(\d+)"><strong>D(\d+)</strong>', page)
    assert [int(n) for n, _ in keys] == list(range(1, len(keys) + 1))
    assert [int(d) for _, d in keys] == sorted(int(d) for _, d in keys)
    assert len(keys) == 36


def test_a_numbered_block_with_arrows_says_so_in_its_caption() -> None:
    page = art.spotlight("led-ring", BLOCKS["led-ring"], FOUND, "", PICTURE)
    assert 'class="flow"' in page
    assert "points from its output to its inputs" in page
