"""Прочитать состояние процесса, совпадающего по точному бинарнику и аргументу --script."""
from datetime import datetime, timezone
from pathlib import Path
import sys

exe, run=map(Path,sys.argv[1:])
print(datetime.now(timezone.utc).isoformat(), "Снимок /proc во время штатного ожидания.")
for process in sorted(Path("/proc").glob("[0-9]*")):
    try:
        argv=(process/"cmdline").read_bytes().decode(errors="replace").split("\0")
    except (OSError, ValueError):
        continue
    if argv[0] != str(exe) or str(run/"nlbnavigator/route.script") not in argv:
        continue
    print("pid",process.name)
    try:
        for line in (process/"status").read_text().splitlines():
            if line.startswith(("State:","Threads:","PPid:")):
                print(line)
        print("wchan", (process/"wchan").read_text())
        libraries = {
            line.split()[-1] for line in (process/"maps").read_text().splitlines()
            if any(s in line for s in ("libSDL", "libGL", "vulkan", "dri.so", "libX11"))
        }
        for library in sorted(libraries):
            print(library)
    except OSError as error:
        print(type(error).__name__, error.filename, "errno=",error.errno)
    print("state-log exists:", (run/"nlbnavigator/state-log.jsonl").exists())
