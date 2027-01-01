# SPDX-License-Identifier: Apache-2.0
"""Tests of the mutation check (plan 13 S2): the mutant list, the patches and run_mutants.sh.

The list tests run on the real files: every patch is in mutants.json and the other way round, every
patch applies cleanly to a scratch copy and the patched file still compiles. The harness tests use a
fake Twister on a tiny fake tree, so they show how the script decides killed, survived, build error,
failing baseline and patch that does not apply. The real mutants are killed by Twister (not here).
"""

from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "run_mutants.sh"
MUT_DIR = REPO / "sw" / "app" / "tests" / "mutants"
REQUIRED = {  # the named mutants of plan 13 section 6
    "floor-to-round",
    "fits-le-to-lt",
    "estimate-ceil-to-floor",
    "reads-raise-at-5",
    "reads-raise-at-7",
    "edge-counter-ignored",
    "shed-event-not-counted",
}
KEYS = {"name", "patch", "file", "suite", "description"}
EXIT_USAGE = 2  # a missing tool or file, an unknown argument, no mutant selected


def load() -> dict[str, dict[str, str]]:
    data = json.loads((MUT_DIR / "mutants.json").read_text())
    assert data["schema"] == 1
    return {m["name"]: m for m in data["mutants"]}


def test_every_patch_is_listed_and_every_listed_patch_exists() -> None:
    listed = {m["patch"] for m in load().values()}
    on_disk = {p.name for p in MUT_DIR.glob("*.patch")}
    assert listed == on_disk
    assert {Path(m["patch"]).stem for m in load().values()} == set(load())


def test_the_named_mutants_of_the_plan_are_present() -> None:
    assert set(load()) >= REQUIRED


def test_entries_are_complete_and_point_at_real_files_and_suites() -> None:
    for name, m in load().items():
        assert set(m) == KEYS, name
        assert (REPO / m["file"]).is_file(), name
        assert (REPO / "sw/app/tests" / m["suite"] / "testcase.yaml").is_file(), name
        assert m["description"].endswith("."), name
        assert f"+++ b/{m['file']}" in (MUT_DIR / m["patch"]).read_text(), name


def needs_zephyr(source: Path) -> bool:
    """The file or a header beside it, also through another header, includes Zephyr."""
    todo, seen = [source], set()
    while todo:
        path = todo.pop()
        seen.add(path)
        text = path.read_text()
        if "#include <zephyr/" in text:
            return True
        beside = (path.parent / name for name in re.findall(r'^#include "([^"/]+)"', text, re.M))
        todo += [p for p in beside if p.is_file() and p not in seen]
    return False


@pytest.mark.parametrize("name", sorted(load()))
def test_the_patch_applies_cleanly_and_the_mutant_compiles(name: str, tmp_path: Path) -> None:
    mutant = load()[name]
    shutil.copytree(REPO / "sw/app/src", tmp_path / "sw/app/src")
    patch = MUT_DIR / mutant["patch"]
    done = subprocess.run(
        ["patch", "-p1", "-d", str(tmp_path)],
        input=patch.read_text(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    patched = tmp_path / mutant["file"]
    assert patched.read_text() != (REPO / mutant["file"]).read_text()
    if needs_zephyr(patched):
        pytest.skip("needs Zephyr: run_mutants.sh reports a mutant that does not build")
    gcc = shutil.which("gcc")
    if gcc is None:
        pytest.skip("gcc not installed: the compile check was not run")
    cmd = [gcc, "-fsyntax-only", "-Wall", "-Wextra", "-Werror", "-std=c11"]
    cmd += ["-I", str(tmp_path / "sw/app/src"), str(patched)]
    built = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert built.returncode == 0, built.stderr


# ---- the harness, on a fake tree with a fake Twister ----

FAKE_TWISTER = """#!/usr/bin/env bash
while [[ $# -gt 0 ]]; do
  case "$1" in -T) dir="$2"; shift ;; -O) out="$2"; shift ;; *) ;; esac
  shift
done
mkdir -p "$out"
mutated=0
more=
grep -q 'return 2' "$dir/../../src/x.c" && mutated=1
case "$FAKE_MODE" in
  kill) [[ $mutated -eq 1 ]] && status=failed || status=passed ;;
  pass) status=passed ;;
  fail) status=failed ;;
  build) [[ $mutated -eq 1 ]] && status=error || status=passed ;;
  skip) [[ $mutated -eq 1 ]] && status=failed || status=passed; more=',{"status":"skipped"}' ;;
  allskip) status=skipped ;;
  none) exit 0 ;;
  *) exit 3 ;;
esac
printf '{"testsuites":[{"name":"s","status":"%s","testcases":[{"status":"%s"}%s]}]}' \\
  "$status" "$status" "$more" >"$out/twister.json"
exit 0
"""
ORIGINAL = "int f(void) { return 1; }\n"
MUTATED = "int f(void) { return 2; }\n"


def fake_tree(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "sw/app/src").mkdir(parents=True)
    (root / "sw/app/src/x.c").write_text(ORIGINAL)
    (root / "sw/app/tests/suite").mkdir(parents=True)
    (root / "sw/app/tests/suite/testcase.yaml").write_text("tests: {}\n")
    mut = root / "sw/app/tests/mutants"
    mut.mkdir(parents=True)
    diff = difflib.unified_diff(
        ORIGINAL.splitlines(True), MUTATED.splitlines(True), "a/sw/app/src/x.c", "b/sw/app/src/x.c"
    )
    (mut / "m1.patch").write_text("".join(diff))
    entry = {"name": "m1", "patch": "m1.patch", "file": "sw/app/src/x.c", "suite": "suite"}
    (mut / "mutants.json").write_text(json.dumps({"schema": 1, "mutants": [entry]}))
    twister = tmp_path / "fake_twister.sh"
    twister.write_text(FAKE_TWISTER)
    twister.chmod(0o755)
    return root


def run_script(
    tmp_path: Path, root: Path, mode: str, *args: str
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["MUTANT_ROOT"] = str(root)
    env["MUTANT_TWISTER"] = str(tmp_path / "fake_twister.sh")
    env["FAKE_MODE"] = mode
    return subprocess.run(
        ["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, check=False
    )


def test_a_killed_mutant_passes_and_the_tree_is_untouched(tmp_path: Path) -> None:
    root = fake_tree(tmp_path)
    done = run_script(tmp_path, root, "kill")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "m1" in done.stdout
    assert "killed" in done.stdout
    assert "every mutant killed" in done.stdout
    assert (root / "sw/app/src/x.c").read_text() == ORIGINAL


def test_a_surviving_mutant_fails(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "pass")
    assert done.returncode == 1
    assert "SURVIVED" in done.stdout


def test_a_failing_baseline_fails_and_the_mutant_is_not_run(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "fail")
    assert done.returncode == 1
    assert "BASELINE" in done.stdout
    assert "not run (baseline failed)" in done.stdout


def test_a_build_error_is_not_a_kill(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "build")
    assert done.returncode == 1
    assert "BUILD ERROR (not killed)" in done.stdout


def test_a_case_that_one_scenario_skips_does_not_stop_the_check(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "skip")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "every mutant killed" in done.stdout


def test_a_suite_that_skips_every_case_is_not_a_result(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "allskip")
    assert done.returncode == 1
    assert "BASELINE" in done.stdout


def test_a_run_without_a_result_fails(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "none")
    assert done.returncode == 1
    assert "BASELINE" in done.stdout


def test_a_patch_that_does_not_apply_fails(tmp_path: Path) -> None:
    root = fake_tree(tmp_path)
    (root / "sw/app/src/x.c").write_text("int f(void) { return 7; }\n")
    done = run_script(tmp_path, root, "kill")
    assert done.returncode == 1
    assert "PATCH DOES NOT APPLY" in done.stdout


def test_only_selects_a_mutant_and_an_unknown_name_is_an_error(tmp_path: Path) -> None:
    root = fake_tree(tmp_path)
    assert run_script(tmp_path, root, "kill", "--only", "m1").returncode == 0
    done = run_script(tmp_path, root, "kill", "--only", "nope")
    assert done.returncode == EXIT_USAGE
    assert "no mutant selected" in done.stderr


def test_a_missing_list_and_an_unknown_argument_exit_2(tmp_path: Path) -> None:
    root = fake_tree(tmp_path)
    assert run_script(tmp_path, root, "kill", "--bogus").returncode == EXIT_USAGE
    (root / "sw/app/tests/mutants/mutants.json").unlink()
    done = run_script(tmp_path, root, "kill")
    assert done.returncode == EXIT_USAGE
    assert "MISSING" in done.stderr


def test_list_prints_the_names_without_running_twister(tmp_path: Path) -> None:
    done = run_script(tmp_path, fake_tree(tmp_path), "bogus-mode-would-fail", "--list")
    assert done.returncode == 0
    assert done.stdout.split() == ["m1"]


def test_list_of_the_real_tree_equals_mutants_json() -> None:
    done = subprocess.run(
        ["bash", str(SCRIPT), "--list"], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0
    assert set(done.stdout.split()) == set(load())
