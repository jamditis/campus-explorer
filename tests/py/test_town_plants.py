"""The plants that a look names at its building (tools/town/plants.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

TOWN = Path(__file__).resolve().parents[2] / "tools/town"
sys.path.insert(0, str(TOWN))

import plants  # noqa: E402

HOUSE, SOUTH = [(0, 0), (10, 0), (10, 8), (0, 8)], (0.0, -1.0)


@unittest.skipUnless(importlib.util.find_spec("shapely"), "needs shapely")
class Plants(unittest.TestCase):
    def at(self, row, porches=()):
        return [tuple(round(v, 2) for v in q) for q in plants.spots(HOUSE, SOUTH, row, porches)]

    def test_a_share_counts_from_the_left_seen_from_outside(self):
        for side, spot in (
            ("front", (2, -1)),
            ("right", (11, 1.6)),
            ("back", (8, 9)),
            ("left", (-1, 6.4)),
        ):
            self.assertEqual([spot], self.at({"kind": "ball", "side": side, "at": 0.2, "out": 1}))

    def test_a_row_runs_from_at_to_to(self):
        row = {"kind": "low", "at": 0.1, "to": 0.9, "n": 3, "out": 1}
        self.assertEqual([(1, -1), (5, -1), (9, -1)], self.at(row))

    def test_the_low_eaves_of_a_gambrel_roof_are_walls_too(self):
        import build

        rows = [[0, 16, 2, 13, "gambrel_x", 3.4, 1.2], [8, 15, 13, 15, "ridge_y", 5.2, 0.6]]
        foot = build.footprint({"at": (0, 0), "turn": (1, 0), "parts": rows})
        self.assertGreater(foot.area, 130)

    def test_a_plant_stands_before_the_porch_and_not_in_it(self):
        porch = [{"kind": "enclosed", "at": 0.5, "wide": 4, "deep": 2.5}]
        row = {"kind": "ball", "at": 0.1, "to": 0.5, "n": 2, "out": 1}
        self.assertEqual([(1, -1), (5, -3.5)], self.at(row, porch))
        self.assertEqual([(1, -3.1), (5, -3.1)], self.at(row, [{"kind": "open"}]))

    def test_a_tree_goes_to_the_trees_and_a_bush_to_the_kit(self):
        grown, held = [], []
        p = SimpleNamespace(
            d={"kinds": [], "trees": [[5, -4, 9, 3, 0]]}, z=lambda x, y: 40.0, laid={}
        )
        x = SimpleNamespace(grow=lambda *a: grown.append(a), hold=lambda *a: held.append(a))
        rows = [
            {"kind": "BlueSpruce", "out": 4, "high": 8},
            {"kind": "cone", "at": 0.1, "high": 3.6},
        ]
        self.assertEqual(2, plants.place(p, x, rows, HOUSE, SOUTH))
        self.assertEqual(["BlueSpruce"], p.d["kinds"])
        self.assertEqual([[5, -4, 8]], [t[:3] for t in p.d["trees"]])
        self.assertEqual(["arborvitae"], [g[0] for g in grown])

    def test_a_named_tree_keeps_off_the_paving(self):
        from shapely.geometry import box

        def trees(**laid):
            p = SimpleNamespace(d={"kinds": [], "trees": []}, z=lambda x, y: 40.0, laid=laid)
            plants.place(p, None, [{"kind": "BlueSpruce", "out": 4}], HOUSE, SOUTH)
            return [tuple(t[:2]) for t in p.d["trees"]]

        self.assertEqual([(5, -4)], trees(lawn=box(-9, -9, 19, 0)))
        # a walk 3.5 to 5 m before the wall: the tree goes 0.6 m clear of it, to the house
        self.assertEqual([(5, -2.75)], trees(walk=box(-9, -5, 19, -3.5)))
        # paved up to the wall: no tree
        self.assertEqual([], trees(asphalt=box(-9, -9, 19, 0)))

    def test_a_bush_keeps_its_leaves_off_the_walk(self):
        from shapely.geometry import box

        def bush(row, **laid):
            grown = []
            p = SimpleNamespace(d={}, z=lambda x, y: 40.0, laid=laid)
            x = SimpleNamespace(grow=lambda *a: grown.append(a), hold=lambda *a: None)
            plants.place(p, x, [row], HOUSE, SOUTH)
            return [(a[1], a[2], a[5]) for a in grown]

        cone = {"kind": "cone", "out": 1.5, "high": 3.6}
        reach = lambda size: plants.KIT["cone"][2] * size - plants.OVER  # noqa: E731
        ((x, y, full),) = bush(cone, lawn=box(-9, -9, 19, 0))
        self.assertEqual((x, y), (5, -1.5))
        # a walk from 1.6 m before the wall: nearer to the wall, as large as it was
        ((_, y, size),) = bush(cone, pave=box(-9, -5, 19, -1.6))
        self.assertEqual(size, full)
        self.assertGreaterEqual(y + 1.6, reach(size))
        self.assertGreaterEqual(-y, plants.KIT["cone"][2] * size)  # and out of the wall
        # a bed of 0.6 m only: a smaller one
        ((_, y, size),) = bush(cone, pave=box(-9, -5, 19, -0.6))
        self.assertLess(size, full)
        self.assertGreaterEqual(y + 0.6, reach(size))
        self.assertGreaterEqual(-y, plants.KIT["cone"][2] * size)
        self.assertEqual([], bush(cone, yard=box(-9, -9, 19, 0)))  # paved up to the wall

    def test_a_word_it_does_not_know_stops_the_build(self):
        plants.check("a", [{"kind": "ball", "at": 0.5}])
        for row in (
            {"kind": "palm"},
            {"kind": "ball", "size": 2},
            {"kind": "ball", "side": "north"},
        ):
            with self.assertRaises(ValueError):
                plants.check("a", [row])


if __name__ == "__main__":
    unittest.main()
