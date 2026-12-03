"""Предохранители Setup без изменения готовых префиксов и без сети."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common


class Guards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(dir=os.environ["NLB_RUN_ROOT"], prefix="cloud-guards."))
        common.safe_path(cls.root)

    def test_refuse_symlink_and_parent_traversal(self):
        ready = self.root / "original"
        ready.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(ready)
        with self.assertRaises(ValueError):
            common.safe_path(alias)
        with self.assertRaises(ValueError):
            common.safe_path(f"{self.root}/../other", absent=True)
        with self.assertRaises(ValueError):
            common.check_separation(ready, ready / "inside")
        self.assertEqual(list(ready.iterdir()), [])

    def test_archive_path_and_link_types(self):
        archive_root = self.root / "archive"
        archive_root.mkdir()
        cases = (("../outside", tarfile.REGTYPE, ""),
                 ("/outside", tarfile.REGTYPE, ""),
                 ("link", tarfile.SYMTYPE, "../../outside"),
                 ("link", tarfile.SYMTYPE, "/workspace"),
                 ("link", tarfile.LNKTYPE, "other"),
                 ("pipe", tarfile.FIFOTYPE, ""))
        for name, kind, link in cases:
            with self.subTest(name=name, link=link):
                member = tarfile.TarInfo(name)
                member.type, member.linkname = kind, link
                with self.assertRaises((ValueError, tarfile.FilterError)):
                    common.validate_tar_member(member, archive_root)
        common.validate_tar_member(tarfile.TarInfo("root/file"), archive_root)
        self.assertEqual(list(archive_root.iterdir()), [])

    def test_reject_cpu_override_outside_affinity(self):
        with patch.dict(os.environ, NLB_JOBS="1"):
            self.assertEqual(common.jobs(), 1)
        with patch.dict(os.environ, NLB_JOBS=str(len(os.sched_getaffinity(0)) + 1)):
            with self.assertRaises(ValueError):
                common.jobs()
        with patch.dict(os.environ, NLB_JOBS="0"):
            with self.assertRaises(ValueError):
                common.jobs()

    def test_repository_and_full_git_sha(self):
        loader = importlib.util.spec_from_file_location("pins", common.SCRIPTS / "wolfman-pins.py")
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        catalog = json.loads((common.SCRIPTS.parents[1] / common.CATALOG).read_text())
        self.assertEqual(len(module.pins(json.dumps(catalog))), 3)
        book = next(book for book in catalog["books"] if book["id"] == "wolfman")
        book["nlb"]["repository"] = "other/wolfman"
        with self.assertRaises(ValueError):
            module.pins(json.dumps(catalog))
        book["nlb"]["repository"] = "nlbproject/wolfman"
        book["nlb"]["reference_commit"] = "888b4b7"
        with self.assertRaises(ValueError):
            module.pins(json.dumps(catalog))


if __name__ == "__main__":
    unittest.main()
