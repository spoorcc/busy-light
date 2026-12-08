# SPDX-License-Identifier: Apache-2.0
"""Order marking and identity fields of the package (plan 21 S3; HW-024 (2), TC-221)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import fab_package as fp

REVISION = {
    "text": "8bc0055-dirty",
    "commit": "8bc0055" + "0" * 33,
    "describe": "8bc0055-dirty",
    "tag_signature": "no tag",
}


def package(tmp_path: Path, gerbers: bool = True) -> Path:
    out = tmp_path / "pkg"
    out.mkdir()
    (out / "bom.csv").write_text("x\n", encoding="utf-8")
    (out / "stamped_busy_light.kicad_pcb").write_text("(kicad_pcb)\n", encoding="utf-8")
    if gerbers:
        with zipfile.ZipFile(out / fp.GERBERS, "w") as zf:
            zf.writestr("a.gbr", "G04*")
    return out


def test_manifest_carries_the_identity_fields(tmp_path: Path) -> None:
    out = package(tmp_path)
    doc = fp.manifest(
        out, revision=REVISION, orderable=False, reasons=["dirty tree"], tools={}, inputs={}
    )
    assert doc["hw_revision"] == "8bc0055-dirty"
    assert doc["commit"] == REVISION["commit"]
    assert doc["git_describe"] == "8bc0055-dirty"
    assert doc["orderable"] is False
    assert doc["not_orderable_reasons"] == ["dirty tree"]
    assert doc["tag_signature"] == "no tag"
    files = doc["files"]
    assert isinstance(files, dict)
    assert "stamped_busy_light.kicad_pcb" in files  # the ordered board is hashed with the package


def test_package_has_no_subfolder(tmp_path: Path) -> None:
    """The publish job uploads fab-package/*, which takes files only (RV-030 readiness B4)."""
    out = package(tmp_path)
    assert all(p.is_file() for p in out.iterdir())


def test_not_for_order_marks_the_package_and_the_archive(tmp_path: Path) -> None:
    out = package(tmp_path)
    fp.not_for_order(out, ["not a release build", "dirty tree"])
    text = (out / fp.NOT_FOR_ORDER).read_text(encoding="utf-8")
    assert "not a release build" in text
    assert "dirty tree" in text
    assert not (out / fp.GERBERS).exists()
    with zipfile.ZipFile(out / fp.GERBERS_NOT_FOR_ORDER) as zf:
        assert zf.read(fp.NOT_FOR_ORDER).decode() == text
        assert "a.gbr" in zf.namelist()


def test_not_for_order_without_gerbers_writes_only_the_text(tmp_path: Path) -> None:
    out = package(tmp_path, gerbers=False)
    fp.not_for_order(out, ["kikit panelize blocked"])
    assert (out / fp.NOT_FOR_ORDER).is_file()
    assert not (out / fp.GERBERS_NOT_FOR_ORDER).exists()


def test_an_orderable_package_is_not_marked(tmp_path: Path) -> None:
    out = package(tmp_path)
    rev = tmp_path / "rev.json"
    rev.write_text(json.dumps({**REVISION, "text": "hw-1.0.0"}), encoding="utf-8")
    code = fp.main(["manifest", str(out), "--revision", str(rev), "--orderable", "yes"])
    assert code == 0
    doc = json.loads((out / fp.MANIFEST).read_text(encoding="utf-8"))
    assert doc["orderable"] is True
    assert doc["hw_revision"] == "hw-1.0.0"
    assert not (out / fp.NOT_FOR_ORDER).exists()
    assert (out / fp.GERBERS).exists()
