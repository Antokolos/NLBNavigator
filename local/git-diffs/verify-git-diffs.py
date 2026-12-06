"""Прогнать селектор на реальных деревьях Git, не меняя рабочие refs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

source = Path("/workspace/NLBNavigator")
sys.path.insert(0, str(source / "tests/differential/ci"))
import select_routes

root = Path(sys.argv[1]).resolve()
root.mkdir()
def git(*args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

git("init", "-q")
x11 = Path("tests/differential/instead_x11.py")
validator = Path("tools/check_state_log.py")
semantics = Path("tests/differential/save_load_semantics.py")
docs = Path("tests/differential/README.md")
renamed = x11.with_name("ввод X11.md")
for path in (x11, validator, semantics, docs):
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / path, root / path)
git("add", "--", ".")
base = git("write-tree")

full = ("22", "true", "true", "true")
cases = (
    ("X11 изменён", x11, "modify", {x11}, full),
    ("X11 удалён", x11, "delete", {x11}, full),
    ("X11 переименован в .md", x11, "rename", {x11, renamed}, full),
    ("Валидатор SDL изменён", validator, "modify", {validator}, full),
    ("Только документация", docs, "modify", {docs}, ("0", "false", "false", "false")),
    ("Только матрица", semantics, "modify", {semantics}, ("0", "false", "true", "true")),
)
fields = ("count", "achievements", "save_load", "build")
catalog = select_routes.load_routes()
for label, path, change, expected_paths, expected in cases:
    git("read-tree", base)
    original = (root / path).read_bytes()
    if change == "modify":
        with (root / path).open("ab") as file:
            file.write(b"\n")
        git("add", "--", str(path))
        (root / path).write_bytes(original)
    elif change == "delete":
        git("update-index", "--force-remove", "--", str(path))
    else:
        (root / renamed).write_bytes(original)
        git("update-index", "--force-remove", "--", str(path))
        git("add", "--", str(renamed))
    head = git("write-tree")
    if change == "rename":
        assert git("-c", "core.quotePath=false", "diff", "--find-renames", "--name-status", base, head).startswith("R100\t")
    with patch.object(select_routes, "ROOT", root):
        paths = select_routes.changed_files(base, head)
    assert {Path(path) for path in paths} == expected_paths, (label, paths)
    values = select_routes.outputs(*select_routes.select(catalog, paths))
    assert tuple(values[field] for field in fields) == expected, (label, values)
    print(json.dumps({"case": label, "paths": paths, **{field: values[field] for field in fields}},
                     ensure_ascii=False))
