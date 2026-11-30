"""Изолированный Linux-запуск с ожиданием и уборкой собственного дерева детей."""
import ctypes
import json
import os
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

POLL = 0.025
NATURAL_EXIT = 0.5
TERM_GRACE = 1.0
KILL_GRACE = 3.0
PR_SET_CHILD_SUBREAPER = 36


def child_subreaper():
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number))


def direct_children():
    parent = str(os.getpid())
    children = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isascii() or not entry.name.isdecimal():
            continue
        try:
            fields = (entry / "stat").read_text(errors="replace").rpartition(")")[2].split()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if len(fields) > 1 and fields[1] == parent:
            children.append(int(entry.name))
    return children


def reap(exits):
    while True:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return True
        if not pid:
            return False
        exits[pid] = os.waitstatus_to_exitcode(status)


def send_owned(sig, deliveries, signalled):
    # Прямые дети принадлежат только этому выделенному наблюдателю. Пока он
    # не вызовет waitpid, PID умершего ребёнка не переиспользуется.
    for pid in direct_children():
        if pid in signalled:
            continue
        try:
            fd = os.pidfd_open(pid)
        except ProcessLookupError:
            continue
        try:
            # Ядро подтверждает, что открытый pidfd относится к нашему ребёнку.
            os.waitid(os.P_PIDFD, fd, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            signal.pidfd_send_signal(fd, sig)
            deliveries.append({"pid": pid, "signal": sig.name})
            signalled.add(pid)
        except (ChildProcessError, ProcessLookupError):
            pass
        finally:
            os.close(fd)


def drain(exits, seconds, sig=None, deliveries=None):
    deadline = time.monotonic() + seconds
    signalled = set()
    while not reap(exits):
        if time.monotonic() >= deadline:
            return False
        if sig is not None:
            send_owned(sig, deliveries, signalled)
        time.sleep(POLL)
    return True


def supervise(directory, seconds, command):
    child_subreaper()
    # Проверка доступности /proc и pidfd до запуска игровых процессов.
    if os.readlink("/proc/self") != str(os.getpid()):
        raise RuntimeError("/proc и процесс используют разные пространства PID")
    fd = os.pidfd_open(os.getpid())
    os.close(fd)
    if not hasattr(signal, "pidfd_send_signal") or not hasattr(os, "P_PIDFD"):
        raise RuntimeError("Linux Python не предоставляет pidfd_send_signal")
    cancelled = False

    def cancel(_signum, _frame):
        nonlocal cancelled
        cancelled = True

    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGINT, cancel)
    exits, signals = {}, []
    started = time.monotonic()
    with (directory / "stdout.log").open("xb") as stdout, (directory / "stderr.log").open("xb") as stderr:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
        deadline = started + seconds
        while not cancelled and time.monotonic() < deadline:
            reap(exits)
            if process.pid in exits:
                break
            time.sleep(POLL)
        timed_out = process.pid not in exits and not cancelled
        # Осиротевшие потомки, в том числе setsid(), усыновляются этим subreaper.
        # Короткое ожидание допускает штатный выход Xvfb после выхода оболочки.
        clean = drain(exits, 0 if timed_out or cancelled else NATURAL_EXIT)
        leftover = not clean and not timed_out and not cancelled
        if not clean:
            clean = drain(exits, TERM_GRACE, signal.SIGTERM, signals)
        if not clean:
            clean = drain(exits, KILL_GRACE, signal.SIGKILL, signals)
        process.returncode = exits.get(process.pid)
    return {"exit": process.returncode, "pid": process.pid, "timed_out": timed_out, "cancelled": cancelled,
            "clean": clean, "leftover": leftover, "signals": signals, "reaped": exits,
            "seconds": round(time.monotonic() - started, 3)}


def isolated_environment(profile):
    profile.mkdir(mode=0o700)
    for name in ("config", "data", "cache", "runtime", "tmp"):
        (profile / name).mkdir(mode=0o700)
    return dict(os.environ, HOME=str(profile), USERPROFILE=str(profile),
                XDG_CONFIG_HOME=str(profile / "config"), XDG_DATA_HOME=str(profile / "data"),
                XDG_CACHE_HOME=str(profile / "cache"), XDG_RUNTIME_DIR=str(profile / "runtime"),
                APPDATA=str(profile / "data"), LOCALAPPDATA=str(profile / "cache"),
                TMPDIR=str(profile / "tmp"), TMP=str(profile / "tmp"), TEMP=str(profile / "tmp"),
                SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="x11", LP_NUM_THREADS="1",
                OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")


def private_bus(directory):
    # Abstract-сокет не зависит от длины пути и не использует общий /tmp.
    config = directory / "session-bus.conf"
    address = "unix:abstract=nlb-save-load-" + uuid.uuid4().hex
    with config.open("x", encoding="utf-8") as output:
        output.write(
            "<busconfig><type>session</type><auth>EXTERNAL</auth>"
            f"<listen>{address}</listen>"
            '<policy context="default"><allow send_destination="*"/>'
            '<allow receive_sender="*"/><allow own="*"/></policy></busconfig>\n'
        )
    return ["dbus-run-session", f"--config-file={config}", "--"]


def run_command(command, log, cwd, timeout, *, display=None):
    log.mkdir(parents=True, mode=0o700)
    env = isolated_environment(log / "profile")
    command = list(map(str, command))
    if display is not None:
        command = [*private_bus(log), "xvfb-run", "-a", "-n", str(display), "-e", str(log / "xvfb.log"), "-s",
                   "-screen 0 1920x1080x24 -noreset", *command]
    (log / "command.json").write_text(json.dumps(command, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (log / "supervisor.log").open("xb") as diagnostics:
        monitor = subprocess.Popen([sys.executable, __file__, str(log), str(timeout), *command],
                                   env=env, cwd=cwd, stdout=diagnostics, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            code = monitor.wait()
        except BaseException:
            monitor.terminate()
            monitor.wait(timeout=TERM_GRACE + KILL_GRACE + NATURAL_EXIT + 2)
            raise
    path = log / "process.json"
    if code != 0 or not path.is_file():
        raise RuntimeError(f"Наблюдатель завершился с кодом {code}, см. {log / 'supervisor.log'}")
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    output = Path(sys.argv[1])
    result = supervise(output, float(sys.argv[2]), sys.argv[3:])
    (output / "process.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
