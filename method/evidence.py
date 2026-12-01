from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parents[1]
name, commit, source_name = sys.argv[1:4]
source = root / source_name
dest = root / ("evidence-" + name)
dest.mkdir(mode=0o700)
assert source.resolve(strict=True) == source

allowed = {
    "REVIEW_REPORT.md", "route-report.json", "comparison-report.json", "comparison-skipped.json",
    "report.json", "summary.json", "process.json", "progress.json", "README.md", "command.json",
    "build.log", "build-tests.log", "configure.log", "instead-state.tsv", "instead-state.partial.tsv",
    "instead-readiness.tsv",
    "x11-diagnostics.jsonl", "failure.jsonl", "x11-input.jsonl", "state-log.jsonl", "runner.log",
    "stdout.log", "stderr.log", "session.log", "openbox.log", "xvfb.log", "supervisor.log",
    "probe.jsonl", "outcome.json", "slots.json", "achievement-summary.json", "insteadrc",
}


def add(path, relative):
    assert path.resolve(strict=True) == path and path.is_file()
    target = dest / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if path.stat().st_size <= 650_000 or path.suffix in (".sav", ".png"):
        shutil.copyfile(path, target)
    else:
        with path.open("rb") as stream:
            part = 0
            while chunk := stream.read(650_000):
                part += 1
                target.with_name(target.name + f".part-{part:03d}").write_bytes(chunk)


excluded = {"profile", "instead-home", ".nlbnavigator", "instead-game-overlay", "__pycache__"}
for item in sorted(source.rglob("*")):
    relative = item.relative_to(source)
    if excluded.intersection(relative.parts) and item.name not in {"slot1.sav", "slot9.sav", "save9"}:
        continue
    if item.is_symlink() or not item.is_file():
        continue
    known_prefix = item.name.startswith(("lua-", "burners-", "d1-d5-", "static-"))
    if (item.name in allowed or item.name.endswith("-summary.json") or known_prefix
            or item.name in ("save9", "slot1.sav", "slot9.sav")
            or (item.name.startswith("seed-") and item.suffix == ".sav")
            or item.name.endswith(".achievements")):
        if "instead-appdata" in relative.parts and item.name not in {"insteadrc", "save9"}:
            continue
        add(item, Path("runs") / relative)

add(root / f"work/report-{name}.md", Path("REVIEW_REPORT.md"))
for path in sorted((root / "work").glob("*")):
    if path.suffix in (".py", ".c", ".sh") or path.name == "ingress-route.json":
        add(path, Path("method") / path.name)
for arg in sys.argv[4:]:
    path = root / arg
    add(path, Path("extra") / path.name)
meta = {
    "tested_head": commit, "base": os.environ.get("NLB_EVIDENCE_BASE", "0ebc446998d627cdfa2d9efa76f88393cd136f2f"), "issue": 80,
    "repository": "Antokolos/NLBNavigator",
    "pins": {"wolfman": "888b4b7a7a564693274f53341728ee9f3b4c2879",
             "instead": "0db8d2c611faa596987baaf041763ef6c9282484",
             "base_theme": "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e"},
    "environment": {"os": "Debian 13.7 amd64", "INSTEAD": "3.5.2", "SDL2": "SDL2 runtime in NLB-Developer",
                    "python": "3.12.14", "Pillow": "13.0.0", "ImageMagick": "7.1.1-43",
                    "Openbox": "3.6.1", "display": "1920x1080x24 -noreset", "cpus": 2,
                    "MAGICK_THREAD_LIMIT": 2, "sample": name},
}
(dest / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
with (dest / "SHA256SUMS.txt").open("x", encoding="utf-8") as ledger:
    for item in sorted(path for path in dest.rglob("*") if path.is_file() and path != dest/"SHA256SUMS.txt"):
        print(f"{sha256(item.read_bytes()).hexdigest()}  {item.relative_to(dest)}", file=ledger)
