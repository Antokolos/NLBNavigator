#!/usr/bin/env python3
"""Read-only Wolfman transition/state audit, using the pinned native book and Git evidence."""
import argparse
import csv
import itertools
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from graph import CORE, edge_guard, inventory, names, validate_inventory
from runtime import (Archive, clean_report, instead_rows, label_candidates, lua_inventory,
                     observed_edge, sdl_rows, sha, state)


from search import traverse


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def tsv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: json.dumps(row.get(k), ensure_ascii=False, sort_keys=True)
                          if isinstance(row.get(k), (list, dict, tuple))
                          else row.get(k) for k in fields} for row in rows)


def old_hash(repo, revision, path):
    out = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", f"{revision}:{path}"],
                         capture_output=True, check=True)
    return sha(out.stdout)


def routes(repo, runner, pages, by_source):
    directory = "tests/differential"
    cat_path = repo / directory / "catalog.json"
    catalog = json.loads(cat_path.read_bytes())
    path_hashes = {"catalog": sha(cat_path.read_bytes())}
    result, direct, endpoints, ui, expected_states = {}, defaultdict(list), defaultdict(list), [], []
    for entry in catalog["routes"]:
        if entry["book_id"] != "wolfman":
            continue
        path = entry["path"]
        r = runner.load_route(repo / path)
        path_hash = sha((repo / path).read_bytes())
        fragments = {f"{directory}/routes/fragments/{name}.json":
                     sha((repo / directory / "routes/fragments" / f"{name}.json").read_bytes())
                     for name in r["prefix_chain"]}
        old = "7c67fc5cd3c2befbbde1be1018539bd39bed5849"
        old_route = old_hash(repo, old, path)
        old_fragments = {}
        for file, digest in fragments.items():
            try:
                old_fragments[file] = old_hash(repo, old, file)
            except subprocess.CalledProcessError:
                old_fragments[file] = None
        result[r["id"]] = {"path": path, "raw_sha256": path_hash, "pr84_raw_sha256": old_route,
                            "fragment_sha256": fragments, "pr84_same_route": old_route == path_hash,
                            "pr84_fragment_sha256": old_fragments, "pr84_same_fragments": fragments == old_fragments,
                            "prefix_chain": r["prefix_chain"], "language": r["language"], "steps": []}
        previous = None
        old_expect = {}
        for step in r["steps"]:
            action, expect = step["action"], step.get("expect", {})
            current = expect.get("page_id")
            ordered = [item["page_id"] for item in action.get("expect_pages", [])]
            assert all(k in pages for k in ordered + ([current] if current else [])), step["id"]
            ref = {"route": r["id"], "step": step["id"], "language": r["language"]}
            choice_text = action.get("text") if action["type"] == "choose" else None
            assertion = {k: v for k, v in expect.items() if k in
                         {"screen", "instead_screen_kind", "choices_contains", "instead_choices_contains",
                          "variables", "page_id", "image_suffix", "instead_background_suffix",
                          "portion_index", "portion_count", "end_screen", "instead_end_screen"}}
            segment = [p for p, _ in itertools.groupby(([previous] if previous else []) + ordered
                                                        + ([current] if current else []))]
            scope = {"type": "unknown_boundary" if current and not previous else "no_known_pair", "pairs": []}
            if len(segment) > 1:
                scope = {"type": "checkpoint_segment", "pairs": list(zip(segment, segment[1:]))}
                for start, end in scope["pairs"]:
                    endpoints[start, end].append(ref)
            if choice_text and previous and current:
                # Runner uses substring. Only a uniquely identified eligible native label qualifies.
                from runtime import normalized
                eligible = [e for e in by_source[previous]
                            if not e["auto"] and e["text"].get("ru")
                            and normalized(choice_text) in normalized(e["text"]["ru"])
                            and edge_guard(e, old_expect.get("variables", {})) is not False]
                if len(eligible) == 1 and eligible[0]["target"] == current:
                    direct[eligible[0]["id"]].append(dict(ref, source_expect=old_expect.get("variables", {}),
                                                         target_expect=assertion))
                    scope["type"] = "direct_text_intent"
            if action.get("until") == "end_screen":
                ui.append(dict(ref, page=current, assertion=assertion))
            if current and expect.get("variables"):
                expected_states.append(dict(ref, page=current, variables=expect["variables"],
                                            choices=expect.get("choices_contains", []),
                                            instead_choices=expect.get("instead_choices_contains", [])))
            result[r["id"]]["steps"].append(dict(ref, action=action, expect=assertion,
                                                 endpoints=scope, previous_checkpoint=previous))
            # An intervening unknown step may move the player. Do not carry forward a source.
            previous = current or (ordered[-1] if ordered else None)
            old_expect = expect
    return result, path_hashes, direct, endpoints, ui, expected_states


def process_report(archive, path):
    value = archive.json(path)
    if not clean_report(value):
        raise ValueError(f"Unaccepted route report: {archive.name}/{path}")
    return value


def evidence_cases(archives, route_data):
    historical = archives["pr84"]
    summary = historical.json("catalog-runtime/summary.json")
    if summary["status"] != "passed" or set(summary["routes"]) != set(route_data):
        raise ValueError("Historical catalog summary mismatch")
    out = []
    for route, item in route_data.items():
        hist = summary["routes"][route]
        if hist["status"] != "passed" or any(
                p["exit"] != 0 or not p["clean"] or p["leftover"] for p in hist["processes"].values()):
            raise ValueError("Historical route supervision mismatch: " + route)
        applicable = "historical-identical-route-inputs" if item["pr84_same_route"] and item["pr84_same_fragments"] else "historical-earlier-route"
        out.append((historical, route, "catalog-runtime/" + route, applicable, None))
    out.append((archives["p1-diagnostic"], "wolfman-guard-low-wolfiness-escape-page42-observation",
                "diagnostic", "p1-historical-diagnostic", "diagnostic-route.json"))
    out.append((archives["p1-acceptance"], "wolfman-guard-low-wolfiness-escape",
                "positive", "p1-accepted-same-tree", "positive-route.json"))
    return out


def record_choices(row, ref, outgoing, model_sdl, on_screen):
    engine = ref["engine"]
    for choice in row["choices"]:
        if not choice.get("enabled"):
            continue
        candidates = label_candidates(outgoing, row, choice["text"])
        if len(candidates) != 1:
            continue
        edge_id = candidates[0]["id"]
        row_key = "index" if engine == "sdl" else "seq"
        witness = dict(ref, page=row["page"], edge_id=edge_id, text=choice["text"],
                       choice_index=choice["index"], **{row_key: row["row"]})
        key = ref["case"], engine, tuple(row["variables"][name] for name in CORE)
        if engine == "sdl":
            model_sdl[edge_id].setdefault(key, witness)
        if row["screen"] == "choices":
            on_screen[edge_id].setdefault(key, witness)


def trace_data(archives, route_data, runner, graph, by_source):
    traces, source_inputs, pairs, exact, model_sdl, on_screen, guards, views, ui = (
        {}, [], defaultdict(list), defaultdict(list), defaultdict(dict), defaultdict(dict),
        defaultdict(dict), {}, [])
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "trace.tsv"
        for archive, route, prefix, applicability, route_path in evidence_cases(archives, route_data):
            case = archive.name + "/" + route
            paths = {"sdl": prefix + "/nlbnavigator/state-log.jsonl",
                     "instead": prefix + "/instead/instead-state.tsv"}
            reports = {engine: process_report(archive, prefix + "/" + directory + "/route-report.json")
                       for engine, directory in (("sdl", "nlbnavigator"), ("instead", "instead"))}
            compare_path = prefix + "/comparison-report.json"
            compare = process_report(archive, compare_path)
            if compare.get("route") != route:
                raise ValueError("Comparison route ID mismatch " + case)
            inputs = {"case": case, "archive_commit": archive.commit, "route": route,
                      "applicability": applicability, "traces": paths,
                      "runtime_reports": [prefix + "/nlbnavigator/route-report.json",
                                          prefix + "/instead/route-report.json", compare_path],
                      "compared_steps": {engine: [s["id"] for s in report["steps"]]
                                         for engine, report in reports.items()}}
            if route_path:
                raw = archive.read(route_path)
                inputs["route_snapshot"] = {"path": route_path, "sha256": sha(raw)}
                if archive.name == "p1-acceptance" and sha(raw) != route_data[route]["raw_sha256"]:
                    raise ValueError("P1 accepted route inputs differ")
                for engine in ("nlbnavigator", "instead", "compare"):
                    cmd_path = prefix + "-" + engine + ".command.txt"
                    archive.read(cmd_path)
                    inputs.setdefault("command_logs", []).append(cmd_path)
                    process_path = prefix + "/supervision/" + engine + "-result.json"
                    process = archive.json(process_path)
                    if (process["exit"] != 0 or not process["clean"] or process["leftover"]
                            or process["timed_out"] or process["cancelled"]):
                        raise ValueError("Unclean P1 process in " + process_path)
                    inputs.setdefault("supervision_logs", []).append(process_path)
            source_inputs.append(inputs)
            for engine, path in paths.items():
                raw = archive.read(path)
                rows = list(sdl_rows(raw) if engine == "sdl" else instead_rows(raw, scratch, runner))
                if len({r["row"] for r in rows}) != len(rows):
                    raise ValueError("Duplicate journal rows in " + case)
                traces[case, engine] = {"rows": len(rows), "first": rows[0]["row"], "last": rows[-1]["row"]}
                previous = None
                page_path = []
                for row in rows:
                    if not row["ok"] or row["page"] not in graph["pages"]:
                        previous = None
                        continue
                    if not page_path or page_path[-1][0] != row["page"]:
                        page_path.append((row["page"], row["row"]))
                    ref = {"case": case, "engine": engine, "row": row["row"], "path": path,
                           "variables": row["variables"], "screen": row["screen"]}
                    view = {k: row.get(k) for k in ("page", "variables", "background", "inventory", "screen")}
                    view["choices"] = [c["text"] for c in row["choices"] if c.get("enabled")]
                    signature = json.dumps(view, sort_keys=True, ensure_ascii=False)
                    entry = views.setdefault(signature, dict(view, witnesses={}, histories={}))
                    entry["witnesses"].setdefault(case + "/" + engine, ref)
                    if case + "/" + engine not in entry["histories"]:
                        entry["histories"][case + "/" + engine] = page_path.copy()
                    for edge in by_source[row["page"]]:
                        if edge["guard"]:
                            result = str(edge_guard(edge, row["variables"])).lower()
                            variables = tuple(row["variables"].items())
                            key = result, variables, engine, case
                            guards[edge["id"]].setdefault(key, dict(ref, result=result))
                    record_choices(row, ref, by_source[row["page"]], model_sdl, on_screen)
                    if previous and previous["page"] != row["page"]:
                        e = observed_edge(by_source[previous["page"]], previous, row, engine)
                        obs = dict(ref, before_row=previous["row"], before=previous["variables"],
                                   before_screen=previous["screen"], command=row["command"],
                                   source=previous["page"], target=row["page"], attributed=e)
                        pairs[previous["page"], row["page"]].append(obs)
                        if e:
                            exact[e].append(obs)
                    if previous and previous["page"] == row["page"]:
                        before_final = previous.get("portion") or {}
                        on_end = (row["screen"] == "finished" if engine == "sdl" else row["finished"] is True)
                        was_end = (previous["screen"] == "finished" if engine == "sdl" else previous["finished"] is True)
                        is_terminal = graph["pages"][row["page"]]["kind"] == "ending"
                        if is_terminal and on_end and not was_end:
                            ui.append(dict(ref, page=row["page"], previous_row=previous["row"],
                                           command=row["command"], previous_portion=before_final,
                                           previous_screen=previous["screen"]))
                    previous = row
    return traces, source_inputs, pairs, exact, model_sdl, on_screen, guards, views, ui


def pair_records(observations):
    by_key = defaultdict(dict)
    for x in observations:
        before = tuple(x["before"].get(name) for name in CORE)
        after = tuple(x["variables"].get(name) for name in CORE)
        if None not in before and None not in after:
            by_key[x["case"], before, after].setdefault(x["engine"], x)
    return [v for v in by_key.values() if set(v) == {"sdl", "instead"}]


def page_pair_rows(checkpoints, pairs, by_source):
    keys = {k for k, refs in checkpoints.items() if refs} | {k for k, obs in pairs.items() if obs}
    rows = []
    for source, target in sorted(keys):
        key = source, target
        obs = pairs.get(key, [])
        structural = [e["id"] for e in by_source.get(source, []) if e["target"] == target]
        rows.append({"source": source, "target": target, "observed": obs,
                     "paired": pair_records(obs), "declared": checkpoints.get(key, []),
                     "structural_candidate_edges": structural,
                     "ambiguity": ("projection_without_direct_edge" if not structural else
                                   "parallel_edges" if len(structural) > 1 else
                                   "snapshots_may_hide_atomic_hops")})
    return rows


def conditions(graph):
    exprs = {g["expression"] for e in graph["edges"].values() for g in e["guard"] if g["expression"]}
    exprs |= {m["expression"] for m in graph["effects"].values() if m["type"] in ("IF", "ELSEIF")}
    variable_data = {}
    for name in sorted({v["name"] for v in graph["variables"].values() if v["name"]}):
        defs = [v for v in graph["variables"].values() if v["name"] == name]
        variable_data[name] = {
            "definitions": [v["id"] for v in defs],
            "types": sorted({v["datatype"] or "AUTO" for v in defs}),
            "initial": 0 if "NUMBER" in {v["datatype"] for v in defs} else False,
            "runtime_scope": "shared named PlayerContext scope; definition paths track lexical lookup",
            "guard_reads": [e["id"] for e in graph["edges"].values()
                            if any(name in names(g["expression"]) for g in e["guard"])],
            "modification_reads_scalar": [m["id"] for m in graph["effects"].values()
                                          if m["type"] in ("IF", "ELSEIF", "ASSIGN") and name in names(m["expression"])],
            "modification_operands": [m["id"] for m in graph["effects"].values()
                                      if m["variable"] == name or m["expression"] == name],
            "visit_writes": [p["id"] for p in graph["pages"].values()
                             if (p["visit_variable"] or {}).get("name") == name],
        }
    return {"definitions": graph["variables"], "variables": variable_data, "predicates": sorted(exprs),
            "modifications": graph["effects"], "non_scalar": {
                "objects": graph["objects"], "parameters": ["room", "tagsArg", "tagsObj", "infoObj", "HUMAN", "WOLF"],
                "achievements": "ACHIEVE effects recorded per source; no predicate on achievement state in pinned book",
                "ui": "Paginator / VN choices / terminal screens are separate from the native link graph"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("repo", "book", "export", "pages", "baseline", "out"):
        parser.add_argument("--" + argument, required=True, type=Path)
    parser.add_argument("--archive", action="append", default=[])
    parser.add_argument("--inventory-only", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    baseline = json.loads(args.pages.read_bytes())
    graph = inventory(args.book, baseline)
    counts = validate_inventory(args.book, baseline, graph)
    if args.inventory_only:
        print(json.dumps(counts, sort_keys=True))
        return
    sys.path.insert(0, str((args.repo / "tests/differential").resolve()))
    import run_route as runner
    by_source = defaultdict(list)
    for edge in graph["edges"].values():
        by_source[edge["source"]].append(edge)
    routes_data, paths, direct, checkpoints, ui_declared, asserted = routes(args.repo, runner, graph["pages"], by_source)
    archives = {name: Archive(Path(path), name) for name, path in (x.split("=", 1) for x in args.archive)}
    regimes = {"p1-acceptance": "2c78be0d50a0a82a08e1ace6b4ffcc803b70d06d",
               "p1-diagnostic": "8986e01ac9791854fe1093d2dd6527400178897a",
               "pr84": "7c67fc5cd3c2befbbde1be1018539bd39bed5849"}
    current_book = subprocess.check_output(["git", "-C", str(args.book), "rev-parse", "HEAD"], text=True).strip()
    current_export = subprocess.check_output(["git", "-C", str(args.export), "rev-parse", "HEAD"], text=True).strip()
    for name, archive in archives.items():
        meta = archive.json("metadata.json")
        if (meta["tested_head"] != regimes[name] or meta["pins"]["wolfman"]["commit"] != current_book
                or meta["pins"]["instead-am_i_a_monster_vn"]["commit"] != current_export
                or meta["pins"]["instead"]["commit"] != "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e"):
            raise ValueError("Unexpected archived head or data pin")
    traces, inputs, pairs, exact, model_sdl, on_screen, guards, views, terminal = trace_data(
        archives, routes_data, runner, graph, by_source)
    lua = lua_inventory(args.export, graph)
    scalar = traverse(graph)
    cases = defaultdict(list)
    for c in scalar["candidates"]:
        cases[c["edge"]].append(c)
    rows = []
    for edge in graph["edges"].values():
        edge_id = edge["id"]
        key = edge["source"], edge["target"]
        witness = exact.get(edge_id, [])
        paired = pair_records(witness)
        declared = checkpoints.get(key, [])
        screen_witnesses = on_screen.get(edge_id, {}).values()
        row = {"id": edge_id, "kind": edge["kind"], "source": key[0], "target": key[1],
               "structural": edge["resolved"], "declared_direct": direct[edge_id],
               "declared_segment_candidates": declared,
               "observed_sdl": [w for w in witness if w["engine"] == "sdl"],
               "observed_instead": [w for w in witness if w["engine"] == "instead"],
               "paired_observed": paired,
               "available_choice_sdl_model": list(model_sdl.get(edge_id, {}).values()),
               "displayed_choice": [w for w in screen_witnesses],
               "asserted_direct_intent": direct[edge_id],
               "asserted_endpoint_and_state": [a for a in asserted if a["page"] == key[1]
                                               and any(a["route"] == r["route"] and a["step"] == r["step"]
                                                       for r in declared)],
               "projection_observations": len(pairs.get(key, [])), "reachability": "witness" if witness else "unknown",
               "guard_outcome_witnesses": list(guards[edge_id].values()),
               "guard_outcomes_by_engine": {
                   engine: sorted({w["result"] for w in guards[edge_id].values() if w["engine"] == engine})
                   for engine in ("sdl", "instead")},
               "model_candidate_states": len(cases[edge_id]),
               "lua_literal_locations": lua[edge_id]}
        rows.append(row)
    pair_rows = page_pair_rows(checkpoints, pairs, by_source)
    declared_pairs = {(r["source"], r["target"]) for r in pair_rows if r["declared"]}
    observed_pairs = {(r["source"], r["target"]) for r in pair_rows if r["observed"]}
    screened = {engine: {r["id"] for r in rows if any(w["engine"] == engine for w in r["displayed_choice"])}
                for engine in ("sdl", "instead")}
    model_edges = {r["id"] for r in rows if r["available_choice_sdl_model"]}
    write(args.out / "choice-coverage.json", {
        "available_in_sdl_model": sorted(model_edges),
        "displayed_on_sdl_choices": sorted(screened["sdl"]),
        "displayed_on_instead_choices": sorted(screened["instead"]),
        "displayed_by_both": sorted(screened["sdl"] & screened["instead"]),
        "available_in_model_but_not_displayed": sorted(model_edges - screened["sdl"]),
    })
    stock = json.loads(args.baseline.read_bytes())
    summary = {"structure": dict(counts), "pages": baseline["counts"], "problems": graph["problems"],
               "route_count": len(routes_data), "steps": sum(len(r["steps"]) for r in routes_data.values()),
               "languages": Counter(r["language"] for r in routes_data.values()),
               "advance_until": sum(s["action"]["type"] == "advance_until"
                                    for r in routes_data.values() for s in r["steps"]),
               "declared_ui_routes": len({r["route"] for r in ui_declared}),
               "declared_ui_endings": len({r["page"] for r in ui_declared}),
               "declared_direct_edges": sum(bool(r["declared_direct"]) for r in rows),
               "declared_checkpoint_pairs": len(declared_pairs),
               "declared_checkpoint_pairs_without_graph_edge": sum(
                   bool(r["declared"]) and not r["structural_candidate_edges"] for r in pair_rows),
               "projected_pairs_sets_equal": declared_pairs == observed_pairs,
               "projected_pairs_declared_only": sorted(declared_pairs - observed_pairs),
               "projected_pairs_observed_only": sorted(observed_pairs - declared_pairs),
               "runtime_exact_sdl_edges": sum(bool(r["observed_sdl"]) for r in rows),
               "runtime_exact_instead_edges": sum(bool(r["observed_instead"]) for r in rows),
               "runtime_exact_paired_edges": sum(bool(r["paired_observed"]) for r in rows),
               "runtime_exact_union_edges": sum(r["reachability"] == "witness" for r in rows),
               "runtime_observed_view_signatures": len(views),
               "asserted_page_state_checkpoints": len(asserted),
               "asserted_distinct_page_state_patterns": len({(a["page"], json.dumps(a["variables"], sort_keys=True))
                                                            for a in asserted}),
               "runtime_available_sdl_model_edges": len(model_edges),
               "runtime_displayed_sdl_choices_edges": len(screened["sdl"]),
               "runtime_displayed_instead_choices_edges": len(screened["instead"]),
               "runtime_displayed_both_choices_edges": len(screened["sdl"] & screened["instead"]),
               "guarded_edges_true_false_both_engines": sum(
                   all(v == ["false", "true"] for v in row["guard_outcomes_by_engine"].values()) for row in rows),
               "native_non_auto_with_authored_labels": sum(
                   e["kind"] == "native-choice" and bool(e["text"]) for e in graph["edges"].values()),
               "runtime_projected_pairs": len(observed_pairs),
               "runtime_projected_paired": sum(bool(r["paired"]) for r in pair_rows),
               "predicates": len(conditions(graph)["predicates"]),
               "scalar_visited": scalar["visited"], "scalar_candidate_edges": scalar["found_edges"],
               "guarded_edges": sum(bool(e["guard"]) for e in graph["edges"].values()),
               "runtime_terminal_pages_sdl": sorted({x["page"] for x in terminal if x["engine"] == "sdl"}),
               "runtime_terminal_pages_instead": sorted({x["page"] for x in terminal if x["engine"] == "instead"}),
               "unresolved_targets": sum(not e["resolved"] for e in graph["edges"].values()),
               "proven_unreachable": 0,
               "runtime_unknown": sum(r["reachability"] == "unknown" for r in rows),
               "stock_unknown_page_ids": stock["unknown_route_page_ids"],
               "stock_advance_until_missing_pages": stock["advance_until_missing_expect_pages"],
               "archive_cases": len(inputs), "trace_rows": sum(x["rows"] for x in traces.values())}
    if (summary["route_count"], summary["steps"], summary["advance_until"],
            summary["declared_ui_routes"], summary["declared_ui_endings"]) != (22, 771, 54, 7, 6):
        raise ValueError("Catalog baseline unexpected " + repr(summary))
    write(args.out / "summary.json", summary)
    write(args.out / "bounded-search.json", scalar)
    write(args.out / "transitions.json", {"graph": graph, "ui_contracts": ui_declared})
    tsv(args.out / "transitions.tsv", ["id", "kind", "source", "target", "chain", "target_chain",
                                     "order", "text", "guard", "auto", "path", "origin",
                                     "modifications", "resolved"], graph["edges"].values())
    write(args.out / "conditions.json", conditions(graph))
    write(args.out / "coverage-by-transition.json", rows)
    tsv(args.out / "coverage-by-transition.tsv",
        ["id", "kind", "source", "target", "reachability", "declared_direct", "declared_segment_candidates",
         "observed_sdl", "observed_instead", "paired_observed", "asserted_direct_intent",
         "available_choice_sdl_model", "displayed_choice",
         "projection_observations"], rows)
    write(args.out / "state-classes.json", {"predicates": conditions(graph)["predicates"],
                                          "observed_views": list(views.values()),
                                          "asserted_page_states": asserted,
                                          "classes": {"wolfiness": ["<0", "0", "1", "2", "3", ">3"],
                                                      "hp": ["<=1", ">1"],
                                                      "boolean": ["false", "true"]},
                                          "integer_effects": "tagged numeric bounds used for guard presentation only; transitions retain exact integers"})
    write(args.out / "route-checkpoints.json", routes_data)
    write(args.out / "page-pairs.json", pair_rows)
    write(args.out / "terminal-screen.json", {"declared": ui_declared, "trace_observations": terminal})
    write(args.out / "sources.json", {"route_hashes": paths,
                                     "historical_cases": inputs,
                                     "logs": {case + "/" + engine: data for (case, engine), data in traces.items()},
                                     "archives": {key: {"commit": a.commit, "tested_head": regimes[key],
                                                        "pins": a.json("metadata.json")["pins"],
                                                        "recipe_ref": a.json("metadata.json")["recipe_ref"],
                                                        "files": a.files} for key, a in archives.items()}})
    print(json.dumps(summary, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
