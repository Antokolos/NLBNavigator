import json
import os
from pathlib import Path
import subprocess
import sys
import time

attempt = Path(sys.argv[1])
observer = sys.argv[2]
player = "/usr/bin/xmessage"
with subprocess.Popen([player, "-title", "NLBNavigator synthetic observer", "synthetic observer"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as child:
    try:
        start = time.monotonic()
        while time.monotonic() - start < 5:
            tree = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, timeout=0.5)
            if b"NLBNavigator synthetic observer" in tree.stdout:
                break
            if child.poll() is not None:
                raise RuntimeError(f"xmessage exit {child.returncode}")
            time.sleep(0.05)
        else:
            raise RuntimeError("Окно синтетического процесса не найдено")
        fixture = {"runner_pid": os.getpid(), "player": player,
                   "display": os.environ["DISPLAY"], "xauthority": os.environ["XAUTHORITY"],
                   "launch_ns": time.monotonic_ns() - 61_000_000_000}
        (attempt / "nlbnavigator/x11-session.json").write_text(json.dumps(fixture))
        subprocess.run([sys.executable, "-B", observer, attempt], check=True, timeout=10)
        data = json.loads((attempt / "observation.json").read_bytes())
        assert any(proc["pid"] == child.pid and proc["player_confirmed_by_argv"] for proc in data["processes"]), data
        assert any("IsViewable" in reply.get("stdout", "") for reply in data["x11"]), data
        assert not data["state_log_exists_after"]
        print("synthetic observer: PID confirmed, WM collected, IsViewable, state-log absent")
    finally:
        if child.poll() is None:
            child.terminate()
        child.wait(timeout=2)
