"""Подготовка и строгая проверка байтов evidence-пакета с корнем в Git tree."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys

MANIFEST = "SHA256SUMS.txt"
SPLITS = "SPLIT_FILES.json"
MODE = {"100644", "100755"}
CREDENTIALS = re.compile(rb'(?:gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[a-zA-Z0-9_]{25,}|'
                         rb'-----BEGIN [A-Z ]*PRIVATE KEY-----|https?://[^\s/:]+:[^\s/@]+@|'
                         rb'(?im:authorization:[ \t]*(?:bearer|basic)[ \t]+[a-z0-9_+/=.-]{12,})|'
                         rb'\bhttps?://[^\s]+[?&]sig=)')

def checked_path(name):
    uri = PurePosixPath(name)
    if (not name or uri.is_absolute() or uri.as_posix() != name or not uri.parts
            or any(part in (".", "..", ".git") for part in uri.parts)
            or re.match(r"[A-Za-z]:", name) or "\\" in name or any(ord(ch) < 32 or ord(ch) == 127 for ch in name)):
        raise ValueError(f"Неканонический путь: {name!r}")
    return name

def walk(root):
    for path in sorted(root.rglob("*")):
        name = checked_path(path.relative_to(root).as_posix())
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if not stat.S_ISREG(mode) or path.resolve(strict=True) != path.absolute():
            raise ValueError(f"Недопустимый объект: {path}")
        yield name, path

def digest(value):
    return hashlib.sha256(value).hexdigest()

def prepare(root):
    splits = []
    for name, path in list(walk(root)):
        if path.suffix.lower() == ".png":
            if path.open("rb").read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"Некорректный PNG: {name}")
            continue
        raw = path.read_bytes()
        raw.decode("utf-8")
        if CREDENTIALS.search(raw):
            raise ValueError(f"Возможные учётные данные: {name}")
        if len(raw) <= 350_000:
            continue
        dest = root / "parts" / name
        dest.mkdir(parents=True, exist_ok=False)
        parts = []
        batch = bytearray()
        def write_part():
            part = dest / f"part-{len(parts) + 1:03d}.txt"
            part.write_bytes(batch)
            parts.append(part.relative_to(root).as_posix())
            batch.clear()
        for line in raw.splitlines(keepends=True):
            if len(line) > 300_000:
                raise ValueError(f"Запись превышает лимит части: {name}")
            if batch and len(batch) + len(line) > 300_000:
                write_part()
            batch.extend(line)
        if batch:
            write_part()
        assert b"".join((root / item).read_bytes() for item in parts) == raw
        splits.append({"original_path": name, "bytes": len(raw), "sha256": digest(raw), "parts": parts})
        # Целая копия остаётся доступна локально вместе с публикуемыми побайтными частями.
        retained = root.parent / (root.name + "-originals") / name
        retained.parent.mkdir(parents=True, exist_ok=True)
        if retained.exists() or retained.is_symlink():
            raise FileExistsError(retained)
        path.rename(retained)
    if splits:
        (root / SPLITS).write_text(json.dumps(splits, ensure_ascii=False, indent=2) + "\n")
    with (root / MANIFEST).open("x", encoding="utf-8", newline="\n") as sums:
        for name, path in walk(root):
            if name != MANIFEST:
                print(f"{digest(path.read_bytes())}  {name}", file=sums)

def git_path(git_dir):
    return ["git", f"--git-dir={git_dir}"]

def index(root, git_dir, attr_log):
    git = git_path(git_dir)
    run = lambda args, **opts: subprocess.run(args, check=True, stdout=subprocess.PIPE, **opts).stdout
    entries = list(walk(root))
    paths = b"".join(name.encode() + b"\x00" for name, _ in entries)
    attrs = run([*git, f"--work-tree={root}", "check-attr", "-z", "--stdin",
                 "text", "eol", "filter", "ident", "working-tree-encoding"], input=paths)
    auto = run([*git, "config", "--type=bool", "--get", "core.autocrlf"])
    attr_log.write_bytes(b"core.autocrlf=" + auto + attrs.replace(b"\x00", b"\n"))
    raw = []
    for name, path in entries:
        with path.open("rb") as stream:
            oid = run([*git, "hash-object", "-w", "--no-filters", "--stdin"], stdin=stream).strip()
        raw.append(b"100644 " + oid + b"\t" + name.encode() + b"\x00")
    run([*git, "update-index", "-z", "--index-info"], input=b"".join(raw))

def verify(git_dir, commit, mandatory_file):
    git = git_path(git_dir)
    tree = {}
    listing = subprocess.check_output([*git, "ls-tree", "-r", "-z", "--full-tree", commit])
    for entry in listing.strip(b"\x00").split(b"\x00"):
        metadata, path = entry.split(b"\t", 1)
        mode, kind, oid = metadata.decode().split()
        name = checked_path(path.decode())
        if mode not in MODE or kind != "blob" or name in tree:
            raise ValueError(f"Тип, режим или дубликат: {name}")
        tree[name] = oid

    def blob(name):
        return subprocess.check_output([*git, "cat-file", "blob", tree[name]])

    manifest = {}
    for line in blob(MANIFEST).decode().splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise ValueError(f"Строка манифеста: {line!r}")
        wanted, name = match.groups()
        checked_path(name)
        if name in manifest or name == MANIFEST:
            raise ValueError(f"Повтор или самоссылка: {name}")
        manifest[name] = wanted
    actual_tree = set(tree) - {MANIFEST}
    if actual_tree != set(manifest):
        raise ValueError(f"Состав отличается: missing={set(manifest)-actual_tree}, extra={actual_tree-set(manifest)}")
    mismatch = [name for name, wanted in manifest.items() if digest(blob(name)) != wanted]
    if mismatch:
        raise ValueError(f"Не совпали SHA-256: {mismatch}")

    split_paths = set()
    if SPLITS in tree:
        for row in json.loads(blob(SPLITS)):
            path = checked_path(row["original_path"])
            if path in split_paths or path in tree:
                raise ValueError(f"Неоднозначные части: {path}")
            split_paths.add(path)
            parts = [checked_path(part) for part in row["parts"]]
            if len(set(parts)) != len(parts) or not parts or parts != [
                    f"parts/{path}/part-{i:03d}.txt" for i in range(1, len(parts) + 1)]:
                raise ValueError(f"Порядок частей: {path}")
            value = b"".join(blob(part) for part in parts)
            if len(value) != row["bytes"] or digest(value) != row["sha256"]:
                raise ValueError(f"Не восстановлены исходные байты: {path}")
    required = {checked_path(path) for path in mandatory_file.read_text().splitlines() if path}
    if not required <= set(tree) | split_paths:
        raise ValueError(f"Недостающие обязательные доказательства: {required-set(tree)-split_paths}")
    print(json.dumps({"commit": commit, "root": ".", "files": len(tree), "manifest_entries": len(manifest),
                      "matching": len(manifest), "mismatches": 0, "complete": True,
                      "split_originals_verified": len(split_paths), "required": len(required),
                      "method": "git ls-tree -r -z / git cat-file blob / sha256", "exit": 0}, ensure_ascii=False))

cmd, *args = sys.argv[1:]
if cmd == "prepare":
    prepare(Path(args[0]))
elif cmd == "index":
    index(*(Path(arg) for arg in args))
elif cmd == "verify":
    verify(Path(args[0]), args[1], Path(args[2]))
else:
    sys.exit("Unknown evidence command")
