#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check docs/schema/lumnal-flow-1.schema.json against the flow corpus (plan 30 T23).

The schema documents the format; the C validator is the oracle. The schema must accept every text
file in accept/ and refuse every file in reject_schema/ (rules that a schema can express).

Usage: check_flow_schema.py [--schema FILE] [--corpus DIR]    (exit 0 pass, 1 finding, 2 no files)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", type=Path, default=ROOT / "docs/schema/lumnal-flow-1.schema.json")
    ap.add_argument("--corpus", type=Path, default=ROOT / "sw/app/tests/flow_corpus")
    args = ap.parse_args(argv)
    schema = json.loads(args.schema.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)
    accept = sorted((args.corpus / "accept").glob("*.json"))
    reject = sorted((args.corpus / "reject_schema").glob("*.json"))
    if not accept or not reject:
        print("flow schema: no files", file=sys.stderr)
        return 2
    problems = 0
    for path in [*accept, *reject]:
        valid = validator.is_valid(json.loads(path.read_text(encoding="utf-8")))
        if valid != (path in accept):
            problems += 1
            print(f"{path.name}: {'accepted' if valid else 'refused'} by the schema")
    print(f"flow schema: {len(accept)} accept, {len(reject)} reject, {problems} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
