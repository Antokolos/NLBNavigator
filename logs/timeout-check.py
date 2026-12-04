from pathlib import Path
import os
import subprocess
import sys

scratch = Path(__file__).resolve().parent
test = scratch / "timeout-check"
test.mkdir(mode=0o700)
repo = Path("/workspace/NLBNavigator")
tree = scratch / "runs/task.4gzuGjUA/diagnostic-copy"
player = test / "fake-player"
player.write_text("#!/usr/bin/python3\nimport os, time\nos.write(1, b'partial stdout\\n')\nos.write(2, b'partial stderr \\xff\\n')\ntime.sleep(20)\n")
player.chmod(0o700)
results = []
for label, runner in (("original", repo / "tests/differential/run_route.py"),
                      ("diagnostic", tree / "tests/differential/run_route.py")):
    out = test / label
    route = repo / "tests/differential/routes/wolfman-opening.json"
    cmd = [sys.executable, "-B", str(runner), "--route", str(route), "--runtime", "nlbnavigator",
           "--timeout", "1", "--player", str(player), "--book", str(test), "--theme", str(test),
           "--base-theme", str(test), "--output", str(out)]
    result = subprocess.run(cmd, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=4)
    print(f"{label}: exit={result.returncode}, runner.log={(out / 'runner.log').is_file()}", flush=True)
    print(result.stdout.decode())
    assert result.returncode == 1 and b"timed out after 1 seconds" in result.stdout
    assert not (out / "route-report.json").exists()
assert not (test / "original/runner.log").exists()
partial = (test / "diagnostic/runner.log").read_bytes()
assert partial == b"partial stdout\npartial stderr \xff\n", partial
print(f"partial_bytes={len(partial)}: {partial!r}")
