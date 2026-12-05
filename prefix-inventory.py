import collections
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

root, inventory, summary = (Path(value) for value in sys.argv[1:])
root_device = root.stat().st_dev
counts = collections.Counter()
groups = collections.defaultdict(hashlib.sha256)
bytes_by_group = collections.Counter()

with inventory.open("x", encoding="utf-8", newline="\n") as output:
    def collect(path):
        relative = path.relative_to(root)
        info = path.lstat()
        group = relative.parts[0] if relative.parts else "."
        row = {
            "path": relative.as_posix(),
            "type": stat.filemode(info.st_mode)[0],
            "mode": format(stat.S_IMODE(info.st_mode), "04o"),
            "uid": info.st_uid,
            "gid": info.st_gid,
            "mtime_ns": info.st_mtime_ns,
        }
        if info.st_dev != root_device:
            raise RuntimeError(f"Unexpected mount under prefix: {relative}")
        if stat.S_ISREG(info.st_mode):
            with path.open("rb") as stream:
                row["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
            row["size"] = info.st_size
            bytes_by_group[group] += info.st_size
        elif stat.S_ISLNK(info.st_mode):
            row["target"] = os.readlink(path)
        elif not stat.S_ISDIR(info.st_mode):
            raise RuntimeError(f"Unexpected entry type under prefix: {relative}")
        encoded = json.dumps(row, sort_keys=True) + "\n"
        output.write(encoded)
        counts[group] += 1
        groups[group].update(encoded.encode())
        if stat.S_ISDIR(info.st_mode):
            for child in sorted(path.iterdir()):
                collect(child)
    collect(root)

with inventory.open("rb") as stream:
    inventory_sha = hashlib.file_digest(stream, "sha256").hexdigest()
data = {
    "root": str(root),
    "inventory_sha256": inventory_sha,
    "entries": sum(counts.values()),
    "regular_bytes": sum(bytes_by_group.values()),
    "groups": {group: {"entries": counts[group], "regular_bytes": bytes_by_group[group],
                       "sha256": groups[group].hexdigest()} for group in sorted(groups)},
}
with summary.open("x", encoding="utf-8") as out:
    json.dump(data, out, indent=2, sort_keys=True)
    out.write("\n")
print(f"entries={data['entries']} regular_bytes={data['regular_bytes']} inventory_sha256={inventory_sha}")
