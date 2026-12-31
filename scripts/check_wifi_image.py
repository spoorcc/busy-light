#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the ESP32-C3 image with Wi-Fi (plan 39 6.3) and its bootloader (plan 40): size, options,
the signed file and the button.

The limits are those of plan 39 section 4.10 and plan 40 C2. They are about static RAM only. What
the radio and TLS take while they run can only be measured on a board. BUILD is from --sysbuild.

Usage: check_wifi_image.py BUILD BINUTILS_PREFIX CONF...    Exit: 0, 1 with findings, or 2.
"""

import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import product_record  # noqa: E402

PARTS_MAX = 40960  # src/web, src/wifi and src/net together
DRAM_MAX = 356000  # the complete image, of 360 208: the bootloader has the rest until the start
FLASH_MAX = 1376256  # the signed file: 75 % of a slot (SYS-026)
BOOT_MAX = 65536
BOOT_NEEDS = {
    "CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256": "y",
    "CONFIG_BOOT_SWAP_USING_OFFSET": "y",
    "CONFIG_BOOT_VALIDATE_SLOT0": "y",
    "CONFIG_MCUBOOT_USE_TLV_ALLOW_LIST": "n",  # a later file can have a second signature (ADR-0052)
}
BOOT_FUNCTIONS = ("mcuboot_watchdog_setup", "mcuboot_watchdog_feed")  # those of MCUboot are weak
MAGIC, TLV, TLV_PROTECTED = 0x96F3B83D, 0x6907, 0x6908
SHA256, ECDSA = 0x10, 0x22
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


def tlvs(data: bytes, at: int, magic: int) -> tuple[dict[int, bytes], int]:
    """The records of one area of a signed file, and where the area ends."""
    found, size = struct.unpack_from("<HH", data, at)
    if found != magic:
        raise ValueError(f"no records at {at}")
    end, at, records = at + size, at + 4, {}
    while at < end:
        kind, length = struct.unpack_from("<HH", data, at)
        records[kind] = data[at + 4 : at + 4 + length]
        at += 4 + length
    return records, end


def bad_file(data: bytes, hardware: int, data_format: int) -> list[str]:
    """The signed file: its product record is under the signature, and nothing comes after it."""
    try:
        magic, _, header, _, size = struct.unpack_from("<IIHHI", data)
        if magic != MAGIC:
            return ["the signed file is not one of MCUboot"]
        safe, end = tlvs(data, header + size, TLV_PROTECTED)
        rest, end = tlvs(data, end, TLV)
    except (struct.error, ValueError) as error:
        return [f"the signed file is damaged or has no protected records: {error}"]
    checks = {
        "the product record is wrong": safe.get(product_record.TYPE)
        == product_record.record(hardware, data_format),
        "the signed file has no hash or no signature": {SHA256, ECDSA} <= rest.keys(),
        "the signed file has data after the records": end == len(data),
    }
    return [what for what, good in checks.items() if not good]


def bad_bootloader(config: str, symbols: str, app_config: str) -> list[str]:
    got, app = options(config), options(app_config)
    findings = [
        f"bootloader: {k} is not {v}" for k, v in BOOT_NEEDS.items() if got.get(k, "n") != v
    ]
    findings += [
        f"bootloader: no own {name}" for name in BOOT_FUNCTIONS if f" T {name}\n" not in symbols
    ]
    key = got.get("CONFIG_BOOT_SIGNATURE_KEY_FILE", "")
    if not key.strip('"') or key != app.get("CONFIG_MCUBOOT_SIGNATURE_KEY_FILE"):
        findings.append("the bootloader and the file do not have the same key")
    return findings


def run(*command: str) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def check(build: Path, prefix: str, confs: list[Path]) -> list[str]:
    app, boot = build / "app", build / "mcuboot" / "zephyr"
    zephyr = app / "zephyr"
    signed = zephyr / "zephyr.signed.bin"
    elf = str(zephyr / "zephyr.elf")
    config = (zephyr / ".config").read_text()
    findings = lost_options([c.read_text() for c in confs], config)
    objects = [
        str(o)
        for part in ("web", "wifi", "net")
        for o in sorted((app / "CMakeFiles/app.dir/src" / part).glob("*.obj"))
    ]
    sizes = {
        "static RAM of src/web, src/wifi and src/net": (
            static_ram(run(f"{prefix}size", "-A", *objects)),
            PARTS_MAX,
        ),
        "static RAM of the image": (dram_used(run(f"{prefix}size", "-A", elf)), DRAM_MAX),
        "signed file": (signed.stat().st_size, FLASH_MAX),
        "bootloader": ((boot / "zephyr.bin").stat().st_size, BOOT_MAX),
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
    product = [int(options(config)[f"CONFIG_LUMNAL_{n}"]) for n in ("HARDWARE", "DATA_FORMAT")]
    findings += bad_file(signed.read_bytes(), *product)
    findings += bad_bootloader(
        (boot / ".config").read_text(), run(f"{prefix}nm", str(boot / "zephyr.elf")), config
    )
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
