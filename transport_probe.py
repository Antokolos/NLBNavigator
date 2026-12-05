import errno
import json
import os
from pathlib import Path
import signal
import sys
import threading
import time

repo = Path("/workspace/NLBNavigator")
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import Cancellation, run_command

task = Path(__file__).resolve().parent
ubuntu = task / "ubuntu/usr/bin"
shim = task / "shim"
os.environ["PATH"] = f"{ubuntu}{os.pathsep}{os.environ['PATH']}"
os.environ["CI286_EXPERIMENT_XVFB_RUN"] = str(ubuntu / "xvfb-run")
stdout = b"stdout: CI286 sentinel\n"
stderr = b"stderr: CI286 sentinel\n"
start = r"""
import errno
import os
from pathlib import Path
import sys

assert sys.argv[1] == "literal argument ; with spaces"
assert os.environ["DISPLAY"]
assert Path(os.environ["XAUTHORITY"]).is_file()
assert os.environ["DBUS_SESSION_BUS_ADDRESS"]
for descriptor in (8, 9):
    try:
        os.fstat(descriptor)
    except OSError as error:
        assert error.errno == errno.EBADF
    else:
        raise AssertionError(f"fd {descriptor} leaked into payload")
os.write(1, b"stdout: CI286 sentinel\n")
os.write(2, b"stderr: CI286 sentinel\n")
"""

def probe(label, prefix, display, program, seconds=12, cancellation=None):
    log = task / label
    outcome = run_command(
        [sys.executable, "-B", "-c", start + program, "literal argument ; with spaces"],
        log, repo, seconds, display=display, path_prefix=prefix, cancellation=cancellation,
    )
    captured = (log / "stdout.log").read_bytes(), (log / "stderr.log").read_bytes()
    print(label, json.dumps(outcome, ensure_ascii=False, sort_keys=True))
    print(label, "stdout", repr(captured[0]), "stderr", repr(captured[1]))
    assert outcome["clean"] is True and outcome["leftover"] is False
    assert outcome["supervisor_error"] is None and outcome["monitor_exit"] == 0
    assert outcome["reaped"]
    return outcome, captured

original, merged = probe("ubuntu-stock", ubuntu, 666, "\nraise SystemExit(37)\n")
assert original["exit"] == 37 and not original["timed_out"] and not original["cancelled"]
assert merged == (stdout + stderr, b"")

wrapped, separate = probe("ubuntu-wrapped", shim, 667, "\nraise SystemExit(37)\n")
assert wrapped["exit"] == 37 and not wrapped["timed_out"] and not wrapped["cancelled"]
assert separate == (stdout, stderr)

noise, extra = probe(
    "ubuntu-wrapped-extra-error", shim, 668,
    '\nos.write(2, b"foreign diagnostic\\n")\nraise SystemExit(1)\n',
)
assert noise["exit"] == 1 and extra == (stdout, stderr + b"foreign diagnostic\n")

timeout, partial = probe("ubuntu-wrapped-timeout", shim, 669, "\nimport time\ntime.sleep(30)\n", seconds=3)
assert timeout["timed_out"] and not timeout["cancelled"]
assert partial == (stdout, stderr)

cancel = Cancellation()
def request_when_payload_started():
    marker = task / "ubuntu-wrapped-cancelled/stdout.log"
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if marker.is_file() and marker.read_bytes() == stdout:
            cancel.request(signal.SIGTERM)
            return
        time.sleep(0.02)

thread = threading.Thread(target=request_when_payload_started)
thread.start()
try:
    stopped, partial = probe("ubuntu-wrapped-cancelled", shim, 670, "\nimport time\ntime.sleep(30)\n",
                             seconds=12, cancellation=cancel)
finally:
    thread.join()
assert stopped["cancelled"] and stopped["cancel_signal"] == "SIGTERM" and not stopped["timed_out"]
assert partial == (stdout, stderr)
print("Все 5 транспортных проверок прошли.")
