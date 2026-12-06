import json
import os
from pathlib import Path
import subprocess
import sys

repo, base = sys.argv[1:]
repo = Path(repo)
fixture = repo / "selector-fixture"
checkout = repo / "checkout"
env = dict(os.environ, GIT_AUTHOR_NAME="Tester fixture", GIT_AUTHOR_EMAIL="tester@example.invalid",
           GIT_COMMITTER_NAME="Tester fixture", GIT_COMMITTER_EMAIL="tester@example.invalid",
           GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
env.pop("GITHUB_OUTPUT", None)

def run(*argv, cwd=fixture, data=None, index=None):
    selected = env if index is None else dict(env, GIT_INDEX_FILE=str(index))
    result = subprocess.run(argv, cwd=cwd, input=data, env=selected, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.stderr:
        print(result.stderr.decode(), end="")
    if result.returncode:
        raise RuntimeError(f"exit={result.returncode}: {argv!r}")
    return result.stdout

def git(*argv, **kwargs):
    return run("git", "--no-optional-locks", "-c", "core.hooksPath=/dev/null", *argv, **kwargs)

git("clone", "--shared", "--no-checkout", str(checkout), str(fixture), cwd=repo)
git("checkout", "--detach", base)
x11 = "tests/differential/instead_x11.py"
state = "tools/check_state_log.py"
semantics = "tests/differential/save_load_semantics.py"
docs = "tests/differential/README.md"
full = ("22", "true", "true", "true")
cases = [
    ("x11-modified", x11, "modify", full),
    ("state-log-modified", state, "modify", full),
    ("x11-deleted", x11, "delete", full),
    ("x11-renamed-md", x11, "rename", full),
    ("docs-only", docs, "modify", ("0", "false", "false", "false")),
    ("semantics-only", semantics, "modify", ("0", "false", "true", "true")),
]
for name, path, operation, expected in cases:
    index = repo / f"selector-{name}.index"
    print(f"case={name}", flush=True)
    git("read-tree", base, index=index)
    if operation == "modify":
        original = git("show", f"{base}:{path}")
        blob = git("hash-object", "-w", "--stdin", data=original + b"\n", index=index).decode().strip()
        git("update-index", "--cacheinfo", f"100644,{blob},{path}", index=index)
    else:
        original = git("rev-parse", f"{base}:{path}").decode().strip()
        git("update-index", "--force-remove", path, index=index)
        if operation == "rename":
            git("update-index", "--add", "--cacheinfo", f"100644,{original},{path}.md", index=index)
    tree = git("write-tree", index=index).decode().strip()
    test_head = git("commit-tree", tree, "-p", base, "-m", name).decode().strip()
    diff = git("diff", "--name-status", "-M", base, test_head).decode().strip()
    expected_diff = {"modify": f"M\t{path}", "delete": f"D\t{path}", "rename": f"R100\t{path}\t{path}.md"}
    assert diff == expected_diff[operation], diff
    print(diff)
    result = run(sys.executable, "-B", "tests/differential/ci/select_routes.py", "--base", base, "--head", test_head).decode()
    print(result, end="")
    output = dict(line.split("=", 1) for line in result.splitlines())
    assert tuple(output[key] for key in ("count", "achievements", "save_load", "build")) == expected
    assert len(json.loads(output["matrix"])["include"]) == int(expected[0])
assert git("status", "--porcelain=v1", "--untracked-files=all") == b""
print("Проверены шесть фактических git diff")
