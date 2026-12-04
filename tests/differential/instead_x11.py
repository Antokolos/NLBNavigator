"""Диагностика команд, геометрии и кадров Linux-раннера INSTEAD."""

from contextvars import ContextVar
import json
import re
import shlex
import stat
import subprocess
import sys
import time


CURRENT_DIAGNOSTICS = ContextVar("instead_diagnostics", default=None)
WINDOW_CLASS = "NLB-Instead-Route"
OPENBOX_CONFIG = """<openbox_config xmlns="http://openbox.org/3.4/rc">
  <theme><keepBorder>no</keepBorder></theme>
  <applications>
    <application class="NLB-Instead-Route">
      <decor>no</decor>
      <position force="yes"><x>0</x><y>0</y></position>
    </application>
  </applications>
</openbox_config>
"""


class Diagnostics:
    def __init__(self, directory):
        self.directory = directory
        self.started = time.monotonic()
        self.phase = "setup"
        self.step = None

    def write(self, filename, data):
        try:
            with (self.directory / filename).open("a", encoding="utf-8") as output:
                output.write(json.dumps(data, ensure_ascii=False) + "\n")
        except OSError as error:
            print(f"[INSTEAD] диагностика {filename}: {error}", file=sys.stderr, flush=True)

    def event(self, kind, **fields):
        self.write("x11-diagnostics.jsonl", {"kind": kind, "phase": self.phase,
                   "step": self.step, "time_s": time.monotonic() - self.started, **fields})

    def failure(self, error, cleanup_errors=()):
        self.write("failure.jsonl", {"phase": self.phase, "step": self.step,
                   "time_s": time.monotonic() - self.started,
                   "type": type(error).__name__, "message": str(error),
                   "cleanup_errors": list(cleanup_errors)})


def _decoded(value):
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def run_command(command, timeout_seconds=5, env=None, cwd=None):
    diagnostics = CURRENT_DIAGNOSTICS.get()
    started = time.monotonic()
    fields = {"argv": list(map(str, command)), "timeout_s": timeout_seconds}
    try:
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True,
                                text=True, encoding="utf-8", errors="replace",
                                timeout=timeout_seconds)
    except (subprocess.TimeoutExpired, OSError) as error:
        if diagnostics:
            diagnostics.event("command", **fields, seconds=time.monotonic() - started,
                              status=type(error).__name__, error=str(error), rc=None,
                              stdout=_decoded(getattr(error, "stdout", None)),
                              stderr=_decoded(getattr(error, "stderr", None)))
        raise
    if diagnostics:
        diagnostics.event("command", **fields, seconds=time.monotonic() - started,
                          rc=result.returncode, stdout=result.stdout, stderr=result.stderr)
    return result


def command_output(result):
    return "\n".join(value for value in (result.stdout.strip(), result.stderr.strip()) if value)


def require_command(result, label):
    if result.returncode != 0:
        raise RuntimeError(f"{label}, код {result.returncode}: {command_output(result)}")


def geometry(text):
    values = [re.search(pattern, text) for pattern in (
        r"Absolute upper-left X:\s+(-?\d+)", r"Absolute upper-left Y:\s+(-?\d+)",
        r"Width:\s+(\d+)", r"Height:\s+(\d+)")]
    return tuple(int(value[1]) for value in values) if all(values) else None


def check_bounds(bounds, root_size):
    x, y, width, height = bounds
    if (x < 0 or y < 0 or width <= 0 or height <= 0
            or x + width > root_size[0] or y + height > root_size[1]):
        raise RuntimeError(f"Окно INSTEAD {bounds} выходит за границы X11 root {root_size}")


def root_window(command):
    result = command(["xwininfo", "-root"], 3)
    require_command(result, "Недоступен X11 root")
    bounds = geometry(result.stdout)
    if not bounds or bounds[:2] != (0, 0) or min(bounds[2:]) <= 0:
        raise RuntimeError("Не определена геометрия X11 root")
    return bounds[2:]


def openbox_window(command, *, require_openbox=False):
    result = command(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK"], 3)
    require_command(result, "Не удалось проверить готовность Openbox")
    marker = re.search(r"window id # (0x[0-9a-fA-F]+)", result.stdout)
    if not marker:
        return None
    window = marker[1]
    result = command(["xprop", "-id", window, "_NET_SUPPORTING_WM_CHECK", "_NET_WM_NAME"], 3)
    if result.returncode != 0 and "BadWindow" in command_output(result):
        # При повторном использовании Xvfb свойство root может пережить Openbox.
        return None
    require_command(result, "Не удалось проверить служебное окно оконного менеджера")
    if f"window id # {window}" not in result.stdout:
        raise RuntimeError(f"Служебное окно {window} не подтверждает владение X11")
    if require_openbox and not re.search(r'_NET_WM_NAME\([^)]*\)\s*=\s*"Openbox"', result.stdout):
        raise RuntimeError(f"Служебное окно {window} не принадлежит Openbox")
    return window


def openbox_command(config, startup_marker):
    try:
        startup_marker.lstat()
    except FileNotFoundError:
        pass
    else:
        raise RuntimeError(f"Startup-маркер Openbox уже существует: {startup_marker}")
    # Openbox разбирает значение --startup как отдельную команду через GLib.
    startup_command = shlex.join(["touch", "--", str(startup_marker.absolute())])
    return ["openbox", "--sm-disable", "--config-file", str(config), "--startup", startup_command]


def wait_openbox(process, command, *, startup_marker, timeout=5):
    deadline = time.monotonic() + timeout
    window = None

    def check_process():
        if process.poll() is not None:
            raise RuntimeError(f"Openbox завершился при запуске с кодом {process.returncode}")

    def bounded_command(argv, command_timeout):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(argv, 0)
        return command(argv, min(command_timeout, remaining))

    while time.monotonic() < deadline:
        check_process()
        try:
            window = openbox_window(bounded_command, require_openbox=True)
        except subprocess.TimeoutExpired as error:
            check_process()
            raise RuntimeError("Openbox не подтвердил EWMH-маркер: истёк срок команды X11") from error
        except (OSError, RuntimeError):
            check_process()
            raise
        startup_ready = False
        if window:
            try:
                mode = startup_marker.lstat().st_mode
            except FileNotFoundError:
                pass
            else:
                if not stat.S_ISREG(mode):
                    raise RuntimeError(f"Некорректный startup-маркер Openbox: {startup_marker}")
                startup_ready = True
        check_process()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        if startup_ready:
            return window
        time.sleep(min(0.05, remaining))

    check_process()
    if window:
        if startup_ready:
            raise RuntimeError("Openbox подтвердил готовность после истечения срока")
        raise RuntimeError("Openbox подтвердил EWMH, но не создал startup-маркер в срок")
    raise RuntimeError("Openbox не опубликовал EWMH-маркер в срок")
