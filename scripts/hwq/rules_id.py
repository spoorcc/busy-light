# SPDX-License-Identifier: Apache-2.0
"""Identity rules (plan 21 section 4.4; HW-024, ADR-0034).

ID-01: the schematic and board title blocks and the project variable carry no revision: title,
       company and comment 1 fixed, revision `${HW_REV}`, empty date, no "spike" or "exploratory";
       the project file sets `HW_REV` to `unreleased`.
ID-02: the board has exactly one board-level B.SilkS text `busy-light ${HW_REV}`, mirrored, at
       least 1.0 mm high with at least 0.15 mm stroke, and no other board-level text that contains
       `busy-light`.

The files are read with `sexpr.parse` and JSON only, not with `sch.load` or `pcb.load` (those
refuse a hierarchical sheet or arc tracks, which says nothing about the identity). The file
versions are checked against the same tested versions. The constants are repeated from the
identity writer of the generators on purpose (hwq imports no generator code); a test keeps both
equal.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from hwq import pcb, sch
from hwq.findings import Finding, RuleNotRunError
from hwq.sexpr import SexprError, Str, as_float, as_str, child, children, head, parse

PRODUCT = "busy-light"
VAR = "HW_REV"
PLACEHOLDER = "unreleased"
BOARD_TEXT = "busy-light ${HW_REV}"
TITLE = "busy-light"
COMPANY = "busy-light"
COMMENT_1 = "Revision: the hw-x.y.z tag of the fab package (ADR-0034)"
REVISION = "${HW_REV}"
TEXT_H_MM = 1.0
TEXT_STROKE_MM = 0.15
FORBIDDEN_WORDS = ("spike", "exploratory")
TOLERANCE = 1e-6


def _root(path: Path, tested: tuple[int, ...], kind: str) -> list[Any]:
    if not path.is_file():
        raise RuleNotRunError(f"no {kind} file {path.name}")
    try:
        root = parse(path.read_text(encoding="utf-8"))
    except (OSError, SexprError) as exc:
        raise RuleNotRunError(f"{kind} unreadable: {exc}") from exc
    ver = child(root, "version")
    version = int(as_str(ver[1])) if ver else 0
    if version not in tested:
        raise RuleNotRunError(
            f"{kind} version {version} is not one of the tested versions {tested}"
        )
    return root


def _project(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise RuleNotRunError(f"no project file {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuleNotRunError(f"project file unreadable: {exc}") from exc
    if not isinstance(data, dict):
        raise RuleNotRunError("project file is not a JSON object")
    return data


def _value(node: list[Any] | None) -> str | None:
    return as_str(node[1]) if node is not None and len(node) > 1 else None


def _title_block(root: list[Any], where: str) -> list[Finding]:
    tb = child(root, "title_block")
    if tb is None:
        return [Finding("ID-01", where, "no title_block")]
    out = []
    for name, want in (("title", TITLE), ("rev", REVISION), ("company", COMPANY)):
        got = _value(child(tb, name))
        if got != want:
            out.append(Finding("ID-01", where, f"{name} is {got!r}, expected {want!r}"))
    date = _value(child(tb, "date"))
    if date:
        out.append(Finding("ID-01", where, f"date is {date!r}, expected empty"))
    comments = {
        as_str(c[1]): as_str(c[2])
        for c in children(tb, "comment")
        if len(c) > 2  # noqa: PLR2004
    }
    if comments != {"1": COMMENT_1}:
        out.append(
            Finding(
                "ID-01", where, f"comments are {comments}, expected only comment 1 {COMMENT_1!r}"
            )
        )
    for node in tb[1:]:
        text = (
            " ".join(as_str(x) for x in node[1:] if not isinstance(x, list))
            if isinstance(node, list)
            else ""
        )
        low = text.lower()
        for word in FORBIDDEN_WORDS:
            if word in low:
                out.append(Finding("ID-01", where, f"{head(node)} contains {word!r}: {text!r}"))
    return out


def id01_title_blocks(sch_path: Path, pcb_path: Path, pro_path: Path) -> list[Finding]:
    """ID-01: title blocks of schematic and board, and the project variable."""
    s = _root(sch_path, sch.TESTED_VERSIONS, "schematic")
    b = _root(pcb_path, pcb.TESTED_VERSIONS, "board")
    pro = _project(pro_path)
    out = _title_block(s, "schematic") + _title_block(b, "board")
    variables = pro.get("text_variables")
    got = variables.get(VAR) if isinstance(variables, dict) else None
    if got != PLACEHOLDER:
        out.append(
            Finding(
                "ID-01", "project", f"text_variables.{VAR} is {got!r}, expected {PLACEHOLDER!r}"
            )
        )
    return out


def _layer(node: list[Any]) -> str:
    return _value(child(node, "layer")) or ""


def _font(node: list[Any]) -> tuple[float, float]:
    effects = child(node, "effects")
    font = child(effects, "font") if effects else None
    size = child(font, "size") if font else None
    thick = child(font, "thickness") if font else None
    height = as_float(size[2]) if size is not None and len(size) > 2 else 0.0  # noqa: PLR2004
    return height, (as_float(thick[1]) if thick is not None and len(thick) > 1 else 0.0)


def _mirrored(node: list[Any]) -> bool:
    effects = child(node, "effects")
    justify = child(effects, "justify") if effects else None
    return justify is not None and "mirror" in [str(x) for x in justify[1:]]


def id02_board_text(sch_path: Path, pcb_path: Path, pro_path: Path) -> list[Finding]:  # noqa: ARG001
    """ID-02: the one board text `busy-light ${HW_REV}` on B.SilkS. Needs only the board."""
    b = _root(pcb_path, pcb.TESTED_VERSIONS, "board")
    texts = [
        (kind, n)
        for kind in ("gr_text", "gr_text_box")
        for n in children(b, kind)
        if len(n) > 1 and isinstance(n[1], Str)
    ]
    ident = [
        n
        for kind, n in texts
        if kind == "gr_text" and str(n[1]) == BOARD_TEXT and _layer(n) == "B.SilkS"
    ]
    out = []
    if len(ident) != 1:
        out.append(
            Finding("ID-02", "B.SilkS", f"{len(ident)} texts {BOARD_TEXT!r}, expected exactly one")
        )
    for n in ident:
        height, stroke = _font(n)
        if height < TEXT_H_MM - TOLERANCE:
            out.append(
                Finding("ID-02", "B.SilkS", f"text {height} mm high, expected at least {TEXT_H_MM}")
            )
        if stroke < TEXT_STROKE_MM - TOLERANCE:
            out.append(
                Finding(
                    "ID-02", "B.SilkS", f"stroke {stroke} mm, expected at least {TEXT_STROKE_MM}"
                )
            )
        if not _mirrored(n):
            out.append(Finding("ID-02", "B.SilkS", "text is not mirrored"))
    for kind, n in texts:
        if PRODUCT in str(n[1]) and not (kind == "gr_text" and any(n is i for i in ident)):
            where = _layer(n) or kind
            out.append(
                Finding("ID-02", where, f"{kind} {str(n[1])!r} on {where} names the product")
            )
    return out


RULES: dict[str, Callable[[Path, Path, Path], list[Finding]]] = {
    "ID-01": id01_title_blocks,
    "ID-02": id02_board_text,
}
