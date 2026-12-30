#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the ESP32-C3 image with Wi-Fi: its size, its options and its button (plan 39 6.3).

The limits are those of plan 39 section 4.10. They are about static RAM only. What the radio and TLS
take while they run can only be measured on a board.

Usage: check_wifi_image.py BUILD BINUTILS_PREFIX CONF...    Exit: 0, 1 with findings, or 2.
"""

import re
import subprocess
import sys
from pathlib import Path

PARTS_MAX = 40960  # src/web, src/wifi and src/net together
DRAM_MAX = 364000  # the complete image, of 378 640
FLASH_MAX = 1376256  # 75 % of a slot (SYS-026)
# RISK-072, both seen on a board (2026-12-30). The defaults are 768, 1024 and 2400.
STACKS_MIN = {
    "CONFIG_LOG_PROCESS_THREAD_STACK_SIZE": 1024,  # it used 772
    "CONFIG_SYSTEM_WORKQUEUE_STACK_SIZE": 2048,  # the DHCP offer to a phone went over 1024
    "CONFIG_NET_SOCKETS_SERVICE_STACK_SIZE": 4096,  # the DHCP server went over 2400
}
# RISK-072: with less than this the Wi-Fi library held what the board sent, for up to a minute
# (2026-12-30). One of the two is not enough while the radio saves power.
SEND_NEEDS = {
    "CONFIG_ESP32_WIFI_DYNAMIC_TX_BUFFER_NUM": "32",
    "CONFIG_ESP32_WIFI_AMPDU_TX_ENABLED": "y",
    "CONFIG_ESP32_WIFI_AMPDU_RX_ENABLED": "y",
}
POLL_EVENT = 20  # struct net_socket_service_event of Zephyr v4.5.0
ARGUMENTS = 3  # at least: one file with options
RAM_SECTION = re.compile(r"\.(s?bss|s?data|noinit)")
SIMULATION = ("sim_state", "sim_panel", "sim_wifi", "wifi_port_sim", "led_driver_sim")
NEEDED = ("wifi_port_get", "wifi_radio_stop", "wifi_thread_start", "web_api_route")


def options(text: str) -> dict[str, str]:
    """The options of a configuration file. The last line of a name counts."""
    return dict(re.findall(r"^(CONFIG_\w+)=(.*)$", text, re.MULTILINE))


def lost_options(confs: list[str], result: str) -> list[str]:
    """What the files ask for and the build does not have. Zephyr gives no error for each case."""
    wanted: dict[str, str] = {}
    for conf in confs:
        wanted |= options(conf)
    got = options(result)
    return [
        f"{k}={v}, but the image has {got.get(k, 'n')}"
        for k, v in wanted.items()
        if got.get(k, "n") != v
    ]


def sections(size_output: str) -> list[tuple[str, int, int]]:
    """Name, size and address of each section of `size -A`, of one or more files."""
    rows = re.findall(r"^(\S+)\s+(\d+)\s+(\d+)\s*$", size_output, re.MULTILINE)
    return [(name, int(size), int(address)) for name, size, address in rows]


def static_ram(size_output: str) -> int:
    """The RAM of object files."""
    return sum(size for name, size, _ in sections(size_output) if RAM_SECTION.match(name))


def dram_used(size_output: str) -> int:
    """The data RAM of the image, with the code in RAM, as the linker counts it."""
    by_name = {name: (size, address) for name, size, address in sections(size_output)}
    size, address = by_name[".dram0.bss"]
    return address + size - by_name[".dram0.dummy"][1]


def polls_needed(symbols: str) -> int:
    """What the socket service of Zephyr must wait for: the sockets of each service and its own.

    With a smaller CONFIG_ZVFS_POLL_MAX its thread ends at the start, and Zephyr tells it only in
    the log. Then there is no DHCP server, and nobody can set the device up.
    """
    rows = re.findall(r"^\w+ (\w+) \w __z_net_socket_service_(?!idx_)\w+$", symbols, re.MULTILINE)
    return 1 + sum(int(size, 16) for size in rows) // POLL_EVENT


def button_has_pull_up(dts: str) -> bool:
    """HW-007: the button has no resistor on the board. 0x10 is GPIO_PULL_UP."""
    flags = re.search(r"button-gpios = < &gpio0 0x5 (0x[0-9a-f]+) >", dts)
    return flags is not None and (int(flags[1], 16) & 0x10) != 0


def small_stacks(config: str) -> list[str]:
    """The image has no guard for the stacks, so an overflow damages the data below the stack."""
    got = options(config)
    return [
        f"{name} is below {least}"
        for name, least in STACKS_MIN.items()
        if int(got.get(name, "0")) < least
    ]


def weak_sending(config: str) -> list[str]:
    """These values stopped the answers of the board after some minutes of load."""
    got = options(config)
    return [f"{name} is not {v}" for name, v in SEND_NEEDS.items() if got.get(name) != v]


def run(*command: str) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def check(build: Path, prefix: str, confs: list[Path]) -> list[str]:
    zephyr = build / "zephyr"
    elf = str(zephyr / "zephyr.elf")
    config = (zephyr / ".config").read_text()
    findings = lost_options([c.read_text() for c in confs], config)
    objects = [
        str(o)
        for part in ("web", "wifi", "net")
        for o in sorted((build / "CMakeFiles/app.dir/src" / part).glob("*.obj"))
    ]
    sizes = {
        "static RAM of src/web, src/wifi and src/net": (
            static_ram(run(f"{prefix}size", "-A", *objects)),
            PARTS_MAX,
        ),
        "static RAM of the image": (dram_used(run(f"{prefix}size", "-A", elf)), DRAM_MAX),
        "flash of the image": ((zephyr / "zephyr.bin").stat().st_size, FLASH_MAX),
    }
    for what, (size, limit) in sizes.items():
        print(f"wifi image: {what}: {size} of {limit} bytes")
        if not 0 < size <= limit:
            findings.append(f"{what} is not in its limit")
    symbols = run(f"{prefix}nm", "-S", elf)
    findings += [f"code of the simulation: {s}" for s in SIMULATION if s in symbols]
    findings += [f"not in the image: {s}" for s in NEEDED if s not in symbols]
    needed = polls_needed(symbols)
    polls = int(options(config).get("CONFIG_ZVFS_POLL_MAX", "0"))
    print(f"wifi image: the socket service waits for {needed} sockets of {polls}")
    if needed > polls:
        findings.append("the socket service cannot start: CONFIG_ZVFS_POLL_MAX")
    findings += small_stacks(config)
    findings += weak_sending(config)
    if not button_has_pull_up((zephyr / "zephyr.dts").read_text()):
        findings.append("the pin of the button has no pull-up")
    return findings


def main(args: list[str]) -> int:
    if len(args) < ARGUMENTS:
        print(__doc__, file=sys.stderr)
        return 2
    findings = check(Path(args[0]), args[1], [Path(a) for a in args[2:]])
    for f in findings:
        print(f"wifi image: {f}", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
