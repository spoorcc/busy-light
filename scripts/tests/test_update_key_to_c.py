# SPDX-License-Identifier: Apache-2.0
"""Tests of update_key_to_c.py (plan 40). The suite image_sign uses its result with real files."""

import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import update_key_to_c as key_to_c  # noqa: E402

USAGE = 2


def new_key(to: Path, *kind: str) -> Path:
    subprocess.run(
        ["openssl", "genpkey", "-algorithm", *kind, "-out", str(to)],
        check=True,
        capture_output=True,
    )
    return to


def test_the_point_of_the_key(tmp_path: Path) -> None:
    key = new_key(tmp_path / "k.pem", "EC", "-pkeyopt", "ec_paramgen_curve:P-256")
    out = tmp_path / "key.c"
    assert key_to_c.main([str(key), str(out)]) == 0
    data = bytes(int(b, 16) for b in re.findall(r"0x([0-9a-f]{2}),", out.read_text()))
    got, key_hash = data[: key_to_c.POINT], data[key_to_c.POINT :]
    der = subprocess.run(
        ["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER"],
        check=True,
        capture_output=True,
    ).stdout
    assert key_hash == hashlib.sha256(der).digest()
    text = subprocess.run(
        ["openssl", "pkey", "-in", str(key), "-noout", "-text_pub"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    want = re.search(r"pub:\s*((?:[0-9a-f]{2}[:\s]*)+)", text)
    assert want
    assert got == bytes.fromhex(re.sub(r"[:\s]", "", want[1]))


def test_another_key_gives_no_code(tmp_path: Path) -> None:
    out = tmp_path / "key.c"
    p384 = new_key(tmp_path / "p384.pem", "EC", "-pkeyopt", "ec_paramgen_curve:P-384")
    for key in (p384, new_key(tmp_path / "ed.pem", "ED25519"), tmp_path / "none.pem"):
        assert key_to_c.main([str(key), str(out)]) == USAGE
    assert key_to_c.main([]) == USAGE
    assert not out.exists()
