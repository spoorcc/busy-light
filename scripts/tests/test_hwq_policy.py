# SPDX-License-Identifier: Apache-2.0
"""Tests of the policy file and of the stored policy (plan 12, S2)."""

import json
import tempfile
import unittest
from pathlib import Path

from hwq import netlist, policy, sch
from hwq_fixtures import policy_json, write

ROOT = Path(__file__).resolve().parents[2]
STORED = ROOT / "scripts" / "hwq" / "policy" / "lumnal.json"
BOARD = ROOT / "hw" / "kicad" / "board" / "lumnal.kicad_sch"
NETLIST = ROOT / "hw" / "kicad" / "tests" / "data" / "board.net"
GENERATED = ROOT / "hw" / "kicad" / "tests" / "data" / "board-generated.net"


def load_data(data: object) -> policy.Policy:
    with tempfile.TemporaryDirectory() as tmp:
        return policy.load_policy(write(Path(tmp) / "p.json", json.dumps(data)))


class LoadTests(unittest.TestCase):
    def test_valid_policy_loads(self) -> None:
        p = load_data(policy_json())
        self.assertEqual(p.layers.count, 4)
        self.assertEqual(p.layers.board_file, "hw/kicad/board/lumnal.kicad_pcb")
        self.assertEqual(p.mcu.ref, "U9")

    def test_underscore_keys_are_comments(self) -> None:
        self.assertEqual(load_data({"_comment": "x", **policy_json()}).board, "test")

    def test_unknown_missing_and_wrong_schema_raise(self) -> None:
        for bad in (
            {**policy_json(), "surprise": 1},
            {k: v for k, v in policy_json().items() if k != "rails"},
            {**policy_json(), "schema": 2},
            [1, 2],
        ):
            with self.assertRaises(policy.PolicyError):
                load_data(bad)

    def test_nested_key_errors_raise(self) -> None:
        for key, nested in (("mcu", {"ref": "U9"}), ("layers", {"count": 4})):
            with self.assertRaises(policy.PolicyError):
                load_data({**policy_json(), key: nested})

    def test_the_old_board_profile_key_is_refused(self) -> None:
        """Plan 20 S2: the layer key board_profile is gone; a policy that still has it fails."""
        base = policy_json()["layers"]
        assert isinstance(base, dict)
        layers = {k: v for k, v in base.items() if k != "board_file"}
        layers["board_profile"] = "r58r8"
        with self.assertRaises(policy.PolicyError):
            load_data({**policy_json(), "layers": layers})

    def test_malformed_entry_raises(self) -> None:
        with self.assertRaises(policy.PolicyError):
            load_data({**policy_json(), "waivers": [{"rule": "RQ-01"}]})

    def test_empty_lists_that_switch_a_rule_off_are_refused(self) -> None:
        base = policy_json()
        for bad in (
            {**base, "rails": []},
            {**base, "ground_nets": []},
            {**base, "mcu": {**base["mcu"], "debug_pins": []}},  # type: ignore[dict-item]
            {**base, "exposed_nets": [{"net": "BUTTON", "reason": ""}]},
            {**base, "exposed_nets": [{"net": "BUTTON", "reason": "short"}]},
        ):
            with self.assertRaises(policy.PolicyError):
                load_data(bad)

    def test_an_exposed_net_with_a_written_reason_loads(self) -> None:
        reason = "the user touches the disc that carries this net (plan 09)"
        p = load_data({**policy_json(), "exposed_nets": [{"net": "BUTTON", "reason": reason}]})
        self.assertEqual(p.exposed_nets, {"BUTTON": reason})

    def test_a_leg_of_a_diff_pair_may_be_a_chain_of_nets(self) -> None:
        pair = {"p": ["A", "B"], "n": "C"}
        p = load_data({**policy_json(), "diff_pairs": [pair]})
        self.assertEqual((p.diff_pairs[0].p, p.diff_pairs[0].n), (("A", "B"), ("C",)))
        self.assertEqual(p.diff_pairs[0].where, "A+B/C")
        with self.assertRaises(policy.PolicyError):
            load_data({**policy_json(), "diff_pairs": [{"p": [], "n": "C"}]})

    def test_unreadable_file_raises(self) -> None:
        with self.assertRaises(policy.PolicyError):
            policy.load_policy(Path("/nonexistent/policy.json"))

    def test_waiver_entries_are_read(self) -> None:
        w = {"rule": "SQ-07", "where": "EN/GND", "dev": "DEV-005", "reason": "why"}
        p = load_data({**policy_json(), "waivers": [w]})
        self.assertEqual((p.waivers[0].rule, p.waivers[0].dev), ("SQ-07", "DEV-005"))


class StoredPolicyTests(unittest.TestCase):
    def test_stored_policy_loads_and_has_only_owner_approved_waivers(self) -> None:
        p = policy.load_policy(STORED)
        # plan 22 G0 (D67, D68) and D87: the waivers the owner approved; a new one needs a decision
        # (the waiver of DEV-011 went with the old circuit, ADR-0043)
        approved = [("RQ-13", "DEV-012")]
        self.assertEqual([(w.rule, w.dev) for w in p.waivers], approved)

    def test_stored_policy_names_things_that_exist_in_the_stored_schematic(self) -> None:
        self.assertTrue(BOARD.is_file() and NETLIST.is_file())  # a skip would hide a missing file
        p = policy.load_policy(STORED)
        s = sch.load(BOARD)
        nets = sch.Nets(s)
        symbols = {x.ref: x for x in s.symbols}
        generated_refs = {
            ref for nodes in netlist.load_netlist(GENERATED).values() for ref, _pin in nodes
        }
        for ref in [*p.connectors, *p.protection_refs, p.mcu.ref]:
            # U16 (plan 22 G2, D72) is in the generator netlist only, until S5
            self.assertTrue(ref in symbols or (ref == "U16" and ref in generated_refs), ref)
        for src in p.rail_sources:
            self.assertIn(src.pin, {pin.num for pin in symbols[src.ref].pins}, src)
        names = {nets.name_of(n) for n in nets.nets()} | {
            nets.name_of(n) for n in range(len(nets.nets()) + 400)
        }
        for net in [*p.rails, *p.ground_nets]:
            self.assertIn(net, names, net)
        mcu_pins = {pin.name.split()[0] for pin in symbols[p.mcu.ref].pins if pin.name.split()}
        for pin_name in [*p.mcu.debug_pins, *p.mcu.strap_pins, *p.mcu.reserved_pins]:
            self.assertIn(pin_name, mcu_pins, pin_name)
        board_nets = netlist.load_netlist(NETLIST)
        for pair in p.diff_pairs:
            for n in (*pair.p, *pair.n):
                self.assertTrue(any(k.lstrip("/") == n for k in board_nets), n)


if __name__ == "__main__":
    unittest.main()
