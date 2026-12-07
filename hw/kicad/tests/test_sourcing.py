# SPDX-License-Identifier: Apache-2.0
"""Tests of the BOM sourcing fields (HW-008): table and schematic properties (needs kiutils)."""
import os
import subprocess
import sys
import tempfile
import unittest

import pytest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import pcb_fabreview  # noqa: E402
import sourcing  # noqa: E402
from kiutils.schematic import Schematic  # noqa: E402


class SourcingTableTest(unittest.TestCase):
    def test_every_entry_has_mpn_and_evidence(self):
        for value, e in sourcing.SOURCING.items():
            self.assertTrue(e.get("MPN"), value)
            self.assertTrue(e.get("Evidence"), value)

    def test_lcsc_numbers_have_the_shop_format(self):
        for value, e in sourcing.SOURCING.items():
            if e.get("LCSC"):
                self.assertRegex(e["LCSC"], r"^C\d{3,9}$", value)

    def test_unknown_part_gets_empty_fields(self):
        empty = {"MPN": "", "Manufacturer": "", "LCSC": ""}
        self.assertEqual(sourcing.sourcing_fields("no such part"), empty)


class OrderBlockerReplacementsTest(unittest.TestCase):
    """Live check of 2026-11-29 (scripts/sourcing_check.py, plan 10): three BOM lines could not be bought (the LED was
    stop_product with 0 stock; R21 and SW1 had 0 stock). The owner chose the replacements in the session of 2026-11-29.
    The old numbers must not come back; U5 keeps C19653 (owner: re-check the stock on the order day)."""

    DEAD = {"C965555", "C23259", "C2886898"}

    def test_the_led_is_the_v6_part(self):
        f = sourcing.sourcing_fields("WS2812B", "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm")
        self.assertEqual(f, {"MPN": "WS2812B-2020-V6", "Manufacturer": "Worldsemi", "LCSC": "C52917434"})

    def test_r21_is_the_yageo_887k(self):
        f = sourcing.sourcing_fields("887k", "Resistor_SMD:R_0603_1608Metric")
        self.assertEqual(f, {"MPN": "AC0603FR-07887KL", "Manufacturer": "Yageo", "LCSC": "C228084"})

    def test_sw1_is_the_shou_han_switch(self):
        f = sourcing.sourcing_fields("Button", "Button_Switch_SMD:SW_SPST_TL3342")
        self.assertEqual(f, {"MPN": "TS5215A 160gf", "Manufacturer": "SHOU HAN", "LCSC": "C412369"})

    def test_sw1_b3u_is_the_omron_switch(self):
        # plan 11 C8 / ADR-0026: the value of the r58r8 SW1; the entry is keyed by value, so the TL3342 "Button" stays
        f = sourcing.sourcing_fields("B3U-1000P", "Button_Switch_SMD:SW_SPST_B3U-1000P")
        self.assertEqual(f, {"MPN": "B3U-1000P", "Manufacturer": "Omron", "LCSC": "C231329"})
        self.assertIn("2026-11-29", sourcing.SOURCING["B3U-1000P"]["Evidence"])
        self.assertEqual(sourcing.sourcing_fields("Button", "Button_Switch_SMD:SW_SPST_TL3342")["LCSC"], "C412369")

    def test_u5_is_unchanged(self):
        f = sourcing.sourcing_fields("TPS3808G01", "Package_TO_SOT_SMD:SOT-23-6")
        self.assertEqual(f["LCSC"], "C19653")
        self.assertEqual(f["MPN"], "TPS3808G01DBVR")

    def test_no_entry_uses_a_number_that_could_not_be_bought(self):
        used = {e.get("LCSC") for e in sourcing.SOURCING.values()}
        used |= {e.get("LCSC") for e in sourcing.SOURCING_BY_FP.values()}
        self.assertFalse(used & self.DEAD, used & self.DEAD)

    def test_rev8_ilim_resistor_has_the_lcsc_number_and_says_what_was_not_seen(self):
        """Plan 13 S4 (HW-020, ADR-0030): R_ILIM1 = 16.2k 0.1 %, Yageo RT0603BRD0716K2L = C728583 (JLCPCB page read 2026-12-06)."""
        e = sourcing.SOURCING["16.2k 0.1%"]
        self.assertEqual(e["MPN"], "RT0603BRD0716K2L")
        self.assertEqual(e["Manufacturer"], "Yageo")
        self.assertEqual(e["LCSC"], "C728583")
        self.assertIn("2026-12-06", e["Evidence"])
        self.assertIn("Extended", e["Evidence"])
        self.assertIn("stock not shown", e["Evidence"])       # no stock or price on either page: an open check, not a claim
        f = sourcing.sourcing_fields("16.2k 0.1%", "Resistor_SMD:R_0603_1608Metric")
        self.assertEqual((f["MPN"], f["LCSC"]), ("RT0603BRD0716K2L", "C728583"))

    def test_the_new_entries_name_their_evidence(self):
        for value in ("WS2812B", "887k", "Button"):
            ev = sourcing.SOURCING[value]["Evidence"]
            self.assertIn("2026-11-29", ev, value)


class SchematicFieldsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # fresh process: a second layout_full.build() in one process draws extra symbols
        # (existing defect, not fixed here)
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "full.kicad_sch")
            script = str(HERE.parent / "gen" / "layout_full.py")
            subprocess.run([sys.executable, script, out], check=True)
            cls.sch = Schematic.from_file(out)

    def fields(self, ref):
        for s in self.sch.schematicSymbols:
            if any(p.key == "Reference" and p.value == ref for p in s.properties):
                return {p.key: p for p in s.properties}
        self.fail("no symbol " + ref)

    @pytest.mark.r58
    def test_listed_part_carries_fields(self):
        f = self.fields("U14")
        self.assertEqual(f["MPN"].value, "TMUX1101DCKR")
        self.assertEqual(f["LCSC"].value, "C2673506")
        self.assertTrue(f["MPN"].effects.hide)

    def test_a_listed_part_of_the_board_carries_hidden_fields(self):
        """Plan 20 S1a port of test_listed_part_carries_fields (U14 went with the gate): U5, the TPS3808G01DBVR of ADR-0025
        (sourcing table `TPS3808G01`), carries MPN and LCSC, and the MPN is hidden on the sheet."""
        f = self.fields("U5")
        self.assertEqual(f["MPN"].value, "TPS3808G01DBVR")
        self.assertEqual(f["LCSC"].value, "C19653")
        self.assertTrue(f["MPN"].effects.hide)

    def test_passives_of_the_board_carry_fields(self):
        """Plan 20 S1a port of test_passive_carries_fields (R2 and C24 went with the gate)."""
        self.assertEqual(self.fields("R1")["MPN"].value, "0402WGF1003TCE")      # 0402 since ADR-0023
        self.assertEqual(self.fields("R21")["MPN"].value, "AC0603FR-07887KL")    # stays 0603; Yageo since 2026-11-29
        self.assertEqual(self.fields("U9")["MPN"].value, "ESP32-C3-MINI-1-N4")

    @pytest.mark.r58r8
    def test_the_ilim_resistor_of_the_board_carries_its_fields(self):
        """Plan 13 S4 (HW-020, ADR-0030): R_ILIM1 = 16.2k 0.1 %, Yageo RT0603BRD0716K2L = C728583 (sourcing table)."""
        f = self.fields("R_ILIM1")
        self.assertEqual((f["MPN"].value, f["LCSC"].value), ("RT0603BRD0716K2L", "C728583"))

    def test_esd_part_has_its_lcsc_number(self):
        """2026-11-18: U6 USBLC6-2P6 found as LCSC C15999 (web search); U5 is the TPS3808G01DBVR C19653 since ADR-0025 (2026-11-24)."""
        self.assertEqual(self.fields("U6")["LCSC"].value, "C15999")
        self.assertEqual(self.fields("U5")["LCSC"].value, "C19653")

    def test_every_reference_has_an_mpn_and_the_missing_check_reports_an_empty_one(self):
        # J1 (GCT USB4085-GF-A) and TVS1, TVS2 (PESD parts) are listed since 2026-11-09
        for ref, mpn in (("J1", "USB4085-GF-A"), ("TVS1", "PESD5V0S1BA,115"), ("TVS2", "PESD3V3L1BA,115")):
            self.assertEqual(self.fields(ref)["MPN"].value, mpn, ref)
        row = {"MPN": "", "Manufacturer": "", "LCSC": ""}
        self.assertEqual(pcb_fabreview.missing_mpn([("X1", row)]), ["X1"])

    def test_bias_analysed_capacitors_carry_fields(self):
        # HW-014/015: C2, C3, C5, C6 follow hw/sim/scripts/dc_bias_caps.py
        for ref, mpn in (("C2", "CL10A475KO8NNNC"), ("C3", "CL21A106KAYNNNE"),
                         ("C5", "CL10A225KO8NNNC"), ("C6", "CL10A106KP8NNNC")):
            self.assertEqual(self.fields(ref)["MPN"].value, mpn, ref)

    @pytest.mark.r58
    def test_passive_carries_fields(self):
        self.assertEqual(self.fields("R1")["MPN"].value, "0402WGF1003TCE")      # 0402 since ADR-0023
        self.assertEqual(self.fields("R2")["MPN"].value, "0402WGF1002TCE")      # 10k in 0402
        self.assertEqual(self.fields("R21")["MPN"].value, "AC0603FR-07887KL")    # stays 0603; Yageo since 2026-11-29 (0 stock of the old part)
        self.assertEqual(self.fields("C24")["MPN"].value, "CL05B104KO5NNNC")    # 100n in 0402 (ADR-0023)
        self.assertEqual(self.fields("R_ILIM1")["MPN"].value, "RT0603BRD0747KL")   # HW-010 table; FH out of stock 2026-11-22
        self.assertEqual(self.fields("U9")["MPN"].value, "ESP32-C3-MINI-1-N4")

    def test_power_symbols_have_no_fields(self):
        for s in self.sch.schematicSymbols:
            if s.libraryNickname == "power":
                self.assertNotIn("MPN", {p.key for p in s.properties})


if __name__ == "__main__":
    unittest.main()
