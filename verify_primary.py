"""Check that the attached textual selection is byte-identical to the manifest."""
import hashlib
import json
from pathlib import Path, PurePosixPath
from stat import S_IFLNK, S_IFMT
from zipfile import ZipFile

root = Path(__file__).resolve().parent
archive = root / "CI286_D5a_primary_evidence.zip"
primary = root / "primary"
with ZipFile(archive) as zip_file:
    assert zip_file.testzip() is None
    entries = zip_file.infolist()
    paths = set()
    manifest = json.loads(zip_file.read("evidence-manifest.json"))
    for entry in entries:
        name = entry.filename
        path = PurePosixPath(name)
        assert name not in paths and path.as_posix() == name and not path.is_absolute()
        assert path.parts and all(part not in (".", "..") for part in path.parts)
        assert not entry.is_dir() and S_IFMT(entry.external_attr >> 16) != S_IFLNK
        assert entry.file_size <= 5 * 1024 * 1024
        data = zip_file.read(entry)
        extracted = primary / Path(path)
        assert extracted.is_file() and not extracted.is_symlink()
        assert extracted.resolve().is_relative_to(primary) and extracted.read_bytes() == data
        if name != "evidence-manifest.json":
            assert hashlib.sha256(data).hexdigest() == manifest["files"][name], name
        paths.add(name)

assert {path.relative_to(primary).as_posix() for path in primary.rglob("*") if path.is_file()} == paths
assert len(paths) == 39 and len(manifest["files"]) == 616
print(f"CI286 selection ZIP SHA-256: {hashlib.sha256(archive.read_bytes()).hexdigest()}")
print(f"{len(paths) - 1} primary files agree with the original {len(manifest['files'])}-record manifest")
print(f"run_id={manifest['context']['run_id']} run_attempt={manifest['context']['run_attempt']} "
      f"checkout={manifest['context']['checkout_sha']}")
d5a = primary / "phases/missing-slot/logs"
for engine, expected in (
    ("nlbnavigator", "[ERROR] nlb_sdl: load-missing: не выполнено: menu:1"),
    ("instead", "[ERROR] Проверка INSTEAD не прошла: load-missing: отсутствует Lua state trace для контрольной точки; "
     "load-missing: нет свежей записи команды load для save9 — выполнение не подтверждено"),
):
    logs = d5a / engine
    process = json.loads((logs / "process.json").read_text(encoding="utf-8"))
    assert process["exit"] == 1 and process["clean"] and not process["leftover"]
    assert not process["timed_out"] and not process["cancelled"] and process["supervisor_error"] is None
    stdout = (logs / "stdout.log").read_bytes()
    stderr = (logs / "stderr.log").read_bytes()
    assert expected in stdout.decode("utf-8").splitlines() and not stderr
    print(f"{engine}: exit=1 clean=true leftover=false stdout={len(stdout)} bytes stderr={len(stderr)} bytes")
    print(expected)
