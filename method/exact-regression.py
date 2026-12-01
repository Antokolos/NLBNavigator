import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo-acceptance"
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import run_command

pins = Path("/workspace/nlb-issue80.vcv8HaXm/pins")
wolf = root / "pins/wolfman"
export = pins / "export"
base_theme = pins / "instead/themes/default"
binary = Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead")
player = root / "build/nlb_sdl"
dest = root / "out" / "exact" / sys.argv[1]
dest.mkdir()


def execute(name, command, display=None, timeout=600):
    result = run_command(command, dest / (name + "-launch"), repo, timeout, display=display)
    (dest / (name + ".json")).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(name, result, flush=True)
    return result["exit"] == 0 and result["clean"] and not result["leftover"]


def python(name, arguments=()):
    return [sys.executable, repo / "tests/differential" / name, *arguments]


book_options = ["--player", player, "--book", wolf, "--theme", export / "themes/default",
                "--base-theme", base_theme]
instead_options = ["--game", export, "--base-theme", base_theme, "--instead-binary", binary]
checks = []
if sys.argv[1] == "static":
    checks.append(execute("python", [sys.executable, "-m", "unittest", "discover",
                                     "-s", "tests/differential", "-p", "test_*.py"]))
    checks.append(execute("catalog", python("validate_catalog.py")))
    checks.append(execute("d1-d5-check", python("check_wolfman_paired_save_load.py",
                                               ["--check", "--output", dest / "d1-d5-check"])))
    checks.append(execute("diff", ["git", "diff", "--check", "origin/main...HEAD"]))
    checks.append(execute("ctest", ["ctest", "--test-dir", root / "build", "--output-on-failure"]))
    for case in ("unchanged", "cmd", "fmt", "both", "nested", "scene", "repeat", "inflight",
                 "global-reset", "append", "new-file"):
        lua = dest / ("lua-" + case)
        lua.mkdir()
        checks.append(execute("lua-" + case, [
            root/"work/lua-run", repo/"tests/differential/check_instead_trace_lifecycle.lua",
            repo/"tests/differential/instead_trace.lua", lua, case]))
elif sys.argv[1] == "regression":
    commands = (
        ("save-load", "check_wolfman_save_load.py", book_options, 190, 360),
        ("save-portion", "check_wolfman_save_portion.py", book_options, 190, 400),
        ("achievements", "check_wolfman_achievement.py", book_options, 190, 900),
        ("instead-save-load", "check_instead_save_load.py", instead_options, 190, 700),
        ("d1-d5", "check_wolfman_paired_save_load.py", [*book_options, "--game", export, "--instead-binary", binary],
         None, 3000),
    )
    for mode, script, options, display, deadline in commands:
        checks.append(execute(mode, python(script, [*options, "--output", dest / mode]), display, deadline))
else:
    raise RuntimeError(sys.argv[1])
sys.exit(0 if checks and all(checks) else 1)
