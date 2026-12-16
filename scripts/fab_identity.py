# SPDX-License-Identifier: Apache-2.0
"""The board revision of an order package, stamped at fab time (plan 21 section 4.2; HW-024,
ADR-0034).

Usage:
  python3 scripts/fab_identity.py revision [--repo R] --board B [--release-tag T] --json
  python3 scripts/fab_identity.py stamp [--repo R] --board B --out D --text T
  python3 scripts/fab_identity.py check-panel PANEL TEXT --panel-json J
  python3 scripts/fab_identity.py drc-parity STORED_DRC STAMPED_DRC

revision: the text for the board (`hw-x.y.z` for a clean build of exactly one valid `hw-` tag on
HEAD, else the
          7-character commit, plus `-dirty`), and whether the package may be ordered (release_ok,
          with reasons).
stamp:    copies the tracked files of the board folder to D and writes the literal revision into
          the copy: the board text, the board title-block revision and the project variable
          HW_REV. Checks that the text fits the box reserved for identity.RESERVE_STRIP_TEXT
          and that the copy differs from the stored board only in those places.
check-panel: the KiKit panel carries `lumnal <text>` once per board of the panel and no
unresolved `${`.
drc-parity:  the strict DRC reports of the stored and the stamped board have equal tallies and both
a parity section.

Exit 0: pass. 1: a check failed. 2: cannot run (git refused, ambiguous tags, no identity text,
unreadable file).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
STORED_BOARD = "hw/kicad/board/lumnal.kicad_pcb"
TAG_RE = re.compile(r"^hw-(0|[1-9][0-9]?)\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]?)$")
RELEASES = "docs/verification/releases"
SHORT = 7
EPS_MM = 1e-6


class CannotRun(Exception):
    """Exit 2."""


@dataclass(frozen=True)
class Revision:
    text: str
    commit: str
    describe: str
    tag: str | None
    dirty: bool
    board_ok: bool
    release_ok: bool
    reasons: tuple[str, ...]
    tag_signature: str


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["git", "-C", str(repo), *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
    )


def _paths(porcelain: str) -> list[str]:
    return [ln[3:] for ln in porcelain.splitlines() if len(ln) > 3]  # noqa: PLR2004


def _signature(repo: Path, tag: str | None) -> str:
    if tag is None:
        return "no tag"
    res = _git(repo, "verify-tag", "--raw", tag)
    out = res.stdout + res.stderr
    if "no signature found" in out or "non-tag object" in out:
        return "unsigned"
    if "cannot exec" in out or "cannot run" in out:
        return "not checked"
    if res.returncode == 0 and ("GOODSIG" in out or "VALIDSIG" in out):
        return "verified"
    if "ERRSIG" in out or "NO_PUBKEY" in out:
        return "no key"
    return "unverified"


def revision(repo: Path, board: Path, release_tag: str | None) -> Revision:
    head = _git(repo, "rev-parse", "--verify", "HEAD")
    if head.returncode != 0:
        raise CannotRun(f"git rev-parse failed: {head.stderr.strip()}")
    commit = head.stdout.strip()
    top = Path(_git(repo, "rev-parse", "--show-toplevel").stdout.strip()).resolve()
    try:
        rel = board.resolve().relative_to(top).as_posix()
    except ValueError:
        rel = ""
    board_ok = rel == STORED_BOARD
    folder = str(Path(rel).parent) if rel else str(board.resolve().parent)
    tracked = _git(repo, "status", "--porcelain", "--untracked-files=no").stdout
    inside = _git(repo, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", folder)
    dirty = bool(tracked.strip()) or any(
        not p.endswith(".kicad_prl") for p in _paths(inside.stdout)
    )
    listed = _git(repo, "tag", "--points-at", "HEAD", "--list", "hw-*").stdout.split()
    valid = [t for t in listed if TAG_RE.match(t)]
    for t in listed:
        if t not in valid:
            print(
                f"fab_identity: tag {t} does not match {TAG_RE.pattern}; ignored", file=sys.stderr
            )
    if len(valid) > 1:
        raise CannotRun(f"more than one release tag on HEAD: {valid}")
    tag = valid[0] if valid else None
    short = commit[:SHORT]
    text = tag if tag and not dirty and board_ok else short + ("-dirty" if dirty else "")
    describe = _git(repo, "describe", "--tags", "--always", "--dirty").stdout.strip()
    reasons = _reasons(repo, release_tag, tag, dirty=dirty, board_ok=board_ok)
    return Revision(
        text=text,
        commit=commit,
        describe=describe,
        tag=tag,
        dirty=dirty,
        board_ok=board_ok,
        release_ok=not reasons,
        reasons=tuple(reasons),
        tag_signature=_signature(repo, tag),
    )


def _reasons(
    repo: Path, release_tag: str | None, tag: str | None, *, dirty: bool, board_ok: bool
) -> list[str]:
    """Why the package may not be ordered; empty when it may."""
    reasons = []
    if not release_tag:
        reasons.append("not a release build (no release tag given)")
    elif tag is None:
        reasons.append(f"release tag {release_tag} is not a valid hw- tag on HEAD")
    elif release_tag != tag:
        reasons.append(f"release tag {release_tag} is not the tag on HEAD ({tag})")
    if dirty:
        reasons.append("dirty tree")
    if not board_ok:
        reasons.append(f"board is not the stored board {STORED_BOARD}")
    if tag:
        if _git(repo, "cat-file", "-t", f"refs/tags/{tag}").stdout.strip() != "tag":
            reasons.append(f"tag {tag} is not an annotated tag")
        anc = _git(repo, "merge-base", "--is-ancestor", "HEAD", "origin/main")
        if anc.returncode == 1:
            reasons.append("HEAD is not on origin/main")
        elif anc.returncode != 0:
            reasons.append("origin/main is not available")
        if _git(repo, "cat-file", "-e", f"HEAD:{RELEASES}/{tag}.md").returncode != 0:
            reasons.append(f"no release record {RELEASES}/{tag}.md at HEAD")
    return reasons


def _gen() -> Any:
    sys.path.insert(0, str(ROOT / "hw" / "kicad" / "gen"))
    sys.path.insert(0, str(ROOT / "scripts"))
    import identity  # type: ignore[import-not-found,unused-ignore]  # noqa: PLC0415

    return identity


def _normalised(path: Path, literal: str) -> list[Any]:
    """The board tree with the places the stamp may change replaced by markers."""
    from hwq.sexpr import Str, head, parse  # noqa: PLC0415

    identity = _gen()

    def walk(node: Any) -> Any:
        if not isinstance(node, list):
            return node
        name = head(node)
        if name == "property" and len(node) > 1 and str(node[1]) == identity.VAR:
            return ["property", "HW_REV", "<value>"]
        if (
            name == "gr_text"
            and len(node) > 1
            and isinstance(node[1], Str)
            and str(node[1]) in (identity.BOARD_TEXT, literal)
        ):
            return ["gr_text", "<identity>", *[walk(c) for c in node[2:]]]
        if name == "rev":
            return ["rev", "<revision>"]
        return [walk(c) for c in node]

    return [walk(c) for c in parse(path.read_text(encoding="utf-8"))]


def stamp(repo: Path, board: Path, out_dir: Path, text: str) -> Path:
    identity = _gen()
    top = Path(_git(repo, "rev-parse", "--show-toplevel").stdout.strip()).resolve()
    folder = board.resolve().parent
    listed = _git(repo, "ls-files", "--", str(folder.relative_to(top))).stdout.split("\n")
    files = [top / f for f in listed if f and not f.endswith(".kicad_prl")]
    if not files:
        raise CannotRun(f"board folder not tracked: {folder}")
    for f in files:
        dst = out_dir / f.relative_to(folder)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
    pro = out_dir / board.with_suffix(".kicad_pro").name
    data = json.loads(pro.read_text(encoding="utf-8"))
    data.setdefault("text_variables", {})[identity.VAR] = text
    pro.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    stamped = out_dir / board.name
    literal = f"{identity.PRODUCT} {text}"
    import pcbnew  # type: ignore[import-not-found,import-untyped,unused-ignore]  # noqa: PLC0415

    b = pcbnew.LoadBoard(str(stamped))
    ident = [
        d
        for d in b.GetDrawings()
        if d.GetClass() == "PCB_TEXT" and d.GetText() == identity.BOARD_TEXT
    ]
    if len(ident) != 1:
        raise CannotRun(f"{len(ident)} texts {identity.BOARD_TEXT!r} on the board, expected one")
    t = ident[0]
    t.SetText(identity.RESERVE_STRIP_TEXT)
    reserve = t.GetBoundingBox()
    t.SetText(literal)
    box = t.GetBoundingBox()
    tol = int(EPS_MM * 1e6)
    if not (
        box.GetLeft() >= reserve.GetLeft() - tol
        and box.GetRight() <= reserve.GetRight() + tol
        and box.GetTop() >= reserve.GetTop() - tol
        and box.GetBottom() <= reserve.GetBottom() + tol
    ):
        raise ValueError(
            f"{literal!r} does not fit the box reserved for {identity.RESERVE_STRIP_TEXT!r}"
        )
    tb = b.GetTitleBlock()
    tb.SetRevision(text)
    b.SetTitleBlock(tb)
    b.Save(str(stamped))
    if _normalised(board, literal) != _normalised(stamped, literal):
        raise ValueError("the stamped board differs from the stored board outside the identity")
    return stamped


def check_panel(panel: Path, text: str, panel_json: Path) -> list[str]:
    from hwq.sexpr import Str, child, children, parse  # noqa: PLC0415

    sys.path.insert(0, str(ROOT / "scripts"))
    root = parse(panel.read_text(encoding="utf-8"))
    layout = json.loads(panel_json.read_text(encoding="utf-8")).get("layout", {})
    expected = int(layout.get("rows", 1)) * int(layout.get("cols", 1))
    literal = f"lumnal {text}"
    problems = []
    silk = ("F.SilkS", "B.SilkS")
    texts = [
        n
        for kind in ("gr_text", "gr_text_box")
        for n in children(root, kind)
        if len(n) > 1 and isinstance(n[1], Str)
    ]
    count = sum(
        1
        for n in texts
        if str(n[1]) == literal and (child(n, "layer") or [None, ""])[1] == "B.SilkS"
    )
    if count != expected:
        problems.append(f"{count} texts {literal!r} on B.SilkS, expected {expected} (panel.json)")
    for n in texts:
        layer = str((child(n, "layer") or [None, ""])[1])
        if layer in silk and "${" in str(n[1]):
            problems.append(f"unresolved text {str(n[1])!r} on {layer}")
    tb = child(root, "title_block")
    for node in tb[1:] if tb else []:
        if isinstance(node, list) and any("${" in str(x) for x in node[1:]):
            problems.append(f"unresolved title-block field {node}")
    return problems


def drc_parity(stored: Path, stamped: Path) -> list[str]:
    sys.path.insert(0, str(ROOT / "hw" / "kicad" / "gen"))
    import kicad_strict  # type: ignore[import-not-found,unused-ignore]  # noqa: PLC0415

    a = json.loads(stored.read_text(encoding="utf-8"))
    b = json.loads(stamped.read_text(encoding="utf-8"))
    problems = []
    for name, rep in (("stored", a), ("stamped", b)):
        if "schematic_parity" not in rep:
            problems.append(f"the {name} DRC report has no schematic_parity section")
    ta, tb = kicad_strict.tally(a, "drc"), kicad_strict.tally(b, "drc")
    for key in sorted(set(ta) | set(tb)):
        if ta[key] != tb[key]:
            problems.append(f"{key[0]} {key[1]}: stored {ta[key]}, stamped {tb[key]}")
    return problems


def main(argv: list[str]) -> int:
    sys.path.insert(0, str(ROOT / "scripts"))
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("revision")
    s.add_argument("--repo", type=Path, default=ROOT)
    s.add_argument("--board", type=Path, required=True)
    s.add_argument("--release-tag", default="")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("stamp")
    s.add_argument("--repo", type=Path, default=ROOT)
    s.add_argument("--board", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--text", required=True)
    s = sub.add_parser("check-panel")
    s.add_argument("panel", type=Path)
    s.add_argument("text")
    s.add_argument("--panel-json", type=Path, required=True)
    s = sub.add_parser("drc-parity")
    s.add_argument("stored", type=Path)
    s.add_argument("stamped", type=Path)
    args = p.parse_args(argv)
    try:
        if args.cmd == "revision":
            rev = revision(args.repo, args.board, args.release_tag or None)
            print(json.dumps(asdict(rev), indent=1) if args.json else rev.text)
            return 0
        if args.cmd == "stamp":
            print(stamp(args.repo, args.board, args.out, args.text))
            return 0
        problems = (
            check_panel(args.panel, args.text, args.panel_json)
            if args.cmd == "check-panel"
            else drc_parity(args.stored, args.stamped)
        )
    except CannotRun as exc:
        print(f"fab_identity: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        code = 1 if args.cmd == "stamp" and not isinstance(exc, OSError) else 2
        print(f"fab_identity: {exc}", file=sys.stderr)
        return code
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
