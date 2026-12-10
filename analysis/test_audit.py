import json
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

from audit import page_pair_rows, pair_records, record_choices
from graph import CORE, edge_guard, evaluate, inventory, validate_inventory
from runtime import observed_edge
from search import available, traverse


def file(root, relpath, value):
    p = root / relpath
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")


def page(row_id, path, links, kind="page"):
    return {"id": row_id, "path": path, "links": links, "kind": kind, "caption": row_id}


def edge(key, target, expression="", auto=False, label="Далее", order=1):
    return {"id": key, "target": target, "order": order, "auto": auto,
            "guard": [{"expression": expression, "negate": False}] if expression else [],
            "text": {"ru": label, "en": "Next"}}


class AuditTest(unittest.TestCase):
    def test_distinct_parallel_ids(self):
        left, right = edge("left", "b"), edge("right", "b")
        before = {"choices": [{"index": 0, "enabled": True, "text": "Далее"}], "variables": {}}
        after = {"command": "clickchoice:0", "page": "b"}
        self.assertIsNone(observed_edge([left, right], before, after, "sdl"))
        right["text"]["ru"] = "Направо"
        self.assertEqual(observed_edge([left, right], before, after, "sdl"), "left")

    def test_guard_threshold_at_same_uuid(self):
        e = edge("edge", "b", "wolfiness > 1 && !guardDone")
        self.assertFalse(edge_guard(e, {"wolfiness": 1, "guardDone": False}))
        self.assertTrue(edge_guard(e, {"wolfiness": 2, "guardDone": False}))
        self.assertFalse(edge_guard(e, {"wolfiness": 2, "guardDone": True}))
        self.assertIsNone(edge_guard(e, {"wolfiness": 2}))
        self.assertIsNone(evaluate("undefined(2)", {}))

    def test_auto_first_and_choice_fallback(self):
        a = edge("a", "b", "hp > 1", True)
        b = edge("b", "c", "hp <= 1", True)
        c = edge("c", "d")
        self.assertEqual(available([a, b, c], {"hp": 1})[0], [b])
        self.assertEqual(available([a, b, c], {"hp": 2})[0], [a])
        self.assertEqual(available([a, b, c], {})[1], ["a", "b"])

    def test_nested_return_clones_parent_order_and_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file(root, "startpoint", "outer")
            file(root, "pages/outer/module/startpoint", "inner")
            file(root, "pages/outer/module/pages/inner/lnkorder", "lia")
            file(root, "pages/outer/module/pages/inner/links/lia/target", "dest")
            file(root, "pages/outer/module/pages/inner/module/startpoint", "exit")
            file(root, "pages/outer/module/pages/inner/module/pages/exit/use_mpl", "true")
            (root / "pages/outer/module/pages/dest").mkdir()
            stock = {"pages": [page("outer", "pages/outer", 0, "module"),
                               page("inner", "pages/outer/module/pages/inner", 1, "module"),
                               page("exit", "pages/outer/module/pages/inner/module/pages/exit", 0, "return"),
                               page("dest", "pages/outer/module/pages/dest", 0, "ending")]}
            g = inventory(root, stock)
            self.assertEqual(validate_inventory(root, stock, g)["module-return-mpl"], 1)
            e = g["edges"]["return:exit:lia"]
            self.assertEqual((e["source"], e["target"], e["target_chain"]), ("exit", "dest", ("outer",)))

    def test_auto_chain_candidate_has_every_edge(self):
        graph = {"books": [{"start": "a"}],
                 "pages": {k: {"modifications": []} for k in "abc"},
                 "edges": {k: dict(edge(k, target, auto=True), source=source, resolved=True,
                                   modifications=[]) for k, source, target in (("1", "a", "b"), ("2", "b", "c"))}}
        search = traverse(graph)
        self.assertEqual(search["candidates"][1]["path"], ("1", "2"))
        self.assertFalse(search["truncated"])

    def test_unresolved_target_stays_visible_and_removed_link_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file(root, "startpoint", "a")
            file(root, "pages/a/lnkorder", "id")
            file(root, "pages/a/links/id/target", "missing")
            stock = {"pages": [page("a", "pages/a", 1)]}
            g = inventory(root, stock)
            self.assertFalse(g["edges"]["id"]["resolved"])
            self.assertEqual(g["problems"][0]["unresolved_target"], "missing")
            (root / "pages/a/links/id/target").unlink()
            with self.assertRaisesRegex(ValueError, "Native link ID/path drift"):
                validate_inventory(root, stock, inventory(root, stock))

    def test_unknown_intermediate_is_not_a_chosen_edge(self):
        before = {"choices": [], "variables": {"wolfiness": 2}}
        after = {"command": "click:960,540", "page": "dest"}
        self.assertIsNone(observed_edge([edge("step", "dest")], before, after, "sdl"))

    def test_shared_label_at_different_source_does_not_map(self):
        before = {"choices": [{"index": 2, "enabled": True, "text": "Кухня"}], "variables": {}}
        self.assertIsNone(observed_edge([edge("wrong", "elsewhere", label="Кухня")], before,
                                        {"command": "act 02", "page": "destination"}, "instead"))

    def test_pair_requires_same_case_and_state(self):
        values = dict.fromkeys(CORE, False)
        values.update(hp=1, wolfiness=1)
        sdl = {"engine": "sdl", "case": "a", "before": values, "variables": values}
        instead = dict(sdl, engine="instead")
        self.assertEqual(len(pair_records([sdl, dict(instead, before=dict(reversed(tuple(values.items()))))])), 1)
        self.assertFalse(pair_records([sdl, dict(instead, case="b")]))
        self.assertFalse(pair_records([sdl, dict(instead, before=dict(values, hp=2))]))
        self.assertFalse(pair_records([sdl, dict(instead, variables=dict(values, wolfiness=2))]))
        incomplete = {"hp": 1}
        self.assertFalse(pair_records([dict(sdl, before=incomplete), dict(instead, before=incomplete)]))

    def test_structural_edge_without_declaration_or_observation_is_not_a_page_pair(self):
        structural = {"a": [edge("return", "b")]}
        checkpoints, observations = defaultdict(list), defaultdict(list)
        self.assertEqual(page_pair_rows(checkpoints, observations, structural), [])
        self.assertEqual((dict(checkpoints), dict(observations)), ({}, {}))
        checkpoints["a", "b"] = []
        observations["a", "b"] = []
        self.assertEqual(page_pair_rows(checkpoints, observations, structural), [])
        self.assertEqual(structural["a"][0]["id"], "return")

    def test_sdl_first_display_witness_follows_first_model_witness(self):
        available, displayed = defaultdict(dict), defaultdict(dict)
        outgoing = [edge("kitchen", "b", label="Кухня")]
        values = dict.fromkeys(CORE, False)
        choices = [{"index": 1, "enabled": True, "text": "Кухня"}]
        for index, screen in ((103, "page"), (106, "choices"), (107, "choices")):
            ref = dict(case="archive/eat", engine="sdl", row=index, screen=screen, variables=values)
            record_choices(dict(ref, page="a", choices=choices), ref, outgoing, available, displayed)
        first_available, = available["kitchen"].values()
        first_display, = displayed["kitchen"].values()
        self.assertEqual((first_available["screen"], first_available["index"]), ("page", 103))
        self.assertEqual((first_display["screen"], first_display["index"]), ("choices", 106))
        self.assertEqual((first_display["page"], first_display["edge_id"]), ("a", "kitchen"))


if __name__ == "__main__":
    unittest.main()
