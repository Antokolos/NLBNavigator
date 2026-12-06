"""Последовательный локальный запуск 22 штатных пар с проверкой первичных исходов."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

repo, root, build, prefix = (Path(value) for value in sys.argv[1:])
sys.path[:0] = [str(repo / "tests/differential"), str(repo / "tests/differential/ci")]
from report_results import verify_route
from save_load_process import Cancellation, run_command
from select_routes import load_routes, timeouts

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def strict(result, label):
    if (result["exit"] != 0 or result["clean"] is not True or result["leftover"] is not False
            or result["timed_out"] is not False or result["cancelled"] is not False or result["supervisor_error"]):
        raise RuntimeError(f"{label}: {result}")

checkout = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
manifest = read(build / "build-manifest.json")
marker = read(prefix / "ready.json")
player = build / "nlb_sdl"
assert manifest["head"] == checkout and manifest["environment"] == marker["key"] and manifest["player_sha256"] == digest(player)
assert all(path.resolve(strict=True) == path for path in (repo, root.parent, build, prefix, player))
assert not any(left.is_relative_to(right) for left, right in ((root, repo), (root, prefix), (root, build)))
routes = load_routes()
assert len(routes) == 22 and len({route["id"] for route in routes}) == 22
root.mkdir(mode=0o700)
game = prefix / "test-data/instead-am_i_a_monster_vn"
base = prefix / "test-data/instead/themes/default"
book = prefix / "test-data/wolfman"
instead = prefix / "instead/bin/sdl-instead"
runner = repo / "tests/differential/run_route.py"
pins = marker["pins"]
status = {"checkout": checkout, "player_sha256": manifest["player_sha256"], "planned": [route["id"] for route in routes],
          "routes": {}, "status": "running"}
write(root / "summary.json", status)
with Cancellation().watch() as cancellation:
    for route in routes:
        name = route["id"]
        folder = root / name
        timeouts_for_route = timeouts(route["path"])
        time_instead = max(360, timeouts_for_route["instead_timeout"])
        time_sdl = max(180, timeouts_for_route["nlb_timeout"])
        usage = shutil.disk_usage(root)
        stat = os.statvfs(root)
        row = status["routes"][name] = {"status": "running", "seconds": None, "available_bytes_before": usage.free,
                                        "inodes_before": stat.f_favail, "limits": {"instead": time_instead, "nlbnavigator": time_sdl},
                                        "processes": {}}
        write(root / "summary.json", status)
        print(f"{name}: запуск пары, свободно {usage.free} байт и {stat.f_favail} inode", flush=True)
        began = time.monotonic()
        try:
            folder.mkdir(mode=0o700)
            path = (repo / route["path"]).resolve(strict=True)
            assert path.is_relative_to(repo / "tests/differential/routes")
            cmd = [sys.executable, "-B", runner, "--route", path]
            instead_output = folder / "instead"
            result = run_command([*cmd, "--runtime", "instead", "--isolated-x11", "--timeout", str(time_instead),
                                  "--instead-binary", instead, "--game", game, "--base-theme", base, "--output", instead_output],
                                 folder / "logs/instead", repo, time_instead + 20, cancellation=cancellation)
            row["processes"]["instead"] = result
            write(root / "summary.json", status)
            strict(result, f"{name}/instead")
            isolated = read(instead_output / "isolation/process.json")
            strict(isolated, f"{name}/instead/isolation")
            row["processes"]["instead_isolation"] = isolated
            sdl_output = folder / "nlbnavigator"
            probe = repo / "tools/cloud/check-x11.py"
            result = run_command([sys.executable, "-B", probe, folder, *cmd, "--runtime", "nlbnavigator",
                                  "--timeout", str(time_sdl), "--player", player, "--book", book, "--theme", game / "themes/default",
                                  "--base-theme", base, "--output", sdl_output],
                                 folder / "logs/nlbnavigator", repo, time_sdl + 30, display=199, cancellation=cancellation)
            row["processes"]["nlbnavigator"] = result
            write(root / "summary.json", status)
            strict(result, f"{name}/nlbnavigator")
            comparison = run_command([*cmd, "--runtime", "compare", "--output", folder],
                                     folder / "logs/compare", repo, max(120, time_sdl), cancellation=cancellation)
            row["processes"]["compare"] = comparison
            write(root / "summary.json", status)
            strict(comparison, f"{name}/compare")
            verify_route(folder, route["path"], checkout)
            sdl_report = read(sdl_output / "route-report.json")
            instead_report = read(instead_output / "route-report.json")
            assert sdl_report["command"][0] == str(player)
            assert sdl_report["metadata"]["book_commit"] == pins["wolfman"]["commit"]
            assert sdl_report["metadata"]["theme_commit"] == instead_report["metadata"]["instead_export_commit"] == pins["instead-am_i_a_monster_vn"]["commit"]
            assert sdl_report["metadata"]["base_theme_commit"] == instead_report["metadata"]["base_theme_commit"] == pins["instead"]["commit"]
            assert instead_report["metadata"]["instead_binary"] == str(instead)
            row.update(status="passed", steps=len(sdl_report["steps"]),
                       seconds=round(time.monotonic() - began, 3))
            print(f"{name}: 0/0/0, {row['steps']} контрольных точек, ok=true, errors=[], clean=true, leftover=false", flush=True)
            write(root / "summary.json", status)
        except (OSError, RuntimeError, AssertionError, ValueError, KeyError, IndexError) as error:
            row.update(status="failed", error_type=type(error).__name__, error=str(error),
                       seconds=round(time.monotonic() - began, 3))
            status["status"] = "failed"
            status["first_failed"] = name
            write(root / "summary.json", status)
            raise
assert digest(player) == manifest["player_sha256"]
status["status"] = "passed"
write(root / "summary.json", status)
print("Каталог 22/22, по одной попытке на маршрут", flush=True)
