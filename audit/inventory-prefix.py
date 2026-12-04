"""Снять инвентарь нового префикса, исключив только atime чтения."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

root = Path(__file__).resolve().parent.parent
prefix = root / "prefix"
assert prefix.resolve(strict=True) == prefix and prefix.is_dir()
assert sys.argv[1] in ("before","after")
destination=root/f"inventory-new-{sys.argv[1]}.jsonl"

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

counts=Counter()
with destination.open("x",encoding="utf-8") as stream:
    for path in [prefix,*sorted(prefix.rglob("*"))]:
        info=path.lstat()
        item=dict(path=str(path.relative_to(prefix)),mode=info.st_mode,uid=info.st_uid,gid=info.st_gid,
                  inode=info.st_ino,mtime_ns=info.st_mtime_ns)
        if stat.S_ISLNK(info.st_mode):
            item.update(type="symlink",target=os.readlink(path))
        elif stat.S_ISREG(info.st_mode):
            item.update(type="file",size=info.st_size,sha256=sha(path))
        elif stat.S_ISDIR(info.st_mode):
            item.update(type="directory")
        else:
            raise ValueError(f"Неожиданный тип файла {path}")
        counts[item["type"]]+=1
        stream.write(json.dumps(item,ensure_ascii=False,sort_keys=True)+"\n")
print(sys.argv[1], dict(counts), sha(destination))
