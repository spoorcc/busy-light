# SPDX-License-Identifier: Apache-2.0
"""Tests of check_wifi_image.py. The build itself runs in scripts/sim_target.sh."""

import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_power_budgets as budgets  # noqa: E402
import check_wifi_image as image  # noqa: E402
import product_record  # noqa: E402

DRAM_USED = 367584
DRAM_USED_C6 = 388400
OBJECTS_RAM = 4220
USAGE = 2
POLLS = 5
SERVICES = """3fc8f90c 00000014 d __z_net_socket_service_dhcpv4_server
3fcb1a6c 00000004 b __z_net_socket_service_idx_dhcpv4_server
3fc8f920 00000014 d __z_net_socket_service_resolve_svc
3fc8f934 00000028 d __z_net_socket_service_v4_svc
"""

ELF = """zephyr.elf  :
section            size         addr
.iram0.text       60200   1077411840
.dram0.dummy      62352   1070071808
.dram0.data       12688   1070134160
.dram0.bss       164768   1070274624
.text            646192   1107296256
"""


def test_dram_as_the_linker_counts_it() -> None:
    assert image.dram_used(ELF, ".dram0.dummy") == DRAM_USED


def test_the_ram_of_the_esp32c6_begins_with_the_code() -> None:
    text = ".iram0.text 85124 1082130432\n.dram0.bss 154912 1082363920\n"
    assert image.dram_used(text, image.CHIPS["ESP32C6"].ram_from) == DRAM_USED_C6


def test_static_ram_of_objects() -> None:
    text = (
        "a.obj  :\n.text.a 9 0\n.bss.x 100 0\n.data.y 20 0\n"
        "b.obj :\n.noinit.s 4096 0\n.sbss.z 4 0\n.rodata 7 0\n"
    )
    assert image.static_ram(text) == OBJECTS_RAM


def test_an_option_that_the_build_lost() -> None:
    first = "# text\nCONFIG_A=y\nCONFIG_B=4096\nCONFIG_C=y\n"
    second = 'CONFIG_B=6144\nCONFIG_C=n\nCONFIG_D="192.168.4.1"\n'
    good = 'CONFIG_A=y\nCONFIG_B=6144\n# CONFIG_C is not set\nCONFIG_D="192.168.4.1"\n'
    assert image.lost_options([first, second], good) == []
    lost = image.lost_options([first, second], "CONFIG_B=4096\nCONFIG_C=y\n")
    assert [t.split("=")[0] for t in lost] == ["CONFIG_A", "CONFIG_B", "CONFIG_C", "CONFIG_D"]


@pytest.mark.parametrize(
    ("flags", "good"),
    [("0x5 0x11", True), ("0x5 0x1", False), ("0x4 0x11", False)],
    ids=["good", "no-pull", "pin"],
)
def test_the_button(flags: str, good: bool) -> None:
    assert image.button_has_pull_up(f"button-gpios = < &gpio0 {flags} >;   /* x */", 5) is good


def test_the_button_of_the_esp32c6() -> None:
    assert image.button_has_pull_up("button-gpios = < &gpio0 0xe 0x11 >;", 14)
    assert not image.button_has_pull_up("button-gpios = < &gpio0 0x5 0x11 >;", 14)


TABLE = (ROOT / "docs/verification/power-budgets.json").read_text()


def budget_lines(chip: str) -> str:
    table = json.loads(TABLE)
    rows = budgets.expected_symbols(table, table["chips"][chip])
    return f"CONFIG_SOC_SERIES_{chip.upper()}=y\n" + "".join(
        f"CONFIG_LUMNAL_{k}={v}\n" for k, v in rows.items() if v != "n"
    )


def test_the_budgets_of_each_chip() -> None:
    c3, c6 = budget_lines("esp32c3"), budget_lines("esp32c6")
    assert image.wrong_budgets(c3, TABLE) == image.wrong_budgets(c6, TABLE) == []
    swapped = c6.replace("ESP32C6", "ESP32C3")
    assert len(image.wrong_budgets(swapped, TABLE)) == len(budgets.LEVELS)
    unlocked = c6 + "CONFIG_LUMNAL_HIGH_UNLOCKED=y\n"
    assert image.wrong_budgets(unlocked, TABLE) == ["CONFIG_LUMNAL_HIGH_UNLOCKED is y, approved n"]
    assert image.wrong_budgets("CONFIG_SOC_SERIES_ESP32S3=y\n", TABLE)


@pytest.mark.parametrize(
    ("config", "dts", "on"),
    [
        ("", 'uart0: uart@6 {\n\tstatus = "disabled";', False),
        ("", 'uart0: uart@6 {\n\tstatus = "okay";', True),
        ("CONFIG_UART_ESP32=y\n", 'uart0: uart@6 {\n\tstatus = "disabled";', True),
        ("", "", True),
    ],
)
def test_the_uart(config: str, dts: str, on: bool) -> None:
    assert image.uart_is_on(config, dts) is on


BOOT_DTS = "zephyr,code-partition = &boot_partition; /* x */\n"
BOOT_BIN = b"\xe9\x04\x02\x20" + b"x" * 96


def test_the_place_and_the_header_of_the_bootloader() -> None:
    """Both were wrong in the first build for the ESP32-C6 (2027-01-01)."""
    assert image.bad_boot_place(BOOT_BIN, BOOT_DTS) == []
    for bad in (b"", b"\xe9\x04\x02\x30", b"\x00\x04\x02\x20"):
        assert len(image.bad_boot_place(bad, BOOT_DTS)) == 1
    assert len(image.bad_boot_place(BOOT_BIN, BOOT_DTS.replace("boot_", "slot0_"))) == 1


BOOT_CONFIG = "".join(f"{k}={v}\n" for k, v in image.BOOT_NEEDS.items() if v == "y")
BOOT_CONFIG += 'CONFIG_BOOT_SIGNATURE_KEY_FILE="/k.pem"\n'
APP_CONFIG = 'CONFIG_MCUBOOT_SIGNATURE_KEY_FILE="/k.pem"\n'
BOOT_NAMES = "".join(f"403c0000 T {name}\n" for name in image.BOOT_FUNCTIONS)


def area(magic: int, records: dict[int, bytes]) -> bytes:
    body = b"".join(struct.pack("<HH", k, len(v)) + v for k, v in records.items())
    return struct.pack("<HH", magic, 4 + len(body)) + body


def signed_file(
    safe: dict[int, bytes] | None = None, rest: dict[int, bytes] | None = None
) -> bytes:
    """A file like the one of imgtool: a header of 32 bytes, 8 bytes of code, the records."""
    if safe is None:
        safe = {product_record.TYPE: product_record.record(2, 1)}
    if rest is None:
        rest = {image.SHA256: b"h" * 32, image.ECDSA: b"s" * 70}
    head = struct.pack("<IIHHI", image.MAGIC, 0, 32, 0, 8).ljust(32, b"\0")
    code = head + b"c" * 8
    return code + area(image.TLV_PROTECTED, safe) + area(image.TLV, rest)


def test_the_signed_file() -> None:
    assert image.bad_file(signed_file(), 2, 1) == []


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"x" * 100,
        signed_file()[:60],
        signed_file(safe={}),
        signed_file(safe={product_record.TYPE: product_record.record(1, 1)}),
        signed_file(safe={product_record.TYPE: product_record.record(2, 2)}),
        # outside the protected records: the signature does not cover it
        signed_file(
            safe={},
            rest={product_record.TYPE: product_record.record(2, 1), image.SHA256: b"", 0x22: b""},
        ),
        signed_file(rest={image.SHA256: b"h" * 32}),
        signed_file(rest={image.ECDSA: b"s" * 70}),
        signed_file() + b"x",
    ],
)
def test_a_bad_signed_file(data: bytes) -> None:
    assert len(image.bad_file(data, 2, 1)) == 1


def test_the_bootloader() -> None:
    assert image.bad_bootloader(BOOT_CONFIG, BOOT_NAMES, APP_CONFIG) == []
    for line in BOOT_CONFIG.splitlines():
        assert image.bad_bootloader(BOOT_CONFIG.replace(line, ""), BOOT_NAMES, APP_CONFIG), line
    more = "CONFIG_MCUBOOT_USE_TLV_ALLOW_LIST=y\n"
    assert image.bad_bootloader(BOOT_CONFIG + more, BOOT_NAMES, APP_CONFIG)
    assert image.bad_bootloader(BOOT_CONFIG, BOOT_NAMES.replace(" T ", " W "), APP_CONFIG)
    assert image.bad_bootloader(BOOT_CONFIG, BOOT_NAMES, APP_CONFIG.replace("/k", "/other"))
    assert image.bad_bootloader(BOOT_CONFIG.replace("/k.pem", ""), BOOT_NAMES, "")


def fake_build(tmp_path: Path, bss: int, extra: str = "", polls: int = 5) -> tuple[Path, str]:
    """A build folder, and tools that answer with fixed text."""
    build = tmp_path / "build"
    for part in ("web", "wifi", "net"):
        folder = build / "app/CMakeFiles/app.dir/src" / part
        folder.mkdir(parents=True)
        (folder / "a.c.obj").touch()
    boot = build / "mcuboot/zephyr"
    boot.mkdir(parents=True)
    (boot / ".config").write_text(BOOT_CONFIG)
    (boot / "zephyr.bin").write_bytes(BOOT_BIN)
    (boot / "zephyr.dts").write_text(BOOT_DTS)
    zephyr = build / "app/zephyr"
    zephyr.mkdir()
    (zephyr / ".config").write_text(
        f"CONFIG_LUMNAL_WIFI=y\nCONFIG_ZVFS_POLL_MAX={polls}\n{APP_CONFIG}"
        f"CONFIG_LUMNAL_HARDWARE=2\nCONFIG_LUMNAL_DATA_FORMAT=1\n{budget_lines('esp32c3')}"
        + "".join(f"{name}={least}\n" for name, least in image.STACKS_MIN.items())
        + "".join(f"{name}={v}\n" for name, v in image.SEND_NEEDS.items())
    )
    (zephyr / "zephyr.signed.bin").write_bytes(signed_file())
    (zephyr / "zephyr.dts").write_text("button-gpios = < &gpio0 0x5 0x11 >;\n")
    (tmp_path / "elf").write_text(ELF.replace("164768", str(bss)))
    names = "\n".join(image.NEEDED) + extra + "\n" + SERVICES + BOOT_NAMES
    (tmp_path / "x-size").write_text(
        f'#!/bin/sh\ncase "$2" in *.elf) cat "{tmp_path}/elf";; *) echo ".bss.a 40000 0";; esac\n'
    )
    (tmp_path / "x-nm").write_text(f"#!/bin/sh\necho '{names}'\n")
    for tool in ("x-size", "x-nm"):
        (tmp_path / tool).chmod(0o755)
    return build, f"{tmp_path}/x-"


def test_a_complete_check(tmp_path: Path) -> None:
    build, prefix = fake_build(tmp_path, 150000)
    conf = tmp_path / "wifi.conf"
    conf.write_text("CONFIG_LUMNAL_WIFI=y\n")
    assert image.main([str(build), prefix, str(conf)]) == 0
    assert image.main([str(build)]) == USAGE


def test_a_socket_service_that_cannot_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The default of Zephyr was 3: no DHCP server on the chip (RV-054)."""
    assert image.polls_needed(SERVICES) == POLLS
    build, prefix = fake_build(tmp_path, 150000, polls=POLLS - 1)
    conf = tmp_path / "wifi.conf"
    conf.write_text("CONFIG_LUMNAL_WIFI=y\n")
    assert image.main([str(build), prefix, str(conf)]) == 1
    assert "CONFIG_ZVFS_POLL_MAX" in capsys.readouterr().err


def test_findings(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    build, prefix = fake_build(tmp_path, 164768, "\nsim_wifi_join")
    conf = tmp_path / "wifi.conf"
    conf.write_text("CONFIG_WIFI=y\n")
    (build / "app/zephyr/zephyr.dts").write_text("")
    assert image.main([str(build), prefix, str(conf)]) == 1
    err = capsys.readouterr().err
    for text in ("CONFIG_WIFI=y", "static RAM of the image is not", "sim_wifi", "pull-up"):
        assert text in err


def test_an_image_for_the_wrong_hardware_or_chip(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    build, prefix = fake_build(tmp_path, 150000)
    conf = tmp_path / "wifi.conf"
    conf.write_text("CONFIG_LUMNAL_WIFI=y\n")
    config = build / "app/zephyr/.config"
    text = config.read_text()
    config.write_text(text.replace("HARDWARE=2", "HARDWARE=3"))
    assert image.main([str(build), prefix, str(conf)]) == 1
    assert "the hardware number is 3, not 2" in capsys.readouterr().err
    config.write_text(text.replace("SERIES_ESP32C3", "SERIES_ESP32S3"))
    assert image.main([str(build), prefix, str(conf)]) == 1
    assert "unknown chip" in capsys.readouterr().err


def test_the_files_of_the_image_have_the_options_of_the_plan() -> None:
    """Plan 39 section 4.10, and D124."""
    got: dict[str, str] = {}
    for name in ("prj", "push_check", "poll_check", "wifi_check"):
        got |= image.options((ROOT / f"sw/app/{name}.conf").read_text())
    want = {
        "CONFIG_LUMNAL_WIFI": "y",
        "CONFIG_MBEDTLS_HEAP_SIZE": "52000",  # D124 moved 8 000 bytes
        "CONFIG_ESP32_WIFI_ENABLE_WPA3_SAE": "y",
        "CONFIG_PSA_WANT_ALG_PBKDF2_HMAC": "y",
        "CONFIG_NET_HOSTNAME_DYNAMIC": "y",
        "CONFIG_WIFI_STA_AUTO_DHCPV4": "n",
        "CONFIG_NET_DHCPV4_SERVER_OPTION_DNS_ADDRESS": '"192.168.4.1"',
        "CONFIG_NET_DHCPV4_SERVER_ADDR_COUNT": "1",
        "CONFIG_NET_DHCPV4_OPTION_NTP_SERVER": "y",
        "CONFIG_NET_MAX_CONTEXTS": "10",
        "CONFIG_NET_MAX_CONN": "10",
        "CONFIG_ZVFS_POLL_MAX": "8",
        # without them the server closes each connection before it reads (a board, 2026-12-30)
        "CONFIG_NET_CONTEXT_RCVTIMEO": "y",
        "CONFIG_NET_CONTEXT_SNDTIMEO": "y",
        "CONFIG_LOG_PRINTK": "n",
    }
    assert {k: got.get(k) for k in want} == want


def test_stacks_that_were_too_small_on_a_board() -> None:
    """RISK-072: the log thread used 772 bytes, and the DHCP offer to a phone more than 1024."""
    good = "".join(f"{name}={least}\n" for name, least in image.STACKS_MIN.items())
    assert image.small_stacks(good) == []
    assert len(image.small_stacks("")) == len(image.STACKS_MIN)
    for name, default in (
        ("CONFIG_LOG_PROCESS_THREAD_STACK_SIZE", 768),
        ("CONFIG_SYSTEM_WORKQUEUE_STACK_SIZE", 1024),
        ("CONFIG_NET_SOCKETS_SERVICE_STACK_SIZE", 2400),
    ):
        findings = image.small_stacks(good + f"{name}={default}\n")
        assert len(findings) == 1
        assert name in findings[0]


def test_wifi_buffers_that_held_the_answers_of_a_board() -> None:
    """RISK-072: 8 send buffers without groups of frames, and each correction alone."""
    good = "".join(f"{name}={v}\n" for name, v in image.SEND_NEEDS.items())
    assert image.weak_sending(good) == []
    for name, bad in (
        ("CONFIG_ESP32_WIFI_DYNAMIC_TX_BUFFER_NUM", "8"),
        ("CONFIG_ESP32_WIFI_AMPDU_TX_ENABLED", "n"),
        ("CONFIG_ESP32_WIFI_AMPDU_RX_ENABLED", "n"),
    ):
        assert image.weak_sending(good + f"{name}={bad}\n") == [
            f"{name} is not {image.SEND_NEEDS[name]}"
        ]
    assert len(image.weak_sending("")) == len(image.SEND_NEEDS)
