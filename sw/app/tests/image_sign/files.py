# SPDX-License-Identifier: Apache-2.0
"""Make firmware files with imgtool, as C arrays, for the suites image_check and image_sign.

Usage: files.py MCUBOOT_FOLDER FILE
"""

import subprocess
import sys
import tempfile
from pathlib import Path

RECORD = "0x4c4d4e4c02000100"  # hardware 2, data format 1
CODE = bytes((i * 7 + (i >> 8)) & 0xFF for i in range(40000))  # three passes of the hash


def main(mcuboot: Path, to: Path) -> None:
    ours, other = mcuboot / "root-ec-p256.pem", mcuboot / "samples/zephyr/bad-keys/bad-ec-p256.pem"
    files = {
        "good": ["--key", ours, "--custom-tlv", "0x00A0", RECORD],
        "extra": [
            "--key",
            ours,
            "--custom-tlv",
            "0x00A0",
            RECORD,
            "--custom-tlv",
            "0x00A2",
            "0x01",
        ],
        "other_key": ["--key", other, "--custom-tlv", "0x00A0", RECORD],
        "no_signature": ["--custom-tlv", "0x00A0", RECORD],
        "no_record": ["--key", ours],
        "p384": ["--key", mcuboot / "root-ec-p384.pem", "--custom-tlv", "0x00A0", RECORD],
    }
    text = "/* Made by files.py. */\n"
    with tempfile.TemporaryDirectory() as folder:
        code, signed = Path(folder) / "code.bin", Path(folder) / "signed.bin"
        code.write_bytes(CODE)
        for name, more in files.items():
            command = [
                sys.executable,
                mcuboot / "scripts/imgtool.py",
                "sign",
                "--version",
                "1.2.3+4",
            ]
            command += ["--header-size", "0x20", "--pad-header", "--slot-size", "0x1c0000"]
            command += ["--align", "4", *more, code, signed]
            subprocess.run([str(c) for c in command], check=True, capture_output=True)
            data = signed.read_bytes()
            rows = (data[i : i + 24] for i in range(0, len(data), 24))
            text += f"static const uint8_t file_{name}[] = {{\n"
            text += "".join(",".join(map(str, row)) + ",\n" for row in rows) + "};\n"
    to.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
