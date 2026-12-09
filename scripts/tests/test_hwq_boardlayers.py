# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 8: the waiver profile of the strict DRC follows the copper layer count.

`scripts/hwq/boardlayers.py` and the defaults of `gate.py` (policy) and `drc_strict.py` (board).
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest
from hwq import boardlayers, drc_strict, gate

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light.json"
STORED = ROOT / "hw" / "kicad" / "board" / "busy_light.kicad_pcb"
TWO = (
    '(kicad_pcb\n\t(layers\n\t\t(0 "F.Cu" signal)\n\t\t(2 "B.Cu" signal)\n'
    '\t\t(9 "F.Adhes" user)\n\t)\n)\n'
)
FOUR = TWO.replace(
    '\t\t(2 "B.Cu" signal)',
    '\t\t(4 "In1.Cu" signal)\n\t\t(6 "In2.Cu" signal)\n\t\t(2 "B.Cu" signal)',
)
TWO_LAYERS, FOUR_LAYERS = 2, 4


def test_the_count_is_read_from_the_layer_block() -> None:
    assert boardlayers.copper_layers(TWO) == TWO_LAYERS
    assert boardlayers.copper_layers(FOUR) == FOUR_LAYERS
    assert boardlayers.copper_layers("(kicad_pcb)") == 0
    assert boardlayers.copper_layers(STORED.read_text(encoding="utf-8")) == FOUR_LAYERS


def test_a_mention_of_a_copper_name_outside_a_layer_entry_is_not_counted() -> None:
    text = TWO + '(gr_text "In1.Cu" (layer "F.SilkS"))\n(property "x" "(7 \\"In2.Cu\\" signal)")\n'
    assert boardlayers.copper_layers(text) == TWO_LAYERS


def test_profile_names() -> None:
    assert boardlayers.profile_name(2) == "stitched-2l"
    assert boardlayers.profile_name(4) == "stitched-4l"


@pytest.mark.parametrize(
    ("text", "code", "out"), [(TWO, 0, "2"), (FOUR, 0, "4"), ("(kicad_pcb)", 2, "")]
)
def test_the_command_line(tmp_path: Path, text: str, code: int, out: str) -> None:
    board = tmp_path / "b.kicad_pcb"
    board.write_text(text, encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-I", str(ROOT / "scripts" / "hwq" / "boardlayers.py"), str(board)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (res.returncode, res.stdout.strip()) == (code, out)


def test_the_command_line_refuses_a_missing_file_and_a_wrong_argument_count(tmp_path: Path) -> None:
    with contextlib.redirect_stderr(io.StringIO()):
        assert boardlayers.main([str(tmp_path / "none.kicad_pcb")]) == 2  # noqa: PLR2004
        assert boardlayers.main([]) == 2  # noqa: PLR2004


def test_drc_strict_takes_the_profile_from_the_board(tmp_path: Path) -> None:
    for text, name in ((TWO, "stitched-2l"), (FOUR, "stitched-4l")):
        board = tmp_path / "b.kicad_pcb"
        board.write_text(text, encoding="utf-8")
        assert drc_strict._profile_of(board) == name


def test_drc_strict_is_not_run_for_a_board_without_two_or_four_layers(tmp_path: Path) -> None:
    board = tmp_path / "b.kicad_pcb"
    board.write_text("(kicad_pcb)", encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = drc_strict.main([str(board)])
    assert code == 2  # noqa: PLR2004
    assert "NOT RUN" in out.getvalue()
    assert "0 copper layers" in out.getvalue()


def test_drc_strict_default_profile_reaches_the_allowance(tmp_path: Path) -> None:
    board = tmp_path / "b.kicad_pcb"
    board.write_text(TWO, encoding="utf-8")
    allow = tmp_path / "known.json"
    allow.write_text(json.dumps({"drc": {"stitched-2l": {}}}), encoding="utf-8")
    seen: list[str] = []
    real = drc_strict._load_allowance

    def spy(path: Path, profile: str) -> dict[str, dict[str, object]]:
        seen.append(profile)
        return real(path, profile)

    with (
        mock.patch.object(drc_strict, "_load_allowance", spy),
        mock.patch.object(shutil, "which", lambda _: None),
        contextlib.redirect_stdout(io.StringIO()),
    ):
        drc_strict.main([str(board), "--allow", str(allow)])
    assert seen == []  # kicad-cli is looked up first: no profile read yet
    with (
        mock.patch.object(drc_strict, "_load_allowance", spy),
        mock.patch.object(shutil, "which", lambda _: "/bin/true"),
        mock.patch.object(drc_strict, "_run_cli", side_effect=drc_strict.NotRunError("stop")),
        contextlib.redirect_stdout(io.StringIO()),
    ):
        drc_strict.main([str(board), "--allow", str(allow)])
    assert seen == ["stitched-2l"]


def gate_profile(policy_path: Path, *extra: str) -> str:
    """The `drc_profile` that `gate.main` hands to the board rules for these arguments."""
    got: list[str] = []

    def spy(args: object, policy: object, th: object) -> list[object]:
        got.append(args.drc_profile)  # type: ignore[attr-defined]
        return []

    with (
        mock.patch.object(gate, "run_board", spy),
        contextlib.redirect_stdout(io.StringIO()),
    ):
        gate.main(["--policy", str(policy_path), "--only", "pcb", *extra])
    return got[0]


@pytest.mark.parametrize("count", [2, 4])
def test_gate_takes_the_profile_from_the_layer_count_of_the_policy(
    tmp_path: Path, count: int
) -> None:
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    policy["layers"]["count"] = count
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(policy), encoding="utf-8")
    assert gate.build_parser().parse_args(["--policy", str(path)]).drc_profile is None
    assert gate_profile(path) == f"stitched-{count}l"
    assert gate_profile(path, "--drc-profile", "other") == "other"


def test_no_script_names_a_fixed_profile() -> None:
    for rel in ("scripts/ci_hw.sh", "scripts/fab.sh", "hw/kicad/gen/run_finish.sh"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert not re.search(r"stitched-[24]l\b", text), rel
