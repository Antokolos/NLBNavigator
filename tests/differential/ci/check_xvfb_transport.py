"""Проверка транспорта матрицы через штатный Linux-наблюдатель."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

DIFFERENTIAL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DIFFERENTIAL))

from save_load_process import run_command  # noqa: E402

STDOUT = b"Wolfman Xvfb stdout\n"
STDERR = b"Wolfman Xvfb stderr\n"
EXIT = 37


def probe():
    for fd in (8, 9):
        if os.path.lexists(f"/proc/self/fd/{fd}"):
            raise RuntimeError(f"Служебный дескриптор {fd} открыт в дочерней команде")
    geometry = subprocess.check_output(["xdotool", "getdisplaygeometry"])
    if geometry != b"1920 1080\n":
        raise RuntimeError(f"Неожиданный ответ X11: {geometry!r}")
    address = os.environ.get("DBUS_SESSION_BUS_ADDRESS", "")
    if not address.startswith("unix:abstract=nlb-save-load-"):
        raise RuntimeError(f"Не запущена частная D-Bus-сессия: {address!r}")
    bus_id = subprocess.check_output([
        "dbus-send", "--session", "--print-reply=literal", "--dest=org.freedesktop.DBus",
        "/org/freedesktop/DBus", "org.freedesktop.DBus.GetId",
    ])
    if not re.fullmatch(rb" +[0-9a-f]{32}\n?", bus_id):
        raise RuntimeError(f"Неожиданный ответ D-Bus: {bus_id!r}")
    sys.stdout.buffer.write(STDOUT)
    sys.stderr.buffer.write(STDERR)
    return EXIT


def verify_transport(log, result):
    for filename, expected in (("stdout.log", STDOUT), ("stderr.log", STDERR)):
        seen = (log / filename).read_bytes()
        if seen != expected:
            raise ValueError(f"Xvfb preflight: неверное содержимое {log / filename}: {seen[:512]!r}")
    if (result["exit"] != EXIT or result["monitor_exit"] != 0 or result["clean"] is not True
            or any(result[key] is not False for key in ("leftover", "timed_out", "cancelled"))
            or result["cancel_signal"] is not None or result["supervisor_error"] is not None):
        raise ValueError(f"Xvfb preflight: неподтверждённый исход, см. {log / 'process.json'}")


def main():
    if sys.argv[1:] == ["--probe"]:
        return probe()
    if len(sys.argv) != 2:
        raise SystemExit("check_xvfb_transport.py LOG_DIR")
    log = Path(sys.argv[1]).resolve()
    command = [sys.executable, "-B", Path(__file__).resolve(), "--probe"]
    result = run_command(command, log, DIFFERENTIAL.parents[1], 15, display=619)
    (log / "monitor.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    verify_transport(log, result)
    print("Xvfb preflight: X11 и D-Bus, раздельные потоки, exit 37, потомки завершились")
    return 0


if __name__ == "__main__":
    sys.exit(main())
