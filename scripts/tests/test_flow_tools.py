# SPDX-License-Identifier: Apache-2.0
"""Tests of the flow format scripts (plan 30 T23, T25, T31): the repository passes, faults fail."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import check_flow_annex as annex
import check_flow_corpus as corpus
import check_flow_presets as presets
import check_flow_schema as schema
import flow_corpus_to_c
import flow_presets_to_c
import pytest

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "sw/app/tests/flow_corpus"
USE_ERROR = 3


@pytest.fixture(scope="module")
def cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if shutil.which("gcc") is None:
        pytest.skip("gcc not installed")
    out = tmp_path_factory.mktemp("tools with space")
    done = subprocess.run(
        [REPO / "scripts/build_flow_tools.sh", out], capture_output=True, text=True, check=True
    )
    return Path(done.stdout.strip())


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    shutil.copytree(CORPUS, tmp_path / "corpus")
    return tmp_path / "corpus"


def run_corpus(cli: Path, tree: Path) -> int:
    return corpus.main([str(cli), "--corpus", str(tree)])


def test_the_stored_corpus_passes(cli: Path) -> None:
    assert run_corpus(cli, CORPUS) == 0


def test_a_reject_file_with_another_code_fails(
    cli: Path, tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tree / "reject/FLOW_ERR_DEPTH__nine.json").rename(tree / "reject/FLOW_ERR_CYCLE__x.json")
    assert run_corpus(cli, tree) == 1
    out = capsys.readouterr().out
    assert "FLOW_ERR_CYCLE__x.json: exit 2, FLOW_ERR_DEPTH" in out
    assert "FLOW_ERR_DEPTH: no reject case" in out


def test_a_valid_flow_in_reject_fails(cli: Path, tree: Path) -> None:
    shutil.copy(tree / "accept/jenkins_job.json", tree / "reject/FLOW_ERR_TYPE__valid.json")
    assert run_corpus(cli, tree) == 1


def test_an_accept_file_that_is_not_canonical_fails(cli: Path, tree: Path) -> None:
    path = tree / "accept/jenkins_job.json"
    path.write_text(path.read_text().replace('","type"', '", "type"'))
    assert run_corpus(cli, tree) == 1


def test_a_changed_stored_form_fails(cli: Path, tree: Path) -> None:
    path = tree / "accept/jenkins_job.hex"
    path.write_text(path.read_text().replace("4c464c31", "4c464c32", 1))
    assert run_corpus(cli, tree) == 1


def test_an_empty_corpus_is_not_a_pass(cli: Path, tmp_path: Path) -> None:
    assert run_corpus(cli, tmp_path) == corpus.CLI_INVALID


def test_the_command_line_reports_wrong_use(cli: Path, tmp_path: Path) -> None:
    (tmp_path / "bad.hex").write_text("0g")
    for args in ([], ["--what"], [tmp_path / "absent"], ["--compact", tmp_path / "bad.hex"]):
        assert corpus.run(cli, *args)[0] == USE_ERROR


def dump(cli: Path) -> str:
    return corpus.run(cli, "--dump-desc")[1].decode()


def test_the_annex_and_the_table_agree(cli: Path) -> None:
    assert annex.main([str(cli)]) == 0


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("out: `state` (state), `level` (number)", "out: `level` (number), `state` (state)"),
        ("| `latch` |", "| `latches` |"),
        ("`on_ms`, `off_ms`, `count` (0", "`off_ms`, `on_ms`, `count` (0"),
        ("`_FANIN`, `_UNWIRED`", "`_UNWIRED`"),
        ("| `not` | in: `in` (bool) | out: `out` (bool) |\n", ""),
    ],
)
def test_a_changed_annex_fails(cli: Path, old: str, new: str) -> None:
    text = annex.ANNEX.read_text()
    assert text.count(old) == 1
    assert annex.compare(text.replace(old, new), dump(cli))


def test_the_schema_agrees_with_the_corpus(tree: Path) -> None:
    assert schema.main([]) == 0
    name = "FLOW_ERR_CHARSET__id.json"
    shutil.copy(tree / "accept/jenkins_job.json", tree / "reject_schema" / name)
    assert schema.main(["--corpus", str(tree)]) == 1


def test_a_schema_that_refuses_a_flow_fails(tmp_path: Path) -> None:
    text = json.loads((REPO / "docs/schema/lumnal-flow-1.schema.json").read_text())
    text["required"].append("author")
    (tmp_path / "s.json").write_text(json.dumps(text))
    assert schema.main(["--schema", str(tmp_path / "s.json")]) == 1


def test_the_corpus_header(tmp_path: Path) -> None:
    out = tmp_path / "corpus.h"
    assert flow_corpus_to_c.main(["x", str(CORPUS), str(out)]) == 0
    text = out.read_text()
    assert '{"reject/FLOW_ERR_SYNTAX__empty.json", FLOW_ERR_SYNTAX, false, corpus_' in text
    assert '{"accept/jenkins_job.hex", FLOW_OK, true, corpus_' in text
    assert "LIMIT_FLOWS__five" not in text  # a set of flows is checked by the command line only
    assert flow_corpus_to_c.main(["x"]) != 0


def test_the_flow_modules_use_no_heap(tmp_path: Path) -> None:
    """SW-015: the object files of the firmware modules call plain string functions only."""
    if shutil.which("gcc") is None or shutil.which("nm") is None:
        pytest.skip("gcc or nm not installed")
    allowed = {"memchr", "memcmp", "memcpy", "memmove", "memset", "strchr", "strrchr"}
    allowed |= {"strcmp", "strncmp", "strcspn", "strlen", "strnlen", "crc32_of"}
    src = REPO / "sw/app/src"
    modules = sorted((src / "flow").glob("flow_*.c"))
    assert modules
    for module in modules:
        obj = tmp_path / (module.stem + ".o")
        cmd = [
            "gcc",
            "-std=c11",
            "-Os",
            "-fno-stack-protector",
            "-U_FORTIFY_SOURCE",
            "-I",
            str(src),
        ]
        subprocess.run([*cmd, "-c", str(module), "-o", str(obj)], check=True)
        found = subprocess.run(["nm", "-u", obj], capture_output=True, text=True, check=True)
        used = {line.split()[-1] for line in found.stdout.splitlines()} - {"_GLOBAL_OFFSET_TABLE_"}
        assert not {u for u in used if not u.startswith("flow_")} - allowed, module.name


def test_the_presets_pass(cli: Path) -> None:
    assert presets.main([str(cli)]) == 0


@pytest.mark.parametrize(
    "case",
    [
        ("level-gauge", '"in_max":100', '"in_max":0', "refused: FLOW_ERR_"),
        ("level-gauge", '{"schema"', '{ "schema"', "not in canonical form"),
        ("jenkins-build", '"name":"Jenkins build"', '"name":"Default status"', "the same name as"),
    ],
)
def test_a_wrong_preset_fails(
    cli: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    case: tuple[str, str, str, str],
) -> None:
    file, old, new, want = case
    shutil.copytree(presets.PRESETS, tmp_path / "p")
    path = tmp_path / "p" / f"{file}.json"
    text = path.read_text()
    assert text.count(old) == 1
    path.write_text(text.replace(old, new))
    assert presets.main([str(cli), "--presets", str(tmp_path / "p")]) == 1
    assert f"{file}.json: {want}" in capsys.readouterr().out


def test_a_missing_preset_fails(cli: Path, tmp_path: Path) -> None:
    assert presets.main([str(cli), "--presets", str(tmp_path)]) == 1


def test_the_preset_source(tmp_path: Path) -> None:
    out = tmp_path / "out.c"
    tool = "flow_presets_to_c.py"
    assert flow_presets_to_c.main([tool, str(tmp_path), str(out)]) != 0
    assert flow_presets_to_c.main([tool]) != 0
    (tmp_path / "b.json").write_text("{}")
    (tmp_path / "a.json").write_text("[1]")
    assert flow_presets_to_c.main([tool, str(tmp_path), str(out)]) == 0
    text = out.read_text()
    assert "0x5b, 0x31, 0x5d," in text
    assert text.index('{"a", preset_0,') < text.index('{"b", preset_1,')
    assert "flow_presets_count = 2U" in text
    (tmp_path / "b.json").write_text('"\u00e9"', encoding="utf-8")
    assert flow_presets_to_c.main([tool, str(tmp_path), str(out)]) != 0
