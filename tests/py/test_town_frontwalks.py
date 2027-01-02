"""Every front door of the town has a walk that reaches paving, or a named reason why not."""

import os
import sys
import unittest
from pathlib import Path

TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]

import build  # noqa: E402
import byhand  # noqa: E402
import frontwalks  # noqa: E402
import looks  # noqa: E402
import own  # noqa: E402
from shapely.geometry import Point, box  # noqa: E402

REASONS = {
    "paved at the door",
    "shares the walk beside it",
    "something in the way",
    "nothing paved within reach",
}


class FrontWalks(unittest.TestCase):
    def one(self, others=None, trees=()):
        """A house of 8 m with its door 10 m from a pavement in the south."""
        homes = [("a", (0, 0), (8, 0), (4.0, 0.0))]
        return frontwalks.plan(homes, [], {"a": box(0, 0, 8, 9), **(others or {})},
                               [box(-40, -12, 48, -10)], box(-40, -20, 48, -12), trees)  # fmt: skip

    def test_a_walk_is_straight_and_ends_at_the_pavement(self):
        walks, why = self.one()
        self.assertEqual((len(walks), why), (1, {}))
        x0, y0, x1, y1 = walks[0][1].bounds
        self.assertTrue(1.0 <= x1 - x0 <= 1.2 and -10.3 < y0 < -10 and abs(y1) < 0.01)

    def test_it_goes_round_a_tree_and_stops_for_a_wall(self):
        walks, _ = self.one(trees=[(4.0, -8.0)])
        self.assertGreater(walks[0][1].distance(Point(4.0, -8.0)), 0.3)
        walks, why = self.one({"b": box(-30, -8, 38, -7)})
        self.assertEqual((walks, why), ([], {("a", 0): "something in the way"}))

    @unittest.skipUnless(os.environ.get("WHOLE_TOWN"), "lays out the whole town: after a release")
    def test_every_door_of_bloomfield_has_a_walk_or_a_reason(self):
        folder = TOWN / "bloomfield"
        p, table = build.Plan(build.read(folder, "plan"), own), looks.table(folder)
        years, hand = build.read(folder, "years"), byhand.modules(folder)
        p.taken = own.OWN | set(byhand.owned(hand))
        p.d["buildings"] = [looks.shaped(b, table.get(b["id"]), years.get(b["id"]))
                            for b in p.d["buildings"]]  # fmt: skip
        trial, once = build.rehearse(p, table, hand)
        d = build.surfaces(p, hand, once.gates)
        walks, why = build.front_walks(p, trial, d)
        self.assertGreater(len(walks), 500)
        self.assertLessEqual(set(why.values()), REASONS)
        blocked = [k for k, v in why.items() if v == "something in the way"]
        self.assertLess(len(blocked), 15, blocked)
        paved = frontwalks.Near([d[k] for k in ("pave", "yard", "lot")])
        loose = [name for name, g in walks if paved.at(g).is_empty]
        self.assertEqual(loose, [])


if __name__ == "__main__":
    unittest.main()
