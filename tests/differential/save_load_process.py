"""Изолированный Linux-запуск с ожиданием и уборкой собственного дерева детей."""
import ctypes
import json
import os
import signal
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

POLL = 0.025
NATURAL_EXIT = 0.5
TERM_GRACE = 1.0
KILL_GRACE = 3.0
PR_SET_CHILD_SUBREAPER = 36
CANCEL_WAIT = TERM_GRACE + KILL_GRACE + NATURAL_EXIT + 2


class Cancellation:
    def __init__(self):
        self.signal = None

    def request(self, number, _frame=None):
        # Обработчик работает в главном потоке. Он только сохраняет первый сигнал.
        if self.signal is None:
            self.signal = signal.Signals(number)

    @contextmanager
    def watch(self):
        handlers = {number: signal.signal(number, self.request)
                    for number in (signal.SIGINT, signal.SIGTERM)}
        try:
            yield self
        finally:
            for number, handler in handlers.items():
                signal.signal(number, handler)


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


def wait_game(pid, deadline, exits, cancellation):
    while cancellation.signal is None and time.monotonic() < deadline:
        reap(exits)
        if pid in exits:
            return
        time.sleep(POLL)


def supervise(directory, seconds, command):
    child_subreaper()
    # Проверка доступности /proc и pidfd до запуска игровых процессов.
    if os.readlink("/proc/self") != str(os.getpid()):
        raise RuntimeError("/proc и процесс используют разные пространства PID")
    fd = os.pidfd_open(os.getpid())
    os.close(fd)
    if not hasattr(signal, "pidfd_send_signal") or not hasattr(os, "P_PIDFD"):
        raise RuntimeError("Linux Python не предоставляет pidfd_send_signal")
    cancellation = Cancellation()
    exits, signals = {}, []
    started = time.monotonic()
    error = None
    with cancellation.watch(), (directory / "stdout.log").open("xb") as stdout, \
            (directory / "stderr.log").open("xb") as stderr:
        # До этой отметки игровой процесс запущен быть не может.
        (directory / "supervisor.ready").touch(exist_ok=False)
        process = None
        timed_out = False
        try:
            if cancellation.signal is None:
                process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
                wait_game(process.pid, started + seconds, exits, cancellation)
                timed_out = process.pid not in exits and cancellation.signal is None
        except BaseException as caught:
            error = f"{type(caught).__name__}: {caught}"
        finally:
            interrupted = timed_out or cancellation.signal is not None or error is not None
            # Осиротевшие потомки, в том числе setsid(), усыновляются этим subreaper.
            # Короткое ожидание допускает штатный выход Xvfb после выхода оболочки.
            clean = drain(exits, 0 if interrupted else NATURAL_EXIT)
            leftover = not clean and not interrupted
            if not clean:
                clean = drain(exits, TERM_GRACE, signal.SIGTERM, signals)
            if not clean:
                clean = drain(exits, KILL_GRACE, signal.SIGKILL, signals)
            if process is not None:
                process.returncode = exits.get(process.pid)
    return {"exit": process.returncode if process else None, "pid": process.pid if process else None,
            "timed_out": timed_out, "cancelled": cancellation.signal is not None,
            "cancel_signal": cancellation.signal.name if cancellation.signal else None,
            "supervisor_error": error, "clean": clean, "leftover": leftover,
            "signals": signals, "reaped": exits, "seconds": round(time.monotonic() - started, 3)}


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


def cancel_monitor(monitor, ready, number):
    deadline = time.monotonic() + 1
    while monitor.poll() is None and not ready.exists() and time.monotonic() < deadline:
        time.sleep(POLL)
    monitor.send_signal(number)
    try:
        return monitor.wait(timeout=CANCEL_WAIT)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"Наблюдатель {monitor.pid}: очистка после отмены не подтверждена") from error


def wait_monitor(monitor, ready, cancellation):
    if cancellation is None:
        return monitor.wait()
    while cancellation.signal is None:
        try:
            return monitor.wait(timeout=0.1)
        except subprocess.TimeoutExpired:
            pass
    return cancel_monitor(monitor, ready, cancellation.signal)


def run_command(command, log, cwd, timeout, *, display=None, cancellation=None, path_prefix=None):
    if cancellation is not None and cancellation.signal is not None:
        raise RuntimeError(f"Отмена до запуска: {cancellation.signal.name}")
    log.mkdir(parents=True, mode=0o700)
    env = isolated_environment(log / "profile")
    if path_prefix is not None:
        env["PATH"] = str(path_prefix) + os.pathsep + env["PATH"]
    command = list(map(str, command))
    if display is not None:
        command = [*private_bus(log), "xvfb-run", "-a", "-n", str(display), "-e", str(log / "xvfb.log"), "-s",
                   "-screen 0 1920x1080x24 -noreset", *command]
    (log / "command.json").write_text(json.dumps(command, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (log / "supervisor.log").open("xb") as diagnostics:
        monitor = subprocess.Popen([sys.executable, __file__, str(log), str(timeout), *command],
                                   env=env, cwd=cwd, stdout=diagnostics, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        ready = log / "supervisor.ready"
        try:
            code = wait_monitor(monitor, ready, cancellation)
        except BaseException:
            if monitor.poll() is None:
                cancel_monitor(monitor, ready, signal.SIGTERM)
            raise
    path = log / "process.json"
    if code != 0 or not path.is_file():
        raise RuntimeError(f"Наблюдатель завершился с кодом {code}, см. {log / 'supervisor.log'}")
    result = json.loads(path.read_text(encoding="utf-8"))
    return dict(result, monitor_pid=monitor.pid, monitor_exit=code)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    result = supervise(output, float(sys.argv[2]), sys.argv[3:])
    (output / "process.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
