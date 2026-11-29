from pathlib import Path
import hashlib
import json
import sys

root = Path(__file__).resolve().parent
phase = sys.argv[1]
cases = ("choices_failed_pending", "portion_failed_pending")
proof = {}
for case in cases:
    runs = sorted((root / "build").glob(case + "-*"), key=lambda path: path.stat().st_mtime_ns)
    fixture = runs[-1] / "fixture" / "saves"
    assert fixture.resolve(strict=True) == fixture and fixture.is_relative_to(root / "build"), fixture
    proof[case] = {}
    for number in (1, 2, 3):
        path = fixture / f"slot{number}.sav"
        assert path.resolve(strict=True) == path and path.is_file()
        data = path.read_bytes()
        records = [line.removesuffix("\r").split("\t") for line in data.decode().split("\n")
                   if line.startswith(("page\t", "ui\t"))]
        proof[case][str(number)] = {"file": str(path.relative_to(root)), "bytes": len(data),
                                    "sha256": hashlib.sha256(data).hexdigest(), "records": records}
(root / "logs" / f"slots-{phase}.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n")
