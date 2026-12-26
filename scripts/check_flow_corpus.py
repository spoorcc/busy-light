#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the flow validator over the shared corpus (plan 30 T25, SW-012, TC-352).

accept/X.json          exit 0, and the canonical text is the file itself
accept/X.foreign.json  exit 0, and the canonical text is accept/X.json
accept/X.hex           stored form: its canonical text is accept/X.json, and X.json gives X.hex
reject/CODE__case.json, .hex, or a directory (a set of files)   exit 2 with CODE
Every error code of the validator needs a reject case.

Usage: check_flow_corpus.py CLI [--corpus DIR]    (exit 0 pass, 1 finding, 2 nothing to check)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "sw/app/tests/flow_corpus"
CLI_INVALID = 2


def run(cli: Path, *args: str | Path) -> tuple[int, bytes, str]:
    done = subprocess.run([cli, *args], capture_output=True, timeout=60, check=False)
    return done.returncode, done.stdout, done.stderr.decode(errors="replace").strip()


def check_accept(cli: Path, path: Path) -> list[str]:
    stored = path.suffix == ".hex"
    want = path.with_name(
        path.name.removesuffix(".foreign.json").removesuffix(".hex").removesuffix(".json") + ".json"
    )
    code, out, err = run(cli, *(["--compact"] if stored else []), "--canonical", path)
    if code != 0:
        return [f"{path.name}: refused: {err}"]
    if out != want.read_bytes():
        return [f"{path.name}: the canonical text differs from {want.name}"]
    if stored and run(cli, "--to-compact", want)[1] != path.read_bytes():
        return [f"{path.name}: the stored form of {want.name} differs"]
    return []


def check_reject(cli: Path, path: Path) -> list[str]:
    want = path.name.split("__")[0]
    files = sorted(path.iterdir()) if path.is_dir() else [path]
    code, _, err = run(cli, *(["--compact"] if path.suffix == ".hex" else []), *files)
    if code != CLI_INVALID or err.split(" ")[0] != want:
        return [f"{path.name}: exit {code}, {err or 'no error'}"]
    return []


def codes(cli: Path) -> set[str]:
    lines = run(cli, "--dump-desc")[1].decode().splitlines()
    return {line.split()[2] for line in lines if line.startswith("err ")} - {"FLOW_OK"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cli", type=Path)
    ap.add_argument("--corpus", type=Path, default=CORPUS)
    args = ap.parse_args(argv)
    accept = sorted((args.corpus / "accept").glob("*"))
    reject = sorted((args.corpus / "reject").glob("*"))
    if not accept or not reject:
        print("flow corpus: no files", file=sys.stderr)
        return 2
    problems = [p for path in accept for p in check_accept(args.cli, path)]
    problems += [p for path in reject for p in check_reject(args.cli, path)]
    missing = codes(args.cli) - {path.name.split("__")[0] for path in reject}
    problems += [f"{code}: no reject case" for code in sorted(missing)]
    for p in problems:
        print(p)
    print(f"flow corpus: {len(accept)} accept, {len(reject)} reject, {len(problems)} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
