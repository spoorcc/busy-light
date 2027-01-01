# SPDX-License-Identifier: Apache-2.0
"""Tests of check_firmware_options.py. scripts/sim_target.sh runs it on the images."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_firmware_options as options  # noqa: E402

GOOD = 'CONFIG_BOARD="esp32c3_devkitm"\n# CONFIG_SHELL is not set\nCONFIG_SHELL_STACK_SIZE=2048\n'
GOOD += "".join(f"{option}=y\n" for option in options.REQUIRED)
USAGE = 2


def test_a_good_and_a_bad_image(tmp_path: Path) -> None:
    good, bad = tmp_path / "good", tmp_path / "bad"
    good.write_text(GOOD, encoding="utf-8")
    assert options.main([str(good)]) == 0
    for option in options.FORBIDDEN:
        bad.write_text(f"{GOOD}{option}=y\n", encoding="utf-8")
        assert options.main([str(good), str(bad)]) == 1
    for option in options.REQUIRED:
        bad.write_text(GOOD.replace(f"{option}=y", f"# {option} is not set"), encoding="utf-8")
        assert options.main([str(bad)]) == 1


def test_it_needs_the_result_of_a_build(tmp_path: Path) -> None:
    part = tmp_path / "prj.conf"
    part.write_text("CONFIG_LOG=y\n", encoding="utf-8")
    assert options.main([str(part)]) == USAGE
    assert options.main([]) == USAGE


def test_the_images_are_checked() -> None:
    script = (ROOT / "scripts" / "sim_target.sh").read_text(encoding="utf-8")
    assert "check_firmware_options.py build-c3{,-push,-poll,-wifi/app}/zephyr/.config" in script
    assert "check_firmware_options.py build-c6{,-wifi/app}/zephyr/.config" in script


def test_an_image_with_tls_needs_its_mechanisms() -> None:
    tls = GOOD + "CONFIG_NET_SOCKETS_SOCKOPT_TLS=y\nCONFIG_LUMNAL_POLL=y\n"
    assert len(options.findings(tls)) == len(options.REQUIRED_TLS)
    tls += "".join(f"{option}=y\n" for option in options.REQUIRED_TLS)
    assert options.findings(tls) == []
