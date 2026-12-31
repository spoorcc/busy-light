# SPDX-License-Identifier: Apache-2.0
"""Tests of check_update_key.py (plan 40 U8, TC-406)."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_update_key as check  # noqa: E402

MCUBOOT = ROOT / "bootloader" / "mcuboot"
PUBLISHED, CANNOT_CHECK = 1, 2
KINDS = {"ec": ["EC", "-pkeyopt", "ec_paramgen_curve:P-256"], "ed": ["ED25519"]}


def new_key(to: Path, kind: str = "ec") -> Path:
    command = ["openssl", "genpkey", "-algorithm", *KINDS[kind], "-out", str(to)]
    subprocess.run(command, check=True, capture_output=True)
    return to


@pytest.fixture
def published(tmp_path: Path) -> Path:
    folder = tmp_path / "mcuboot"
    (folder / "deep").mkdir(parents=True)
    new_key(folder / "root-ec-p256.pem")
    new_key(folder / "deep" / "root-ed25519.pem", "ed")
    (folder / "not-a-key.pem").write_text("no key\n")
    return folder


@pytest.mark.parametrize("name", ["root-ec-p256.pem", "deep/root-ed25519.pem"])
def test_a_published_key_fails_also_with_another_name(
    published: Path, tmp_path: Path, name: str
) -> None:
    copy = tmp_path / "our-key.pem"
    shutil.copy(published / name, copy)
    assert check.main([str(copy), str(published)]) == PUBLISHED


def test_the_public_part_alone_is_enough(published: Path, tmp_path: Path) -> None:
    public = tmp_path / "public.pem"
    source = str(published / "root-ec-p256.pem")
    subprocess.run(["openssl", "pkey", "-in", source, "-pubout", "-out", str(public)], check=True)
    assert check.main([str(public), str(published)]) == PUBLISHED


def test_a_new_key_passes(published: Path, tmp_path: Path) -> None:
    assert check.main([str(new_key(tmp_path / "new.pem")), str(published)]) == 0


def test_without_a_key_or_a_list_it_does_not_pass(published: Path, tmp_path: Path) -> None:
    key = new_key(tmp_path / "new.pem")
    (tmp_path / "empty").mkdir()
    assert check.main([str(tmp_path / "none.pem"), str(published)]) == CANNOT_CHECK
    assert check.main([str(published / "not-a-key.pem"), str(published)]) == CANNOT_CHECK
    assert check.main([str(key), str(tmp_path / "empty")]) == CANNOT_CHECK
    assert check.main([str(key)]) == CANNOT_CHECK


@pytest.mark.skipif(not MCUBOOT.is_dir(), reason="needs the west workspace")
def test_each_root_key_of_mcuboot_fails(tmp_path: Path) -> None:
    keys = sorted(MCUBOOT.glob("root-*.pem"))
    assert keys
    for key in keys:
        assert check.main([str(key), str(MCUBOOT)]) == PUBLISHED, key.name
    assert check.main([str(new_key(tmp_path / "new.pem")), str(MCUBOOT)]) == 0
