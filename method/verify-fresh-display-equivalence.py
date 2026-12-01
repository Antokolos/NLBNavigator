"""Сверка команд старта по первичным журналам до точечного изменения EWMH."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo-acceptance"
sys.path.insert(0, str(repo / "tests/differential"))
from instead_x11 import openbox_window

prior = "9128ff704d1d03d51a951fd0b599d76f75004053"
head = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
changed = subprocess.check_output(["git", "-C", repo, "diff", "--name-only", prior, head], text=True).splitlines()
assert changed == ["tests/differential/instead_x11.py", "tests/differential/test_instead_x11.py"]

cases = []
for mode in ("serial", "pressure", "catalog-parallel"):
    dest = root / "out/accepted" / mode
    for case in sorted(dest.iterdir()):
        log = case / "instead/x11-diagnostics.jsonl"
        if not (case / "instead/route-report.json").is_file() or not log.is_file():
            continue
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        phase = [row for row in rows if row["phase"] == "openbox_ready"]
        assert phase[0]["kind"] == "command" and phase[1]["kind"] == "started"
        commands = iter(row for row in phase if row["kind"] == "command")
        calls = []

        def command(argv, seconds):
            row = next(commands)
            assert row["argv"] == argv and row["timeout_s"] == seconds, (row, argv)
            calls.append(argv)
            return subprocess.CompletedProcess(argv, row["rc"], row["stdout"], row["stderr"])

        assert openbox_window(command) is None  # штатный preflight чистого дисплея
        assert len(calls) == 1
        ready = next(row["window_id"] for row in phase if row["kind"] == "ready")
        while (window := openbox_window(command, require_openbox=True)) is None:
            pass
        assert window == ready
        assert next(commands, None) is None
        cases.append({"mode":mode,"case":case.name,"calls":calls,"window":window})
result = {"tested_head":prior,"replayed_with":head,"changed_files":changed,"verified":len(cases),"cases":cases}
(root/"logs/fresh-display-equivalence.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k!="cases"},ensure_ascii=False))
