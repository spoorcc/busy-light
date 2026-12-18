# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (TC-340, TC-341, SYS-054): circuits read their sources and match the netlist."""

import dataclasses

import docs_circuits as dc
import docs_sim as ds
import pytest

NET = dc.read_netlist(dc.NETLIST)


@pytest.mark.parametrize("key", ds.CIRCUITS)
def test_each_circuit_matches_the_netlist(key: str) -> None:
    circuit = ds.load(key, NET)
    assert ds.check_connectivity(circuit) == []
    assert circuit.emit().startswith("$ ")


def _with_pins_swapped(net: dc.Netlist, first: str, second: str) -> dc.Netlist:
    """The netlist after two nets exchanged one pin each, as after a rewired board."""
    nodes = {name: list(found) for name, found in net.nets.items()}
    where = {
        f"{n.ref}.{n.pin}": (name, i) for name, found in nodes.items() for i, n in enumerate(found)
    }
    (net_a, i), (net_b, j) = where[first], where[second]
    nodes[net_a][i], nodes[net_b][j] = nodes[net_b][j], nodes[net_a][i]
    return dataclasses.replace(net, nets={name: tuple(found) for name, found in nodes.items()})


@pytest.mark.parametrize(
    ("key", "first", "second"),
    [
        ("usb-input", "R24.1", "R25.1"),  # the two CC lines rewired
        ("usb-input", "R6.1", "R6.2"),  # a divider resistor turned round
        ("led-data", "U11.2", "U11.4"),  # buffer input and output swapped
        ("led-data", "R10.1", "R10.2"),
    ],
)
def test_a_rewired_board_fails_the_circuit(key: str, first: str, second: str) -> None:
    with pytest.raises(ValueError, match="does not match the netlist"):
        ds.load(key, _with_pins_swapped(NET, first, second))


def test_a_changed_part_number_fails() -> None:
    parts = {**NET.parts, "D17": dataclasses.replace(NET.parts["D17"], mpn="OTHER-LED")}
    with pytest.raises(ValueError, match="D17: part number 'OTHER-LED'"):
        ds.load("led-data", dataclasses.replace(NET, parts=parts))


def test_values_come_from_the_netlist() -> None:
    parts = {**NET.parts, "R10": dataclasses.replace(NET.parts["R10"], value="470")}
    changed = ds.load("led-data", dataclasses.replace(NET, parts=parts))
    assert changed.drawn()[changed.index()["R10"]].line.endswith(" 470")


def test_an_unknown_reference_and_a_missing_claim_fail() -> None:
    circuit = ds.Circuit("x", NET, rails=())
    with pytest.raises(KeyError):
        circuit.value("NOPE1")
    with pytest.raises(KeyError, match="no such claim"):
        circuit.claim("ws2812b-2020-v6", "NO.SUCH", "x")


def test_the_source_table_states_the_status_of_each_source() -> None:
    table = ds.source_table(ds.load("usb-input", NET).sources)
    assert "HW-020 Approved" in table
    assert "model value" in table
    assert "claim verified" in ds.source_table(
        ds.load("led-data", NET).sources
    )  # goldfish check 2026-12-18
    assert ds.requirement_status("HW-002") == "HW-002 Draft"
    assert ds.requirement_status("ADR-0038") == "ADR-0038 Accepted"


@pytest.mark.parametrize(
    ("text", "number"),
    [("330", 330), ("10k", 10000), ("16.2k 0.1%", 16200), ("5m 1% 1W", 0.005), ("100n", 1e-7)],
)
def test_parse_value(text: str, number: float) -> None:
    assert ds.parse_value(text) == pytest.approx(number)


def test_names_that_the_simulator_would_change_are_refused() -> None:
    circuit = ds.Circuit("x", NET, rails=())
    with pytest.raises(ValueError, match="changes this label"):
        circuit.node("+5V", (0, 0), (16, 0))
    with pytest.raises(ValueError, match="plus sign"):
        circuit.text((0, 0), "+5 V")


def test_two_pins_of_different_nets_on_one_point_are_reported() -> None:
    circuit = ds.Circuit("x", NET, rails=("GND",))
    circuit.pin((0, 0), "R10.1")
    circuit.pin((0, 0), "R10.2")
    assert "drawn node joins nets" in ds.check_connectivity(circuit)[0]
