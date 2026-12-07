# SPDX-License-Identifier: Apache-2.0
"""Scope of the board-profile machinery (plan 20 S0; process s.9 naming rule).

Lists, with `ast`, in every tracked `*.py` file:
- each function and lambda with a parameter whose name contains `profile`
  (multi-line signatures included);
- each read of the environment keys "P1_PROFILE" or "P1": a subscript, a `.get(...)` or
  `getenv(...)` call, or a dict literal with that string key (inside functions too);
- each use of the name `PROFILES`.

The default listing leaves out the other meanings of "profile" (plan 20 F3), the refusal of a
set P1_PROFILE (plan 20 S2) and this tool and the golden tool with their tests. `--all` lists
everything. Plan 20 S2 ends when `--expect-empty` exits 0.

Usage: python3 -I scripts/profile_scope.py [--all] [--expect-empty]
Exit codes: 0 listed; 1 `--expect-empty` and the listing is not empty; 2 usage error or no git.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_KEYS = frozenset({"P1_PROFILE", "P1"})
# (path, qualified function name) of the meanings of "profile" that stay (plan 20 F3).
F3_FUNCTIONS = frozenset(
    {
        ("hw/kicad/gen/pcb_fix.py", "auto"),
        ("hw/kicad/gen/pcb_pick.py", "strict_fails"),
        ("hw/kicad/gen/kicad_strict.py", "allowed_for"),
        ("scripts/hwq/drc_strict.py", "_load_allowance"),
        ("scripts/hwq/rules_dq.py", "dq05_waiver_ratchet"),
    }
)
# The refusal of a set P1_PROFILE and its test (plan 20 S2 item 2, owner decision D20).
REFUSAL = frozenset(
    {
        ("hw/kicad/gen/mech_outline.py", "_refuse_profile_variable"),
        ("hw/kicad/tests/test_mech_outline.py", "test_a_set_profile_variable_exits_2"),
    }
)
TOOL_FILES = frozenset(
    {
        "scripts/profile_scope.py",
        "scripts/golden_hw.py",
        "scripts/tests/test_profile_scope.py",
        "scripts/tests/test_golden_hw.py",
    }
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str  # "param" or "read"
    scope: str  # qualified name of the enclosing function, "" at module level
    text: str

    def render(self) -> str:
        where = f" in {self.scope}" if self.scope else ""
        return f"{self.path}:{self.line}: {self.kind} {self.text}{where}"


def _is_env_key(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and node.value in ENV_KEYS


class _Visitor(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        self.path = path
        self.stack: list[str] = []
        self.found: list[Finding] = []

    def _add(self, node: ast.AST, kind: str, text: str) -> None:
        line = getattr(node, "lineno", 0)
        self.found.append(Finding(self.path, line, kind, ".".join(self.stack), text))

    def _params(self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda, name: str) -> None:
        a = node.args
        every = [*a.posonlyargs, *a.args, *a.kwonlyargs]
        every += [x for x in (a.vararg, a.kwarg) if x is not None]
        names = [x.arg for x in every if "profile" in x.arg]
        if names:
            self._add(node, "param", f"{name}({', '.join(names)})")

    def _function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.stack.append(node.name)
        self._params(node, ".".join(self.stack))
        self.generic_visit(node)
        self.stack.pop()

    visit_FunctionDef = _function
    visit_AsyncFunctionDef = _function

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._params(node, "<lambda>")
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if _is_env_key(node.slice):
            self._add(node, "read", f"[{node.slice.value!r}]")  # type: ignore[attr-defined]
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        getter = name in ("get", "getenv", "pop", "setdefault")
        if getter and node.args and _is_env_key(node.args[0]):
            self._add(node, "read", f"{name}({node.args[0].value!r})")  # type: ignore[attr-defined]
        self.generic_visit(node)

    def visit_Dict(self, node: ast.Dict) -> None:
        for key in node.keys:
            if _is_env_key(key):
                self._add(node, "read", f"{{{key.value!r}: ...}}")  # type: ignore[union-attr]
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == "PROFILES":
            self._add(node, "read", "PROFILES")


def scan_source(path: str, source: str) -> list[Finding]:
    """Findings of one file; a file that does not parse is an error finding."""
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        return [Finding(path, exc.lineno or 0, "error", "", f"does not parse: {exc.msg}")]
    v = _Visitor(path)
    v.visit(tree)
    return v.found


def exempt(f: Finding) -> bool:
    """True for the meanings that stay (F3), the refusal and the tools."""
    if f.path in TOOL_FILES:
        return True
    top = f.scope.split(".")
    return any(f.path == path and func in top for path, func in F3_FUNCTIONS | REFUSAL)


def tracked_python(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.py"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return sorted(p for p in out.split("\0") if p)


def scan(root: Path = ROOT, everything: bool = False) -> list[Finding]:
    found: list[Finding] = []
    for rel in tracked_python(root):
        path = root / rel
        if not path.is_file():
            continue
        found += scan_source(rel, path.read_text(encoding="utf-8"))
    return found if everything else [f for f in found if not exempt(f)]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if any(a not in ("--all", "--expect-empty") for a in args):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        found = scan(ROOT, everything="--all" in args)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"profile_scope: git ls-files failed: {exc}", file=sys.stderr)
        return 2
    for f in found:
        print(f.render())
    params = sum(1 for f in found if f.kind == "param")
    reads = sum(1 for f in found if f.kind == "read")
    errors = sum(1 for f in found if f.kind == "error")
    print(f"profile_scope: {params} functions or lambdas, {reads} reads, {errors} errors")
    if errors:
        return 2
    return 1 if "--expect-empty" in args and found else 0


if __name__ == "__main__":
    sys.exit(main())
