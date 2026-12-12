# SPDX-License-Identifier: Apache-2.0
"""scripts/fab_identity.py (plan 21 S3; HW-024 (2), TC-221).

The revision tests run in a synthetic git repository with its own identity and an empty global
config (no developer `tag.gpgSign`; the CI container runs as root without a git identity). The
stamp tests copy the stored board folder into such a repository and need pcbnew.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import fab_identity as F

ROOT = Path(__file__).resolve().parents[2]
BOARD_DIR = ROOT / "hw" / "kicad" / "board"
BOARD = "hw/kicad/board/busy_light.kicad_pcb"

try:
    import pcbnew  # type: ignore[import-not-found,import-untyped,unused-ignore]
except ImportError:  # pragma: no cover
    pcbnew = None


class Repo:
    def __init__(self, path: Path, board_files: bool = False) -> None:
        self.path = path
        path.mkdir(parents=True)
        self.cfg = path.parent / "gitconfig"
        self.cfg.write_text("", encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "tag.gpgSign", "false")
        board = path / "hw" / "kicad" / "board"
        board.mkdir(parents=True)
        if board_files:
            for f in BOARD_DIR.iterdir():
                if f.is_file() and not f.name.endswith(".kicad_prl"):
                    shutil.copy2(f, board / f.name)
            shutil.copytree(BOARD_DIR / "CUSTOM.pretty", board / "CUSTOM.pretty")
        else:
            (board / "busy_light.kicad_pcb").write_text("(kicad_pcb)\n", encoding="utf-8")
        (path / ".gitignore").write_text("*.kicad_prl\nignored/\n", encoding="utf-8")
        self.commit("board")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def git(self, *args: str) -> str:
        env = {**os.environ, "GIT_CONFIG_GLOBAL": str(self.cfg), "GIT_CONFIG_NOSYSTEM": "1"}
        res = subprocess.run(
            ["git", "-C", str(self.path), *args],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        return res.stdout.strip()

    def commit(self, msg: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)

    def release(self, tag: str, annotated: bool = True, record: bool = True) -> None:
        if record:
            rec = self.path / "docs" / "verification" / "releases" / f"{tag}.md"
            rec.parent.mkdir(parents=True, exist_ok=True)
            rec.write_text(f"# {tag}\n", encoding="utf-8")
            self.commit(f"release record {tag}")
            self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        if annotated:
            self.git("tag", "-a", tag, "-m", tag)
        else:
            self.git("tag", tag)

    def revision(self, release_tag: str | None = None, board: str = BOARD) -> F.Revision:
        old = os.environ.get("GIT_CONFIG_GLOBAL")
        os.environ["GIT_CONFIG_GLOBAL"] = str(self.cfg)
        try:
            return F.revision(self.path, self.path / board, release_tag)
        finally:
            if old is None:
                del os.environ["GIT_CONFIG_GLOBAL"]
            else:
                os.environ["GIT_CONFIG_GLOBAL"] = old


class RevisionCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self._tmp.name) / "repo")

    def tearDown(self) -> None:
        self._tmp.cleanup()


class RevisionTests(RevisionCase):
    def test_a_clean_annotated_release_on_main_is_orderable(self) -> None:
        self.repo.release("hw-1.0.0")
        rev = self.repo.revision("hw-1.0.0")
        self.assertEqual(rev.text, "hw-1.0.0")
        self.assertTrue(rev.release_ok, rev.reasons)
        self.assertEqual(rev.tag_signature, "unsigned")

    def test_without_a_release_tag_the_package_is_not_orderable(self) -> None:
        self.repo.release("hw-1.0.0")
        rev = self.repo.revision(None)
        self.assertEqual(rev.text, "hw-1.0.0")
        self.assertFalse(rev.release_ok)
        self.assertIn("not a release build", " ".join(rev.reasons))

    def test_a_different_release_tag_is_named(self) -> None:
        self.repo.release("hw-1.0.0")
        rev = self.repo.revision("hw-1.0.1")
        self.assertIn("not the tag on HEAD", " ".join(rev.reasons))

    def test_a_lightweight_tag_is_not_orderable(self) -> None:
        self.repo.release("hw-1.0.0", annotated=False)
        rev = self.repo.revision("hw-1.0.0")
        self.assertIn("not an annotated tag", " ".join(rev.reasons))

    def test_a_release_without_a_record_is_not_orderable(self) -> None:
        self.repo.release("hw-1.0.0", record=False)
        rev = self.repo.revision("hw-1.0.0")
        self.assertIn("no release record", " ".join(rev.reasons))

    def test_a_commit_not_on_main_is_not_orderable(self) -> None:
        self.repo.release("hw-1.0.0")
        self.repo.git("update-ref", "refs/remotes/origin/main", "HEAD~1")
        rev = self.repo.revision("hw-1.0.0")
        self.assertIn("not on origin/main", " ".join(rev.reasons))

    def test_an_rc_tag_beside_a_valid_tag_is_ignored(self) -> None:
        self.repo.release("hw-1.0.0")
        self.repo.git("tag", "-a", "hw-1.0.0-rc1", "-m", "rc")
        self.assertEqual(self.repo.revision("hw-1.0.0").tag, "hw-1.0.0")

    def test_two_valid_tags_cannot_run(self) -> None:
        self.repo.release("hw-1.0.0")
        self.repo.git("tag", "-a", "hw-1.0.1", "-m", "x")
        with self.assertRaises(F.CannotRun):
            self.repo.revision("hw-1.0.0")

    def test_tags_with_long_fields_are_ignored(self) -> None:
        self.repo.release("hw-100.0.0")
        self.assertIsNone(self.repo.revision().tag)

    def test_untracked_files_outside_the_board_folder_keep_the_tree_clean(self) -> None:
        self.repo.release("hw-1.0.0")
        (self.repo.path / "fab-package").mkdir()
        (self.repo.path / "fab-package" / "x.txt").write_text("x", encoding="utf-8")
        rev = self.repo.revision("hw-1.0.0")
        self.assertFalse(rev.dirty)
        self.assertTrue(rev.release_ok, rev.reasons)

    def test_an_untracked_file_in_the_board_folder_makes_it_dirty(self) -> None:
        (self.repo.path / "hw" / "kicad" / "board" / "extra.txt").write_text("x", encoding="utf-8")
        rev = self.repo.revision()
        self.assertTrue(rev.dirty)
        self.assertTrue(rev.text.endswith("-dirty"))

    def test_the_kicad_view_settings_file_does_not_count(self) -> None:
        prl = self.repo.path / "hw" / "kicad" / "board" / "busy_light.kicad_prl"
        prl.write_text("{}", encoding="utf-8")
        self.assertFalse(self.repo.revision().dirty)

    def test_a_tracked_change_anywhere_is_dirty_and_shows_the_short_commit(self) -> None:
        self.repo.release("hw-1.0.0")
        (self.repo.path / "docs" / "verification" / "releases" / "hw-1.0.0.md").write_text(
            "changed", encoding="utf-8"
        )
        rev = self.repo.revision("hw-1.0.0")
        self.assertEqual(rev.text, rev.commit[:7] + "-dirty")
        self.assertFalse(rev.release_ok)

    def test_an_untagged_build_shows_seven_characters(self) -> None:
        rev = self.repo.revision()
        self.assertEqual(rev.text, rev.commit[:7])
        self.assertEqual(len(rev.text), 7)
        self.assertEqual(rev.tag_signature, "no tag")

    def test_another_board_path_is_never_a_release(self) -> None:
        self.repo.release("hw-1.0.0")
        other = self.repo.path / "ignored" / "busy_light.kicad_pcb"
        other.parent.mkdir()
        other.write_text("(kicad_pcb)\n", encoding="utf-8")
        rev = self.repo.revision("hw-1.0.0", board="ignored/busy_light.kicad_pcb")
        self.assertFalse(rev.board_ok)
        self.assertFalse(rev.release_ok)
        # the board lies in an ignored folder: its folder is not clean, so the text is the commit
        # with -dirty
        self.assertEqual(rev.text, rev.commit[:7] + "-dirty")

    def test_not_a_repository_cannot_run(self) -> None:
        with self.assertRaises(F.CannotRun):
            F.revision(Path(self._tmp.name), Path(self._tmp.name) / "b.kicad_pcb", None)

    def test_a_signed_tag_without_gpg_is_not_checked(self) -> None:
        commit = self.repo.git("rev-parse", "HEAD")
        body = (
            f"object {commit}\ntype commit\ntag hw-2.0.0\n"
            "tagger Test <test@example.invalid> 0 +0000\n\n"
            "x\n-----BEGIN PGP SIGNATURE-----\n\nAAAA\n-----END PGP SIGNATURE-----\n"
        )
        env = {**os.environ, "GIT_CONFIG_GLOBAL": str(self.repo.cfg)}
        sha = subprocess.run(
            ["git", "-C", str(self.repo.path), "mktag"],
            input=body,
            capture_output=True,
            text=True,
            env=env,
            check=True,
        ).stdout.strip()
        self.repo.git("update-ref", "refs/tags/hw-2.0.0", sha)
        self.repo.git("config", "gpg.program", "/nonexistent/gpg")
        self.assertEqual(self.repo.revision().tag_signature, "not checked")


class PanelAndParity(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.layout = self.dir / "panel.json"
        self.layout.write_text(json.dumps({"layout": {"rows": 1, "cols": 2}}), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def panel(self, *texts: tuple[str, str]) -> Path:
        body = " ".join(f'(gr_text "{t}" (at 0 0) (layer "{layer}"))' for t, layer in texts)
        fp = '(footprint "X" (fp_text user "${REFERENCE}" (at 0 0) (layer "F.Fab")))'
        p = self.dir / "panel.kicad_pcb"
        p.write_text(f"(kicad_pcb (version 20260206) {fp} {body})\n", encoding="utf-8")
        return p

    def test_one_text_per_board_passes(self) -> None:
        p = self.panel(("busy-light hw-1.0.0", "B.SilkS"), ("busy-light hw-1.0.0", "B.SilkS"))
        self.assertEqual(F.check_panel(p, "hw-1.0.0", self.layout), [])

    def test_a_missing_copy_fails(self) -> None:
        p = self.panel(("busy-light hw-1.0.0", "B.SilkS"))
        self.assertTrue(F.check_panel(p, "hw-1.0.0", self.layout))

    def test_an_unresolved_silkscreen_text_fails(self) -> None:
        p = self.panel(
            ("busy-light hw-1.0.0", "B.SilkS"),
            ("busy-light hw-1.0.0", "B.SilkS"),
            ("busy-light ${HW_REV}", "F.SilkS"),
        )
        self.assertTrue(any("unresolved" in m for m in F.check_panel(p, "hw-1.0.0", self.layout)))

    def report(self, name: str, findings: list[str], parity: bool = True) -> Path:
        doc: dict[str, object] = {
            "violations": [{"severity": "error", "type": t} for t in findings],
            "unconnected_items": [],
        }
        if parity:
            doc["schematic_parity"] = []
        p = self.dir / name
        p.write_text(json.dumps(doc), encoding="utf-8")
        return p

    def test_equal_reports_pass(self) -> None:
        a = self.report("a.json", ["courtyards_overlap"])
        b = self.report("b.json", ["courtyards_overlap"])
        self.assertEqual(F.drc_parity(a, b), [])

    def test_a_different_count_fails(self) -> None:
        a = self.report("a.json", ["courtyards_overlap"])
        b = self.report("b.json", ["courtyards_overlap", "silk_overlap"])
        self.assertTrue(F.drc_parity(a, b))

    def test_a_missing_parity_section_fails(self) -> None:
        a = self.report("a.json", [])
        b = self.report("b.json", [], parity=False)
        self.assertTrue(any("parity" in m for m in F.drc_parity(a, b)))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class StampTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self._tmp.name) / "repo", board_files=True)
        self.out = Path(self._tmp.name) / "stamped"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def stamp(self, text: str) -> Path:
        return F.stamp(self.repo.path, self.repo.path / BOARD, self.out, text)

    def test_the_stamp_writes_the_literal_text_title_block_and_variable(self) -> None:
        prl = '{"source": "not copied"}'
        (self.repo.path / "hw" / "kicad" / "board" / "busy_light.kicad_prl").write_text(prl)
        stamped = self.stamp("hw-1.0.0")
        b = pcbnew.LoadBoard(str(stamped))
        texts = [d.GetText() for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT"]
        self.assertIn("busy-light hw-1.0.0", texts)
        self.assertNotIn("busy-light ${HW_REV}", texts)
        self.assertEqual(b.GetTitleBlock().GetRevision(), "hw-1.0.0")
        pro = json.loads((self.out / "busy_light.kicad_pro").read_text(encoding="utf-8"))
        self.assertEqual(pro["text_variables"]["HW_REV"], "hw-1.0.0")
        for name in (
            "busy_light.kicad_sch",
            "busy_light.kicad_dru",
            "sym-lib-table",
            "fp-lib-table",
        ):
            self.assertTrue((self.out / name).is_file(), name)
        self.assertTrue((self.out / "CUSTOM.pretty").is_dir())
        out_prl = (
            self.out / "busy_light.kicad_prl"
        )  # pcbnew's save writes its own; the source's is not copied
        self.assertFalse(out_prl.exists() and out_prl.read_text(encoding="utf-8") == prl)

    def test_the_widest_commit_stamp_fits(self) -> None:
        self.stamp("0000000-dirty")

    def test_a_too_wide_text_fails(self) -> None:
        with self.assertRaises(ValueError):
            self.stamp("0000000000-dirty")

    def test_a_board_without_the_identity_text_cannot_run(self) -> None:
        pcb = self.repo.path / BOARD
        pcb.write_text(
            pcb.read_text(encoding="utf-8").replace("busy-light ${HW_REV}", "busy-light"),
            encoding="utf-8",
        )
        with self.assertRaises(F.CannotRun):
            self.stamp("hw-1.0.0")

    def test_an_untracked_folder_cannot_run(self) -> None:
        other = Path(self._tmp.name) / "repo" / "ignored" / "b"
        other.mkdir(parents=True)
        (other / "busy_light.kicad_pcb").write_text("(kicad_pcb)\n", encoding="utf-8")
        with self.assertRaises(F.CannotRun):
            F.stamp(self.repo.path, other / "busy_light.kicad_pcb", self.out, "x")


if __name__ == "__main__":
    unittest.main()
