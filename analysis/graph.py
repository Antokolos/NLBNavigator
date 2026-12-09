"""Inventory for the pinned native Wolfman format. Run through audit.py."""
import ast
import re
from collections import Counter, defaultdict

CORE = ("wolfiness", "hp", "barExit", "forestExit", "wolvesTalk", "guardDone")
MODS = set("ASSIGN TAG ACHIEVE END ELSE POP IF SNAPSHOT ACT SPUSH ADDINV".split())
VAR_TYPES = set("EXPRESSION LINKCONSTRAINT MODCONSTRAINT VAR PAGE TAG OBJ OBJCONSTRAINT".split())


def read(path):
    return path.read_text(encoding="utf-8").strip() if path.is_file() else ""


def children(path):
    return sorted(p for p in path.iterdir() if p.is_dir()) if path.is_dir() else []


def localized(path):
    return {p.name: read(p) for p in sorted(path.iterdir()) if p.is_file()} if path.is_dir() else {}


def ordered(owner, dirname, ordername, problems):
    items = {p.name: p for p in children(owner / dirname)}
    order = read(owner / ordername).split()
    if set(order) != set(items) or len(order) != len(items):
        problems.append({"order": str(owner / ordername), "listed": order, "definitions": sorted(items)})
    return [items[key] for key in dict.fromkeys(order + sorted(items)) if key in items]


def program(expression):
    expr = re.sub(r"!(?!=)", " not ", expression)
    expr = re.sub(r"\bfalse\b", "False", re.sub(r"\btrue\b", "True", expr))
    return ast.parse(expr.replace("&&", " and ").replace("||", " or ").strip(), mode="eval").body


def evaluate(expression, state):
    """Scalar fragment only. Unknown inputs and unsupported syntax propagate."""
    def node(item):
        if isinstance(item, ast.Constant) and type(item.value) in (int, bool):
            return item.value
        if isinstance(item, ast.Name):
            return state[item.id]
        if isinstance(item, ast.UnaryOp) and isinstance(item.op, ast.Not):
            return not node(item.operand)
        if isinstance(item, ast.BoolOp):
            return (all if isinstance(item.op, ast.And) else any)([node(e) for e in item.values])
        if isinstance(item, ast.BinOp) and isinstance(item.op, (ast.Add, ast.Sub)):
            left, right = node(item.left), node(item.right)
            return left + right if isinstance(item.op, ast.Add) else left - right
        if isinstance(item, ast.Compare) and len(item.ops) == 1:
            left, right = node(item.left), node(item.comparators[0])
            ops = {ast.Eq: lambda: left == right, ast.NotEq: lambda: left != right,
                   ast.Lt: lambda: left < right, ast.LtE: lambda: left <= right,
                   ast.Gt: lambda: left > right, ast.GtE: lambda: left >= right}
            return ops[type(item.ops[0])]()
        raise ValueError(type(item).__name__)
    if expression is None:
        return None
    try:
        return node(program(expression)) if expression else True
    except (SyntaxError, KeyError, TypeError, ValueError):
        return None


def names(expression):
    try:
        return sorted({n.id for n in ast.walk(program(expression)) if isinstance(n, ast.Name)})
    except (SyntaxError, AttributeError):
        return []


def inventory(root, baseline):
    pages, objects, books, variables, effects, edges, problems = {}, {}, {}, {}, {}, {}, []
    page_rows = {row["id"]: row for row in baseline["pages"]}

    def rel(path):
        return path.relative_to(root).as_posix()

    def walk(book, chain):
        books[chain] = {"path": rel(book), "chain": chain, "start": read(book / "startpoint")}
        for p in children(book / "vars"):
            if p.name in variables:
                raise ValueError("Duplicate variable " + p.name)
            v = {name: read(p / name) for name in ("name", "type", "datatype", "value", "target")}
            variables[p.name] = dict(v, id=p.name, scope=chain, path=rel(p))
            if v["type"] not in VAR_TYPES:
                problems.append({"unclassified_variable_type": v["type"], "id": p.name})
        for container, dirname in ((pages, "pages"), (objects, "objs")):
            for p in children(book / dirname):
                if p.name in container:
                    raise ValueError("Duplicate id " + p.name)
                fields = ("varid", "constrid", "modcnsid", "retpage", "use_mpl", "autoret", "autotrav",
                          "needsact", "autowired", "extmod", "name", "takable", "containerid", "modname")
                container[p.name] = {**{name: read(p / name) for name in fields},
                                     "path": rel(p), "chain": chain, "id": p.name,
                                     "caption": page_rows.get(p.name, {}).get("caption", ""),
                                     "kind": page_rows.get(p.name, {}).get("kind", "object"),
                                     "rettext": localized(p / "rettext"), "travtext": localized(p / "travtext")}
                if dirname == "pages" and (p / "module" / "startpoint").is_file():
                    walk(p / "module", (*chain, p.name))
        if read(book / "autopgs"):
            problems.append({"unsupported": "autowire", "path": rel(book / "autopgs")})

    def var(vid, chain):
        if not vid:
            return None
        v = variables.get(vid)
        if v is None or tuple(chain[:len(v["scope"])]) != v["scope"]:
            problems.append({"unresolved_variable": vid, "scope": chain})
            return None
        return v

    def guard(vid, chain, negate=False):
        v = var(vid, chain)
        if not vid:
            return []
        return [{"var_id": vid, "expression": v["value"] if v else None, "negate": negate,
                 "path": v["path"] + "/value" if v else None}]

    def modifications(owner, chain):
        result = []
        for seq, p in enumerate(ordered(owner, "modifications", "modorder", problems), 1):
            v = var(read(p / "varid"), chain)
            e = var(read(p / "exprid"), chain)
            op = read(p / "type")
            m = {"id": p.name, "order": seq, "path": rel(p), "type": op,
                 "variable_id": read(p / "varid") or None, "expr_id": read(p / "exprid") or None,
                 "variable": (v["name"] or v["value"]) if v else None,
                 "expression": e["value"] if e else None}
            if op not in MODS:
                problems.append({"unsupported_modification": m})
            effects[p.name] = m
            result.append(m)
        return result

    walk(root, ())
    native_by_source = defaultdict(list)
    for item in (*pages.values(), *objects.values()):
        p = root / item["path"]
        chain = item["chain"]
        item["modifications"] = modifications(p, chain)
        item["visit_variable"] = var(item["varid"], chain)
        if item["extmod"] == "true" or item["autowired"] == "true":
            problems.append({"unsupported_page_flag": item["path"]})
        module_guard = pages[chain[-1]]["modcnsid"] if chain else ""
        for seq, link in enumerate(ordered(p, "links", "lnkorder", problems), 1):
            edge_id = link.name
            if edge_id in edges:
                raise ValueError("Duplicate link " + edge_id)
            target = read(link / "target")
            flags = {f.name: read(f) for f in sorted(link.iterdir()) if f.is_file()}
            edge = dict(id=edge_id, kind="native-auto" if flags.get("auto") == "true" else "native-choice",
                        order=seq, source=item["id"], target=target, chain=chain, path=rel(link),
                        text=localized(link / "text"), alt_text=localized(link / "alttext"), flags=flags,
                        guard=guard(flags.get("constrid", ""), chain),
                        modifications=modifications(link, chain),
                        visit_variable=var(flags.get("varid", ""), chain),
                        auto=flags.get("auto") == "true", origin=None)
            if flags.get("obeymodconstr", "true") == "true" and chain:
                edge["guard"].extend(guard(module_guard, chain[:-1]))
            if flags.get("posconstr") == "false":
                edge["negate_combined_guard"] = True
            if set(flags) - {"target", "auto", "modorder", "constrid", "varid",
                             "posconstr", "obeymodconstr"}:
                problems.append({"unmodeled_link_flags": flags, "path": rel(link)})
            edges[edge_id] = edge
            native_by_source[item["id"]].append(edge)

    for pid, item in pages.items():
        chain, p = item["chain"], root / item["path"]
        module = books.get((*chain, pid))
        if module:
            edge_id = "enter:" + pid
            edges[edge_id] = dict(id=edge_id, source=pid, target=module["start"], kind="module-entry",
                                  order=len(native_by_source[pid]) + 1, chain=chain,
                                  path=module["path"] + "/startpoint", origin=None,
                                  text=item["travtext"], guard=guard(item["modcnsid"], chain),
                                  auto=item["autotrav"] == "true", modifications=[], visit_variable=None)
        if not (chain and (item["rettext"] or item["autoret"] == "true" or item["use_mpl"] == "true")):
            continue
        parent = pages[chain[-1]]
        order = len(native_by_source[pid]) + int(bool(module))
        if item["use_mpl"] == "true":
            if not native_by_source[parent["id"]]:
                problems.append({"unresolved_parent_links": item["path"]})
            for seq, original in enumerate(native_by_source[parent["id"]], order + 1):
                edge_id = "return:" + pid + ":" + original["id"]
                edges[edge_id] = dict(original, id=edge_id, kind="module-return-mpl", chain=chain,
                                      source=pid, order=seq, origin=original["id"],
                                      guard=guard(original["flags"].get("constrid", ""), chain),
                                      return_definition=rel(p / "use_mpl"))
        else:
            edge_id = "return:" + pid
            ret_guard = guard(parent["modcnsid"], chain[:-1], negate=True) if native_by_source[pid] else []
            field = "retpage" if item["retpage"] else "autoret" if item["autoret"] else "rettext"
            edges[edge_id] = dict(id=edge_id, source=pid, target=item["retpage"] or parent["id"],
                                  kind="module-return", order=order + 1, chain=chain, path=rel(p / field),
                                  origin=None, text=item["rettext"], guard=ret_guard,
                                  auto=item["autoret"] == "true", modifications=[], visit_variable=None)
    for edge in edges.values():
        edge["resolved"] = edge["target"] in pages
        edge["target_chain"] = pages[edge["target"]]["chain"] if edge["resolved"] else None
        if not edge["resolved"]:
            problems.append({"unresolved_target": edge["target"], "id": edge["id"]})
        for g in edge["guard"]:
            if evaluate(g["expression"], {k: 0 for k in CORE}) is None:
                problems.append({"unsupported_guard": g, "id": edge["id"]})
    return {"pages": pages, "objects": objects, "books": list(books.values()), "variables": variables,
            "effects": effects, "edges": edges, "problems": problems}


def edge_guard(edge, state):
    outcomes = []
    for guard in edge["guard"]:
        result = evaluate(guard["expression"], state)
        outcomes.append(None if result is None else bool(result) != guard["negate"])
    if False in outcomes:
        return bool(edge.get("negate_combined_guard"))
    if None in outcomes:
        return None
    return not edge.get("negate_combined_guard", False)


def validate_inventory(root, baseline, graph):
    expected_pages = {r["id"]: r["path"] for r in baseline["pages"]}
    if {k: v["path"] for k, v in graph["pages"].items()} != expected_pages:
        raise ValueError("Page inventory drift")
    expected = {p.parent.name: p.parent.relative_to(root).as_posix()
                for p in root.rglob("target") if p.parent.parent.name == "links"}
    actual = {k: e["path"] for k, e in graph["edges"].items() if e["kind"].startswith("native-")}
    if expected != actual:
        raise ValueError("Native link ID/path drift")
    if len(actual) != sum(r["links"] for r in baseline["pages"]):
        raise ValueError("Native links disagree with stock page inventory")
    if any("order" in problem for problem in graph["problems"]):
        raise ValueError("Order does not match definitions")
    return Counter(e["kind"] for e in graph["edges"].values())
