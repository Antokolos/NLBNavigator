"""Independently reconcile the correction against the previous evidence and primary records."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from graph import CORE
from runtime import Archive, instead_rows, sdl_rows

root, original_git, pr84_git, checkout = map(Path, sys.argv[1:])
sha = "9897355482e213f797e72bc54ea469f91e5fa15b"
sys.path.insert(0, str(checkout / "tests/differential"))
import run_route


def raw(name):
    return subprocess.check_output(["git", "--git-dir", str(original_git), "cat-file",
                                    "blob", f"{sha}:{name}"])


splits = {row["original_path"]: row["parts"] for row in json.loads(raw("SPLIT_FILES.json"))}


def old(name):
    return json.loads(b"".join(map(raw, splits[name])) if name in splits else raw(name))


def new(name):
    return json.loads((root / name).read_bytes())


before, after = old("summary.json"), new("summary.json")
expected = dict(declared_checkpoint_pairs=70, runtime_projected_pairs=70, runtime_projected_paired=70,
                declared_checkpoint_pairs_without_graph_edge=8, projected_pairs_sets_equal=True,
                projected_pairs_declared_only=[], projected_pairs_observed_only=[],
                runtime_available_sdl_model_edges=30, runtime_displayed_sdl_choices_edges=26,
                runtime_displayed_instead_choices_edges=26, runtime_displayed_both_choices_edges=26,
                archive_cases=24, trace_rows=5641, runtime_exact_sdl_edges=21,
                runtime_exact_instead_edges=22, runtime_exact_paired_edges=21, runtime_exact_union_edges=22,
                runtime_unknown=69, scalar_visited=322, scalar_candidate_edges=82, proven_unreachable=0)
assert {key: after[key] for key in expected} == expected
assert sum(after["structure"].values()) == 91


def pair_key(p):
    return p["source"], p["target"]


old_pairs = {pair_key(p): p for p in old("page-pairs.json")}
new_pairs = {pair_key(p): p for p in new("page-pairs.json")}
phantoms = {k for k, p in old_pairs.items() if not p["declared"] and not p["observed"]}
assert len(phantoms) == 29
assert set(new_pairs) == set(old_pairs) - phantoms
assert all(new_pairs[k] == old_pairs[k] for k in new_pairs)
assert all(p["declared"] and p["observed"] and p["paired"] for p in new_pairs.values())
for p in new_pairs.values():
    for paired in p["paired"]:
        a, b = paired["sdl"], paired["instead"]
        assert a["case"] == b["case"]
        for key in ("before", "variables"):
            assert all(a[key][name] is not None and a[key][name] == b[key][name] for name in CORE)

original_gaps = {r["id"]: r for r in old("gaps.json")["edge_followups"]}
gaps = {r["id"]: r for r in new("gaps.json")["edge_followups"]}


def contradiction(row):
    return row["confirmed_runtime_path_scope"].startswith("separate projected endpoints") and not row["published_projection_count"]


corrected_gaps = [r for r in original_gaps.values() if contradiction(r)]
assert len(corrected_gaps) == 29 and not any(map(contradiction, gaps.values()))
assert {pair_key(r) for r in corrected_gaps} == phantoms
assert all(bool(r["first_projection_witness"]) == bool(r["published_projection_count"]) for r in gaps.values())
assert len(new("transitions.json")["graph"]["edges"]) == 91
for file in ("transitions.json", "bounded-search.json", "sources.json", "route-checkpoints.json"):
    original = b"".join(map(raw, splits[file])) if file in splits else raw(file)
    assert original == (root / file).read_bytes(), file

edges = {r["id"]: r for r in new("coverage-by-transition.json")}
control = new("choice-coverage.json")
returns = []
for eid in control["available_in_model_but_not_displayed"]:
    row = edges[eid]
    witness = row["available_choice_sdl_model"][0]
    assert row["kind"] == "module-return" and not row["displayed_choice"] and witness["text"] == "Далее"
    returns.append({"edge_id": eid, "primary_witness": witness})
assert len(returns) == 4
assert control["displayed_on_sdl_choices"] == control["displayed_on_instead_choices"] == control["displayed_by_both"]

case = "pr84/wolfman-eat-robber"
archive = Archive(pr84_git, "pr84")
sdl_path = "catalog-runtime/wolfman-eat-robber/nlbnavigator/state-log.jsonl"
instead_path = "catalog-runtime/wolfman-eat-robber/instead/instead-state.tsv"
sdl = list(sdl_rows(archive.read(sdl_path)))
with tempfile.TemporaryDirectory() as tmp:
    instead = list(instead_rows(archive.read(instead_path), Path(tmp) / "instead.tsv", run_route))
positive = edges["fab7dbf7-e99d-44d0-80dc-a1ddc04088db"]
zero = edges["cb8d4efa-0386-4ceb-8e54-9b551048d9af"]
assert not positive["observed_sdl"] and not positive["observed_instead"] and zero["paired_observed"]
raw_sdl = [r for r in sdl if r["row"] in (103, 106, 107, 108)]
assert [(r["row"], r["screen"]) for r in raw_sdl] == [(103, "page"), (106, "choices"), (107, "choices"), (108, "choices")]
raw_instead = next(r for r in instead if r["row"] == 307)
assert raw_instead["screen"] == "choices"
for r in [*raw_sdl, raw_instead]:
    assert r["page"] == positive["source"] and r["variables"]["wolfiness"] > 0
    assert any(c["text"] == "Украсть еду с кухни" and c["enabled"] for c in r["choices"])
choice = next(r for r in sdl if r["row"] > 108 and r["page"] != positive["source"])
assert choice["page"] != positive["target"]
other = next(e for e in edges.values()
             if e["source"] == positive["source"] and e["target"] == choice["page"])
instead_selected = next(r for r in other["observed_instead"] if r["case"] == case)
projection = next(p for p in new_pairs[pair_key(other)]["paired"]
                  if p["sdl"]["case"] == case and p["sdl"]["row"] == choice["row"])
result = {
    "original_commit": sha,
    "accepted_metrics": expected,
    "old_empty_pair_count": len(phantoms),
    "old_projection_status_without_observation": len(corrected_gaps),
    "new_projection_status_without_observation": sum(map(contradiction, gaps.values())),
    "removed_empty_pairs": [{"source": a, "target": b} for a, b in sorted(phantoms)],
    "returns_in_model_only": returns,
    "positive_kitchen": {"case": case, "primary_commit": archive.commit, "sdl_path": sdl_path,
                         "sdl_rows": raw_sdl, "instead_path": instead_path, "instead_row": raw_instead,
                         "edge_id": positive["id"], "executed_other_edge_id": other["id"],
                         "executed_sdl_row": choice, "executed_instead_witness": instead_selected,
                         "executed_paired_page_projection": projection},
    "zero_kitchen_paired_witness": zero["paired_observed"][0],
}
print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
