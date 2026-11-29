# SPDX-License-Identifier: Apache-2.0
"""The python-tools job of .github/workflows/ci.yml runs every Python test, not a skip.

Since 2026-11-21 the default pytest run includes hw/sim/scripts. Its surge tests
(test_surge_supply_pin.py, HW-010) skip without ngspice; CI run 44904291971 skipped all 16 because
the ubuntu-24.04 runner does not have it. A skip in CI is a test that is not run."""

import re
import tomllib
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WF = ROOT / ".github" / "workflows" / "ci.yml"
FAB = ROOT / ".github" / "workflows" / "fab-release.yml"


class PythonToolsJob(unittest.TestCase):
    def test_ngspice_installed_before_pytest(self) -> None:
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["python-tools"]["steps"]
        runs = [s.get("run", "") for s in steps]
        pytest_step = next(i for i, r in enumerate(runs) if r.strip() == "pytest")
        installs = [i for i, r in enumerate(runs) if "apt-get install" in r and "ngspice" in r]
        self.assertTrue(installs, "no apt-get install of ngspice in python-tools")
        self.assertLess(installs[0], pytest_step)


class HardwareJob(unittest.TestCase):
    """RV-016 row 26: pull requests run the spike-gate tests (board, placement rules, sourcing),
    not only fab-release.yml on main."""

    def setUp(self) -> None:
        self.job = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["hardware"]
        self.runs = [s.get("run", "") for s in self.job["steps"]]

    def test_spike_gate_suite_runs(self) -> None:
        hit = [r for r in self.runs if "pytest" in r and "spike-gate" in r and " tests" in r]
        self.assertTrue(hit, self.runs)

    def test_ngspice_and_test_pins_installed_first(self) -> None:
        suite = next(i for i, r in enumerate(self.runs) if "pytest" in r and "spike-gate" in r)
        inst = next(i for i, r in enumerate(self.runs) if "requirements-fab-test.txt" in r)
        self.assertIn("ngspice", self.runs[inst])
        self.assertLess(inst, suite)

    def test_image_pinned_by_digest_like_fab_release(self) -> None:
        fab = yaml.safe_load((WF.parent / "fab-release.yml").read_text(encoding="utf-8"))
        self.assertIn("@sha256:", self.job["container"]["image"])
        self.assertEqual(self.job["container"]["image"], fab["jobs"]["build"]["container"]["image"])


class ProfileSteps(unittest.TestCase):
    """Plan 08 section S items 3 and 6: the spike-gate suite runs once per profile.

    Since S6a the default profile is r58. Step 1 is `pytest -m "not r46"`, P1_PROFILE unset.
    Step 2 is `P1_PROFILE=r46 pytest -m "not r58"` (deselect, no skip; it goes with the r46 code at
    S6b). The profile is a prefix of the command, never exported. The root pytest of the
    python-tools job and the `hw/sim/scripts scripts/tests` run of fab-release.yml stay one run,
    default profile."""

    @staticmethod
    def spike_lines(runs: list[str]) -> list[str]:
        lines = [ln for r in runs for ln in r.splitlines() if "pytest" in ln and "spike-gate" in ln]
        return [ln for ln in lines if re.search(r"\btests\)", ln) or " tests" in ln]

    def check_two_runs(self, runs: list[str]) -> None:
        lines = self.spike_lines(runs)
        default = [ln for ln in lines if "P1_PROFILE" not in ln]
        r46 = [ln for ln in lines if "P1_PROFILE=r46" in ln]
        self.assertEqual((len(default), len(r46)), (1, 1), lines)
        self.assertIn('-m "not r46"', default[0])
        self.assertIn('-m "not r58"', r46[0])
        self.assertRegex(
            r46[0], r"\(cd hw/kicad/spike-gate && P1_PROFILE=r46 "
        )  # a prefix, in the subshell
        for r in runs:
            self.assertNotIn("export P1_PROFILE", r)

    def test_ci_runs_the_suite_once_per_profile_in_two_steps(self) -> None:
        job = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["hardware"]
        steps = [
            s
            for s in job["steps"]
            if "pytest" in s.get("run", "") and "spike-gate" in s.get("run", "")
        ]
        self.assertEqual(len(steps), 2)
        for step in steps:
            self.assertTrue(
                step.get("if", "").startswith("always()"),
                "each suite step must run when ci_hw.sh or the other suite fails",
            )
        self.check_two_runs([s["run"] for s in steps])
        self.assertNotIn("P1_PROFILE", steps[0]["run"])

    def test_fab_release_runs_the_suite_once_per_profile(self) -> None:
        steps = yaml.safe_load(FAB.read_text(encoding="utf-8"))["jobs"]["test"]["steps"]
        runs = [s.get("run", "") for s in steps]
        self.check_two_runs(runs)
        root = [ln for r in runs for ln in r.splitlines() if "hw/sim/scripts scripts/tests" in ln]
        self.assertEqual(len(root), 1)
        self.assertNotIn("P1_PROFILE", root[0])
        self.assertNotIn('-m "not', root[0])

    def test_fab_release_summary_lists_both_logs(self) -> None:
        text = FAB.read_text(encoding="utf-8")
        self.assertIn("pytest-spike-r46.txt", text)
        self.assertIn("pytest-spike.txt", text)

    def test_the_root_pytest_stays_one_run_under_the_default_profile(self) -> None:
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["python-tools"]["steps"]
        runs = [s.get("run", "") for s in steps]
        self.assertEqual([r for r in runs if "pytest" in r], ["pytest"])
        self.assertNotIn("P1_PROFILE", WF.read_text(encoding="utf-8").split("hardware:")[0])

    def test_the_markers_are_registered_in_the_root_pyproject(self) -> None:
        cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        markers = cfg["tool"]["pytest"]["ini_options"]["markers"]
        names = {m.split(":")[0] for m in markers}
        self.assertEqual(names, {"r46", "r58"})

    def test_no_test_carries_both_markers(self) -> None:
        for f in (ROOT / "hw" / "kicad" / "spike-gate" / "tests").glob("test_*.py"):
            text = f.read_text(encoding="utf-8")
            if "pytest.mark.r46" in text and "pytest.mark.r58" in text:
                for block in re.split(r"\n(?=class |def |    def )", text):
                    self.assertFalse(
                        "pytest.mark.r46" in block and "pytest.mark.r58" in block, f.name
                    )


class LintStep(unittest.TestCase):
    """hw/kicad/spike-gate is in the ruff extend-exclude, so `ruff check .` and `mypy scripts` never
    see led_cells.py: the python-tools job runs ruff and the strict mypy on it by path (plan 08
    section S items 2 and 6)."""

    def setUp(self) -> None:
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["python-tools"]["steps"]
        self.runs = [s.get("run", "") for s in steps]
        self.text = "\n".join(self.runs)

    def test_ruff_and_mypy_run_on_led_cells_by_path(self) -> None:
        self.assertIn("ruff check hw/kicad/spike-gate/src/led_cells.py", self.text)
        self.assertIn("ruff format --check hw/kicad/spike-gate/src/led_cells.py", self.text)
        self.assertIn(
            "MYPYPATH=hw/kicad/spike-gate/src mypy --strict --follow-imports=silent "
            "hw/kicad/spike-gate/src/led_cells.py hw/sim/scripts/dc_bias_caps.py",
            self.text,
        )

    def test_the_lint_step_comes_before_the_tests(self) -> None:
        lint = next(i for i, r in enumerate(self.runs) if "led_cells.py" in r)
        pytest_step = next(i for i, r in enumerate(self.runs) if r.strip() == "pytest")
        self.assertLess(lint, pytest_step)


if __name__ == "__main__":
    unittest.main()
