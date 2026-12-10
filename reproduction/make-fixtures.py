"""Create test-only copies from the pinned inputs, keeping the originals read-only."""
import shutil
import sys
from pathlib import Path

data, output = map(Path, sys.argv[1:])
container = "f293bb53-86f5-4600-ac29-3b60e8da760e"
page23 = "e10b657b-d06c-4b34-be66-a7322266755c"
forest = "5ce20904-0ac9-422b-b8c6-ad6dbc89d981"
book = output / "wolfman-cancel"
shutil.copytree(data / "wolfman", book, copy_function=lambda src, dst: Path(dst).symlink_to(src),
                ignore=shutil.ignore_patterns(".git"))
parent = book / "pages" / forest / "module"
wolves = parent / "pages" / container
child = wolves / "module"
target = child / "pages" / page23

def write(folder, files):
    folder.mkdir(parents=True, exist_ok=True)
    for name, value in files.items():
        with (folder / name).open("x", encoding="utf-8") as stream:
            stream.write(value)

# Mark entry as attempted, return false, then disable the auto edge so the
# original settle loop reaches a snapshot of the restored container.
write(wolves, {"modcnsid": "p2_guard"})
write(parent / "vars" / "p2_guard",
      {"type": "MODCONSTRAINT", "target": container, "value": "!p2Attempt"})
write(child / "vars" / "p2_flag", {"type": "VAR", "datatype": "BOOLEAN",
      "name": "p2Attempt", "target": page23 + ";p2_assign", "value": "false"})
for value in ("true", "false"):
    write(child / "vars" / ("p2_" + value), {"type": "EXPRESSION",
          "target": page23 + ";p2_" + ("assign" if value == "true" else "return"),
          "value": value})
write(target, {"modorder": "p2_assign\np2_return"})
write(target / "modifications" / "p2_assign", {"type": "ASSIGN", "varid": "p2_flag", "exprid": "p2_true"})
write(target / "modifications" / "p2_return", {"type": "RETURN", "varid": "", "exprid": "p2_false"})

export = output / "instead-cancel"
export.mkdir()
source = data / "instead-am_i_a_monster_vn"
for path in source.iterdir():
    if path.name not in {".git", "module_ru.lua"}:
        (export / path.name).symlink_to(path)
shutil.copyfile(source / "module_ru.lua", export / "module_ru.lua")
with (export / "module_ru.lua").open("a", encoding="utf-8") as stream:
    stream.write((output / "cancel.lua").read_text(encoding="utf-8"))
