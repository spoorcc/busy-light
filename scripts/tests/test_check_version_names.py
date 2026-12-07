# SPDX-License-Identifier: Apache-2.0
"""Plan 20 S3: the version-name lint (process s.9 naming rule)."""

import subprocess
from pathlib import Path

import check_version_names as cvn
import pytest

RULES = cvn.load_rules(cvn.ROOT / cvn.RULES_FILE)


def rules_of(text: str) -> list[str]:
    return [f.rule for f in cvn.scan_text("x.py", text, RULES)]


@pytest.mark.parametrize(
    "text",
    [
        "scripts/fab" + "_p1.sh",
        "def set_p1" + "_fields(): pass",
        "artefact p1" + "-fab",
        "P1" + "_TAB_CAP_MM = 3.0",
        "class Board" + "P1(TestCase): pass",
        "class P1" + "Switch(TestCase): pass",
        "the P1" + " board",
    ],
)
def test_vn02_finds_p1_as_the_board_stage(text: str) -> None:
    assert rules_of(text) == ["VN-02"]


@pytest.mark.parametrize(
    "text",
    [
        "p0, p1 = seg",
        "segment p0-p1 of the outline",
        "patch -p1 < fix.diff",
        'write(t, "p1", rows)',
        "R4 = 10k",
        "P10 and DP1 are other names",
    ],
)
def test_vn02_leaves_points_patch_options_and_other_names(text: str) -> None:
    assert rules_of(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "rev" + "8",
        "_REV" + "8_REMOVED",
        "X_REV" + "8",
        "test_rev" + "8_counts.py",
        "test_testpoints_rev" + "8.py",
        "Rev" + "8 board",
        "revision" + " 8",
        "revision" + "-8",
        "the revision" + " 8.",
    ],
)
def test_vn03_finds_the_revision_label(text: str) -> None:
    assert rules_of(text) == ["VN-03"]


@pytest.mark.parametrize("text", ["prev8 = 1", "revision 8.1 of the plan", "revision 80"])
def test_vn03_leaves_other_numbers(text: str) -> None:
    assert rules_of(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "r" + "58",
        "r" + "58r8",
        "PROFILE_R" + "58",
        "R" + "58Profile",
        "InsideMaskR" + "58",
        "u9_pose_r" + "58",
        "board-46mm r" + "46",
    ],
)
def test_vn04_finds_profile_names(text: str) -> None:
    assert rules_of(text) == ["VN-04"]


@pytest.mark.parametrize("text", ["R5 and R28", "r580 = 1", "R46x"])
def test_vn04_leaves_designators_and_other_names(text: str) -> None:
    assert rules_of(text) == []


def test_vn05_finds_the_old_layout_names() -> None:
    assert rules_of("hw/kicad/" + "spike" + "-gate/src") == ["VN-05"]
    assert rules_of("hw/kicad/board") == []


def test_a_git_show_path_names_an_old_commit_and_is_not_a_finding() -> None:
    line = "see git show 0f999ea:hw/kicad/" + "spike" + "-gate/x.kicad_pcb"
    assert rules_of(line) == []


def test_each_pattern_compiles_on_its_own() -> None:
    assert all(len(r.patterns) >= 1 for r in RULES)
    assert {r.id for r in RULES} == {"VN-02", "VN-03", "VN-04", "VN-05"}


def test_scopes() -> None:
    assert cvn.path_in_scope("scripts/fab.sh")
    assert not cvn.path_in_scope("docs/journal/2026-11-17-x.md")
    assert not cvn.path_in_scope("docs/verification/reports/x.md")
    assert cvn.path_in_scope("docs/verification/reports/images/x.png")
    assert not cvn.path_in_scope("hw/kicad/tests/data/x.net")
    assert cvn.content_in_scope("hw/kicad/gen/pcb_full.py")
    assert cvn.content_in_scope("pyproject.toml")
    assert cvn.content_in_scope(".claude/skills/x/SKILL.md")
    assert not cvn.content_in_scope("docs/standards/hw-quality-rules.md")
    assert not cvn.content_in_scope("scripts/diagrams/package-lock.json")
    assert not cvn.content_in_scope("scripts/hwq/policy/busy-light.json")
    assert not cvn.content_in_scope("sw/app/boards/x.overlay")


def _repo(tmp_path: Path, files: dict[str, bytes | str], allow: str = "") -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    rules = (cvn.ROOT / cvn.RULES_FILE).read_text(encoding="utf-8")
    (tmp_path / cvn.RULES_FILE).write_text(rules, encoding="utf-8")
    (tmp_path / cvn.ALLOW_FILE).write_text(allow, encoding="utf-8")
    for rel, data in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            p.write_bytes(data)
        else:
            p.write_text(data, encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    return tmp_path


def test_check_finds_paths_and_lines_and_skips_binary_files(tmp_path: Path) -> None:
    root = _repo(
        tmp_path,
        {
            "scripts/fab" + "_p1.sh": "echo ok\n",
            "scripts/a.py": "X = 1\nRADIUS_R" + "58 = 29.25\n",
            "scripts/b.json": b"\0binary P1" + b"_X",
        },
    )
    found = {(f.path, f.line, f.rule) for f in cvn.check(root)}
    assert ("scripts/fab" + "_p1.sh", 0, "VN-01") in found
    assert ("scripts/a.py", 2, "VN-04") in found
    assert not any(p == "scripts/b.json" for p, _, _ in found)


def test_an_allow_entry_covers_a_finding_and_a_stale_one_is_a_finding(tmp_path: Path) -> None:
    allow = (
        "scripts/a.py\tRADIUS_R" + "58\tthe constant is renamed later\n"
        "scripts/gone.py\t.\tstale on purpose\n"
    )
    root = _repo(tmp_path, {"scripts/a.py": "RADIUS_R" + "58 = 29.25\n"}, allow=allow)
    found = [f.render() for f in cvn.check(root)]
    assert found == [f"{cvn.ALLOW_FILE}:2: VN-00 stale allow entry: scripts/gone.py"]


def test_a_bad_allow_line_is_an_error(tmp_path: Path) -> None:
    root = _repo(tmp_path, {}, allow="only\ttwo\n")
    with pytest.raises(ValueError, match=":1:"):
        cvn.check(root)


def test_exit_codes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    root = _repo(tmp_path, {"scripts/a.py": "X = 1\n"})
    monkeypatch.setattr(cvn, "ROOT", root)
    assert cvn.main([]) == 0
    (root / "scripts/a.py").write_text("P1" + "_X = 1\n", encoding="utf-8")
    assert cvn.main([]) == 1
    usage = 2
    assert cvn.main(["--bogus"]) == usage


def test_no_git_is_exit_2(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / cvn.RULES_FILE).write_text(
        (cvn.ROOT / cvn.RULES_FILE).read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.setattr(cvn, "ROOT", tmp_path)
    no_git = 2
    assert cvn.main([]) == no_git
