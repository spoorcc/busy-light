# SPDX-License-Identifier: Apache-2.0
"""Tests of the schematic reader and net model of the quality gate (plan 12, S1)."""

import tempfile
import unittest
from pathlib import Path

from hwq import netlist, sch
from hwq.sexpr import SexprError, UnsupportedConstructError
from hwq_fixtures import Field, SchBuilder, write

ROOT = Path(__file__).resolve().parents[2]
STORED_SCH = ROOT / "hw" / "kicad" / "board" / "busy_light.kicad_sch"
NETLIST = ROOT / "hw" / "kicad" / "tests" / "data" / "board.net"


def _load(b: SchBuilder) -> sch.Schematic:
    with tempfile.TemporaryDirectory() as tmp:
        return sch.load(write(Path(tmp) / "t.kicad_sch", b.text()))


class PinTransformTests(unittest.TestCase):
    """`_transform` maps a library offset (y up) to a sheet offset (y down)."""

    def test_rotations(self) -> None:
        # a pin at (2, 1) in library coordinates; counter-clockwise rotation, y down on the sheet
        expected = {0: (2.0, -1.0), 90: (-1.0, -2.0), 180: (-2.0, 1.0), 270: (1.0, 2.0)}
        for rot, (ex, ey) in expected.items():
            dx, dy = sch._transform(2.0, 1.0, float(rot), None)
            self.assertAlmostEqual(dx, ex, places=9, msg=f"rot {rot}")
            self.assertAlmostEqual(dy, ey, places=9, msg=f"rot {rot}")

    def test_mirror_x_negates_library_y_and_mirror_y_negates_library_x(self) -> None:
        self.assertEqual(tuple(round(v, 9) for v in sch._transform(2.0, 1.0, 0.0, "x")), (2.0, 1.0))
        self.assertEqual(
            tuple(round(v, 9) for v in sch._transform(2.0, 1.0, 0.0, "y")), (-2.0, -1.0)
        )

    def test_mirror_applies_before_rotation(self) -> None:
        # mirror x: (2, 1) -> (2, -1); rotate 90 degrees counter-clockwise: (1, 2); sheet y flips
        dx, dy = sch._transform(2.0, 1.0, 90.0, "x")
        self.assertAlmostEqual(dx, 1.0, places=9)
        self.assertAlmostEqual(dy, -2.0, places=9)


class LoaderTests(unittest.TestCase):
    def test_pin_positions_follow_the_symbol_origin(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "10k", 20, 30)
        s = _load(b)
        pins = {p.num: (p.x, p.y) for p in s.symbols[0].pins}
        self.assertEqual(pins, {"1": (20.0, 26.19), "2": (20.0, 33.81)})

    def test_in_bom_flag(self) -> None:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U1", "LDO", 20, 50)
        b.symbol("Regulator:LDO", "TP1", "LDO", 60, 50, in_bom=False)
        flags = {s.ref: s.in_bom for s in _load(b).symbols}
        self.assertEqual(flags, {"U1": True, "TP1": False})

    def test_old_file_version_is_refused(self) -> None:
        with self.assertRaises(sch.UnsupportedVersionError):
            _load(SchBuilder(version=20211123))

    def test_a_newer_or_other_version_is_refused(self) -> None:
        for v in (20250101, 20260101):
            with self.assertRaises(sch.UnsupportedVersionError):
                _load(SchBuilder(version=v))

    def test_elements_that_can_join_nets_are_refused(self) -> None:
        elements = (
            "(bus (pts (xy 0 0) (xy 1 0)))",
            "(sheet (at 0 0))",
            '(hierarchical_label "A" (at 0 0 0))',
            '(netclass_flag "" (at 0 0 0))',
        )
        for element in elements:
            b = SchBuilder()
            b.parts.append(element)
            with self.assertRaises(UnsupportedConstructError, msg=element):
                _load(b)

    def test_mirrored_and_quarter_turn_rotated_symbol_is_refused(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "10k", 0, 0)
        base = b.text()
        for rot, mirror, ok in ((90, "x", False), (270, "y", False), (180, "x", True),
                                (0, "y", True), (90, None, True)):  # fmt: skip
            text = base.replace("(at 0 0 0) (unit 1)", f"(at 0 0 {rot}) (unit 1)")
            if mirror:
                text = text.replace("(unit 1)", f"(unit 1) (mirror {mirror})")
            with tempfile.TemporaryDirectory() as tmp:
                path = write(Path(tmp) / "t.kicad_sch", text)
                if ok:
                    sch.load(path)
                else:
                    with self.assertRaises(UnsupportedConstructError):
                        sch.load(path)

    def test_hide_directly_under_property_counts_as_hidden(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "10k", 0, 0, fields={"Function": Field("x", hidden=False)})
        text = b.text().replace(
            '(property "Function" "x" (at 3.0 -3.0 0)',
            '(property "Function" "x" (hide yes) (at 3.0 -3.0 0)',
        )
        with tempfile.TemporaryDirectory() as tmp:
            s = sch.load(write(Path(tmp) / "t.kicad_sch", text))
        self.assertTrue(s.symbols[0].fields["Function"].hidden)

    def test_garbage_is_a_sexpr_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(SexprError):
            sch.load(write(Path(tmp) / "t.kicad_sch", "(kicad_sch (version 20231120)"))

    def test_hidden_field_forms(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "10k", 0, 0, fields={"Function": Field("x", hidden=False)})
        text = b.text().replace(
            '(property "Value" "10k" (at 3.0 -1.0 0) (effects (font (size 1.27 1.27)) hide))',
            '(property "Value" "10k" (at 3.0 -1.0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        )
        with tempfile.TemporaryDirectory() as tmp:
            s = sch.load(write(Path(tmp) / "t.kicad_sch", text))
        f = s.symbols[0].fields
        self.assertTrue(f["Value"].hidden)
        self.assertTrue(f["Reference"].hidden)
        self.assertFalse(f["Function"].hidden)

    def test_power_and_flag_symbols(self) -> None:
        b = SchBuilder()
        b.symbol("power:+5V", "#PWR001", "+5V", 0, 0)
        b.symbol("power:PWR_FLAG", "#FLG001", "PWR_FLAG", 10, 0)
        b.symbol("Device:R", "R1", "1k", 20, 0)
        s = _load(b)
        flags = {x.ref: (x.is_power, x.is_flag) for x in s.symbols}
        self.assertEqual(
            flags, {"#PWR001": (True, False), "#FLG001": (True, True), "R1": (False, False)}
        )

    def test_frames_notes_and_labels(self) -> None:
        b = SchBuilder()
        b.frame(0, 0, 10, 10)
        b.note("Title", 1, 1)
        b.label("NET", 5, 5)
        s = _load(b)
        self.assertEqual((len(s.frames), len(s.notes), len(s.labels)), (1, 1, 1))


class NetTests(unittest.TestCase):
    def test_wire_joins_pins(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        b.symbol("Device:R", "R2", "1k", 20, 0)
        b.wire(0, 3.81, 20, 3.81)  # R1 pin 2 (sheet y 3.81) to R2 pin 2
        n = sch.Nets(_load(b))
        self.assertEqual(n.net_of("R1", "2"), n.net_of("R2", "2"))
        self.assertNotEqual(n.net_of("R1", "1"), n.net_of("R2", "1"))

    def test_pin_in_the_middle_of_a_wire_connects(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 10, 0)
        b.symbol("Device:R", "R2", "1k", 0, 0)
        b.wire(0, 3.81, 30, 3.81)  # passes over R1 pin 2 at (10, 3.81)
        n = sch.Nets(_load(b))
        self.assertEqual(n.net_of("R1", "2"), n.net_of("R2", "2"))

    def test_same_label_text_joins_and_different_text_does_not(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        b.symbol("Device:R", "R2", "1k", 20, 0)
        b.symbol("Device:R", "R3", "1k", 40, 0)
        b.tie("R1", "1", "A")
        b.tie("R2", "1", "A")
        b.tie("R3", "1", "B")
        n = sch.Nets(_load(b))
        self.assertEqual(n.net_of("R1", "1"), n.net_of("R2", "1"))
        self.assertNotEqual(n.net_of("R1", "1"), n.net_of("R3", "1"))
        net = n.net_of("R1", "1")
        assert net is not None
        self.assertEqual(n.name_of(net), "A")

    def test_power_symbols_of_one_value_are_one_net_and_flags_do_not_name(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        b.symbol("Device:R", "R2", "1k", 20, 0)
        b.tie("R1", "1", "+5V")
        b.tie("R2", "1", "+5V")
        b.flag(*b.pin_xy[("R1", "1")])
        n = sch.Nets(_load(b))
        net = n.net_of("R1", "1")
        self.assertEqual(net, n.net_of("R2", "1"))
        assert net is not None
        self.assertEqual(n.name_of(net), "+5V")
        self.assertEqual(
            [m.ref for m in n.members(net)], ["R1", "R2"]
        )  # no power symbol is a member

    def test_unconnected_pin_is_its_own_net(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        n = sch.Nets(_load(b))
        a, c = n.net_of("R1", "1"), n.net_of("R1", "2")
        self.assertNotEqual(a, c)
        assert a is not None
        self.assertIsNone(n.name_of(a))


class StoredBoardTests(unittest.TestCase):
    def test_nets_equal_kicad_netlist(self) -> None:
        """The model rebuilds the nets of the stored schematic, names included.

        The comparison is the invariant; the number of nets is not pinned (a revision changes it).
        A missing file fails here: a skip in CI is a test that did not run.
        """
        self.assertTrue(STORED_SCH.is_file() and NETLIST.is_file())
        s = sch.load(STORED_SCH)
        n = sch.Nets(s)
        theirs = netlist.load_netlist(NETLIST)
        self.assertEqual(netlist.compare(n, theirs), [])
        self.assertGreater(len([x for x in n.node_sets() if len(x) > 1]), 50)

    def test_a_wrong_net_name_is_reported(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        b.symbol("Device:R", "R2", "1k", 20, 0)
        b.tie("R1", "1", "A")
        b.tie("R2", "1", "A")
        n = sch.Nets(_load(b))
        nodes = frozenset({("R1", "1"), ("R2", "1")})
        self.assertEqual(netlist.compare(n, {"/A": nodes}), [])
        self.assertEqual(len(netlist.compare(n, {"/B": nodes})), 1)
        self.assertEqual(len(netlist.compare(n, {"Net-(R1-Pad1)": nodes})), 1)

    def test_an_unnamed_model_net_equals_an_auto_name(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        b.symbol("Device:R", "R2", "1k", 0, 7.62)  # pin 2 of R1 and pin 1 of R2 meet by position
        n = sch.Nets(_load(b))
        for node_set in (s for s in n.node_sets() if len(s) > 1):
            self.assertEqual(netlist.compare(n, {"Net-(R1-Pad2)": node_set}), [])
            self.assertEqual(len(netlist.compare(n, {"/X": node_set})), 1)

    def test_compare_reports_a_difference_on_either_side(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 0, 0)
        b.symbol("Device:R", "R2", "1k", 20, 0)
        b.tie("R1", "1", "A")
        b.tie("R2", "1", "A")
        n = sch.Nets(_load(b))
        same = {"A": frozenset({("R1", "1"), ("R2", "1")})}
        self.assertEqual(netlist.compare(n, same), [])
        lines = netlist.compare(n, {"A": frozenset({("R1", "1"), ("R2", "2")})})
        self.assertEqual(len(lines), 2)
        self.assertTrue(any("only in the model" in x for x in lines))
        self.assertTrue(any("only in the netlist" in x for x in lines))

    def test_netlist_without_nets_section_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = write(Path(tmp) / "x.net", "(export (version E))")
            with self.assertRaises(ValueError):
                netlist.load_netlist(p)


if __name__ == "__main__":
    unittest.main()
