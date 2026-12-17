# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (TC-342, TC-349, SYS-054): generated tables of the documentation site."""

import dataclasses
import re

import docs_art as art
import docs_circuits as dc
import pytest
from check_docs_style import SENT_MAX, sentences

NET = dc.read_netlist(dc.NETLIST)
BLOCKS = dc.load_blocks()


def test_every_part_is_in_exactly_one_block_with_purpose_and_text() -> None:
    assert dc.check_coverage(BLOCKS, NET) == []


def test_the_netlist_was_read_whole() -> None:
    text = dc.NETLIST.read_text(encoding="utf-8")
    assert len(NET.parts) == len(re.findall(r"\(comp\s+\(ref ", text)) > 100
    assert all(c.function for c in NET.parts.values())


@pytest.mark.parametrize(
    ("block", "finding"),
    [
        (dc.Block("x", ((("NOPE1",), "text"),)), "NOPE1: in x, not in the netlist"),
        (dc.Block("x", ((("J1",), "text"),)), "J1: listed in usb-input and in x"),
        (dc.Block("x", ((("J1",), " "),)), "x: empty text for J1"),
    ],
)
def test_bad_block_is_reported(block: dc.Block, finding: str) -> None:
    assert finding in dc.check_coverage((*BLOCKS, block), NET)


def test_missing_part_is_reported() -> None:
    extra = dataclasses.replace(NET, parts={**NET.parts, "R99": dc.Component("1k", "", "x")})
    assert dc.check_coverage(BLOCKS, extra) == ["R99: in no block"]


def test_block_texts_follow_the_sentence_limit() -> None:
    long = [
        s
        for block in BLOCKS
        for _refs, text in block.groups
        for s in sentences(text)
        if len(s.split()) > SENT_MAX
    ]
    assert long == []


def test_each_block_table_lists_its_parts() -> None:
    for block in BLOCKS:
        table = dc.block_table(block, NET)
        for refs, _text in block.groups:
            for ref in refs:
                assert f"`{ref}`" in table, (block.key, ref)


def test_every_test_point_is_labelled_in_the_board_figure() -> None:
    figure = art.testpoint_figure(NET, art.positions(), "")
    points = [r for r in NET.parts if r.startswith("TP")]
    assert points
    for ref in points:
        assert f">{ref} · " in figure


def test_every_connected_processor_pin_is_labelled_in_the_board_figure() -> None:
    figure = art.pin_figure(NET, "U9", "")
    pins = [
        n.pin
        for name, nodes in NET.nets.items()
        if name != "GND" and not name.startswith("unconnected-")
        for n in nodes
        if n.ref == "U9"
    ]
    assert pins
    for pin in pins:
        assert f">Pin {pin} · " in figure


def test_the_led_chain_order_on_the_page_matches_the_netlist() -> None:
    links = {}
    for nodes in NET.nets.values():
        out = [n.ref for n in nodes if n.pinfunction.startswith("DOUT")]
        into = [n.ref for n in nodes if n.pinfunction.startswith("DIN")]
        if out and into:
            links[out[0]] = into[0]
    chain = ["D17"]
    while chain[-1] in links:
        chain.append(links[chain[-1]])
    expected = [*range(17, 33), *range(1, 17), *range(33, 37)]
    assert chain == [f"D{n}" for n in expected]


def test_parser_rejects_unbalanced_input() -> None:
    with pytest.raises(ValueError, match="unbalanced"):
        dc.parse_sexp("(a (b)")
