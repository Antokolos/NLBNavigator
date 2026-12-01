"""Диагностика команд, геометрии и кадров Linux-раннера INSTEAD."""

from contextvars import ContextVar
import json
import re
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


def openbox_window(command):
    result = command(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK"], 3)
    require_command(result, "Не удалось проверить готовность Openbox")
    window = re.search(r"window id # (0x[0-9a-fA-F]+)", result.stdout)
    return window[1] if window else None


def wait_openbox(process, command, timeout=5):
    deadline = time.monotonic() + timeout
    while True:
        if process.poll() is not None:
            raise RuntimeError(f"Openbox завершился при запуске с кодом {process.returncode}")
        window = openbox_window(command)
        if window:
            result = command(["xprop", "-id", window, "_NET_SUPPORTING_WM_CHECK", "_NET_WM_NAME"], 3)
            require_command(result, "Не удалось проверить служебное окно Openbox")
            if (f"window id # {window}" in result.stdout
                    and re.search(r'_NET_WM_NAME\([^)]*\)\s*=\s*"Openbox"', result.stdout)):
                return window
            raise RuntimeError(f"Служебное окно {window} не подтверждает готовность Openbox")
        if time.monotonic() >= deadline:
            raise RuntimeError("Openbox не опубликовал готовность на X11")
        time.sleep(0.05)
