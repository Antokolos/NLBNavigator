import json
from pathlib import Path
import subprocess
import sys
import time

mode = sys.argv[1] if len(sys.argv) > 1 else "supervise"
root = Path(__file__).resolve().parents[1]
dest = root / "out/historical-xwininfo"
if mode == "supervise":
    sys.path.insert(0, str(root / "repo-acceptance/tests/differential"))
    from save_load_process import run_command
    output = run_command([sys.executable, str(Path(__file__).resolve()), "experiment"],
                         dest / "launch", root, 25, display=218)
    (dest / "outcome.json").write_text(json.dumps(output, indent=2) + "\n")
    print(output)
    raise SystemExit(output["exit"] if output["clean"] and not output["leftover"] else 1)

measurements = []
for arguments in (["-root"], ["-id", "X"], ["-root"]):
    command = ["xwininfo", *arguments]
    start = time.monotonic()
    try:
        child = subprocess.run(command, timeout=3, capture_output=True, text=True)
        entry = {"exit":child.returncode, "stdout":child.stdout, "stderr":child.stderr}
    except subprocess.TimeoutExpired as error:
        clean = lambda text: text.decode(errors="replace") if isinstance(text, bytes) else text
        entry = {"exit":None, "exception":type(error).__name__, "limit_seconds":error.timeout,
                 "stdout":clean(error.stdout), "stderr":clean(error.stderr)}
    entry.update(command=command, seconds=round(time.monotonic()-start, 6))
    measurements.append(entry)
    print(json.dumps(entry, ensure_ascii=False), flush=True)
(dest / "summary.json").write_text(json.dumps(measurements, ensure_ascii=False, indent=2) + "\n")
if measurements[0]["exit"] != 0 or measurements[-1]["exit"] != 0:
    raise SystemExit(1)
