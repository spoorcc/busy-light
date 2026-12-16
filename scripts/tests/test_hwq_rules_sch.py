# SPDX-License-Identifier: Apache-2.0
"""One passing and one failing synthetic schematic per rule SQ-01 to SQ-10 (plan 12, S2) and SQ-19
(plan 22 S1)."""

import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path

from hwq import rules_sch, sch
from hwq.findings import Finding, RuleNotRunError
from hwq.policy import Policy
from hwq.thresholds import DEFAULT, Thresholds
from hwq_fixtures import GOOD_FUNCTION, Field, SchBuilder, make_policy, write

Rule = Callable[[sch.Schematic, sch.Nets, Policy, Thresholds], list[Finding]]


def run(fn: Rule, b: SchBuilder, **policy: object) -> list[Finding]:
    with tempfile.TemporaryDirectory() as tmp:
        s = sch.load(write(Path(tmp) / "t.kicad_sch", b.text()))
        return fn(s, sch.Nets(s), make_policy(Path(tmp), **policy), DEFAULT)


def where(findings: list[Finding]) -> list[str]:
    return sorted(f.where for f in findings)


def visible(text: str = GOOD_FUNCTION) -> dict[str, Field]:
    return {"Function": Field(text, hidden=False)}


def hidden(text: str = GOOD_FUNCTION) -> dict[str, Field]:
    return {"Function": Field(text, hidden=True)}


class Sq01Tests(unittest.TestCase):
    def test_pass_with_a_hidden_function_on_an_ordinary_part(self) -> None:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U1", "LDO", 20, 50, fields=hidden())
        self.assertEqual(run(rules_sch.sq01_function, b), [])

    def test_fail_without_function(self) -> None:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U1", "LDO", 20, 50)
        self.assertEqual(where(run(rules_sch.sq01_function, b)), ["U1"])

    def test_power_symbols_need_no_function(self) -> None:
        b = SchBuilder()
        b.symbol("power:+5V", "#PWR001", "+5V", 0, 0)
        self.assertEqual(run(rules_sch.sq01_function, b), [])

    def test_fail_length_placeholder_and_repeated_value(self) -> None:
        for text, needle in (
            ("too short", "length"),
            ("To be decided later: tbd", "placeholder"),
            ("x" * 81, "length"),
        ):
            b = SchBuilder()
            b.symbol("Regulator:LDO", "U1", "LDO", 20, 50, fields=hidden(text))
            msgs = [f.message for f in run(rules_sch.sq01_function, b)]
            self.assertTrue(any(needle in m for m in msgs), (text, msgs))
        b = SchBuilder()
        value = "Regulates the five volt rail to three volts"
        b.symbol("Regulator:LDO", "U1", value, 20, 50, fields=hidden(value))
        self.assertTrue(any("repeats" in f.message for f in run(rules_sch.sq01_function, b)))

    def test_length_limits_are_inclusive(self) -> None:
        for n, expect in ((19, 1), (20, 0), (80, 0), (81, 1)):
            b = SchBuilder()
            b.symbol("Regulator:LDO", "U1", "LDO", 20, 50, fields=hidden("a" * n))
            self.assertEqual(len(run(rules_sch.sq01_function, b)), expect, n)

    def test_pull_resistor_needs_a_visible_function(self) -> None:
        for fields, expect in ((hidden(), 1), (visible(), 0)):
            b = SchBuilder()
            b.symbol("Device:R", "R1", "10k", 20, 50, fields=fields)
            b.tie("R1", "1", "+5V")
            b.tie("R1", "2", "SIG")
            self.assertEqual(len(run(rules_sch.sq01_function, b)), expect)

    def test_dnp_part_needs_a_visible_function(self) -> None:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U1", "LDO", 20, 50, fields=hidden(), dnp=True)
        self.assertEqual(len(run(rules_sch.sq01_function, b)), 1)

    def test_protection_part_must_cite_an_id(self) -> None:
        for text, expect in (
            ("Clamps the CC1 line to ground, see HW-008 for the level", 0),
            ("Clamps the CC1 line to ground for static discharge", 1),
        ):
            b = SchBuilder()
            b.symbol("Device:D_TVS", "TVS3", "TVS", 20, 50, fields=visible(text))
            self.assertEqual(len(run(rules_sch.sq01_function, b)), expect, text)


class Sq02Tests(unittest.TestCase):
    def test_hidden_rail_name_fails_and_hidden_ground_passes(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.tie("R1", "1", "+5V", power_hidden=True)
        b.tie("R1", "2", "GND", power_hidden=True)
        f = run(rules_sch.sq02_power_labels, b)
        self.assertEqual(len(f), 1)
        self.assertIn("+5V", f[0].message)

    def test_visible_rail_name_passes(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.tie("R1", "1", "+5V")
        self.assertEqual(run(rules_sch.sq02_power_labels, b), [])

    def test_flags_are_not_checked(self) -> None:
        b = SchBuilder()
        b.flag(0, 0)
        self.assertEqual(run(rules_sch.sq02_power_labels, b), [])


class Sq03Tests(unittest.TestCase):
    SOURCE = [{"net": "+3V3", "ref": "U1", "pin": "3"}]

    def _ldo(self, lib: str) -> SchBuilder:
        b = SchBuilder()
        b.symbol(lib, "U1", "LDO", 20, 50)
        b.tie("U1", "3", "+3V3")
        return b

    def test_power_out_source_without_flag_passes(self) -> None:
        b = self._ldo("Regulator:LDO_OUT")
        self.assertEqual(run(rules_sch.sq03_power_flags, b, rail_sources=self.SOURCE), [])

    def test_passive_source_pin_fails(self) -> None:
        b = self._ldo("Regulator:LDO")
        f = run(rules_sch.sq03_power_flags, b, rail_sources=self.SOURCE)
        self.assertEqual(where(f), ["U1.3"])
        self.assertIn("passive", f[0].message)

    def test_flag_on_a_net_with_a_power_out_pin_fails(self) -> None:
        b = self._ldo("Regulator:LDO_OUT")
        b.flag(*b.pin_xy[("U1", "3")])
        f = run(rules_sch.sq03_power_flags, b, rail_sources=self.SOURCE)
        self.assertEqual(where(f), ["+3V3"])

    def test_two_flags_on_one_net_fail_and_one_flag_passes(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.tie("R1", "1", "VIN")
        x, y = b.pin_xy[("R1", "1")]
        b.flag(x, y)
        self.assertEqual(run(rules_sch.sq03_power_flags, b), [])
        b.flag(x, y)
        self.assertEqual(where(run(rules_sch.sq03_power_flags, b)), ["VIN"])

    def test_missing_source_pin_is_a_finding(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        f = run(rules_sch.sq03_power_flags, b, rail_sources=self.SOURCE)
        self.assertIn("not found", f[0].message)


class Sq04Tests(unittest.TestCase):
    def _three(self, name: str | None) -> SchBuilder:
        b = SchBuilder()
        for i in range(3):
            b.symbol("Device:R", f"R{i + 1}", "1k", 20 + 40 * i, 50)
            b.wire(*b.pin_xy[(f"R{i + 1}", "1")], 20, 20)
        if name:
            b.label(name, 20, 20)
        return b

    def test_unnamed_net_with_three_pins_fails(self) -> None:
        self.assertEqual(len(run(rules_sch.sq04_net_names, self._three(None))), 1)

    def test_named_net_passes(self) -> None:
        self.assertEqual(run(rules_sch.sq04_net_names, self._three("SIG")), [])

    def test_unnamed_two_pin_node_passes(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.symbol("Device:R", "R2", "1k", 60, 50)
        b.wire(*b.pin_xy[("R1", "2")], *b.pin_xy[("R2", "1")])
        self.assertEqual(run(rules_sch.sq04_net_names, b), [])


class Sq05Tests(unittest.TestCase):
    def _framed(self, parts: int = 1, title: bool = True, function: bool = True) -> SchBuilder:
        b = SchBuilder()
        b.frame(0, 0, 400, 100)
        if title:
            b.note("Power input", 2, 3)
        if function:
            b.note("Function: protect and filter the input", 2, 20)
        for i in range(parts):
            b.symbol("Device:R", f"R{i + 1}", "1k", 10 + 8 * (i % 45), 50 + 20 * (i // 45))
        return b

    def test_pass(self) -> None:
        self.assertEqual(run(rules_sch.sq05_blocks, self._framed()), [])

    def test_part_outside_every_frame_fails(self) -> None:
        b = self._framed()
        b.symbol("Device:R", "R9", "1k", 600, 50)
        self.assertEqual(where(run(rules_sch.sq05_blocks, b)), ["R9"])

    def test_missing_title_and_function_note_fail(self) -> None:
        self.assertEqual(len(run(rules_sch.sq05_blocks, self._framed(title=False))), 1)
        self.assertEqual(len(run(rules_sch.sq05_blocks, self._framed(function=False))), 1)

    def test_exactly_the_maximum_number_of_parts_passes(self) -> None:
        self.assertEqual(run(rules_sch.sq05_blocks, self._framed(parts=40)), [])

    def test_too_many_parts_in_one_frame_fail(self) -> None:
        f = run(rules_sch.sq05_blocks, self._framed(parts=41))
        self.assertEqual(len(f), 1)
        self.assertIn("41 parts", f[0].message)

    def test_part_inside_two_frames_fails(self) -> None:
        b = self._framed()
        b.frame(5, 5, 50, 80)
        self.assertIn("inside 2 frames", " ".join(f.message for f in run(rules_sch.sq05_blocks, b)))


class Sq06Tests(unittest.TestCase):
    def test_small_font_fails_and_large_font_passes(self) -> None:
        for size, expect in ((1.0, 1), (1.27, 0)):
            b = SchBuilder()
            b.note("Readable text", 10, 10, size=size)
            self.assertEqual(len(run(rules_sch.sq06_legibility, b)), expect, size)

    def test_overlapping_texts_fail_and_separate_texts_pass(self) -> None:
        b = SchBuilder()
        b.note("First note", 10, 10)
        b.note("Second note", 12, 10)
        self.assertEqual(len(run(rules_sch.sq06_legibility, b)), 1)
        b = SchBuilder()
        b.note("First note", 10, 10)
        b.note("Second note", 10, 20)
        self.assertEqual(run(rules_sch.sq06_legibility, b), [])

    def test_text_of_a_turned_part_is_read_relative_to_the_part(self) -> None:
        # KiCad stores the field angle relative to the symbol: a part turned by 90 degrees with
        # fields at 270 draws its text horizontally. Read as absolute, Reference and Value
        # (2.54 mm apart) were two vertical boxes on top of each other.
        b = SchBuilder()
        b.symbol(
            "Device:R",
            "R1",
            "5m 1% 1W",
            20,
            50,
            fields={
                "Reference": Field("R1", dx=3.0, dy=-1.0, hidden=False),
                "Value": Field("5m 1% 1W", dx=3.0, dy=1.54, hidden=False),
            },
            rot=90,
            field_angle=270,
        )
        self.assertEqual(run(rules_sch.sq06_legibility, b), [])

    def test_text_that_crosses_a_wire_fails_and_text_beside_it_passes(self) -> None:
        # The check that the rendered sheet needed: a caption or a value that runs over a wire
        # is hard to read, the text against text rule did not see it (C5 of the stored sheet,
        # 2026-12-07).
        b = SchBuilder()
        b.note("A long caption over a wire", 10, 10)
        b.wire(15, 5, 15, 15)
        f = run(rules_sch.sq06_legibility, b)
        self.assertEqual(len(f), 1)
        self.assertIn("crosses a wire", f[0].message)
        b = SchBuilder()
        b.note("A long caption beside a wire", 10, 10)
        b.wire(60, 5, 60, 15)
        self.assertEqual(run(rules_sch.sq06_legibility, b), [])

    def test_text_that_runs_into_a_symbol_body_fails(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 40, 50)
        b.note("A caption that runs into R1", 30, 50)
        f = run(rules_sch.sq06_legibility, b)
        self.assertEqual(len(f), 1)
        self.assertIn("body of R1", f[0].message)

    def test_hidden_text_does_not_overlap(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)  # Reference and Value are hidden
        b.note("Note", 23, 49)
        self.assertEqual(run(rules_sch.sq06_legibility, b), [])

    def test_overlapping_symbol_bodies_fail(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.symbol("Device:R", "R2", "1k", 20.5, 50)
        f = run(rules_sch.sq06_legibility, b)
        self.assertEqual(where(f), ["R1|R2"])

    def test_wire_through_a_foreign_body_fails_and_wire_on_a_pin_passes(self) -> None:
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.wire(10, 50, 30, 50)  # crosses the body of R1 between its pins
        f = run(rules_sch.sq06_legibility, b)
        self.assertEqual(len(f), 1)
        self.assertIn("R1", f[0].message)
        b = SchBuilder()
        b.symbol("Device:R", "R1", "1k", 20, 50)
        b.wire(20, 46.19, 20, 20)  # leaves pin 1 upwards
        self.assertEqual(run(rules_sch.sq06_legibility, b), [])

    def test_wire_that_starts_on_its_own_pin_is_not_a_crossing(self) -> None:
        b = SchBuilder()
        b.symbol("Test:Wide", "U2", "WIDE", 40, 50)  # the pin ends lie inside the drawn body
        b.wire(36.19, 50, 33, 50)
        self.assertEqual(run(rules_sch.sq06_legibility, b), [])


class Sq07Tests(unittest.TestCase):
    def _pulls(self, rails: tuple[str, ...]) -> SchBuilder:
        b = SchBuilder()
        for i, rail in enumerate(rails):
            b.symbol("Device:R", f"R{i + 1}", "10k", 20 + 40 * i, 50)
            b.tie(f"R{i + 1}", "1", rail)
            b.tie(f"R{i + 1}", "2", "EN")
        return b

    def test_one_pull_passes(self) -> None:
        self.assertEqual(run(rules_sch.sq07_parallel_pulls, self._pulls(("GND",))), [])

    def test_two_pulls_to_the_same_rail_fail(self) -> None:
        f = run(rules_sch.sq07_parallel_pulls, self._pulls(("GND", "GND")))
        self.assertEqual(where(f), ["EN/GND"])
        self.assertIn("R1, R2", f[0].message)

    def test_resistors_between_two_rails_are_not_pulls(self) -> None:
        b = SchBuilder()
        for i in range(2):
            b.symbol("Device:R", f"R{i + 1}", "10k", 20 + 40 * i, 50)
            b.tie(f"R{i + 1}", "1", "+5V")
            b.tie(f"R{i + 1}", "2", "GND")
        self.assertEqual(run(rules_sch.sq07_parallel_pulls, b), [])

    def test_a_pull_up_and_a_pull_down_pass(self) -> None:
        self.assertEqual(run(rules_sch.sq07_parallel_pulls, self._pulls(("GND", "+5V"))), [])


class Sq08Tests(unittest.TestCase):
    def _connector(self, b: SchBuilder) -> None:
        b.symbol("Connector:USB_C", "J1", "USB", 20, 50)

    def test_two_single_channel_tvs_on_connector_lines_fail(self) -> None:
        b = SchBuilder()
        self._connector(b)
        b.tie("J1", "A5", "CC1")
        b.tie("J1", "B5", "CC2")
        for i, net in enumerate(("CC1", "CC2")):
            b.symbol("Device:D_TVS", f"TVS{i + 3}", "TVS", 80 + 40 * i, 50)
            b.tie(f"TVS{i + 3}", "1", net)
            b.tie(f"TVS{i + 3}", "2", "GND")
        f = run(rules_sch.sq08_esd_consolidation, b)
        self.assertEqual(where(f), ["J1"])
        self.assertIn("TVS3 on CC1", f[0].message)

    def test_one_tvs_passes(self) -> None:
        b = SchBuilder()
        self._connector(b)
        b.tie("J1", "A5", "CC1")
        b.symbol("Device:D_TVS", "TVS3", "TVS", 80, 50)
        b.tie("TVS3", "1", "CC1")
        b.tie("TVS3", "2", "GND")
        self.assertEqual(run(rules_sch.sq08_esd_consolidation, b), [])

    def test_a_multichannel_array_passes(self) -> None:
        b = SchBuilder()
        self._connector(b)
        b.tie("J1", "A6", "DP")
        b.tie("J1", "A7", "DN")
        b.symbol("Power_Protection:USBLC6-2P6", "U6", "USBLC6-2P6", 80, 50)
        b.tie("U6", "1", "DP")
        b.tie("U6", "3", "DN")
        self.assertEqual(run(rules_sch.sq08_esd_consolidation, b), [])

    def test_rail_clamps_are_not_signal_lines(self) -> None:
        b = SchBuilder()
        self._connector(b)
        b.tie("J1", "A5", "+5V")
        b.tie("J1", "B5", "+5V")
        for i in range(2):
            b.symbol("Device:D_TVS", f"TVS{i + 1}", "TVS", 80 + 40 * i, 50)
            b.tie(f"TVS{i + 1}", "1", "+5V")
            b.tie(f"TVS{i + 1}", "2", "GND")
        self.assertEqual(run(rules_sch.sq08_esd_consolidation, b), [])


class Sq09Tests(unittest.TestCase):
    def _tvs(self, net: str) -> SchBuilder:
        b = SchBuilder()
        b.symbol("Connector:USB_C", "J1", "USB", 20, 50)
        b.tie("J1", "A5", "CC1")
        b.symbol("Device:D_TVS", "TVS3", "TVS", 80, 50)
        b.tie("TVS3", "1", net)
        b.tie("TVS3", "2", "GND")
        return b

    def test_listed_part_on_a_connector_net_passes(self) -> None:
        self.assertEqual(
            run(rules_sch.sq09_protection_exposure, self._tvs("CC1"), protection_refs=["TVS3"]), []
        )

    def test_part_without_exposure_fails(self) -> None:
        f = run(rules_sch.sq09_protection_exposure, self._tvs("BUTTON"), protection_refs=["TVS3"])
        self.assertEqual(where(f), ["TVS3"])
        self.assertIn("BUTTON", f[0].message)

    def test_exposed_net_with_a_reason_passes(self) -> None:
        exposed = [{"net": "BUTTON", "reason": "actuator is touched by the user"}]
        f = run(
            rules_sch.sq09_protection_exposure,
            self._tvs("BUTTON"),
            protection_refs=["TVS3"],
            exposed_nets=exposed,
        )
        self.assertEqual(f, [])

    def test_part_missing_from_the_policy_list_fails(self) -> None:
        f = run(rules_sch.sq09_protection_exposure, self._tvs("CC1"))
        self.assertEqual(len(f), 1)
        self.assertIn("protection_refs", f[0].message)


def _test_point(b: SchBuilder, pin: str, net: str, ref: str, y: float) -> None:
    b.tie("U9", pin, net)
    b.symbol("Device:R", ref, "TP", 20, y)
    b.tie(ref, "1", net)


class Sq10Tests(unittest.TestCase):
    def _mcu(self, far: str | None) -> SchBuilder:
        b = SchBuilder()
        b.symbol("MCU:Module", "U9", "MODULE", 100, 50)
        b.tie("U9", "3", "RX")  # GPIO20 U0RXD
        _test_point(b, "4", "TX", "TP2", 70)  # GPIO21 U0TXD
        if far == "R_RAIL":
            b.symbol("Device:R", "TP1", "TP", 20, 80)
            b.tie("TP1", "1", "RX")
        if far == "TP":
            b.symbol("Device:R", "TP1", "TP", 20, 50)
            b.tie("TP1", "1", "RX")
        elif far == "R_SIGNAL":
            b.symbol("Device:R", "R14", "1k", 20, 50)
            b.tie("R14", "1", "RX")
            b.tie("R14", "2", "ILIM_EN")
        elif far == "R_RAIL":
            b.symbol("Device:R", "R14", "1k", 20, 50)
            b.tie("R14", "1", "RX")
            b.tie("R14", "2", "+3V3")
        elif far == "CONNECTOR":
            b.symbol("Connector:USB_C", "J1", "USB", 20, 50)
            b.tie("J1", "A5", "RX")
        return b

    def test_test_point_connector_and_pull_pass(self) -> None:
        for far in ("TP", "CONNECTOR", "R_RAIL"):
            self.assertEqual(run(rules_sch.sq10_pin_policy, self._mcu(far)), [], far)

    def test_functional_use_fails_and_names_the_free_pins(self) -> None:
        f = run(rules_sch.sq10_pin_policy, self._mcu("R_SIGNAL"))
        self.assertEqual(where(f), ["U9.GPIO20"])
        self.assertIn("ILIM_EN", f[0].message)
        self.assertIn("GPIO4", f[0].message)
        self.assertIn("GPIO1 (reserved: orientation sensor)", f[0].message)

    def test_strap_pin_may_have_a_switch(self) -> None:
        b = SchBuilder()
        b.symbol("MCU:Module", "U9", "MODULE", 100, 50)
        b.tie("U9", "5", "BOOT")
        b.symbol("Device:R", "SW1", "SW", 20, 50)
        b.tie("SW1", "1", "BOOT")
        _test_point(b, "3", "RX", "TP1", 70)
        _test_point(b, "4", "TX", "TP2", 90)
        self.assertEqual(run(rules_sch.sq10_pin_policy, b), [])

    def test_missing_mcu_is_not_run(self) -> None:
        with self.assertRaises(RuleNotRunError):
            run(rules_sch.sq10_pin_policy, SchBuilder())


def sourced(mpn: str = "TLV75733PDBVR", maker: str = "Texas Instruments") -> dict[str, Field]:
    return {"MPN": Field(mpn, hidden=True), "Manufacturer": Field(maker, hidden=True)}


class Sq19Tests(unittest.TestCase):
    def test_pass_with_mpn_and_manufacturer(self) -> None:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U1", "LDO", 20, 50, fields=sourced())
        self.assertEqual(run(rules_sch.sq19_sourcing, b), [])

    def test_fail_each_missing_or_empty_field(self) -> None:
        b = SchBuilder()
        b.symbol("Regulator:LDO", "U1", "LDO", 20, 50, fields={"MPN": Field("X1", hidden=True)})
        b.symbol("Regulator:LDO", "U2", "LDO", 60, 50, fields=sourced(mpn=""))
        msgs = sorted(f"{f.where}: {f.message}" for f in run(rules_sch.sq19_sourcing, b))
        self.assertEqual(msgs, ["U1: no Manufacturer", "U2: no MPN"])

    def test_power_flag_and_not_in_bom_symbols_are_skipped(self) -> None:
        b = SchBuilder()
        b.symbol("power:+5V", "#PWR001", "+5V", 0, 0)
        b.flag(10, 10)
        b.symbol("Regulator:LDO", "TP1", "LDO", 20, 50, in_bom=False)
        self.assertEqual(run(rules_sch.sq19_sourcing, b), [])


class RegistryTests(unittest.TestCase):
    def test_every_rule_is_registered_once(self) -> None:
        self.assertEqual(
            sorted(rules_sch.RULES), [*(f"SQ-{i:02d}" for i in range(1, 11)), "SQ-19", "SQ-20"]
        )


if __name__ == "__main__":
    unittest.main()
