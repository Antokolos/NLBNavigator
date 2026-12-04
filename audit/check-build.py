"""Сверить происхождение свежей сборки, версии среды и закреплённые данные."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent.parent
repo = root / "checkout"
prefix = Path("/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester")
build = Path((root / "build.path").read_text().strip())
head = "63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b"
expected_key = "90b19b4ed67563608c4e9c62eaa1ce63600c3076f08c7e8143fbb4cf0474b24a"
expected_ready = "0585ae02079e10bddacff2fd4d1bfb26bb809079cf57d79a8663a4de276f6fd7"
expected_instead = "3b7fcf37ab7d14a215c8b6d9e356f5740eb6ca3d2bcdf89fb69a466066eace79"
pins = {
    "wolfman": "888b4b7a7a564693274f53341728ee9f3b4c2879",
    "instead-am_i_a_monster_vn": "0db8d2c611faa596987baaf041763ef6c9282484",
    "instead": "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e",
}

def load(path):
    return json.loads(path.read_text())

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def git_head(path):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()

assert build.resolve(strict=True) == build and build.is_relative_to(root/"runs")
actual = load(build/"build-manifest.json")
ready = load(prefix/"ready.json")
assert sha(prefix/"ready.json") == sha(prefix/"manifest.json") == expected_ready
assert sha(prefix/"instead/bin/sdl-instead") == expected_instead
assert ready["profile"] == "tester" and ready["key"] == expected_key
assert git_head(repo) == head
assert {name: values["commit"] for name, values in ready["pins"].items()} == pins
assert {name: git_head(prefix/"test-data"/name) for name in pins} == pins
hashes = {}
for name in ("nlb_main", "nlb_sdl", "nlb_save_portion_test"):
    path = build/name
    assert path.is_file() and not path.is_symlink() and os.access(path, os.X_OK)
    hashes[name] = sha(path)
assert actual == dict(head=head, repo=str(repo), environment=expected_key, player_sha256=hashes["nlb_sdl"])
print(json.dumps(dict(manifest=actual, binary_sha256=hashes, ready_and_manifest_sha256=expected_ready,
                      instead_binary_sha256=expected_instead, pins=pins), ensure_ascii=False, indent=2))
