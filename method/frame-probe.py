"""Отдельная проверка стоимости PNG-захвата на неизменном root-окне."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image

base, source = (Path(arg).resolve(strict=True) for arg in sys.argv[1:])
with (base / "phases.jsonl").open("x", encoding="utf-8", buffering=1) as log:
    def invoke(command):
        started = time.monotonic_ns()
        result = subprocess.run(command, capture_output=True, text=True, timeout=12)
        report = {"argv": command, "seconds": (time.monotonic_ns() - started) / 1e9,
                  "rc": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
        log.write(json.dumps(report, ensure_ascii=False) + "\n")
        if result.returncode:
            raise RuntimeError(report)

    invoke(["xdpyinfo"])
    invoke(["display", "-window", "root", str(source)])
    fingerprints = set()
    for iteration in range(5):
        variants = ("standard", "fast") if iteration % 2 == 0 else ("fast", "standard")
        for variant in variants:
            target = base / f"{iteration}-{variant}.png"
            convert = ["import", "-window", "root"]
            if variant == "fast":
                convert += ["-define", "png:compression-level=1"]
            invoke([*convert, str(target)])
            with Image.open(target) as frame:
                rgb = frame.convert("RGB")
                fingerprints.add(hashlib.sha256(rgb.tobytes()).hexdigest())
                for level in (6, 1):
                    output = target.with_suffix(f".pillow-{level}.png")
                    started = time.monotonic_ns()
                    rgb.save(output, compress_level=level)
                    elapsed = (time.monotonic_ns() - started) / 1e9
                    log.write(json.dumps({"operation": "pillow", "input": target.name,
                                          "level": level, "seconds": elapsed,
                                          "bytes": output.stat().st_size}) + "\n")
                    with Image.open(output) as check:
                        fingerprints.add(hashlib.sha256(check.convert("RGB").tobytes()).hexdigest())
            log.write(json.dumps({"capture": target.name, "bytes": target.stat().st_size,
                                  "size": rgb.size}) + "\n")
    print(json.dumps({"decoded_rgb_sha256": sorted(fingerprints)}, indent=2))
    if len(fingerprints) != 1:
        sys.exit(1)
