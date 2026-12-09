"""Pinned evidence ingestion and conservative choice attribution."""
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from graph import CORE, edge_guard

PROJECT = "https://github.com/Antokolos/NLBNavigator"
ARCHIVES = {
    "p1-diagnostic": "fe44c8bcd93fa3ca7a4205fb50e2a171090e16df",
    "p1-acceptance": "c2e618c03094cb8e6990ec5e836742aff5196962",
    "pr84": "300cc5a4b0598757420a156e2c964ee87f2ab18b",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Archive:
    def __init__(self, git_dir, name):
        self.git_dir, self.name, self.commit = git_dir, name, ARCHIVES[name]
        self.files = {}
        self.manifest = {}
        for line in self.raw("SHA256SUMS.txt").decode().splitlines():
            digest, path = line.split(maxsplit=1)
            self.manifest[path.removeprefix("*").removeprefix("./")] = digest
        index = "large-text-parts/index.json" if name == "pr84" else "SPLIT_FILES.json"
        self.split = {x.get("original_path") or x["path"]: x for x in json.loads(self.checked(index))}

    def raw(self, path):
        return subprocess.check_output(["git", "--git-dir", str(self.git_dir), "cat-file",
                                        "blob", f"{self.commit}:{path}"])

    def checked(self, path):
        data = self.raw(path)
        if sha(data) != self.manifest[path]:
            raise ValueError("Manifest mismatch: " + path)
        return data

    def read(self, path):
        entry = self.split.get(path)
        if entry:
            data = b"".join(self.checked(p) for p in entry["parts"])
            if sha(data) != entry["sha256"] or len(data) != entry.get("bytes", len(data)):
                raise ValueError("Split mismatch: " + path)
            parts = entry["parts"]
        else:
            data = self.checked(path)
            parts = [path]
        self.files[path] = {"sha256": sha(data), "bytes": len(data),
                            "parts": [{"path": p, "sha256": self.manifest[p],
                                       "url": f"{PROJECT}/blob/{self.commit}/{p}"} for p in parts]}
        return data

    def json(self, path):
        return json.loads(self.read(path))


def typed(value):
    if value == "true":
        return True
    if value == "false":
        return False
    if isinstance(value, str) and re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def state(values):
    return {k: typed(values.get(k)) for k in CORE}


def sdl_rows(raw):
    for line in raw.splitlines():
        row = json.loads(line)
        m = row.get("model") or {}
        yield {"row": row["index"], "page": row.get("pageId"), "screen": row.get("screen"),
               "command": row["command"], "ok": row["ok"], "variables": state(row.get("variables", {})),
               "background": m.get("pageImage"), "choices": m.get("choices", []),
               "inventory": [obj.get("instanceId") for obj in m.get("inventory", [])],
               "portion": row.get("portion"), "finished": row.get("finished")}


def instead_rows(raw, scratch, runner):
    scratch.write_bytes(raw)
    original = runner.read_instead_trace(scratch)
    expected = sum(1 for line in raw.splitlines() if line and not line.startswith(b"#"))
    if len(original) != expected or not runner.trace_sequence_valid(original):
        raise ValueError("Published TSV has dropped rows or invalid sequence")
    for row in original:
        if row["kind"] == "scene":
            yield {"row": row["seq"], "page": row["page_id"], "screen": row["screen_kind"],
                   "command": row["command"], "ok": True, "variables": state(row),
                   "background": row["background"], "location": row["location_id"], "room": row["room_id"],
                   "choices": [{"index": int(key), "text": label, "enabled": True}
                               for key, label in re.findall(r"<a:act (\d+)>(.*?)</a>", row["rendered"])],
                   "portion": {"index": row["portion_index"], "count": row["portion_count"], "more": row["more"]},
                   "finished": row["end_screen"]}


def normalized(text):
    return " ".join(text.strip().casefold().replace("ё", "е").split())


def label_candidates(edges, row, text):
    label = normalized(text)
    return [e for e in edges if not e["auto"] and label and e["text"].get("ru")
            and normalized(e["text"]["ru"]) == label and edge_guard(e, row["variables"]) is not False]


def selected(row, command, engine):
    if engine == "sdl":
        m = re.fullmatch(r"clickchoice:(?:text=(.+)|(\d+))", command)
    else:
        m = re.fullmatch(r"act (\d+)", command)
    if not m:
        return None
    if engine == "sdl" and m.group(1):
        candidates = [c["text"] for c in row["choices"] if c.get("enabled")
                      and normalized(m.group(1)) in normalized(c["text"])]
    else:
        n = int(m.group(2) if engine == "sdl" else m.group(1))
        candidates = [c["text"] for c in row["choices"] if c.get("enabled") and c["index"] == n]
    return candidates[0] if len(candidates) == 1 else None


def observed_edge(edges, previous, after, engine):
    text = selected(previous, after["command"], engine)
    candidates = label_candidates(edges, previous, text) if text else []
    if len(candidates) == 1 and candidates[0]["target"] == after["page"]:
        return candidates[0]["id"]
    return None


def lua_inventory(export, graph):
    """Find literal exported nlbwalk calls in page/choice rooms. No interpretation."""
    index = defaultdict(list)
    room = re.compile(r"^v_([0-9a-f_]{36})(_choices)?\s*=\s*(vnr|vn_choices)\s*\{")
    go = re.compile(r"nlb:nlbwalk\(v_([0-9a-f_]{36}),\s*v_([0-9a-f_]{36})\b")
    for language in ("ru", "en"):
        filename = f"module_{language}.lua"
        owner = None
        for n, line in enumerate((export / filename).read_text(encoding="utf-8").splitlines(), 1):
            m = room.match(line)
            if m:
                owner = m.group(1).replace("_", "-")
            for src, target in go.findall(line):
                src, target = src.replace("_", "-"), target.replace("_", "-")
                if src == owner:
                    index[src, target].append({"path": filename, "line": n, "language": language})
    return {e["id"]: index[e["source"], e["target"]] for e in graph["edges"].values()}


def clean_report(report):
    return report.get("ok") is True and not report.get("errors")
