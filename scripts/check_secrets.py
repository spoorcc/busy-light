#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Find passwords, tokens and private keys in the files that git tracks (SYS-013, SYS-016).

The repository is public. This is a search for patterns: it finds common mistakes and does not show
that there is no secret. It does not read the history of git. It prints the place, not the secret.

Usage: check_secrets.py [FILE...]    Exit: 0, or 1 with findings.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVERYWHERE = {
    "private key": re.compile(
        r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----(?:\\[rn]|[\s\"'])*[A-Za-z0-9+/]{40}"
    ),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50})"),
    "AWS key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10}"),
    "password in an option": re.compile(
        r"\bCONFIG_\w*(?:PASSWORD|PASSPHRASE|PSK|SECRET|TOKEN)\w*\s*=\s*\"[^\"]+\""
    ),
}
# Not in the unit tests of the firmware: they need invented tokens.
NOT_IN_UNIT_TESTS = {"Bearer token": re.compile(r"\bBearer [A-Za-z0-9_-]{24}")}
# Only in the firmware: a test needs passwords, and they are not used for anything else.
FIRMWARE = {
    "password in the code": re.compile(
        r"\b\w*(?:password|passwd|passphrase|psk|secret|api_?key|token)\w*\s*(?:\[\w*\]\s*)?"
        r"=\s*\"[^\"]{4,}\"",
        re.IGNORECASE,
    )
}


def patterns_for(path: str) -> dict[str, re.Pattern[str]]:
    if path.startswith("sw/app/tests/"):
        return EVERYWHERE
    code = path.startswith("sw/") and path.endswith((".c", ".h"))
    return EVERYWHERE | NOT_IN_UNIT_TESTS | (FIRMWARE if code else {})


def scan(path: str, text: str) -> list[str]:
    return [
        f"{path}:{text.count(chr(10), 0, hit.start()) + 1}: {name}"
        for name, pattern in patterns_for(path).items()
        for hit in pattern.finditer(text)
    ]


def main(arguments: list[str]) -> int:
    if not arguments:
        listed = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
        )
        arguments = [name for name in listed.stdout.decode().split("\0") if name]
    findings = []
    for name in arguments:
        path = ROOT / name
        if path.is_file():  # not a link to a folder, and not a file that is deleted now
            findings += scan(name, path.read_text(encoding="utf-8", errors="ignore"))
    print("\n".join([*findings, f"secrets: {len(arguments)} files, {len(findings)} findings"]))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
