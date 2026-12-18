# SPDX-License-Identifier: Apache-2.0
"""Plan 18 S1: the reference closure sorts referring files by path and checks the path map."""

import re
from pathlib import Path

import pytest
import ref_closure


def test_classes_by_path() -> None:
    assert ref_closure.classify("hw/kicad/x/tests/data/gate.net") == "e"
    assert ref_closure.classify("docs/journal/2026-12-07-x.md") == "d"
    assert ref_closure.classify("CHANGELOG.md") == "d"
    assert ref_closure.classify("sourcing/snapshots/sourcing-check-2026-12-12.md") == "d"
    assert ref_closure.classify("hw/sim/analysis-ilim-switch-leakage.md") == "d"
    assert ref_closure.classify("docs/requirements/hw.md") == "b"
    assert ref_closure.classify("docs/decisions/ADR-0016-x.md") == "b"
    assert ref_closure.classify("docs/risk/risk-register.md") == "b"
    assert ref_closure.classify("scripts/ci_hw.sh") == "a"
    assert ref_closure.classify("hw/kicad/x/src/layout_sch.py") == "a"
    assert ref_closure.classify(".gitignore") == "a"
    assert ref_closure.classify("pyproject.toml") == "a"
    assert ref_closure.classify("hw/sim/README.md") == "c"
    assert ref_closure.classify("hw/evidence/parts/tps3808g01.yaml") == "c"
    assert ref_closure.classify("hw/kicad/x/board.kicad_pcb") == "?"


def test_the_texts_a_refactor_does_not_edit_are_controlled() -> None:
    """Plan 20 S3: approved test procedures, standards, regulatory and process texts are class b."""
    for path in (
        "docs/verification/test-cases-hw-mech.md",
        "docs/standards/deviations.md",
        "docs/regulatory/compliance-matrix.md",
        "docs/process/README.md",
    ):
        assert ref_closure.classify(path) == "b", path


def test_patterns_find_path_name_and_import() -> None:
    pats = [re.compile(p) for p in ref_closure.patterns("hw/k/src/gen_gate.py")]
    assert any(p.search("see hw/k/src/gen_gate.py line 3") for p in pats)
    assert any(p.search("in src/gen_gate.py") for p in pats)
    assert any(p.search("comment in gen_gate.py") for p in pats)
    assert not any(p.search("comment in regen_gate.py") for p in pats)
    assert any(p.search("import gen_gate as G") for p in pats)
    assert any(p.search("from gen_gate import x") for p in pats)


def test_a_directory_matches_its_path_not_a_longer_sibling_or_its_bare_name() -> None:
    pats = [re.compile(p) for p in ref_closure.patterns("hw/k/spike/board/")]
    assert any(p.search("files in hw/k/spike/board/README.md") for p in pats)
    assert any(p.search("the folder spike/board holds") for p in pats)
    assert not any(p.search("hw/k/spike/board-p1/x.kicad_pcb") for p in pats)
    assert not any(p.search("the board is round") for p in pats)


def test_path_map_rows_and_prefix_match(tmp_path: Path) -> None:
    m = tmp_path / "map.tsv"
    m.write_text("# old\tnew\nhw/a/board/\tdeleted@abc123\nhw/a/src\thw/gen\n", encoding="utf-8")
    rows = ref_closure.load_path_map(m)
    assert rows == [("hw/a/board/", "deleted@abc123"), ("hw/a/src", "hw/gen")]
    assert ref_closure.mapped("hw/a/board/README.md", rows)
    assert ref_closure.mapped("hw/a/src/x.py", rows)
    assert not ref_closure.mapped("hw/a/srcx/y.py", rows)
    assert ref_closure.load_path_map(tmp_path / "missing.tsv") == []


def test_main_flags_unmapped_controlled_text_and_unknown_types(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    hits = [
        ref_closure.Hit("a", "scripts/x.py", 3, "t.py"),
        ref_closure.Hit("b", "docs/requirements/hw.md", 9, "t.py"),
    ]
    monkeypatch.setattr(ref_closure, "closure", lambda targets: hits)
    monkeypatch.setattr(ref_closure, "load_path_map", lambda p: [])
    assert ref_closure.main(["t.py"]) == 1
    assert "needs a path-map row" in capsys.readouterr().out
    monkeypatch.setattr(ref_closure, "load_path_map", lambda p: [("t.py", "deleted@x")])
    assert ref_closure.main(["t.py"]) == 0
    hits.append(ref_closure.Hit("?", "a.kicad_pcb", 1, "t.py"))
    assert ref_closure.main(["t.py"]) == 1
    usage_error = 2
    assert ref_closure.main([]) == usage_error
