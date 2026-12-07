# SPDX-License-Identifier: Apache-2.0
"""Tests for the pure-Python parts of fem_disc.py (no gmsh, no CalculiX)."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fem_disc as fd  # noqa: E402

INP = """*Heading
 test
*NODE
1, 0.0, 0.0, 0.0
2, 1.0, 0.0, 0.0
3, 0.0, 1.0, 0.0
4, 0.0, 0.0, 1.0
5, 0.5, 0.0, 0.0
6, 0.5, 0.5, 0.0
7, 0.0, 0.5, 0.0
8, 0.0, 0.0, 0.5
9, 0.5, 0.0, 0.5
10, 0.0, 0.5, 0.5
*ELEMENT, type=CPS6, ELSET=Surface1
1, 1, 2, 3, 5, 6, 7
*ELEMENT, type=C3D10, ELSET=Volume1
2, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
"""


def test_parse_keeps_nodes_and_only_the_tetrahedra() -> None:
    nodes, tets = fd.parse_inp(INP)
    assert len(nodes) == 10  # noqa: PLR2004
    assert nodes[4] == (0.0, 0.0, 1.0)
    assert tets == {2: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]}


def test_select_by_plane_and_radius() -> None:
    nodes, _ = fd.parse_inp(INP)
    on_floor = fd.select(nodes, z=0.0, r_max=0.6)
    assert on_floor == [1, 5, 7]  # node 6 is at r 0.71
    ring = fd.select(nodes, z=0.0, r_min=0.9)
    assert ring == [2, 3]
    near = fd.select(nodes, z=0.0, r_min=0.9, az=0.0, half_angle=10.0)
    assert near == [2]


def test_von_mises() -> None:
    assert fd.von_mises(10.0, 0, 0, 0, 0, 0) == pytest.approx(10.0)
    assert fd.von_mises(0, 0, 0, 5.0, 0, 0) == pytest.approx(5.0 * math.sqrt(3))


def test_deck_has_material_sets_boundaries_and_loads() -> None:
    nodes, tets = fd.parse_inp(INP)
    case = fd.Case(
        name="t",
        fixed_z=[1, 2],
        fixed_xy=[1],
        loads=[([4], (0.0, 0.0, -2.0))],
    )
    deck = fd.deck(nodes, tets, case, e_mpa=1500.0, nu=0.4)
    assert "*ELEMENT, TYPE=C3D10, ELSET=EALL" in deck
    assert "*ELASTIC\n1500.0, 0.4" in deck
    assert "FIXZ, 3, 3" in deck
    assert "FIXXY, 1, 2" in deck
    assert "4, 3, -2.0" in deck  # one node carries the whole load


def test_force_is_shared_over_the_nodes() -> None:
    lines = fd.cload_lines([7, 8], (0.0, 0.0, -10.0))
    assert lines == ["7, 3, -5.0", "8, 3, -5.0"]
