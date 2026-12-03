"""Проверка происхождения сборки и результатов штатного wolfman-opening."""
import json
import os
from pathlib import Path
import signal
import sys

from common import check_separation, digest, git, safe_path, verify_data


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(repo, player, out):
    prefix = Path(os.environ["NLB_ENV"])
    for path in (repo, player, out):
        safe_path(path)
    check_separation(repo, player.parent, out, prefix)
    manifest = read(player.parent / "build-manifest.json")
    marker = read(prefix / "ready.json")
    if (player.name != "nlb_sdl" or manifest["repo"] != str(repo)
            or manifest["head"] != git(repo, "rev-parse", "HEAD")
            or manifest["environment"] != marker["key"] or manifest["player_sha256"] != digest(player)
            or git(repo, "status", "--porcelain")):
        raise ValueError("Нужна свежая сборка текущего чистого HEAD из build.sh")
    data = prefix / "test-data"
    verify_data(data, marker)
    route = repo / "tests/differential/routes/wolfman-opening.json"
    command = [sys.executable, repo / "tests/differential/run_route.py", "--route", route]
    game = data / "instead-am_i_a_monster_vn"
    base = ["--base-theme", data / "instead/themes/default"]
    sys.path.insert(0, str(repo / "tests/differential"))
    from save_load_process import Cancellation, run_command

    def execute(label, args, seconds, *, display=None):
        result = run_command(args, out / "logs" / label, repo, seconds, display=display,
                             cancellation=cancellation)
        code = result["exit"]
        if result["cancelled"]:
            code = 128 + signal.Signals[result["cancel_signal"]].value
        elif result["timed_out"]:
            code = 124
        elif result["supervisor_error"] or not result["clean"] or result["leftover"] or code is None:
            code = 1
        elif code < 0:
            code = 128 - code
        with (out / "exit-codes.tsv").open("a", encoding="utf-8") as stream:
            print(f"{label}\t{code}", file=stream)
        print(f"{label}: exit={code}, clean={result['clean']}, leftover={result['leftover']}", flush=True)
        return code

    with Cancellation().watch() as cancellation:
        instead = execute("instead", [*command, "--runtime", "instead", "--isolated-x11",
                                      "--timeout", "360", "--instead-binary", prefix / "instead/bin/sdl-instead",
                                      "--game", game, *base, "--output", out / "instead"], 380)
        if cancellation.signal is not None:
            return instead
        probe = Path(__file__).with_name("check-x11.py")
        sdl = execute("nlbnavigator", [sys.executable, probe, out, *command, "--runtime", "nlbnavigator",
                                      "--timeout", "180", "--player", player, "--book", data / "wolfman",
                                      "--theme", game / "themes/default", *base,
                                      "--output", out / "nlbnavigator"], 195, display=199)
        if instead or sdl:
            return instead or sdl
        compare = execute("compare", [*command, "--runtime", "compare", "--output", out], 120)
        if compare:
            return compare

    isolated = read(out / "instead/isolation/process.json")
    if isolated["exit"] != 0 or not isolated["clean"] or isolated["leftover"]:
        raise ValueError("Внутренний наблюдатель INSTEAD не подтвердил выход")
    spec = read(route)
    steps = [step["id"] for step in spec["steps"]]
    if spec["id"] != "wolfman-opening" or len(steps) != 7:
        raise ValueError("Ожидался wolfman-opening из семи шагов")
    for path in ("instead/route-report.json", "nlbnavigator/route-report.json", "comparison-report.json"):
        report = read(out / path)
        identity = report["route"] if path == "comparison-report.json" else report["metadata"]["route_id"]
        if (identity != spec["id"] or report["ok"] is not True or report["errors"] != []
                or [step["id"] for step in report["steps"]] != steps):
            raise ValueError(f"Неполный или несогласованный отчёт: {path}")
        print(f"{path}: 7 шагов, ok=true, errors=[]")
    verify_data(data, marker)
    if git(repo, "status", "--porcelain") or git(repo, "rev-parse", "HEAD") != manifest["head"]:
        raise ValueError("Исходники изменились во время прогона")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*map(Path, sys.argv[1:])))
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        sys.exit(f"Smoke: {error}")
