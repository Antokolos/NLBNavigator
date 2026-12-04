"""Один пассивный снимок ранее запущенной попытки SDL до завершения процесса."""
import errno
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

def observe(attempt):
    if (not attempt.is_relative_to("/workspace") or attempt.resolve(strict=True) != attempt
            or not attempt.name.startswith("task.") or attempt.stat().st_uid != os.getuid()
            or attempt.stat().st_mode & 0o077):
        raise ValueError("Нужен приватный каталог попытки")
    trial = json.loads((attempt / "trial.json").read_bytes())
    logs = attempt / "nlbnavigator"
    session = json.loads((logs / "x11-session.json").read_bytes())
    age = (time.monotonic_ns() - session["launch_ns"]) / 1e9
    if age < 45 or age >= 170 or (logs / "state-log.jsonl").exists():
        raise ValueError("Снимок нужен в 45–170 с при отсутствии state-log.jsonl")
    report = {"variant": trial["variant"], "age_s": age, "launch": session,
              "playthrough_bytes": (logs / "playthrough.log").stat().st_size if (logs / "playthrough.log").is_file() else None,
              "processes": [], "x11": []}

    def proc(path):
        try:
            return path.read_bytes()
        except OSError as error:
            return {"path": str(path), "errno": error.errno, "error": error.strerror}

    runner = session["runner_pid"]
    if not isinstance(runner, int) or runner <= 1:
        raise ValueError("Некорректный PID раннера")
    runner_argv = proc(Path(f"/proc/{runner}/cmdline"))
    if not isinstance(runner_argv, bytes):
        report["runner_access"] = runner_argv
    elif os.fsencode(str(attempt / "diagnostic-copy/tests/differential/run_route.py")) not in runner_argv.split(b"\0"):
        report["runner_access"] = "Записанный PID больше не принадлежит диагностическому раннеру"
    else:
        children = proc(Path(f"/proc/{runner}/task/{runner}/children"))
        if not isinstance(children, bytes):
            report["children_access"] = children
            if children["errno"] == errno.ENOENT:
                # Некоторые ядра не предоставляют файл children. При EACCES этот путь закрыт.
                try:
                    result = subprocess.run(["ps", "-o", "pid=", "--ppid", str(runner)],
                                            capture_output=True, timeout=2)
                    report["children_ps_exit"] = result.returncode
                    if result.returncode == 0:
                        children = result.stdout
                except (OSError, subprocess.TimeoutExpired) as error:
                    report["children_ps_error"] = str(error)
        if isinstance(children, bytes):
            for item in children.split():
                pid = int(item)
                root = Path(f"/proc/{pid}")
                argv = proc(root / "cmdline")
                if isinstance(argv, bytes) and argv.split(b"\0", 1)[0] != os.fsencode(session["player"]):
                    continue
                info = {"pid": pid, "player_confirmed_by_argv": isinstance(argv, bytes)}
                if not isinstance(argv, bytes):
                    info["argv_access"] = argv
                for name in ("status", "wchan", "maps"):
                    value = proc(root / name)
                    if isinstance(value, bytes):
                        lines = value.decode("utf-8", "replace").splitlines()
                        if name == "status":
                            lines = [line for line in lines if line.split(":", 1)[0]
                                     in {"Name", "State", "PPid", "Threads", "VmRSS"}]
                        if name == "maps":
                            lines = [line for line in lines if re.search(r"SDL|libGL|libEGL|mesa|/dri/|glvnd", line, re.I)]
                        value = lines
                    info[name] = value
                report["processes"].append(info)

    display = session["display"] or ""
    auth = Path(session["xauthority"] or "/")
    if (not re.fullmatch(r":\d+(?:\.\d+)?", display)
            or not auth.is_relative_to(attempt / "logs/nlbnavigator/profile/tmp")
            or auth.resolve() != auth or not auth.is_file() or auth.stat().st_uid != os.getuid()
            or auth.stat().st_mode & 0o077):
        report["x11_access"] = "Нет доступного обычного Xauthority из Xvfb текущей попытки"
        return report
    environment = dict(os.environ, DISPLAY=display, XAUTHORITY=str(auth))
    deadline = time.monotonic() + 8

    def query(argv):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return ""
        try:
            reply = subprocess.run(argv, env=environment, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=min(2, remaining))
            report["x11"].append({"argv": argv, "exit": reply.returncode,
                                  "stdout": reply.stdout, "stderr": reply.stderr})
            return reply.stdout
        except (subprocess.TimeoutExpired, OSError) as error:
            report["x11"].append({"argv": argv, "error": str(error)})
            return ""

    props = query(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK", "_NET_CLIENT_LIST", "_NET_ACTIVE_WINDOW"])
    wm = re.search(r"_NET_SUPPORTING_WM_CHECK[^\n]*window id # (0x[\da-fA-F]+)", props)
    if wm:
        query(["xprop", "-id", wm[1], "_NET_SUPPORTING_WM_CHECK", "_NET_WM_NAME", "_NET_WM_PID"])
    tree = query(["xwininfo", "-root", "-tree"])
    # Окно с известным названием проверяется первым. Неотображённые окна также есть в дереве.
    windows = re.findall(r'^\s*(0x[\da-fA-F]+)\s+([^\n]*)', tree, re.M)
    confirmed = {item["pid"] for item in report["processes"] if item["player_confirmed_by_argv"]}
    for window, title in sorted(windows, key=lambda pair: "NLBNavigator" not in pair[1])[:32]:
        details = query(["xprop", "-id", window, "_NET_WM_PID", "WM_CLASS", "WM_NAME",
                         "_NET_WM_NAME", "WM_STATE", "_NET_WM_STATE"])
        pid = re.search(r"_NET_WM_PID\(CARDINAL\)\s*=\s*(\d+)", details)
        if "NLBNavigator" in title or "NLBNavigator" in details or (pid and int(pid[1]) in confirmed):
            query(["xwininfo", "-id", window, "-stats"])
    report["state_log_exists_after"] = (logs / "state-log.jsonl").is_file()
    return report


if __name__ == "__main__":
    run = Path(sys.argv[1])
    data = observe(run)
    output = run / "observation.json"
    with output.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(output)
