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
    """Plan 08 section S S6b: the spike-gate suite runs once, under the only profile r58 (the
    default; P1_PROFILE is not set, no marker deselects a test). The root pytest of the python-tools
    job and the `hw/sim/scripts scripts/tests` run of fab-release.yml are one run."""

    @staticmethod
    def spike_lines(runs: list[str]) -> list[str]:
        lines = [ln for r in runs for ln in r.splitlines() if "pytest" in ln and "spike-gate" in ln]
        return [ln for ln in lines if re.search(r"\btests\)", ln) or " tests" in ln]

    def check_one_run(self, runs: list[str]) -> None:
        lines = self.spike_lines(runs)
        self.assertEqual(len(lines), 1, lines)
        self.assertNotIn("P1_PROFILE", lines[0])
        self.assertNotIn('-m "not', lines[0])
        for r in runs:
            self.assertNotIn("export P1_PROFILE", r)

    def test_ci_runs_the_suite_once_and_when_ci_hw_fails(self) -> None:
        job = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["hardware"]
        steps = [
            s
            for s in job["steps"]
            if "pytest" in s.get("run", "") and "spike-gate" in s.get("run", "")
        ]
        self.assertEqual(len(steps), 1)
        self.assertTrue(
            steps[0].get("if", "").startswith("always()"),
            "the suite step must run when ci_hw.sh fails",
        )
        self.check_one_run([steps[0]["run"]])

    def test_fab_release_runs_the_suite_once(self) -> None:
        steps = yaml.safe_load(FAB.read_text(encoding="utf-8"))["jobs"]["test"]["steps"]
        runs = [s.get("run", "") for s in steps]
        self.check_one_run(runs)
        root = [ln for r in runs for ln in r.splitlines() if "hw/sim/scripts scripts/tests" in ln]
        self.assertEqual(len(root), 1)
        self.assertNotIn("P1_PROFILE", root[0])
        self.assertNotIn('-m "not', root[0])

    def test_fab_release_summary_lists_the_logs(self) -> None:
        text = FAB.read_text(encoding="utf-8")
        self.assertIn("pytest-spike.txt", text)
        self.assertNotIn("pytest-spike-r46.txt", text)

    def test_the_root_pytest_is_one_run(self) -> None:
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["python-tools"]["steps"]
        runs = [s.get("run", "") for s in steps]
        self.assertEqual([r for r in runs if "pytest" in r], ["pytest"])
        self.assertNotIn("P1_PROFILE", WF.read_text(encoding="utf-8"))

    def test_no_profile_marker_is_registered_or_used(self) -> None:
        cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertNotIn("markers", cfg["tool"]["pytest"]["ini_options"])
        for f in (ROOT / "hw" / "kicad" / "spike-gate" / "tests").glob("test_*.py"):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("pytest.mark.r46", text, f.name)
            self.assertNotIn("pytest.mark.r58", text, f.name)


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


class SoftwareJob(unittest.TestCase):
    """Plan 13 S2: ci_sw.sh runs clang-tidy and coverage; a runner without clang-tidy would fail
    the script (it reports NOT RUN as a failure), so the job installs it before the script runs."""

    def setUp(self) -> None:
        self.steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["software"]["steps"]
        self.runs = [s.get("run", "") for s in self.steps]

    def test_clang_tidy_installed_before_the_script(self) -> None:
        script = next(i for i, r in enumerate(self.runs) if r.strip() == "scripts/ci_sw.sh")
        installs = [
            i for i, r in enumerate(self.runs) if "apt-get install" in r and "clang-tidy" in r
        ]
        self.assertTrue(installs, "no apt-get install of clang-tidy in the software job")
        self.assertLess(installs[0], script)

    def test_the_script_runs_the_checks_of_plan_13(self) -> None:
        text = (ROOT / "scripts" / "ci_sw.sh").read_text(encoding="utf-8")
        for needle in (
            "check_led_choke_point.py",
            "check_power_budgets.py",
            "-Wall -Wextra",
            "clang-tidy",
            "--enable-coverage",
            "--fail-under-branch 100",
            "--enable-asan",
        ):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
