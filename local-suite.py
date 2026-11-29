from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Empty, Queue
import json
import os
import subprocess
import time

work = Path(__file__).resolve().parent
repo = Path("/workspace/nlb-issue76.nHxaHSiy/repo")
catalog = json.loads((repo / "tests/differential/catalog.json").read_text())
jobs = Queue()
jobs.put(("check", "save_load", "701"))
jobs.put(("check", "save_portion", "702"))
jobs.put(("check", "achievement", "703", "--case-timeout", "800"))
assert len(catalog["routes"]) == 22
for index, route in enumerate(catalog["routes"]):
    jobs.put(("pair", route["id"], str(710 + index), route["path"]))


def worker(wait_for_matrix):
    while wait_for_matrix and not (work / "matrix.complete").is_file():
        if jobs.empty():
            return
        time.sleep(10)
    while True:
        try:
            args = jobs.get_nowait()
        except Empty:
            return
        env = dict(os.environ, NLB_CLICK_PAUSE="0.27")
        proc = subprocess.run(["bash", str(work / "run-final.sh"), *args], cwd=repo, env=env)
        print(f"{args[1]}: код оболочки {proc.returncode}", flush=True)


with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(worker, (False, False, True)))
