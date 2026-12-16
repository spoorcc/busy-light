# SPDX-License-Identifier: Apache-2.0
"""Plan 25 S1 (TC-321): the product-name checker."""

import subprocess
from collections.abc import Mapping
from pathlib import Path

import check_product_name as cpn
import pytest

OLD_KEBAB = "busy" + "-light"
OLD_SNAKE = "busy" + "_light"
CONFIG = cpn.ROOT / cpn.CONFIG


def make_repo(tmp_path: Path, files: Mapping[str, str | bytes], extra_config: str = "") -> Path:
    """A temporary git repository with the real config (plus extra allow entries)."""
    (tmp_path / "scripts").mkdir()
    # real patterns and scope; the allow entries name real lines, so they would be stale here
    base = CONFIG.read_text(encoding="utf-8").split("\n[[allow]]")[0]
    (tmp_path / cpn.CONFIG).write_text(base + "\n", encoding="utf-8")
    if extra_config:
        with (tmp_path / cpn.CONFIG).open("a", encoding="utf-8") as fh:
            fh.write(extra_config)
    for rel, content in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    return tmp_path


def rules(found: list[cpn.Finding]) -> list[tuple[str, str]]:
    return [(f.path, f.rule) for f in found]


@pytest.mark.parametrize(
    "text",
    [
        OLD_KEBAB,
        OLD_SNAKE,
        "Busy" + "-Light",
        "BUSY" + "_LIGHT_PINS",
        "Busy" + "Light",
        "Busy" + "light",
        "busy" + "light_gate",
        "Busy" + " Light",
        "CONFIG_" + "BUSY" + "_LIGHT",
        "busy" + "-light-tools",
    ],
)
def test_pn01_finds_every_spelling_of_the_old_name(tmp_path: Path, text: str) -> None:
    repo = make_repo(tmp_path, {"src/a.c": f"x {text} y\n"})
    assert rules(cpn.check(repo)) == [("src/a.c", "PN-01")]


def test_pn02_finds_the_old_name_in_a_path(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {f"hw/{OLD_SNAKE}.kicad_pcb": "clean text\n"})
    assert rules(cpn.check(repo)) == [(f"hw/{OLD_SNAKE}.kicad_pcb", "PN-02")]


def test_clean_repository_has_no_finding(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"README.md": "Lumnal is a light.\n", "a/b.c": "int x;\n"})
    assert cpn.check(repo) == []


def test_use_case_phrase_needs_the_marker(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {
            "README.md": "First use case: a busy light for a desk.\n",
            "docs/a.md": "A busy light shows status.\n",
            "docs/b.md": "Busy light mode.\n",
        },
    )
    assert rules(cpn.check(repo)) == [("docs/a.md", "PN-01"), ("docs/b.md", "PN-01")]


def test_use_case_phrase_is_allowed_in_the_soft_file(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"docs/user/glossary.md": "**busy light**: a use of Lumnal.\n"})
    assert cpn.check(repo) == []


def test_historical_paths_and_fixtures_are_excluded(tmp_path: Path) -> None:
    files = {
        f"docs/journal/2026-12-01-{OLD_KEBAB}.md": OLD_KEBAB,
        "docs/reviews/RV-001.md": OLD_KEBAB,
        "docs/plans/01-x.md": OLD_KEBAB,
        "docs/verification/reports/r.md": OLD_KEBAB,
        "hw/kicad/tests/data/board.net": OLD_SNAKE,
        "CHANGELOG.md": OLD_KEBAB,
    }
    assert cpn.check(make_repo(tmp_path, files)) == []


def test_accepted_adr_is_skipped_and_proposed_adr_is_checked(tmp_path: Path) -> None:
    accepted = f"# ADR-0001\n\n- **Status:** Accepted\n\n{OLD_KEBAB}\n"
    superseded = f"# ADR-0002\n\n- **Status:** Superseded by ADR-0009\n\n{OLD_KEBAB}\n"
    proposed = f"# ADR-0003\n\n- **Status:** Proposed\n\n{OLD_KEBAB}\n"
    repo = make_repo(
        tmp_path,
        {
            "docs/decisions/ADR-0001-a.md": accepted,
            "docs/decisions/ADR-0002-b.md": superseded,
            "docs/decisions/ADR-0003-c.md": proposed,
        },
    )
    assert rules(cpn.check(repo)) == [("docs/decisions/ADR-0003-c.md", "PN-01")]


def test_svg_is_read_as_text(tmp_path: Path) -> None:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg"><title>{OLD_KEBAB}</title></svg>\n'
    assert rules(cpn.check(make_repo(tmp_path, {"docs/d.svg": svg}))) == [("docs/d.svg", "PN-01")]


def test_binary_file_content_is_skipped_but_its_path_is_checked(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {"img/a.png": b"\x89PNG\0\0" + OLD_KEBAB.encode(), f"img/{OLD_KEBAB}.png": b"\0\0"},
    )
    assert rules(cpn.check(repo)) == [(f"img/{OLD_KEBAB}.png", "PN-02")]


ALLOW = f'''
[[allow]]
glob = "scripts/rename_product.py"
regex = "{OLD_KEBAB}"
reason = "holds the old-to-new map"
'''


def test_allow_entry_covers_its_line_only(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {"scripts/rename_product.py": f'MAP = "{OLD_KEBAB}"\n', "src/a.c": f"{OLD_KEBAB}\n"},
        ALLOW,
    )
    assert rules(cpn.check(repo)) == [("src/a.c", "PN-01")]


def test_stale_allow_entry_is_pn00_and_paths_mode_does_not_report_it(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"README.md": "clean\n"}, ALLOW)
    assert rules(cpn.check(repo)) == [(cpn.CONFIG, "PN-00")]
    assert cpn.check(repo, ["README.md"]) == []


def test_allow_entry_without_reason_is_a_config_error(tmp_path: Path) -> None:
    bad = '\n[[allow]]\nglob = "a"\nregex = "b"\nreason = " "\n'
    repo = make_repo(tmp_path, {"README.md": "clean\n"}, bad)
    with pytest.raises(ValueError, match="no reason"):
        cpn.check(repo)


def test_paths_option_limits_the_scan(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"sw/a.c": OLD_KEBAB, "hw/b.c": OLD_KEBAB})
    assert rules(cpn.check(repo, ["sw"])) == [("sw/a.c", "PN-01")]
    assert rules(cpn.check(repo, ["hw/b.c"])) == [("hw/b.c", "PN-01")]


def test_main_usage_error_and_exit_codes(capsys: pytest.CaptureFixture[str]) -> None:
    assert cpn.main(["--bogus"]) == cpn.USAGE_ERROR
    assert cpn.main(["--paths"]) == cpn.USAGE_ERROR
    assert "Usage" in capsys.readouterr().err


def test_the_real_config_loads() -> None:
    cfg = cpn.load_config(CONFIG)
    assert cfg.hard and cfg.soft and cfg.marker == "use case"
