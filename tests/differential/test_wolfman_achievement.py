"""Границы маршрутов выдачи и чтения достижений Wolfman."""
from copy import deepcopy
import unittest

from check_wolfman_achievement import (
    AWARD_PAGE, AWARD_STEP, PROBE_PAGE, PROBE_STEP, ROUTE, STORY_ROUTE,
    prefix_through, prepare_probe_route,
)
from run_route import load_route


class AchievementRoutesTest(unittest.TestCase):
    def setUp(self):
        self.story = load_route(STORY_ROUTE)
        self.award = load_route(ROUTE)

    def test_story_continues_past_unchanged_award_and_probe_prefixes(self):
        probe = prepare_probe_route(self.story, self.award)
        self.assertGreater(len(self.story["steps"]), 46)
        self.assertEqual(self.award["steps"], self.story["steps"][:46])
        self.assertEqual(probe["steps"], self.award["steps"][:42])
        self.assertEqual((self.award["steps"][-1]["id"], self.award["steps"][-1]["expect"]["page_id"]),
                         (AWARD_STEP, AWARD_PAGE))
        self.assertEqual((probe["steps"][-1]["id"], probe["steps"][-1]["expect"]["page_id"]),
                         (PROBE_STEP, PROBE_PAGE))

    def test_anchors_must_be_present_and_unique(self):
        for anchor, page, count in ((AWARD_STEP, AWARD_PAGE, 46), (PROBE_STEP, PROBE_PAGE, 42)):
            for mutation in ("missing", "duplicate"):
                with self.subTest(anchor=anchor, mutation=mutation):
                    route = deepcopy(self.story)
                    if mutation == "missing":
                        route["steps"][count - 1]["id"] = "missing-anchor"
                    else:
                        route["steps"].append(deepcopy(route["steps"][count - 1]))
                    with self.assertRaisesRegex(RuntimeError, f"ровно один шаг {anchor}"):
                        prefix_through(route, anchor, page, count)

    def test_anchor_position_and_page_are_checked(self):
        for anchor, page, count in ((AWARD_STEP, AWARD_PAGE, 46), (PROBE_STEP, PROBE_PAGE, 42)):
            with self.subTest(anchor=anchor, field="position"):
                early = dict(self.story, steps=self.story["steps"][1:])
                with self.assertRaisesRegex(RuntimeError, rf"из {count} шагов"):
                    prefix_through(early, anchor, page, count)
            with self.subTest(anchor=anchor, field="page"):
                changed = deepcopy(self.story)
                changed["steps"][count - 1]["expect"]["page_id"] = "wrong-page"
                with self.assertRaisesRegex(RuntimeError, f"страницу {page}"):
                    prefix_through(changed, anchor, page, count)

    def test_fixture_cannot_weaken_an_original_expectation(self):
        self.award["steps"][-1]["expect"]["variables"]["hp"] = 1
        with self.assertRaisesRegex(RuntimeError, "расходится с исходными 46 шагами"):
            prepare_probe_route(self.story, self.award)


if __name__ == "__main__":
    unittest.main()
