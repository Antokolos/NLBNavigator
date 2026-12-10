"""Extract and verify one archived Wolfman transition without replaying either engine."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote

matrix_git, runtime_git, book_git, export_git, checkout, out = map(Path, sys.argv[1:])
MATRIX = "c3c6fc9aa996971fc3c9713d79fec053d70ed977"
ARCHIVE = "300cc5a4b0598757420a156e2c964ee87f2ab18b"
BASE = "6320d47c3ba55ffb7250af7ae80efd2c15a99871"
OLD = "7c67fc5cd3c2befbbde1be1018539bd39bed5849"
BOOK = "888b4b7a7a564693274f53341728ee9f3b4c2879"
EXPORT = "0db8d2c611faa596987baaf041763ef6c9282484"
THEME = "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e"
ROUTE = "wolfman-forest-wolfiness-two-right"
RUNTIME_PATH = "catalog-runtime/" + ROUTE
SRC = "3792ac23-4da9-4539-a393-95780a98771a"
END = "e10b657b-d06c-4b34-be66-a7322266755c"
HOP = "f293bb53-86f5-4600-ac29-3b60e8da760e"
PARENT = "8bee9a84-d4f6-4ccd-857e-873bd07eb922"
FOREST = "5ce20904-0ac9-422b-b8c6-ad6dbc89d981"
RIGHT = "8c641e8f-9d6b-4d0d-8551-1092f4fe3808"
LEFT = "93a2e5c6-177f-4c0d-8437-a6691403960b"
NOTE = "https://github.com/Antokolos/NLBNavigator"
out.mkdir(parents=True, exist_ok=True)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class Archive:
    def __init__(self, root, sha, split_file):
        self.root = root
        self.sha = sha
        self.files = {}
        manifest = self.blob("SHA256SUMS.txt")
        self.manifest_sha256 = digest(manifest)
        self.manifest = {}
        for row in manifest.decode().splitlines():
            checksum, path = row.split(maxsplit=1)
            path = path.removeprefix("*").removeprefix("./")
            assert path not in self.manifest
            self.manifest[path] = checksum
        self.split_file = split_file
        self.splits = {r.get("original_path") or r["path"]: r for r in json.loads(self.read(split_file))}

    def blob(self, path):
        return git(self.root, "cat-file", "blob", f"{self.sha}:{path}")

    def read(self, path):
        raw = self.blob(path)
        size = int(git(self.root, "cat-file", "-s", f"{self.sha}:{path}"))
        assert len(raw) == size and digest(raw) == self.manifest[path], path
        self.files[path] = {"sha256": digest(raw), "size": size, "url": f"{NOTE}/blob/{self.sha}/{path}"}
        return raw

    def joined(self, path):
        r = self.splits[path]
        chunks = [(p, self.read(p)) for p in r["parts"]]
        full = b"".join(raw for _, raw in chunks)
        assert len(full) == sum(self.files[p]["size"] for p, _ in chunks)
        assert digest(full) == r["sha256"]
        if "bytes" in r:
            assert len(full) == r["bytes"]
        self.files[path] = {"sha256": digest(full), "size": len(full), "parts": r["parts"],
                            "split_index": self.split_file, "expected_size_from_index": r.get("bytes")}
        return chunks


def record(obj, filename):
    (out / filename).write_text(json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n")


matrix = Archive(matrix_git, MATRIX, "SPLIT_FILES.json")
runtime = Archive(runtime_git, ARCHIVE, "large-text-parts/index.json")
pairs = json.loads(b"".join(raw for _, raw in matrix.joined("page-pairs.json")))
no_direct = [r for r in pairs if r["observed"] and not r["structural_candidate_edges"]]
assert len(no_direct) == 8
picked, = [r for r in no_direct if r["source"] == SRC and r["target"] == END]
paired, = [r for r in picked["paired"] if r["sdl"]["case"] == r["instead"]["case"] == "pr84/" + ROUTE]
assert (paired["sdl"]["before_row"], paired["sdl"]["row"]) == (123, 124)
assert (paired["instead"]["before_row"], paired["instead"]["row"]) == (347, 355)
path = "tests/differential/routes/" + ROUTE + ".json"
runner = "tests/differential/run_route.py"
native = git(checkout, "cat-file", "blob", f"{BASE}:{path}")
runner_raw = git(checkout, "cat-file", "blob", f"{BASE}:{runner}")
assert not git(checkout, "diff", "--name-only", OLD, BASE, "--", "Source", runner,
               "tests/differential/instead_trace.lua", path)
metadata = json.loads(runtime.read("metadata.json"))
assert metadata["tested_head"] == OLD
assert {k: v["commit"] for k, v in metadata["pins"].items()} == {
    "wolfman": BOOK, "instead-am_i_a_monster_vn": EXPORT, "instead": THEME}
for engine in ("nlbnavigator", "instead"):
    report = json.loads(runtime.read(f"{RUNTIME_PATH}/{engine}/route-report.json"))
    assert report["ok"] and not report["errors"]
    assert report["metadata"]["route_sha256"] == digest(native)
    assert report["metadata"]["runner_sha256"] == digest(runner_raw)
    assert report["metadata"]["base_theme_commit"] == THEME
    if engine == "nlbnavigator":
        assert report["metadata"]["navigator_commit"] == OLD and report["metadata"]["book_commit"] == BOOK
    else:
        assert report["metadata"]["instead_export_commit"] == EXPORT

lua_path = "module_ru.lua"
lua = git(export_git, "cat-file", "blob", f"{EXPORT}:{lua_path}")
lua_lines = lua.decode().splitlines()
assert "{Направо}" in lua_lines[2870 - 1] and all(
    uid.replace("-", "_") in lua_lines[2872 - 1] for uid in (SRC, HOP))
assert all(uid.replace("-", "_") in lua_lines[3489 - 1] for uid in (HOP, END))
assert "if (true)" in lua_lines[3489 - 1]
paths = f"pages/{FOREST}/module/pages"
parent_path = f"{paths}/{PARENT}"
source_path = f"{parent_path}/module/pages/{SRC}"
hop_path = f"{paths}/{HOP}"
book_paths = {
    f"{source_path}/use_mpl": "true",
    f"{parent_path}/lnkorder": f"{LEFT}\n{RIGHT}",
    f"{parent_path}/links/{LEFT}/text/ru": "Налево",
    f"{parent_path}/links/{LEFT}/target": "67573c54-0976-4a54-a3c9-f70696f5feae",
    f"{parent_path}/links/{RIGHT}/text/ru": "Направо",
    f"{parent_path}/links/{RIGHT}/target": HOP,
    f"{hop_path}/autotrav": "true",
    f"{hop_path}/module/startpoint": END,
}
for p, expected in book_paths.items():
    assert git(book_git, "cat-file", "blob", f"{BOOK}:{p}").decode().strip() == expected, p
for p in (f"{source_path}/links", f"{source_path}/modifications", f"{source_path}/module",
          f"{parent_path}/links/{RIGHT}/constrid", f"{parent_path}/links/{RIGHT}/modifications",
          f"{hop_path}/modcnsid", f"{hop_path}/modifications"):
    assert not git(book_git, "ls-tree", "-r", "--name-only", BOOK, "--", p), p
graph = json.loads(matrix.read("transitions.json"))["graph"]
returns = [e for e in graph["edges"].values() if e["source"] == SRC]
chosen, = [e for e in returns if e["text"].get("ru") == "Направо"]
left, = [e for e in returns if e["text"].get("ru") == "Налево"]
container_edges = [e for e in graph["edges"].values() if e["source"] == HOP]
auto, = [e for e in container_edges if e["auto"]]
assert len(returns) == 2 and chosen["origin"] == RIGHT and chosen["kind"] == "module-return-mpl"
assert left["origin"] == LEFT and left["target"] == book_paths[f"{parent_path}/links/{LEFT}/target"]
assert all(e["kind"] == "native-choice" for e in container_edges if not e["auto"])
assert not any(e["source"] == left["target"] and e["auto"] for e in graph["edges"].values())
assert chosen["target"] == auto["source"] == HOP and auto["target"] == END
assert auto["kind"] == "module-entry" and not chosen["guard"] and not auto["guard"]

sdl_chunk_list = runtime.joined(f"{RUNTIME_PATH}/nlbnavigator/state-log.jsonl")
raw_sdl = []
sdl_events = []
for p, raw in sdl_chunk_list:
    for n, line in enumerate(raw.splitlines(keepends=True), 1):
        r = json.loads(line)
        if 122 <= r["index"] <= 125:
            raw_sdl.append(line)
            sdl_events.append({"blob_path": p, "line": n, "index": r["index"], "page": r["pageId"],
                               "screen": r["screen"], "command": r["command"], "variables": r["variables"],
                               "choices": r["model"]["choices"], "ok": r["ok"]})
_, b, c, _ = sdl_events
assert [r["index"] for r in sdl_events] == [122, 123, 124, 125]
assert (b["page"], c["page"], b["screen"], c["screen"]) == (SRC, END, "choices", "page")
assert b["ok"] and c["ok"] and c["command"] == "clickchoice:1"
assert [r["text"] for r in b["choices"] if r["enabled"]] == ["Налево", "Направо"]
assert [r["text"] for r in b["choices"] if r["enabled"] and r["index"] == 1] == ["Направо"]
(out / "sdl-excerpt.jsonl").write_bytes(b"".join(raw_sdl))

tsv_path = f"{RUNTIME_PATH}/instead/instead-state.tsv"
tsv = runtime.read(tsv_path).splitlines(keepends=True)
raw_instead = [tsv[0]]
instead_events = []
fields = tsv[0].decode().removeprefix("# ").strip().split("\t")
for n, line in enumerate(tsv[1:], 2):
    r = dict(zip(fields, (unquote(i) for i in line.decode().rstrip("\n").split("\t"))))
    if 346 <= int(r["seq"]) <= 356:
        raw_instead.append(line)
        instead_events.append({**r, "blob_path": tsv_path, "line": n})
assert list(range(346, 357)) == [int(r["seq"]) for r in instead_events]
assert all(r["page_id"] == SRC for r in instead_events if int(r["seq"]) <= 353)
first_dst = next(r for r in instead_events if r["page_id"] == END)
assert (first_dst["seq"], first_dst["kind"], first_dst["command"]) == ("354", "fmt", "act")
i_before = next(r for r in instead_events if r["seq"] == "347")
i_after = next(r for r in instead_events if r["seq"] == "355")
assert i_before["screen_kind"] == "choices" and "<a:act 02>Направо</a>" in i_before["rendered"]
assert i_after["kind"] == "scene" and i_after["command"] == "act 02" and i_after["page_id"] == END
expected_state = dict(wolfiness=2, hp=3, barExit=True, forestExit=False, wolvesTalk=False, guardDone=False)
assert all(r["variables"] == expected_state for r in sdl_events)
assert all(all(r[k] == (str(v).lower() if isinstance(v, bool) else str(v))
               for k, v in expected_state.items()) for r in instead_events)
(out / "instead-excerpt.tsv").write_bytes(b"".join(raw_instead))

play_path = f"{RUNTIME_PATH}/nlbnavigator/playthrough.log"
play_rows = runtime.read(play_path).splitlines(keepends=True)
assert "Ваш выбор: 2. Направо" in play_rows[216].decode()
assert END.encode() in play_rows[219]
(out / "sdl-playthrough-excerpt.log").write_bytes(b"".join(play_rows[205:224]))

record({"matrix": {"sha": MATRIX, "files": matrix.files, "manifest_sha256": matrix.manifest_sha256},
        "runtime": {"sha": ARCHIVE, "tested_navigator": OLD, "files": runtime.files,
                    "manifest_sha256": runtime.manifest_sha256},
        "base": BASE, "pins": metadata["pins"], "route_sha256": digest(native),
        "runner_sha256": digest(runner_raw),
        "book_file_values": book_paths, "lua": {"path": lua_path, "sha256": digest(lua)},
        "excerpts": {"sdl-excerpt.jsonl": "indices 122–125; original anchors in observations.json",
                     "sdl-playthrough-excerpt.log": f"{play_path}#L206-L224",
                     "instead-excerpt.tsv": f"{tsv_path}#L1 and #L347-L357"}}, "integrity.json")
record({"route": ROUTE, "pair_matrix": paired, "matrix_pairs_without_direct_edge": len(no_direct),
        "observed_pagination": {"sdl": sdl_events, "instead": instead_events},
        "attributed_selection": {"edge": chosen, "sdl_input_index": 124, "instead_input_seq": 355},
        "structural_inference": {"edge": auto, "emitted_per_edge_event": False}}, "observations.json")
print(json.dumps({"verified_split_archives": 2, "matrix_pairs_without_direct_edge": len(no_direct),
                  "sdl_range": [122, 125], "instead_range": [346, 356], "attributed_choice_edges": 1,
                  "structural_only_edges": 1}, sort_keys=True))
