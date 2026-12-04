"""Команда внутри отдельного Xvfb. Openbox принадлежит только этому запуску."""
from contextlib import contextmanager
import ctypes
import os
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image

from common import lock, output, run, safe_path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests/differential"))
from instead_x11 import openbox_command, run_command, wait_openbox


@contextmanager
def window_manager(log):
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        raise RuntimeError("Отсутствует частная сессия D-Bus")
    root = Path(os.environ["NLB_ENV"])
    home = safe_path(Path(os.environ["HOME"]))
    config_dir = safe_path(Path(os.environ["XDG_CONFIG_HOME"]))
    if home == log or not home.is_relative_to(log) or home.stat().st_mode & 0o077 or config_dir != home / "config":
        raise RuntimeError("Нужен приватный профиль Openbox текущего запуска")
    config = config_dir / "openbox.xml"
    marker = home / ".openbox-started"
    command = openbox_command(config, marker)
    original = (root / "debian/etc/xdg/openbox/rc.xml").read_text()
    if original.count("</applications>") != 1:
        raise RuntimeError("Не найдена секция приложений Openbox")
    with config.open("x", encoding="utf-8") as stream:
        stream.write(original.replace("</applications>", (
            '<application class="*"><decor>no</decor><maximized>yes</maximized></application>'
            "</applications>")))
    root_property = ""

    def xprop(argv, timeout):
        nonlocal root_property
        result = run_command(argv, timeout)
        if argv[1] == "-root":
            root_property = result.stdout.strip()
        else:
            (log / "xprop.txt").write_text(root_property + "\n" + result.stdout.strip() + "\n")
        return result

    with (log / "openbox.log").open("xb") as stream:
        wm = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        try:
            wait_openbox(wm, xprop, startup_marker=marker, timeout=8)
            print("Живой Openbox подтвердил EWMH и startup-маркер", flush=True)
            yield
        finally:
            if wm.poll() is None:
                wm.terminate()
            code = wm.wait(timeout=4)
            print(f"Openbox wait={code}", flush=True)
            if code != 0 and sys.exc_info()[0] is None:
                raise RuntimeError(f"Неожиданный код Openbox: {code}")


def sdl_versions(root):
    expected = lock()
    libdir = root / "debian/usr/lib/x86_64-linux-gnu"
    libraries = (
        (root / "sdl/lib", "libSDL3.so.0", "SDL_GetVersion", "SDL_VERSION"),
        (libdir, "libSDL3_image.so.0", "IMG_Version", "IMAGE_VERSION"),
        (libdir, "libSDL3_ttf.so.0", "TTF_Version", "TTF_VERSION"),
        (root / "mixer/lib", "libSDL3_mixer.so.0", "MIX_Version", "MIXER_VERSION"),
    )
    loaded = []
    for directory, name, symbol, key in libraries:
        library = ctypes.CDLL(name)
        version = getattr(library, symbol)()
        formatted = f"{version // 1000000}.{version // 1000 % 1000}.{version % 1000}"
        paths = {line.split()[-1] for line in Path("/proc/self/maps").read_text().splitlines()
                 if f"/{name}." in line or line.endswith(f"/{name}")}
        required = (directory / name).resolve(strict=True)
        if paths != {str(required)} or formatted != expected[key]:
            raise RuntimeError(f"{name}: получены {formatted}, {sorted(paths)}, ожидались {expected[key]}, {required}")
        print(f"{name} {formatted} {required}", flush=True)
        loaded.append(library)
    sdl = loaded[0]
    sdl.SDL_Init.argtypes = [ctypes.c_uint32]
    sdl.SDL_Init.restype = ctypes.c_bool
    sdl.SDL_GetError.restype = ctypes.c_char_p
    sdl.SDL_GetCurrentVideoDriver.restype = ctypes.c_char_p
    sdl.SDL_GetCurrentAudioDriver.restype = ctypes.c_char_p
    if not sdl.SDL_Init(0x20 | 0x10):
        raise RuntimeError(f"SDL_Init: {sdl.SDL_GetError()!r}")
    try:
        if (sdl.SDL_GetCurrentVideoDriver(), sdl.SDL_GetCurrentAudioDriver()) != (b"x11", b"dummy"):
            raise RuntimeError("SDL выбрала неожиданные драйверы")
        print("SDL_Init: x11 и dummy", flush=True)
    finally:
        sdl.SDL_Quit()


def check(log):
    root = output(["xwininfo", "-root", "-stats"])
    (log / "xwininfo.txt").write_text(root + "\n")
    for field, value in (("Width", 1920), ("Height", 1080), ("Depth", 24)):
        if not re.search(rf"^\s*{field}:\s*{value}\s*$", root, re.M):
            raise RuntimeError(f"Неожиданная геометрия Xvfb: {field}")
    print(output(["xdotool", "getdisplaygeometry"]), flush=True)
    sdl_versions(Path(os.environ["NLB_ENV"]))
    png = log / "x11.png"
    run(["timeout", "--kill-after=1s", "5s", "import", "-window", "root",
         "-define", "png:compression-level=1", png])
    with Image.open(png) as image:
        image.verify()
    with Image.open(png) as image:
        image.load()
        if image.format != "PNG" or image.size != (1920, 1080):
            raise RuntimeError("Неожиданная геометрия захвата")
    print("PNG: 1920x1080, verify и load", flush=True)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    with window_manager(directory):
        if len(sys.argv) == 2:
            check(directory)
        else:
            run(sys.argv[2:])
