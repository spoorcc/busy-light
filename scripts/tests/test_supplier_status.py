# SPDX-License-Identifier: Apache-2.0
"""TC-377: the supplier status of the technical file follows the records (HW-029)."""

from pathlib import Path

import docs_bom
import pytest
import supplier_status as ss


def test_the_stored_list_is_up_to_date() -> None:
    assert ss.main(["--check"]) == 0


def test_an_old_list_is_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(ss, "ROOT", tmp_path)
    monkeypatch.setattr(ss, "OUT", tmp_path / "parts-status.md")
    assert ss.main(["--check"]) == 1
    assert "not up to date" in capsys.readouterr().out


def test_every_part_is_listed_and_none_has_a_declaration() -> None:
    lines = docs_bom.load_lines()
    text = ss.render(lines, "2026-01-01", ss.load_statements())
    assert text.count("| not on file |") == len(lines)


def test_a_statement_for_a_part_that_is_not_used_is_refused() -> None:
    with pytest.raises(ValueError, match="not on the board"):
        ss.render(docs_bom.load_lines(), "2026-01-01", {"OLD1": {}})


def test_a_statement_without_a_source_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "s.yaml"
    path.write_text('statements:\n  X: {rohs: "yes", reach: "yes"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="needs the fields"):
        ss.load_statements(path)
