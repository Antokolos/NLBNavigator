"""Отдельная приёмка однодвижковых тестов и сюжетного каталога."""
import concurrent.futures
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent / "final-checkout"
ENV = Path("/workspace/nlb-environment")
D = ENV / "test-data"
TEST = REPO / "tests/differential"
sys.path.insert(0, str(TEST))
from run_route import load_route
from save_load_process import run_command

PLAYER = ROOT / "build/nlb_sdl"
INSTEAD = ENV / "instead/bin/sdl-instead"
BOOK = D / "wolfman"
GAME = D / "instead-am_i_a_monster_vn"
THEME = D / "instead/themes/default"
COMMON = ["--base-theme", THEME]
SDL = ["--player", PLAYER, "--book", BOOK, "--theme", GAME / "themes/default", *COMMON]
REF = ["--instead-binary", INSTEAD, "--game", GAME, *COMMON]
RUNNER = TEST / "run_route.py"
ref_lock = threading.Lock()


def catalog_engine(command, logs, timeout, display, side):
    if side == "instead":
        # Пока идут одиночные проверки, каталог может выполнять SDL, но ждёт
        # прежде чем начать ещё один процесс INSTEAD. Затем до конца матрицы
        # каталог использует только одну очередь INSTEAD.
        deadline = time.monotonic() + 1200
        while not (ROOT / "verification/legacy69.exit").is_file():
            if time.monotonic() >= deadline:
                raise TimeoutError("Не завершились однодвижковые проверки")
            time.sleep(2)
        if not (ROOT / "verification/matrix.exit").is_file():
            with ref_lock:
                if not (ROOT / "verification/matrix.exit").is_file():
                    return run_command(command, logs, REPO, timeout, display=display)
    return run_command(command, logs, REPO, timeout, display=display)


def safe():
    for path in (ROOT, REPO, ENV, D, PLAYER, INSTEAD, BOOK, GAME, THEME):
        assert path.resolve(strict=True) == path
    assert not (GAME / "saves").exists() and not (GAME / "saves").is_symlink()


def ok(result):
    return result["exit"] == 0 and result["clean"] and not any(
        result[key] for key in ("timed_out", "cancelled", "leftover"))


def legacy(which, target, display):
    phases = {
        "68": ("check_wolfman_save_portion.py", SDL),
        "69": ("check_instead_save_load.py", REF),
    }
    filename, args = phases[which]
    target.mkdir()
    result = run_command([sys.executable, TEST / filename, *args, "--output", target / "runs"],
                         target / "logs", REPO, 900, display=display)
    print(f"#{which} {result['exit']}, {result['seconds']} с", flush=True)
    return int(not ok(result))


def pair(item, target, display, previous=None):
    target.mkdir(parents=True)
    route = REPO / item["path"]
    specs = {"nlbnavigator": (SDL, 330), "instead": (REF, 440)}
    engines = {}
    for side, (args, timeout) in specs.items():
        if previous:
            old = previous / "logs" / side / "process.json"
            prior = json.loads(old.read_text())
            if ok(prior):
                (target / side).symlink_to(previous / side, target_is_directory=True)
                engines[side] = prior
                continue
        command = [sys.executable, RUNNER, "--runtime", side, "--route", route,
                   "--output", target / side, *args]
        if side == "nlbnavigator":
            command += ["--timeout", str(timeout - 20)]
        engines[side] = catalog_engine(command, target / "logs" / side, timeout, display, side)
        print(item["id"], side, engines[side]["exit"], flush=True)
    comparison = None
    if all(map(ok, engines.values())):
        comparison = run_command([sys.executable, RUNNER, "--runtime", "compare", "--route", route,
                                  "--output", target], target / "logs/compare", REPO, 260)
        print(item["id"], "compare", comparison["exit"], flush=True)
    result = {"path": str(target.relative_to(ROOT)), "engines": engines, "comparator": comparison,
              "ok": comparison is not None and ok(comparison)}
    (target / "verdict.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def catalog(entries, lanes):
    weights = {item["id"]: len(load_route(REPO / item["path"])["steps"]) for item in entries}
    queue = [[] for _ in range(lanes)]
    totals = [0] * lanes
    for item in sorted(entries, key=lambda value: weights[value["id"]], reverse=True):
        lane = min(range(lanes), key=lambda i: totals[i])
        queue[lane].append(item)
        totals[lane] += weights[item["id"]]

    def execute(lane):
        return {item["id"]: pair(item, ROOT / "catalog" / item["id"], 700 + 20 * lane)
                for item in queue[lane]}

    with concurrent.futures.ThreadPoolExecutor(max_workers=lanes) as workers:
        results = dict(item for lane in workers.map(execute, range(lanes)) for item in lane.items())
    (ROOT / "verification/catalog-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    return int(not all(result["ok"] for result in results.values()))


if __name__ == "__main__":
    safe()
    command, *args = sys.argv[1:]
    entries = json.loads((TEST / "catalog.json").read_text())["routes"]
    if command == "legacy":
        raise SystemExit(legacy(args[0], ROOT / args[1], int(args[2])))
    if command == "catalog":
        raise SystemExit(catalog(entries, int(args[0])))
    if command == "retry":
        item = next(item for item in entries if item["id"] == args[0])
        verdict = pair(item, ROOT / "catalog-retry" / args[0], 782, ROOT / "catalog" / args[0])
        raise SystemExit(int(not verdict["ok"]))
    raise SystemExit(2)
