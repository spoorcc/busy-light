# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (TC-347, SYS-054): the netlist comparison finds every kind of drift."""

from pathlib import Path

import docs_netlist_compare as cmp
from docs_circuits import NETLIST, Netlist, read_netlist

TEXT = NETLIST.read_text(encoding="utf-8")


def _run(tmp_path: Path, changed: str) -> int:
    other = tmp_path / "other.net"
    other.write_text(changed, encoding="utf-8")
    return cmp.main([str(NETLIST), str(other)])


def test_same_netlist_has_no_difference(tmp_path: Path) -> None:
    assert _run(tmp_path, TEXT) == 0


def test_changed_value_is_a_difference(tmp_path: Path) -> None:
    assert '(value "61.9k 0.1%")' in TEXT
    assert _run(tmp_path, TEXT.replace('(value "61.9k 0.1%")', '(value "15k 0.1%")')) == 1


def test_changed_part_number_is_a_difference(tmp_path: Path) -> None:
    assert "RT0603BRE0761K9L" in TEXT
    assert _run(tmp_path, TEXT.replace("RT0603BRE0761K9L", "RT0603BRE0715KL")) == 1


def test_moved_pin_is_a_difference(tmp_path: Path) -> None:
    old = read_netlist(NETLIST)
    nets = dict(old.nets)
    a, b = nets["/CC1"], nets["/CC2"]
    nets["/CC1"], nets["/CC2"] = (b[0], *a[1:]), (a[0], *b[1:])
    assert cmp.differences(old, Netlist(old.parts, nets))


def test_missing_or_empty_file_is_not_a_pass(tmp_path: Path) -> None:
    assert cmp.main([str(NETLIST), str(tmp_path / "absent.net")]) == 2
    assert _run(tmp_path, "") == 2
