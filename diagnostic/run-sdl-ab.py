"""Изолированный SDL-этап cloud smoke с явным происхождением диагностических копий."""
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys

HEAD = "63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b"
KIT = Path(__file__).resolve().parent
FILES = ("tools/cloud/check-x11.py", "tools/cloud/common.py", "tools/cloud/dependencies.lock",
         "tests/differential/run_route.py", "tests/differential/instead_x11.py",
         "tests/differential/route_validation.py", "tools/check_state_log.py")


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def read(path):
    return json.loads(path.read_bytes())


def main(mode, repo, prefix, player, out):
    sys.path[:0] = [str(repo / "tools/cloud"), str(repo / "tests/differential")]
    from common import check_separation, digest, git, safe_path, verify_data, verify_prefix
    from save_load_process import Cancellation, run_command

    if mode not in ("A", "B"):
        raise ValueError("Ожидался вариант A или B")
    run_root = safe_path(Path(os.environ["NLB_RUN_ROOT"]))
    for path in (player, out, KIT):
        safe_path(path)
    check_separation(repo, prefix, run_root, player.parent, KIT)
    if (out.parent != run_root or not out.name.startswith("task.") or out.stat().st_mode & 0o077
            or {p.name for p in out.iterdir()} != {"home", "config", "data", "cache", "state", "runtime", "tmp"}):
        raise ValueError("Нужен новый отдельный каталог попытки")
    verify_prefix(repo, prefix, run_root)
    if Path(os.environ["NLB_ENV"]) != prefix:
        raise ValueError("Активирован другой префикс")
    manifest = read(safe_path(player.parent / "build-manifest.json"))
    marker = read(prefix / "ready.json")
    protected = (prefix / "ready.json", prefix / "manifest.json", player, player.parent / "build-manifest.json")
    before = {str(path): digest(path) for path in protected}
    if (player.name != "nlb_sdl" or manifest["repo"] != str(repo) or manifest["head"] != HEAD
            or git(repo, "rev-parse", "HEAD") != HEAD or git(repo, "status", "--porcelain", "--untracked-files=all")
            or manifest["environment"] != marker["key"] or manifest["player_sha256"] != before[str(player)]):
        raise ValueError("Нужна оригинальная сборка текущего чистого HEAD из build.sh")
    data = prefix / "test-data"
    verify_data(data, marker)
    tree = out / "diagnostic-copy"
    tree.mkdir(mode=0o700)
    original = {}
    for relative in FILES:
        target = tree / relative
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        content = subprocess.check_output(["git", "-C", repo, "show", f"{HEAD}:{relative}"])
        with target.open("xb") as stream:
            stream.write(content)
        original[relative] = digest(target)
    patches = [KIT / "run-route-timeout.diff"]
    if mode == "B":
        patches.append(KIT / "check-x11-startup.diff")
    for patch in patches:
        safe_path(patch)
        subprocess.run(["git", "apply", "--check", "--no-index", patch], cwd=tree, check=True)
        subprocess.run(["git", "apply", "--no-index", patch], cwd=tree, check=True)
    modified = {path: digest(tree / path) for path in FILES}
    expected_changes = {"tests/differential/run_route.py"}
    if mode == "B":
        expected_changes.add("tools/cloud/check-x11.py")
    if {path for path in FILES if original[path] != modified[path]} != expected_changes:
        raise ValueError("Набор изменённых копий расходится с вариантом")

    route = repo / "tests/differential/routes/wolfman-opening.json"
    game = data / "instead-am_i_a_monster_vn"
    command = [sys.executable, tree / "tools/cloud/check-x11.py", out, sys.executable,
               tree / "tests/differential/run_route.py", "--route", route, "--runtime", "nlbnavigator",
               "--timeout", "180", "--player", player, "--book", data / "wolfman",
               "--theme", game / "themes/default", "--base-theme", data / "instead/themes/default",
               "--output", out / "nlbnavigator"]
    write_json(out / "trial.json", {"variant": mode, "head": HEAD, "pins": marker["pins"],
               "prefix_key": marker["key"], "protected_before": before, "original_files": original,
               "diagnostic_files": modified, "diffs": {p.name: digest(p) for p in patches},
               "route_sha256": digest(route), "cwd": str(repo), "command": list(map(str, command)),
               "supervisor_s": 195, "player_s": 180, "display_start": 199})
    print(shlex.join(map(str, command)), flush=True)
    with Cancellation().watch() as cancellation:
        result = run_command(command, out / "logs/nlbnavigator", repo, 195, display=199, cancellation=cancellation)
    code = result["exit"]
    if result["cancelled"]:
        code = 128 + signal.Signals[result["cancel_signal"]].value
    elif result["timed_out"]:
        code = 124
    elif result["supervisor_error"] or not result["clean"] or result["leftover"] or code is None:
        code = 1
    elif code < 0:
        code = 128 - code
    with (out / "exit-codes.tsv").open("x", encoding="utf-8") as stream:
        print(f"nlbnavigator\t{code}", file=stream)
    print(f"nlbnavigator: exit={code}, clean={result['clean']}, leftover={result['leftover']}", flush=True)
    after = {str(path): digest(path) for path in protected}
    write_json(out / "provenance-after.json", after)
    verify_data(data, marker)
    if after != before or git(repo, "rev-parse", "HEAD") != HEAD or git(repo, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Исходные входы изменились во время попытки")
    if code:
        return code
    report = read(out / "nlbnavigator/route-report.json")
    spec = read(route)  # В каноническом wolfman-opening нет включаемого префикса.
    if (spec["id"] != "wolfman-opening" or len(spec["steps"]) != 7 or report["ok"] is not True
            or report["errors"] != [] or report["metadata"]["route_id"] != spec["id"]
            or report["metadata"]["runner_sha256"] != modified["tests/differential/run_route.py"]
            or report["metadata"]["route_sha256"] != digest(route)
            or [step["id"] for step in report["steps"]] != [step["id"] for step in spec["steps"]]):
        raise ValueError("Ожидался отчёт по семи строгим шагам с фактическим SHA диагностического раннера")
    print("wolfman-opening: семь строгих шагов, ok=true, errors=[]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], *map(Path, sys.argv[2:])))
