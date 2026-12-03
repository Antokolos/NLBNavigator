import hashlib
import json
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "checkout/tools/cloud/tests"))
from test_guards import Guards

class CapturedGuards(Guards):
    def invoke(self, script, args, prefix, runs):
        def snapshot():
            members = {}
            for path in sorted(prefix.parent.rglob("*")):
                if path.is_symlink():
                    members[str(path)] = ["symlink", str(path.readlink())]
                elif path.is_dir():
                    members[str(path)] = ["directory", path.stat().st_mtime_ns]
                elif path.is_file():
                    members[str(path)] = ["file", path.stat().st_mtime_ns,
                                          hashlib.sha256(path.read_bytes()).hexdigest()]
            return members
        sentinel = prefix.parent / "activation-ran"
        before = snapshot()
        result = super().invoke(script, args, prefix, runs)
        after = snapshot()
        row = dict(test=self._testMethodName, argv=list(map(str,result.args)), prefix=str(prefix),
                   run_root=str(runs), exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr,
                   marker_exists=sentinel.exists(), run_children=[p.name for p in sorted(runs.iterdir())],
                   fixture_unchanged=(before == after),
                   fixture_added=sorted(after.keys()-before.keys()),
                   fixture_removed=sorted(before.keys()-after.keys()))
        with (root/"logs/negative-exit-codes.jsonl").open("a",encoding="utf-8") as output:
            output.write(json.dumps(row,ensure_ascii=False)+"\n")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(row["marker_exists"])
        self.assertEmpty(row["run_children"])
        self.assertTrue(row["fixture_unchanged"])
        return result
    def assertEmpty(self, rows):
        self.assertEqual(rows, [])

if __name__ == "__main__":
    tests = ("test_wrappers_refuse_changed_activation_before_source",
             "test_wrappers_refuse_symlinked_prefix_and_marker",
             "test_wrappers_refuse_invalid_ready_marker",
             "test_maven_refuses_run_root_inside_checkout_before_creating_task")
    suite = unittest.TestSuite(CapturedGuards(t) for t in tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    rows = [json.loads(row) for row in (root/"logs/negative-exit-codes.jsonl").read_text().splitlines()]
    if len(rows) != 9:
        print(f"Ожидалось 9 дочерних запусков, получено {len(rows)}")
    raise SystemExit(not (result.wasSuccessful() and len(rows) == 9))
