"""Контроль и опыт с одним отставанием процесса до пакета событий."""
import json
import os
from pathlib import Path
import runpy
import signal
import sys
import time

root = Path(__file__).resolve().parents[1]
repo = root / "repo"
observe_log = Path(sys.argv[2])
mode = sys.argv[3]
sys.argv[3] = "normal"
sys.path.insert(0, str(repo / "tests/differential"))
import run_route as runner

previous_frame = None
player_pid = None
fd = None
sent = 0
done = False
ledger = (observe_log.parent / "intervention.jsonl").open("x", buffering=1)


def log(kind, **details):
    ledger.write(json.dumps({"kind": kind, "t_ns": time.monotonic_ns(),
                            "mode": mode, **details}) + "\n")


def ownership(pid):
    path = Path(f"/proc/{pid}")
    return (f"PPid:\t{os.getpid()}\n" in (path / "status").read_text()
            and (path / "exe").resolve(strict=True) ==
            Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead").resolve(strict=True))


def release():
    global fd
    if fd is not None:
        try:
            signal.pidfd_send_signal(fd, signal.SIGCONT)
            log("resumed", pid=player_pid, clicks=sent)
        finally:
            os.close(fd)
            fd = None


original_command = runner.run_command


def command(args, *other):
    global fd, sent, done
    in_batch = previous_frame == "11-wolfiness-positive-outcome.png" and args[3:5] == ["xdotool", "click"]
    if mode == "delayed-player" and in_batch and not done and fd is None:
        if not ownership(player_pid):
            raise RuntimeError("Не подтверждён собственный дочерний процесс INSTEAD")
        fd = os.pidfd_open(player_pid)
        if not ownership(player_pid):
            os.close(fd)
            fd = None
            raise RuntimeError("Изменилась принадлежность процесса INSTEAD")
        signal.pidfd_send_signal(fd, signal.SIGSTOP)
        log("paused", pid=player_pid)
    result = original_command(args, *other)
    if in_batch:
        sent += 1
        log("click", counter=sent, rc=result.returncode)
        if sent == 3 and fd is not None:
            release()
            done = True
    return result


original_capture = runner.capture_root


def capture(path, window, pid):
    global previous_frame, player_pid
    release()
    previous_frame = path.name
    player_pid = pid
    return original_capture(path, window, pid)


runner.run_command = command
runner.capture_root = capture
log("start")
try:
    runpy.run_path(str(root / "work/observe.py"), run_name="__main__")
finally:
    release()
    ledger.close()
