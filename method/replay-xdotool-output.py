import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
repo = root / "repo-acceptance"
sys.path.insert(0, str(repo / "tests/differential"))
import run_route

tested_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
assert tested_head == "1159bade80646125925e2239c3715ecf87a4b0e5"
command = ["xdotool", "search", "--onlyvisible", "--pid", "123"]
outcomes = []
for code, stdout, stderr in ((1, "", "X Error: контролируемый пример\n"), (0, "X\n", "")):
    result = subprocess.CompletedProcess(command, code, stdout, stderr)
    with patch.object(run_route, "IS_WINDOWS", False), patch.object(
        run_route, "run_command", return_value=result,
    ) as mocked:
        try:
            run_route.find_instead_window(123)
        except RuntimeError as error:
            calls = [call.args[0] for call in mocked.call_args_list]
            assert calls == [command]
            outcomes.append({"exit": 0, "result": "rejected", "command": command,
                             "simulated_rc": code, "simulated_stdout": stdout,
                             "simulated_stderr": stderr, "diagnostic": str(error),
                             "calls": calls})
        else:
            raise AssertionError("Некорректные данные xdotool приняты за ID окна")
print(json.dumps({"tested_head": tested_head, "cases": outcomes}, ensure_ascii=False, indent=2))
