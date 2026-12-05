# SPDX-License-Identifier: Apache-2.0
"""`scripts/hwq` imports nothing from the generators (guardrails section 2; plan 12, S5)."""

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HWQ = ROOT / "scripts" / "hwq"
GENERATORS = ROOT / "hw" / "kicad" / "spike-gate" / "src"
KICAD_MODULES = {"pcbnew", "eeschema", "kiutils"}


def imported_roots(source: str) -> set[str]:
    out: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            out.add(node.module.split(".")[0])
    return out


def forbidden(source: str, generator_modules: set[str]) -> set[str]:
    bad = generator_modules | KICAD_MODULES | {"hw"}
    return imported_roots(source) & bad


class IndependenceTests(unittest.TestCase):
    def test_the_checker_flags_a_generator_import(self) -> None:
        gens = {"pcb_rules", "layout_full"}
        self.assertEqual(forbidden("import pcb_rules\nimport os", gens), {"pcb_rules"})
        self.assertEqual(forbidden("from layout_full import x", gens), {"layout_full"})
        self.assertEqual(forbidden("import pcbnew", gens), {"pcbnew"})
        self.assertEqual(forbidden("from hwq import sch\nimport json", gens), set())

    def test_generator_modules_are_found(self) -> None:
        self.assertTrue((GENERATORS / "pcb_rules.py").is_file(), "generator folder moved")

    def test_no_hwq_file_imports_a_generator_or_kicad(self) -> None:
        gens = {p.stem for p in GENERATORS.glob("*.py")}
        files = sorted(HWQ.glob("*.py"))
        self.assertGreaterEqual(len(files), 12)
        for f in files:
            self.assertEqual(forbidden(f.read_text(encoding="utf-8"), gens), set(), f.name)

    def test_every_import_is_stdlib_or_hwq(self) -> None:
        allowed = set(sys.stdlib_module_names) | {"hwq", "__future__"}
        for f in sorted(HWQ.glob("*.py")):
            roots = imported_roots(f.read_text(encoding="utf-8"))
            self.assertEqual(roots - allowed, set(), f.name)

    def test_no_hwq_file_puts_the_generator_folder_on_the_path(self) -> None:
        for f in sorted(HWQ.glob("*.py")):
            self.assertNotIn(
                "spike-gate",
                f.read_text(encoding="utf-8").replace("`hw/kicad/spike-gate/`", ""),
                f.name,
            )


if __name__ == "__main__":
    unittest.main()
