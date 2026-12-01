"""Наблюдение фаз штатного раннера, без изменения его вердикта."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

repo = Path(sys.argv.pop(1)).resolve(strict=True)
events_path = Path(sys.argv.pop(1))
mode = sys.argv.pop(1)
sys.path.insert(0, str(repo / "tests/differential"))
import run_route as runner

events = events_path.open("x", buffering=1, encoding="utf-8")
origin = time.monotonic_ns()


def mark(kind, **fields):
    events.write(json.dumps({"kind": kind, "t_ns": time.monotonic_ns(), **fields},
                            ensure_ascii=False) + "\n")


def simple(value):
    return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else value


def own_xvfb():
    """Получить pidfd Xvfb только из дерева нашего xvfb-run."""
    import signal
    ppid = os.getppid()
    wrapper = Path(f"/proc/{ppid}/cmdline").read_bytes().split(b"\0")
    if not any(arg.endswith(b"/xvfb-run") or arg == b"xvfb-run" for arg in wrapper):
        raise RuntimeError("Ожидался собственный родитель xvfb-run")
    display = os.environ["DISPLAY"].encode()
    matches = []
    for item in Path("/proc").iterdir():
        if not item.name.isdecimal():
            continue
        pid = item.name
        status = item / "status"
        try:
            if f"PPid:\t{ppid}\n" not in status.read_text():
                continue
            fmt = (item / "cmdline").read_bytes().split(b"\0")
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if not fmt or Path(os.fsdecode(fmt[0])).name != "Xvfb" or display not in fmt[1:]:
            continue
        fd = os.pidfd_open(int(pid))
        if f"PPid:\t{ppid}\n" not in status.read_text():
            os.close(fd)
            raise RuntimeError("Родитель Xvfb изменился")
        matches.append((fd, int(pid)))
    if len(matches) != 1:
        for fd, _ in matches:
            os.close(fd)
        raise RuntimeError("Не удалось однозначно подтвердить собственный Xvfb")
    return matches[0], signal


original_run = runner.run_command
injected = False


def command(args, timeout_seconds=5, env=None, cwd=None):
    global injected
    token = time.monotonic_ns()
    mark("command_start", token=token, argv=args, limit_s=timeout_seconds)
    inject = not injected and (mode == "window-stop" and args[0] == "xwininfo" or
                              mode == "capture-stop" and "import" in args)
    owned = None
    try:
        if inject:
            owned, signal = own_xvfb()
            signal.pidfd_send_signal(owned[0], signal.SIGSTOP)
            injected = True
            mark("injected", mode=mode, pid=owned[1], token=token)
        result = original_run(args, timeout_seconds, env, cwd)
    except subprocess.TimeoutExpired as error:
        mark("command_timeout", token=token, argv=args, limit_s=timeout_seconds,
             elapsed_ns=time.monotonic_ns() - token, output=simple(error.output),
             stderr=simple(error.stderr))
        raise
    else:
        mark("command_exit", token=token, argv=args, rc=result.returncode,
             elapsed_ns=time.monotonic_ns() - token, combined=result.stdout)
        return result
    finally:
        if owned is not None:
            try:
                signal.pidfd_send_signal(owned[0], signal.SIGCONT)
                mark("resumed", pid=owned[1], token=token)
            finally:
                os.close(owned[0])


original_capture = runner.capture_root


def capture(path, window, pid=None):
    token = time.monotonic_ns()
    mark("frame_start", token=token, name=path.name, window=list(window), pid=pid)
    try:
        return original_capture(path, window, pid)
    finally:
        mark("frame_end", token=token, present=path.is_file(),
             bytes=path.stat().st_size if path.is_file() else 0,
             elapsed_ns=time.monotonic_ns() - token)


original_read = runner.read_instead_trace
last_trace = None


def trace(path):
    global last_trace
    token = time.monotonic_ns()
    rows = original_read(path)
    current = (len(rows), rows[-1].get("seq") if rows else None)
    if current != last_trace:
        start = last_trace[0] if last_trace and current[0] >= last_trace[0] else 0
        mark("trace_observed", count=current[0], last_seq=current[1],
             elapsed_ns=time.monotonic_ns() - token,
             rows=[{key: row.get(key) for key in
                    ("seq", "kind", "command", "page_id", "screen_kind", "portion_index")}
                   for row in rows[start:]])
        last_trace = current
    return rows


runner.run_command = command
runner.capture_root = capture
runner.read_instead_trace = trace
mark("start", argv=sys.argv[1:], mode=mode, display=os.getenv("DISPLAY"), origin=origin)
try:
    result = runner.main()
except Exception as error:
    import traceback
    mark("exception", exception_type=type(error).__name__, msg=str(error))
    traceback.print_exc()
    sys.exit(1)
else:
    mark("finish", rc=result)
    sys.exit(result)
