# SPDX-License-Identifier: Apache-2.0
"""Makes the certificates of the poll_cert suite with openssl, as arrays in a C header."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

EC = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes"]
CA = ["-addext", "basicConstraints=critical,CA:TRUE"]
NOT_CA = ["-addext", "basicConstraints=critical,CA:FALSE"]
LONG = "A company with a name that is much longer than the page shows it"
SELF_SIGNED = {
    "authority": ("/C=NL/O=Example Company/CN=Example CA", CA),
    "self_signed": ("/CN=ci.example.com", NOT_CA),
    "no_common_name": ("/C=NL/O=Example Company", CA),
    "odd_name": ('/CN=a"b\\\\c<\u00e9>', CA),
    "long_name": (f"/CN={LONG}", CA),
    "no_name": ("/", CA),
    "huge_subject": ("".join(f"/OU={LONG[:60]}{i}" for i in range(6)), CA),
}


def openssl(*args: str | Path) -> None:
    subprocess.run(["openssl", *map(str, args)], check=True, capture_output=True)


def main(target: Path) -> None:
    lines = ["/* made by make_certs.py */"]
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        for cert, (subject, extra) in SELF_SIGNED.items():
            openssl("req", "-x509", *EC, "-utf8", "-subj", subject, "-days", "3650", *extra,
                    "-keyout", tmp / f"{cert}.key", "-out", tmp / f"{cert}.pem")  # fmt: skip
        openssl("req", *EC, "-subj", "/CN=ci.example.com", "-keyout", tmp / "l.key", "-out",
                tmp / "l.csr")  # fmt: skip
        openssl("x509", "-req", "-in", tmp / "l.csr", "-CA", tmp / "authority.pem", "-CAkey",
                tmp / "authority.key", "-CAcreateserial", "-days", "90", "-out",
                tmp / "leaf.pem")  # fmt: skip
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=rsa", "-days", "90",
                "-keyout", tmp / "r.key", "-out", tmp / "rsa_2048.pem")  # fmt: skip
        for cert in [*SELF_SIGNED, "leaf", "rsa_2048"]:
            der = tmp / f"{cert}.der"
            openssl("x509", "-in", tmp / f"{cert}.pem", "-outform", "DER", "-out", der)
            data = ", ".join(f"0x{b:02x}" for b in der.read_bytes())
            lines.append(f"static const uint8_t {cert}[] = {{{data}}};")
            end = subprocess.run(
                ["openssl", "x509", "-in", tmp / f"{cert}.pem", "-noout", "-enddate"]
                + ["-dateopt", "iso_8601"],
                check=True, capture_output=True, text=True,
            ).stdout  # fmt: skip
            lines.append(f'#define {cert.upper()}_UNTIL "{end.split("=")[1][:10]}"')
    target.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
