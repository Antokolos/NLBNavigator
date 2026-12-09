"""Bounded scalar graph search. Paths are static candidates, never runtime proof."""
from collections import defaultdict, deque

from graph import CORE, edge_guard, evaluate

INITIAL = (0, 0, False, False, False, False)
DEFAULT_TEXT = {"ru": "Далее", "en": "Next"}
OBSERVED_NEUTRAL_OPERATIONS = {"ACHIEVE", "SNAPSHOT", "ADDINV", "SPUSH", "ACT"}


def apply(item, values):
    result = values.copy()
    skipped = []
    for mod in item["modifications"]:
        if mod["type"] == "ASSIGN" and mod["variable"] in CORE:
            v = evaluate(mod["expression"], result)
            if v is None:
                return None, [mod["id"]]
            result[mod["variable"]] = v
        elif mod["type"] in OBSERVED_NEUTRAL_OPERATIONS:
            # ACT(tagsObj) updates the room tag via tagsArg; appearance is not in this model.
            skipped.append(mod["id"])
        else:
            return None, [mod["id"]]
    visit = item.get("visit_variable") or {}
    if visit.get("name") in CORE:
        result[visit["name"]] = True
    return result, skipped


def available(outgoing, values):
    checked = [(edge, edge_guard(edge, values)) for edge in outgoing]
    unknown = [edge["id"] for edge, value in checked if value is None]
    if unknown:
        return [], unknown
    truthy = [edge for edge, value in checked if value]
    autos = [edge for edge in truthy if edge["auto"]]
    if autos:
        return autos[:1], []
    if outgoing and all(e["auto"] or (not e["text"] or e["text"] == DEFAULT_TEXT)
                        for e in outgoing):
        return truthy[:1], []
    return truthy, []


def traverse(graph, limit=10000, number_bound=12):
    pages_lookup = graph["pages"]
    outgoing = defaultdict(list)
    for edge in graph["edges"].values():
        outgoing[edge["source"]].append(edge)
    for source in outgoing:
        outgoing[source].sort(key=lambda e: e["order"])
    start = graph["books"][0]["start"]
    initial, omitted = apply(pages_lookup[start], dict(zip(CORE, INITIAL)))
    if initial is None:
        raise ValueError("Unsupported root initialization for scalar audit")
    omitted = set(omitted)
    queue = deque([(start, tuple(initial[k] for k in CORE))])
    visited = {queue[0]: ()}
    found, boundaries = {}, []
    while queue and len(visited) < limit:
        node = queue.popleft()
        page, value_tuple = node
        values = dict(zip(CORE, value_tuple))
        usable, unknown = available(outgoing[page], values)
        if unknown:
            boundaries.append({"page": page, "state": values, "unknown_guards": unknown, "path": visited[node]})
        for edge in usable:
            if not edge["resolved"]:
                boundaries.append({"unresolved": edge["id"], "state": values, "path": visited[node]})
                continue
            after_link, ignored = apply(edge, values)
            if after_link is None:
                boundaries.append({"unsupported_effects": ignored, "edge": edge["id"], "state": values})
                continue
            omitted.update(ignored)
            after_page, ignored = apply(pages_lookup[edge["target"]], after_link)
            if after_page is None:
                boundaries.append({"unsupported_effects": ignored, "edge": edge["id"], "state": values})
                continue
            omitted.update(ignored)
            if any(abs(after_page[k]) > number_bound for k in ("wolfiness", "hp")):
                boundaries.append({"integer_bound": number_bound, "edge": edge["id"], "state": values,
                                   "path": visited[node]})
                continue
            path = (*visited[node], edge["id"])
            dest = edge["target"], tuple(after_page[k] for k in CORE)
            key = edge["id"], value_tuple
            found.setdefault(key, {"edge": edge["id"], "before": values, "after": after_page, "path": path})
            if dest not in visited:
                visited[dest] = path
                queue.append(dest)
    return {"classification": "bounded scalar candidate search; no exclusion proof",
            "initial": initial, "limits": {"nodes": limit, "absolute_int": number_bound},
            "truncated": bool(queue), "visited": len(visited),
            "found_edges": len({e for e, _ in found}), "candidates": list(found.values()),
            "boundaries": boundaries, "omitted_non_scalar_effect_ids": sorted(omitted)}
