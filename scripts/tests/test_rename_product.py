# SPDX-License-Identifier: Apache-2.0
"""Plan 25 S3 (TC-329, SYS-048 (3)): the closed-pattern rename of the stored files (DEV-014)."""

from pathlib import Path

import rename_product as rp

OLD_KEBAB = "busy" + "-light"
OLD_SNAKE = "busy" + "_light"


def test_each_pattern_is_renamed_and_other_text_is_kept() -> None:
    before = (
        f'(title "{OLD_KEBAB}") (company "{OLD_KEBAB}")\n'
        f'(gr_text "{OLD_KEBAB} ${{HW_REV}}" (at 1 2))\n'
        f'(lib_id "{OLD_SNAKE}:TPS3808G01") (name "{OLD_SNAKE}")\n'
        f'(uri "${{KIPRJMOD}}/{OLD_SNAKE}.kicad_sym") (generator "{OLD_KEBAB}-custom_fp")\n'
        "(segment (start 1.5 2) (end 3 4))\n"
    )
    assert rp.substitute(before) == (
        '(title "lumnal") (company "lumnal")\n'
        '(gr_text "lumnal ${HW_REV}" (at 1 2))\n'
        '(lib_id "lumnal:TPS3808G01") (name "lumnal")\n'
        '(uri "${KIPRJMOD}/lumnal.kicad_sym") (generator "lumnal-custom_fp")\n'
        "(segment (start 1.5 2) (end 3 4))\n"
    )


def test_a_string_outside_the_closed_list_is_not_touched() -> None:
    text = f'(property "Note" "see {OLD_KEBAB} manual")'
    assert rp.substitute(text) == text


def test_check_finds_an_old_name_in_content_and_path(tmp_path: Path) -> None:
    (tmp_path / f"{OLD_SNAKE}.kicad_pcb").write_text('(title "lumnal")', encoding="utf-8")
    (tmp_path / "sym-lib-table").write_text(f'(name "{OLD_SNAKE}")', encoding="utf-8")
    assert sorted(rp.check(tmp_path)) == [f"{OLD_SNAKE}.kicad_pcb", "sym-lib-table"]


def test_the_stored_board_has_no_former_name() -> None:
    assert rp.check(rp.BOARD_DIR) == []


def test_the_map_gives_no_duplicate_name() -> None:
    news = [new for _, new in rp.PATTERNS]
    assert len(news) == len(set(news))
