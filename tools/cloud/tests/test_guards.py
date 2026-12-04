"""Предохранители Setup без изменения готовых префиксов и без сети."""
import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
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
        run_root = common.safe_path(os.environ["NLB_RUN_ROOT"])
        cls.root = Path(tempfile.mkdtemp(dir=run_root, prefix="cloud-guards."))
        common.safe_path(cls.root)
        cls.repo = common.SCRIPTS.parents[1]
        cls.head = common.git(cls.repo, "rev-parse", "HEAD")

    def prefix_fixture(self, name):
        workspace = self.root / name
        prefix = workspace / "prefix"
        runs = workspace / "runs"
        (prefix / "debian/usr").mkdir(parents=True)
        runs.mkdir()
        marker = common.recipe(self.repo, self.head, "developer")
        self.assertEqual(marker["recipe_files"]["tools/cloud/lua-run.c"], common.digest(common.SCRIPTS / "lua-run.c"))
        for filename in ("activate.sh", "dependencies.lock", "common.py"):
            shutil.copyfile(common.SCRIPTS / filename, prefix / filename)
        (prefix / "profile").write_text("developer\n")
        (prefix / "recipe-ref").write_text(self.head + "\n")
        for filename in ("manifest.json", "ready.json"):
            (prefix / filename).write_text(json.dumps(marker))
        return prefix, runs

    def invoke(self, script, args, prefix, runs):
        env = dict(os.environ, NLB_CLOUD_ROOT=str(prefix), NLB_RUN_ROOT=str(runs),
                   NLB_REPO=str(self.repo), NLB_CLOUD_RECIPE_REF=self.head)
        env.pop("_NLB_PREPARING", None)
        return subprocess.run(["bash", common.SCRIPTS / script, *args], cwd=self.repo,
                              env=env, capture_output=True, text=True, timeout=10)

    def assert_rejected(self, result, diagnostic):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(diagnostic, result.stderr)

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

    def test_wrappers_refuse_changed_activation_before_source(self):
        prefix, runs = self.prefix_fixture("changed-activation")
        sentinel = prefix.parent / "activation-ran"
        (prefix / "activate.sh").write_text(f"printf 'executed\\n' > {shlex.quote(str(sentinel))}\n")
        nlb = prefix.parent / "nlb"
        nlb.mkdir()
        commands = {"build.sh": [runs / "build"], "smoke.sh": [runs / "nlb_sdl"],
                    "check-lua.sh": [], "nlb-maven.sh": [nlb, self.head], "doctor.sh": []}
        for script, args in commands.items():
            with self.subTest(script=script):
                result = self.invoke(script, args, prefix, runs)
                self.assert_rejected(result, "Установленная копия activate.sh расходится")
                self.assertFalse(sentinel.exists())
                self.assertEqual(list(runs.iterdir()), [])

    def test_wrappers_refuse_symlinked_prefix_and_marker(self):
        prefix, runs = self.prefix_fixture("symlinked-prefix")
        alias = prefix.parent / "alias"
        alias.symlink_to(prefix, target_is_directory=True)
        result = self.invoke("check-lua.sh", [], alias, runs)
        self.assert_rejected(result, "Ссылка или неожиданное монтирование")

        marker = prefix / "ready.json"
        target = prefix.parent / "ready.json"
        marker.rename(target)
        marker.symlink_to(target)
        result = self.invoke("check-lua.sh", [], prefix, runs)
        self.assert_rejected(result, "Ссылка или неожиданное монтирование")
        self.assertEqual(list(runs.iterdir()), [])

    def test_wrappers_refuse_invalid_ready_marker(self):
        prefix, runs = self.prefix_fixture("invalid-ready")
        marker = prefix / "ready.json"
        marker.write_text('{"key": "неверный"}\n')
        result = self.invoke("check-lua.sh", [], prefix, runs)
        self.assert_rejected(result, "Маркер готовности не соответствует проверенному рецепту")
        self.assertEqual(list(runs.iterdir()), [])

    def test_recipe_rejects_changed_x11_helper(self):
        repo = self.root / "changed-x11"
        repo.mkdir()
        helper = "tests/differential/instead_x11.py"
        content = common.run(["git", "-C", self.repo, "archive", self.head, "tools/cloud",
                              common.CATALOG, common.SUPERVISOR, helper], stdout=subprocess.PIPE).stdout
        with tarfile.open(fileobj=BytesIO(content)) as archive:
            archive.extractall(repo, filter="data")
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
        git = ["git", "-C", repo, "-c", "user.name=Тест", "-c", "user.email=test@example.invalid"]
        common.run([*git, "init", "-q", "--template="], env=env)
        common.run([*git, "add", "."], env=env)
        common.run([*git, "commit", "-qm", "Проверенный рецепт"], env=env)
        ref = common.git(repo, "rev-parse", "HEAD")
        path = repo / helper

        with patch.object(common, "SCRIPTS", repo / "tools/cloud"):
            manifest = common.recipe(repo, ref, "tester")
            with path.open("a", encoding="utf-8") as stream:
                stream.write("\n# Изменение вне проверенного ref\n")
            with self.subTest("Рабочее дерево"), self.assertRaisesRegex(ValueError, "входы изменены"):
                common.recipe(repo, ref, "tester")
            common.run([*git, "add", helper], env=env)
            common.run([*git, "commit", "-qm", "Изменённый модуль X11"], env=env)
            with self.subTest("Чистый HEAD с изменённым модулем"):
                with self.assertRaises(subprocess.CalledProcessError) as rejected:
                    common.recipe(repo, ref, "tester")
                self.assertEqual(rejected.exception.returncode, 1)
            new_head = common.git(repo, "rev-parse", "HEAD")
            changed = common.recipe(repo, new_head, "tester")
        self.assertEqual(changed["recipe_files"][helper], common.digest(path))
        self.assertNotEqual(manifest["recipe_files"][helper], changed["recipe_files"][helper])
        self.assertNotEqual(manifest["key"], changed["key"])

    def test_maven_refuses_run_root_inside_checkout_before_creating_task(self):
        prefix, _ = self.prefix_fixture("maven-overlap")
        nlb = prefix.parent / "nlb"
        nlb.mkdir()
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
        common.run(["git", "-C", nlb, "init", "-q", "--template="], env=env)
        common.run(["git", "-C", nlb, "-c", "user.name=Тест", "-c", "user.email=test@example.invalid",
                    "commit", "-q", "--allow-empty", "-m", "Искусственный checkout"], env=env)
        ref = common.git(nlb, "rev-parse", "HEAD")
        runs = nlb / "results"
        runs.mkdir()

        def inventory():
            return {path.relative_to(nlb): (path.stat().st_size, path.stat().st_mtime_ns)
                    for path in nlb.rglob("*")}

        before = inventory()
        result = self.invoke("nlb-maven.sh", [nlb, ref], prefix, runs)
        self.assert_rejected(result, "Префикс, checkout и каталог запусков должны быть раздельными")
        self.assertEqual(inventory(), before)
        self.assertEqual(list(runs.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
