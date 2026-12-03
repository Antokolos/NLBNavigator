import datetime, json, os, subprocess, sys, time
from pathlib import Path
root=Path(__file__).resolve().parent
label=sys.argv[1]
command=sys.argv[2:]
started=time.monotonic()
print(f"{label} …",flush=True)
with (root/'logs'/f'{label}.log').open('xb') as stream:
    result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
entry=dict(test=label,argv=command,exit_code=result.returncode,seconds=round(time.monotonic()-started,3),utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
with (root/'logs'/'commands.jsonl').open('a') as f:
    f.write(json.dumps(entry,ensure_ascii=False)+"\n")
print(f"{label} exit={result.returncode} seconds={entry['seconds']}",flush=True)
raise SystemExit(result.returncode)
