"""Только чтение часов и флагов файлов для планирования одного снимка."""
from pathlib import Path
import json
import sys
import time

r=Path(__file__).resolve().parent/"runs"
label=sys.argv[1]
log=r/f"{label}.log"
result={"label":label,"done":(r/f"{label}.exit").is_file()}
if log.is_file():
    line=log.read_text(encoding="utf-8",errors="replace").splitlines()
    if line and line[0].startswith("Попытка SDL "):
        attempt=Path(line[0].split(": ",1)[1])
        assert attempt.resolve()==attempt and attempt.parent==r
        state=attempt/"nlbnavigator/state-log.jsonl"
        session=attempt/"nlbnavigator/x11-session.json"
        result["state"]=state.exists()
        result["attempt"]=str(attempt)
        if session.is_file():
            doc=json.loads(session.read_bytes())
            result["age"]=(time.monotonic_ns()-doc["launch_ns"])/1e9
print(json.dumps(result))
