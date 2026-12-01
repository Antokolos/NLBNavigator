import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import threading
import time

from PIL import Image

root = Path(__file__).resolve().parents[1]
repo = root / "repo-acceptance"
sys.path.insert(0, str(repo / "tests/differential"))
import run_route as runner

mode = sys.argv.pop(1)
evidence = Path(sys.argv.pop(1))
evidence.mkdir()
log = (evidence / "probe.jsonl").open("x", encoding="utf-8", buffering=1)
instead = Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead").resolve()
original_command = runner.run_command
original_capture = runner.capture_root
previous_frame = None
player = None
attempted = False
timer = None
click_count = 0


def record(kind, **details):
    log.write(json.dumps({"kind": kind, "t_ns": time.monotonic_ns(), **details},
                         ensure_ascii=False) + "\n")


def status(pid):
    path = Path("/proc") / str(pid)
    return dict(line.split(":", 1) for line in (path / "status").read_text().splitlines()
                if ":" in line)


def start_pause():
    global timer
    fd = os.pidfd_open(player)
    path = Path("/proc") / str(player) / "exe"
    try:
        assert int(status(player)["PPid"]) == os.getpid() and path.resolve(strict=True) == instead
        signal.pidfd_send_signal(fd, signal.SIGSTOP)
        record("paused", pid=player)
    except Exception:
        os.close(fd)
        raise

    def release():
        try:
            signal.pidfd_send_signal(fd, signal.SIGCONT)
            record("resumed", pid=player)
        finally:
            os.close(fd)

    timer = threading.Timer(0.262, release)
    timer.start()


def xvfb_pidfd():
    parent = os.getppid()
    wrapper = (Path("/proc") / str(parent) / "cmdline").read_bytes().split(b"\0")
    assert any(Path(os.fsdecode(arg)).name == "xvfb-run" for arg in wrapper)
    display = os.environ["DISPLAY"].encode()
    owned = []
    for path in Path("/proc").iterdir():
        if not path.name.isdecimal():
            continue
        try:
            if int(status(path.name)["PPid"]) != parent:
                continue
            argv = (path / "cmdline").read_bytes().split(b"\0")
            if Path(os.fsdecode(argv[0])).name == "Xvfb" and display in argv[1:]:
                owned.append(int(path.name))
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            pass
    assert len(owned) == 1
    pid = owned[0]
    fd = os.pidfd_open(pid)
    assert int(status(pid)["PPid"]) == parent
    return pid, fd


def command(args, *limits):
    global attempted, click_count
    if mode == "pause" and previous_frame == "11-wolfiness-positive-outcome.png" and args[3:5] == ["xdotool", "click"]:
        if not attempted:
            start_pause()
            attempted = True
        click_count += 1
        result = original_command(args, *limits)
        record("click", count=click_count, rc=result.returncode)
        return result
    stop_x = ((mode == "xwininfo" and args[:2] == ["xwininfo", "-id"])
              or (mode == "import" and args[3:4] == ["import"]))
    if stop_x and not attempted:
        attempted = True
        pid, fd = xvfb_pidfd()
        try:
            signal.pidfd_send_signal(fd, signal.SIGSTOP)
            record("xvfb-paused", pid=pid, argv=args)
            return original_command(args, *limits)
        finally:
            signal.pidfd_send_signal(fd, signal.SIGCONT)
            os.close(fd)
            record("xvfb-resumed", pid=pid)
    return original_command(args, *limits)


def signature(path):
    with Image.open(path) as frame:
        rgb = frame.convert("RGB")
        return hashlib.sha256(rgb.tobytes()).hexdigest(), rgb.size


def capture(path, bounds, pid, root_size=None):
    global previous_frame, player
    player = pid
    reference = None
    if mode == "rgb" and path.name in {"00-title.png", "03-opening-choices.png", "04-jump-over-fence.png"}:
        assert tuple(bounds[2:]) == (0, 0, 1920, 1080)
        reference = evidence / ("reference-" + path.name)
        argv = runner.timeout_command(["import", "-window", "root", str(reference)], 5)
        start = time.monotonic()
        result = runner.run_command(argv, 7)
        record("reference", argv=argv, rc=result.returncode, seconds=time.monotonic() - start,
               stdout=result.stdout, stderr=result.stderr)
        assert result.returncode == 0
    original_capture(path, bounds, pid, root_size)
    if reference:
        expected = signature(reference)
        actual = signature(path)
        record("rgb-compare", name=path.name, bounds=bounds, expected=expected, actual=actual,
               old_bytes=reference.stat().st_size, new_bytes=path.stat().st_size)
        assert actual == expected
    previous_frame = path.name


runner.run_command = command
runner.capture_root = capture
try:
    code = runner.main()
finally:
    if timer is not None:
        timer.join()
    log.close()
sys.exit(code)
