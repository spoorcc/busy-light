#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Refuse options that open the device or weaken its keys (SYS-013, SYS-016, SYS-034), and expect
the checks of the stacks (SW-037) and the mechanisms of TLS (SW-038).

Use the .config of a build: it also has the options that Zephyr or a board switches on.

Usage: check_firmware_options.py CONFIG...    Exit: 0, 1 with findings, or 2.
"""

import re
import sys
from pathlib import Path

FORBIDDEN = {
    "CONFIG_SHELL": "commands without a login",
    "CONFIG_GDBSTUB": "a debugger can read all memory",
    "CONFIG_TEST_RANDOM_GENERATOR": "random numbers that can be guessed",
    "CONFIG_TIMER_RANDOM_GENERATOR": "random numbers that can be guessed",
    "CONFIG_ZTEST": "test code",
    "CONFIG_LOG_BACKEND_NET": "the log leaves the device",
    "CONFIG_MCUMGR_TRANSPORT_UDP": "a new image without a login",
}

REQUIRED = {
    "CONFIG_LUMNAL_STACK_GUARD": "the stack guard in hardware",
    "CONFIG_CUSTOM_STACK_GUARD": "the stack guard in hardware",
    "CONFIG_STACK_CANARIES": "the mark behind a local buffer",
    "CONFIG_STACK_CANARIES_TLS": "the mark behind a local buffer, for each thread",
    "CONFIG_STACK_SENTINEL": "the mark at the end of a stack",
}


# Only for an image with TLS.
REQUIRED_TLS = {
    "CONFIG_MBEDTLS_SSL_PROTO_TLS1_3": "the recommended version of TLS",
    "CONFIG_MBEDTLS_SSL_EXTENDED_MASTER_SECRET": "TLS 1.2 is only permitted with it",
    "CONFIG_MBEDTLS_X509_RSASSA_PSS_SUPPORT": "TLS 1.3 with a server that has an RSA key",
}


def findings(text: str) -> list[str]:
    on = set(re.findall(r"^(CONFIG_\w+)=y\s*$", text, re.MULTILINE))
    required = REQUIRED | (
        REQUIRED_TLS if {"CONFIG_NET_SOCKETS_SOCKOPT_TLS", "CONFIG_LUMNAL_POLL"} <= on else {}
    )
    return [f"{option}: {why}" for option, why in FORBIDDEN.items() if option in on] + [
        f"{option} is off: {why}" for option, why in required.items() if option not in on
    ]


def main(arguments: list[str]) -> int:
    if not arguments:
        print(__doc__, file=sys.stderr)
        return 2
    bad = 0
    for name in arguments:
        text = Path(name).read_text(encoding="utf-8")
        if "CONFIG_BOARD=" not in text:
            print(f"{name}: not the .config of a build", file=sys.stderr)
            return 2
        found = findings(text)
        bad += len(found)
        for line in found:
            print(f"{name}: {line}")
    print(f"firmware options: {len(arguments)} images, {bad} findings")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
