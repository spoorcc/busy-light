# SPDX-License-Identifier: Apache-2.0
"""Plan 20 S0: the AST scope of the board-profile machinery."""

import subprocess
from pathlib import Path

import profile_scope as ps

MULTI_LINE = """
def f(
    a,
    profile=None,
):
    return a
"""


def kinds(source: str, path: str = "x.py") -> list[tuple[str, str]]:
    return [(f.kind, f.text) for f in ps.scan_source(path, source)]


def test_a_multi_line_signature_is_found() -> None:
    assert kinds(MULTI_LINE) == [("param", "f(profile)")]


def test_a_lambda_and_a_keyword_only_parameter_are_found() -> None:
    src = "g = lambda profile=None: 1\ndef h(*, board_profile): pass\n"
    assert kinds(src) == [("param", "<lambda>(profile)"), ("param", "h(board_profile)")]


def test_reads_of_the_environment_keys_are_found_inside_functions_too() -> None:
    src = (
        "import os\n"
        "A = os.environ.get('P1_PROFILE', 'r58r8')\n"
        "def p1_enabled(env=None):\n"
        "    return (os.environ if env is None else env).get('P1', '0') == '1'\n"
        "def run():\n"
        "    os.environ['P1'] = '1'\n"
        "    return {'P1_PROFILE': 'r58r8'}\n"
        "B = PROFILES['r58r8']\n"
        "C = os.environ.get('SPIKE_PROFILE')\n"
    )
    found = kinds(src)
    assert ("read", "get('P1_PROFILE')") in found
    assert ("read", "get('P1')") in found
    assert ("read", "['P1']") in found
    assert ("read", "{'P1_PROFILE': ...}") in found
    assert ("read", "PROFILES") in found
    assert not any("SPIKE_PROFILE" in text for _, text in found)


def test_the_other_meanings_and_the_refusal_are_exempt() -> None:
    src = "def auto(folder, stem='s', profile='stitched-4l'):\n    pass\n"
    (f3,) = ps.scan_source("hw/kicad/gen/pcb_fix.py", src)
    assert ps.exempt(f3)
    (other,) = ps.scan_source("hw/kicad/gen/pcb_full.py", src)
    assert not ps.exempt(other)
    refusal = (
        "import os\ndef _refuse_profile_variable():\n    return os.environ.get('P1_PROFILE')\n"
    )
    (read,) = ps.scan_source("hw/kicad/gen/mech_outline.py", refusal)
    assert ps.exempt(read)
    (tool,) = ps.scan_source("scripts/golden_hw.py", "X = {'P1': '1'}\n")
    assert ps.exempt(tool)


def test_a_file_that_does_not_parse_is_an_error() -> None:
    assert kinds("def (:\n")[0][0] == "error"


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    return tmp_path


def test_scan_reads_tracked_files_and_applies_the_exemptions(tmp_path: Path) -> None:
    root = _repo(
        tmp_path,
        {
            "a.py": "def f(profile=None): pass\n",
            "hw/kicad/gen/pcb_fix.py": "def auto(profile='x'): pass\n",
        },
    )
    assert [f.path for f in ps.scan(root)] == ["a.py"]
    assert [f.path for f in ps.scan(root, everything=True)] == ["a.py", "hw/kicad/gen/pcb_fix.py"]


def test_exit_codes(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    root = _repo(tmp_path, {"a.py": "def f(profile=None): pass\n"})
    monkeypatch.setattr(ps, "ROOT", root)
    assert ps.main([]) == 0
    assert ps.main(["--expect-empty"]) == 1
    (root / "a.py").write_text("def f(board): pass\n", encoding="utf-8")
    assert ps.main(["--expect-empty"]) == 0
    usage = 2
    assert ps.main(["--bogus"]) == usage


def test_no_git_is_exit_2(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(ps, "ROOT", tmp_path)  # not a repository
    no_git = 2
    assert ps.main([]) == no_git
