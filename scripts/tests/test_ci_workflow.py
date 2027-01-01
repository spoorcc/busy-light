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


class DocsJob(unittest.TestCase):
    def test_the_product_name_check_is_blocking(self) -> None:
        """Plan 25 S5 (TC-321): the check runs in the docs job and its failure fails the job."""
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["docs"]["steps"]
        hit = [s for s in steps if "check_product_name.py" in s.get("run", "")]
        self.assertEqual(
            [s["run"].strip() for s in hit], ["python3 -I scripts/check_product_name.py"]
        )
        self.assertNotIn("continue-on-error", hit[0])


class SiteJob(unittest.TestCase):
    """Plan 28 (TC-344, TC-345, TC-347): the site is built and tested; the compare blocks."""

    def setUp(self) -> None:
        self.jobs = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]

    def test_the_site_job_builds_from_hashed_requirements(self) -> None:
        runs = [s.get("run", "") for s in self.jobs["site"]["steps"]]
        self.assertIn(
            "python -m pip install --require-hashes -r scripts/requirements-docs.txt", runs
        )
        self.assertIn("python -m playwright install --with-deps chromium", runs)
        self.assertIn("scripts/build_site.sh", runs)

    def test_the_netlist_compare_blocks(self) -> None:
        steps = self.jobs["hardware"]["steps"]
        hit = [s for s in steps if "docs_netlist_compare.py" in s.get("run", "")]
        self.assertEqual(len(hit), 1)
        self.assertNotIn("continue-on-error", hit[0])
        self.assertNotIn("||", hit[0]["run"])

    def test_only_the_deploy_job_can_write_to_pages(self) -> None:
        """Plan 28 S4 (TC-345): main only, after every other job, the only job with write rights."""
        deploy = self.jobs["deploy-pages"]
        self.assertEqual(
            deploy["if"], "github.event_name == 'push' && github.ref == 'refs/heads/main'"
        )
        self.assertEqual(set(deploy["needs"]), set(self.jobs) - {"deploy-pages"})
        self.assertEqual(deploy["permissions"], {"pages": "write", "id-token": "write"})
        self.assertEqual(deploy["environment"]["name"], "github-pages")
        for name, job in self.jobs.items():
            if name != "deploy-pages":
                self.assertNotIn("pages", job.get("permissions", {}), name)
                self.assertNotIn("id-token", job.get("permissions", {}), name)

    def test_the_site_job_uploads_what_it_built_only_on_main(self) -> None:
        steps = self.jobs["site"]["steps"]
        upload = [s for s in steps if "upload-pages-artifact" in s.get("uses", "")]
        self.assertEqual(len(upload), 1)
        self.assertEqual(upload[0]["with"], {"path": "build/site"})
        self.assertIn("refs/heads/main", upload[0]["if"])
        built = next(i for i, s in enumerate(steps) if s.get("run") == "scripts/build_site.sh")
        self.assertLess(built, steps.index(upload[0]))


class HardwareJob(unittest.TestCase):
    """RV-016 row 26: pull requests run the hardware tests (board, placement rules, sourcing),
    not only fab-release.yml on main."""

    def setUp(self) -> None:
        self.job = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["hardware"]
        self.runs = [s.get("run", "") for s in self.job["steps"]]

    def test_hardware_suite_runs(self) -> None:
        hit = [r for r in self.runs if "pytest" in r and "cd hw/kicad &&" in r and " tests" in r]
        self.assertTrue(hit, self.runs)

    def test_ngspice_and_test_pins_installed_first(self) -> None:
        suite = next(i for i, r in enumerate(self.runs) if "pytest" in r and "cd hw/kicad &&" in r)
        inst = next(i for i, r in enumerate(self.runs) if "requirements-fab-test.txt" in r)
        self.assertIn("ngspice", self.runs[inst])
        self.assertLess(inst, suite)

    def test_the_canary_of_the_strict_drc_runs_and_may_not_skip(self) -> None:
        """Plan 22 S1b: KiCad ignores a rule file it rejects, so the canary shows that the strict
        rule file is loaded. It needs pcbnew and kicad-cli (this container); with
        HWQ_CANARY_REQUIRED=1 a missing KiCad fails instead of skipping."""
        steps = [s for s in self.job["steps"] if "scripts/hwq/canary" in s.get("run", "")]
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0].get("env", {}).get("HWQ_CANARY_REQUIRED"), "1")
        self.assertNotIn("continue-on-error", steps[0])
        self.assertEqual(steps[0].get("if"), "always()")  # a failing earlier step does not hide it
        inst = next(i for i, r in enumerate(self.runs) if "requirements-fab-test.txt" in r)
        self.assertLess(inst, self.job["steps"].index(steps[0]))

    def test_image_pinned_by_digest_like_fab_release(self) -> None:
        fab = yaml.safe_load((WF.parent / "fab-release.yml").read_text(encoding="utf-8"))
        self.assertIn("@sha256:", self.job["container"]["image"])
        self.assertEqual(self.job["container"]["image"], fab["jobs"]["build"]["container"]["image"])


class ProfileSteps(unittest.TestCase):
    """Plan 20 S1b: one board, so the hardware suite runs once in ci.yml and once in
    fab-release.yml, without a profile prefix and without a marker filter. The root pytest of the
    python-tools job and the `hw/sim/scripts scripts/tests` run of fab-release.yml stay one run."""

    @staticmethod
    def spike_lines(runs: list[str]) -> list[str]:
        lines = [
            ln for r in runs for ln in r.splitlines() if "pytest" in ln and "cd hw/kicad &&" in ln
        ]
        return [ln for ln in lines if re.search(r"\btests\)", ln) or " tests" in ln]

    def check_one_run(self, runs: list[str]) -> None:
        lines = self.spike_lines(runs)
        self.assertEqual(len(lines), 1, lines)
        self.assertNotIn("P1_PROFILE", lines[0])
        self.assertNotIn('-m "not', lines[0])
        self.assertNotIn("gate.net", lines[0])
        for r in runs:
            self.assertNotIn("export P1_PROFILE", r)

    def test_ci_runs_the_suite_once_and_when_ci_hw_fails(self) -> None:
        job = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["hardware"]
        steps = [
            s
            for s in job["steps"]
            if "pytest" in s.get("run", "") and "cd hw/kicad &&" in s.get("run", "")
        ]
        self.assertEqual(len(steps), 1)
        self.assertTrue(
            steps[0].get("if", "").startswith("always()"),
            "the suite step must run when ci_hw.sh fails",
        )
        self.check_one_run([s["run"] for s in steps])

    def test_fab_release_runs_the_canary_and_may_not_skip(self) -> None:
        steps = yaml.safe_load(FAB.read_text(encoding="utf-8"))["jobs"]["test"]["steps"]
        canary = [s for s in steps if "scripts/hwq/canary" in s.get("run", "")]
        self.assertEqual(len(canary), 1)
        self.assertEqual(canary[0].get("env", {}).get("HWQ_CANARY_REQUIRED"), "1")
        self.assertNotIn("continue-on-error", canary[0])
        self.assertEqual(canary[0].get("if"), "always()")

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
        self.assertIn("pytest-hw.txt", text)
        self.assertNotIn("pytest-hw-r58.txt", text)

    def test_the_root_pytest_is_one_run(self) -> None:
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["python-tools"]["steps"]
        runs = [s.get("run", "") for s in steps]
        self.assertEqual([r for r in runs if "pytest" in r], ["pytest"])

    def test_no_profile_marker_is_registered(self) -> None:
        """Plan 20 S2: one board, so no profile marker (r46, r58 and r58r8 are gone)."""
        cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertNotIn("markers", cfg["tool"]["pytest"]["ini_options"])

    def test_no_retired_profile_marker_is_used(self) -> None:
        for f in (ROOT / "hw" / "kicad" / "tests").glob("test_*.py"):
            text = f.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"pytest\.mark\.r(46|58)", text), f.name)


class LintStep(unittest.TestCase):
    """hw/kicad/ is in the ruff extend-exclude, so `ruff check .` and `mypy scripts` never
    see led_cells.py: the python-tools job runs ruff and the strict mypy on it by path (plan 08
    section S items 2 and 6)."""

    def setUp(self) -> None:
        steps = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["python-tools"]["steps"]
        self.runs = [s.get("run", "") for s in steps]
        self.text = "\n".join(self.runs)

    def test_ruff_and_mypy_run_on_led_cells_by_path(self) -> None:
        self.assertIn("ruff check hw/kicad/gen/led_cells.py", self.text)
        self.assertIn("ruff format --check hw/kicad/gen/led_cells.py", self.text)
        self.assertIn(
            "MYPYPATH=hw/kicad/gen mypy --strict --follow-imports=silent "
            "hw/kicad/gen/led_cells.py hw/sim/scripts/dc_bias_caps.py",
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
        script = next(i for i, r in enumerate(self.runs) if r.strip() == "scripts/ci_sw.sh unit")
        installs = [
            i for i, r in enumerate(self.runs) if "apt-get install" in r and "clang-tidy" in r
        ]
        self.assertTrue(installs, "no apt-get install of clang-tidy in the software job")
        self.assertLess(installs[0], script)

    def test_each_part_of_the_scripts_runs(self) -> None:
        jobs = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]
        runs = {name: [s.get("run", "").strip() for s in j["steps"]] for name, j in jobs.items()}
        sanitizers = jobs["software-sanitizers"]
        self.assertEqual(sanitizers["strategy"]["matrix"], {"part": ["1/2", "2/2"]})
        self.assertIn("scripts/ci_sw.sh sanitize ${{ matrix.part }}", runs["software-sanitizers"])
        self.assertIn("scripts/ci_sim.sh browser", runs["simulation"])
        self.assertIn("scripts/ci_sim.sh target", runs["simulation-target"])
        self.assertIn("scripts/ci_sim.sh target-c6", runs["simulation-target-c6"])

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
