# SPDX-License-Identifier: Apache-2.0
"""scripts/layout_gate.py: labels for the failed gates of pcb_layout_check.py (plan 11 S3).

JSON documents in, labels out. A missed or missing rule is "placement rules"; a failed copper
check is "copper checks", so that a copper failure is not read as a placement rule."""

import json
import subprocess
import sys
from pathlib import Path

import layout_gate as lg

SCRIPT = Path(lg.__file__)


def test_a_clean_document_has_no_label() -> None:
    assert lg.labels({"rules": [], "missed": 0, "missing": 0}) == []


def test_a_clean_document_with_copper_has_no_label() -> None:
    doc = {"rules": [], "missed": 0, "missing": 0, "copper": [], "copper_failed": 0}
    assert lg.labels(doc) == []


def test_a_missed_rule_is_a_placement_rule_failure() -> None:
    assert lg.labels({"missed": 1, "missing": 0}) == ["placement rules"]


def test_a_missing_rule_part_is_a_placement_rule_failure() -> None:
    assert lg.labels({"missed": 0, "missing": 2}) == ["placement rules"]


def test_a_copper_failure_alone_is_labelled_copper_checks() -> None:
    doc = {"missed": 0, "missing": 0, "copper_failed": 1}
    assert lg.labels(doc) == ["copper checks"]


def test_both_failures_give_both_labels_in_a_fixed_order() -> None:
    doc = {"missed": 3, "missing": 0, "copper_failed": 2}
    assert lg.labels(doc) == ["placement rules", "copper checks"]


def test_a_document_without_the_copper_key_is_read_as_zero() -> None:
    assert lg.labels({"missed": 0, "missing": 0}) == []


def run_cli(text: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT)], input=text, capture_output=True, text=True, check=False
    )


def test_the_command_line_prints_one_label_per_line_and_exits_0() -> None:
    doc = {"missed": 1, "missing": 0, "copper_failed": 1}
    res = run_cli(json.dumps(doc))
    assert (res.returncode, res.stdout.splitlines()) == (0, ["placement rules", "copper checks"])


def test_the_command_line_prints_nothing_for_a_clean_document() -> None:
    res = run_cli(json.dumps({"missed": 0, "missing": 0}))
    assert (res.returncode, res.stdout) == (0, "")


def test_unreadable_input_is_exit_2_not_a_silent_pass() -> None:
    assert run_cli("not json").returncode == 2  # noqa: PLR2004
    assert run_cli(json.dumps([1, 2])).returncode == 2  # noqa: PLR2004
