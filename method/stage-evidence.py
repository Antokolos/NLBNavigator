from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parents[1]
mode = sys.argv[1]
output = root / ("publish-" + mode)
output.mkdir(mode=0o700)
limit = 650_000


def publish(source, name):
    relative = Path(name)
    assert not relative.is_absolute() and ".." not in relative.parts
    assert source.resolve(strict=True) == source and source.is_file()
    destination = output / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.stat().st_size <= limit or source.suffix == ".png":
        shutil.copyfile(source, destination)
    else:
        with source.open("rb") as stream:
            index = 0
            while content := stream.read(limit):
                index += 1
                destination.with_name(destination.name + f".part-{index:03d}").write_bytes(content)


def named(source, target, names):
    for name in names:
        candidate = source / name
        if candidate.is_file():
            publish(candidate, target / name)


publish(root / "logs/final-summary.json", Path("statistics/runs.json"))
publish(root / "logs/benchmark-summary.json", Path("statistics/capture.json"))
publish(root / "logs/ingress-summary.json", Path("statistics/ingress.json"))
publish(root / "logs/versions.log", Path("environment/versions.log"))
publish(root / "logs/pins-status.log", Path("environment/pins-status.log"))
publish(root / "logs/refs-before.txt", Path("environment/refs-before.txt"))
publish(root / f"work/REPORT-{mode}.md", Path("REVIEW_REPORT.md"))
publish(root / f"work/metadata-{mode}.json", Path("metadata.json"))
for pattern in ("*.py", "*.sh", "*.c"):
    for p in sorted((root / "work").glob(pattern)):
        publish(p, Path("method") / p.name)
publish(root / "work/ingress-route.json", Path("method/ingress-route.json"))
lanes = ({"quiet", "input-ingress"} if mode == "pass"
         else {"pressure", "injected", "xvfb-stall", "input-ingress"})
for lane in lanes:
    for directory in sorted((root / "runs" / lane).iterdir()):
        if not (directory / "measure.json").is_file():
            continue
        measure = json.loads((directory / "measure.json").read_text())
        success = measure["process"]["exit"] == 0
        if (mode == "pass") != success:
            continue
        target = Path("runs") / lane / directory.name
        named(directory, target, ("measure.json", "observed.jsonl", "intervention.jsonl"))
        named(directory / "launch", target / "launch",
              ("stdout.log", "stderr.log", "xvfb.log", "supervisor.log", "command.json", "process.json"))
        named(directory / "result", target / "result",
              ("session.log", "openbox.log", "progress.json", "instead-state.tsv",
               "instead-state.partial.tsv", "route-report.json"))
        named(directory / "result/instead-game-overlay", target / "result",
              (".nlb-test-trace.tsv",))

bench = "frame-probe-rgb" if mode == "pass" else "frame-probe"
named(root / "runs" / bench, Path("runs") / bench, ("measure.json", "phases.jsonl"))
named(root / "runs" / bench / "launch", Path("runs") / bench / "launch",
      ("stdout.log", "stderr.log", "xvfb.log", "supervisor.log", "command.json", "process.json"))

if mode == "pass":
    for stage in ("quiet", "validate-catalog", "python", "diff-check", "frame-probe-rgb"):
        named(root / "logs", Path("logs"), tuple(stage + ext for ext in (".log", ".command", ".exit")))
    name = "14-road-final-portion.png"
    shot = root / "runs/quiet/wolfman-forest-wolfiness-zero-right/result" / name
    publish(shot, Path("runs/frame-probe-rgb/source-frame.png"))
else:
    for stage in ("pressure", "injected", "xvfb-stall", "frame-probe", "ingress"):
        named(root / "logs", Path("logs"), tuple(stage + ext for ext in (".log", ".command", ".exit")))
    publish(root / "runs/pressure/workers.json", Path("runs/pressure/workers.json"))

paths = sorted(p for p in output.rglob("*") if p.is_file())
with (output / "SHA256SUMS.txt").open("x", encoding="utf-8") as ledger:
    for path in paths:
        print(f"{sha256(path.read_bytes()).hexdigest()}  {path.relative_to(output)}", file=ledger)
print(f"{mode}: {len(paths)} файлов доказательств")
