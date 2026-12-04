from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

root = Path(__file__).resolve().parent
prefix = Path("/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester")
name = sys.argv[1]
manifest = root / ("inventory-" + name + ".jsonl")
# atime changes on legitimate reads. Mode, ownership, inode, mtime, links and bytes are checked.
def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
categories = Counter()
size = 0
with manifest.open("x",encoding="utf-8") as output:
    for path in [prefix, *sorted(prefix.rglob("*"))]:
        st = path.lstat()
        relative = str(path.relative_to(prefix))
        row = dict(path=relative, mode=st.st_mode, uid=st.st_uid, gid=st.st_gid,
                   inode=st.st_ino, mtime_ns=st.st_mtime_ns)
        if stat.S_ISLNK(st.st_mode):
            row.update(type="symlink", target=os.readlink(path))
        elif stat.S_ISDIR(st.st_mode):
            row.update(type="directory")
        elif stat.S_ISREG(st.st_mode):
            row.update(type="file", size=st.st_size, sha256=sha(path))
            size += st.st_size
        else:
            row.update(type="other")
        categories[row["type"]] += 1
        output.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
print(name, "categories", dict(categories), "file_bytes", size, "inventory_sha256", sha(manifest))
key_files = ["ready.json","manifest.json","profile","recipe-ref","common.py","activate.sh","dependencies.lock",
             "base-packages.tsv","debian-packages.tsv","instead/bin/sdl-instead","sdl/lib/libSDL3.so.0",
             "mixer/lib/libSDL3_mixer.so.0","debian/usr/lib/x86_64-linux-gnu/libSDL3_image.so.0",
             "debian/usr/lib/x86_64-linux-gnu/libSDL3_ttf.so.0"]
for key in key_files:
    print(sha(prefix / key), key)
if name != "after-setup":
    baseline = root / "inventory-after-setup.jsonl"
    if sha(manifest) != sha(baseline):
        def rows(file):
            return {item["path"]:item for item in map(json.loads,file.open())}
        original, actual = rows(baseline), rows(manifest)
        print("removed:",sorted(original.keys()-actual.keys()))
        print("added:",sorted(actual.keys()-original.keys()))
        print("modified:",[key for key in sorted(original.keys() & actual.keys()) if original[key]!=actual[key]])
        raise SystemExit(1)
    print("Префикс совпадает с инвентаризацией после Setup.")
