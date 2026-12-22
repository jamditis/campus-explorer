"""Roads at heights of their own (blender/scripted/grades.py), and the interchange's plan heights.

Needs numpy (Blender has it; the tests are skipped where it is missing).
"""

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import geom  # noqa: E402
import layout  # noqa: E402

try:
    import grades
    import numpy as np
    import terrain
except ImportError:  # no numpy on this machine
    np = None

SCRIPTED = ROOT / "blender" / "scripted"


@unittest.skipIf(np is None, "numpy is not installed")
class GradesTest(unittest.TestCase):
    """A road 10 m wide running east, 6 m above flat ground at 0."""

    HIGH = [[0, 0, 6], [100, 0, 6]]
    ROAD = [[0, -5], [100, -5], [100, 5], [0, 5]]

    def works(self, **more):
        return {
            "profiles": {"high": self.HIGH, "low": [[50, -50, 0], [50, 50, 0]]},
            "roads": [{"ring": self.ROAD, "profile": "high"}],
            "unders": [],
            **more,
        }

    def heights(self, works, pts, edge=100.0):
        x, y = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
        return grades.Grades(works).apply(x, y, np.zeros(len(pts)), np.full(len(pts), edge))

    def test_along_is_the_height_at_the_nearest_point_of_the_line(self):
        z = grades.along([[0, 0, 0], [10, 0, 5], [10, 10, 5]], [5, -3, 12, 10], [2, 0, 5, 30])
        np.testing.assert_allclose(z, [2.5, 0, 5, 5])

    def test_the_ground_is_the_road_on_it_and_a_bank_beside_it(self):
        z = self.heights(self.works(), [(50, 0), (50, 5), (50, 9), (50, 17), (50, 40)])
        np.testing.assert_allclose(z, [6, 6, 4, 0, 0], atol=1e-9)

    def test_a_bank_gives_way_to_the_neighbour_at_the_footprint_edge(self):
        z = self.heights(self.works(), [(50, 9)], edge=0.0)
        np.testing.assert_allclose(z, [0], atol=1e-9)

    def test_a_road_meets_the_neighbour_at_the_footprint_edge(self):
        works, pts = self.works(), [(50, 0)]
        z = [self.heights(works, pts, edge=e)[0] for e in (0.0, 2.0, 4.0)]
        np.testing.assert_allclose(z, [0, 3, 6], atol=1e-9)

    def test_under_a_deck_the_ground_is_what_runs_below(self):
        # the plan ends the high road at the deck's joints and draws the deck as a bridge
        west, east = [[0, -5], [40, -5], [40, 5], [0, 5]], [[60, -5], [100, -5], [100, 5], [60, 5]]
        works = self.works(
            roads=[{"ring": r, "profile": "high"} for r in (west, east)],
            unders=[{"ring": [[42, -5], [58, -5], [58, 5], [42, 5]], "profile": "low"}],
        )
        z = self.heights(works, [(30, 0), (42, 0), (50, 0), (58, 0), (70, 0)])
        np.testing.assert_allclose(z, [6, 0, 0, 0, 6], atol=1e-9)

    def test_the_ground_falls_straight_down_behind_a_wall(self):
        works = self.works(walls=[{"name": "south", "path": [[0, -5], [100, -5]]}])
        z = self.heights(works, [(50, -5), (50, -5.5), (50, 5), (50, 9)])
        np.testing.assert_allclose(z, [6, 0, 6, 4], atol=1e-9)

    def test_a_bank_that_is_gone_is_graded_level_with_the_road(self):
        ring = [[0, 5], [100, 5], [100, 60], [0, 60]]
        works = self.works(graded=[{"name": "infield", "ring": ring}])
        x, y = np.array([50.0, 50.0]), np.array([25.0, -25.0])
        z = grades.Grades(works).apply(x, y, np.full(2, 30.0), np.full(2, 100.0))
        np.testing.assert_allclose(z, [7, 16], atol=1e-9)  # 1 in 20 up, and 1 in 2 outside it

    def test_paving_evens_a_step_out_but_not_across_a_gap(self):
        west = [[0, -5], [50, -5], [50, 5], [0, 5]]
        east = [[50, -5], [100, -5], [100, 5], [50, 5]]
        works = self.works(
            profiles={"a": [[0, 0, 6], [50, 0, 6]], "b": [[50, 0, 7], [100, 0, 7]]},
            roads=[{"ring": west, "profile": "a"}, {"ring": east, "profile": "b"}],
        )
        x = np.arange(5.0, 96.0)
        y, flat = np.zeros(len(x)), np.zeros(len(x))
        far = np.full(len(x), 100.0)

        def built(paving):
            return grades.Grades(works, paving).apply(x, y, flat, far)

        z = built([{"ring": [[0, -5], [100, -5], [100, 5], [0, 5]], "holes": []}])
        self.assertLess(np.abs(np.diff(z)).max(), 0.12)
        np.testing.assert_allclose(z[[0, -1]], [6, 7], atol=1e-6)
        # two pieces of paving with a gap (a bridge's joints) keep their own heights
        gap = [[[0, -5], [48, -5], [48, 5], [0, 5]], [[52, -5], [100, -5], [100, 5], [52, 5]]]
        z = built([{"ring": r, "holes": []} for r in gap])
        np.testing.assert_allclose(z[x < 48], 6, atol=1e-6)
        np.testing.assert_allclose(z[x > 52], 7, atol=1e-6)

    def test_paint_lies_on_the_evened_paving_and_a_deck_keeps_its_height(self):
        paving = [{"ring": self.ROAD, "holes": []}]
        g = grades.Grades(self.works(), paving)
        z = [p[2] for p in g.settle([(50.0, 0.0, 6.3), (50.0, 0.0, 12.0), (50.0, 40.0, 1.0)])]
        np.testing.assert_allclose(z, [6, 12, 1], atol=1e-6)

    def test_two_roads_that_join_have_no_step_at_either_edge(self):
        works = self.works(
            profiles={"high": self.HIGH, "ramp": [[0, 8, 5.5], [100, 8, 5.5]]},
            roads=[
                {"ring": self.ROAD, "profile": "high"},
                {"ring": [[0, 3], [100, 3], [100, 13], [0, 13]], "profile": "ramp"},
            ],
        )
        z = self.heights(works, [(50, 2.99), (50, 3.01), (50, 4.99), (50, 5.01)])
        self.assertLess(abs(z[1] - z[0]), 0.01)
        self.assertLess(abs(z[3] - z[2]), 0.01)
        self.assertTrue(5.5 < z[1] <= 6 and 5.5 <= z[2] < 6)


class JoinFew(unittest.TestCase):
    def test_a_strip_past_a_grid_line_stays_with_the_tile_beside_it(self):
        cells = {(0, 0): set(range(100)), (0, 1): {100, 101}, (5, 5): {200}}
        got = layout.join_few(cells)
        self.assertEqual(got, {(0, 0): set(range(102)), (5, 5): {200}})
        self.assertEqual(len(cells[0, 0]), 100)  # the input is left as it was


@unittest.skipIf(np is None, "numpy is not installed")
class RoadworksOutput(unittest.TestCase):
    """The interchange's bridges and heights, from the plan (the built ground follows it)."""

    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "interchange")
        cls.works = cls.lay["roadworks"]
        cls.rings = [(geom.expand(r["ring"], True), r["profile"]) for r in cls.works["roads"]]

    def test_a_road_is_driveable(self):
        for name, line in self.works["profiles"].items():
            for a, b in zip(line, line[1:], strict=False):
                grade = abs(b[2] - a[2]) / math.dist(a[:2], b[:2])
                self.assertLess(grade, 0.10, f"{name} at {a}")

    def test_roads_that_join_agree_on_their_height(self):
        # the ground between two roads that overlap is a mix of both: a difference between them
        # is a bank across the road (the ramp to the roundabout once had one of 1.9 m)
        roads = [
            ([p[:2] for p in geom.expand(r["ring"], True)], r["profile"])
            for r in self.works["roads"]
        ]
        boxes = [geom.bounds(ring) for ring, _name in roads]
        for i, (ring, name) in enumerate(roads):
            for j in range(i):
                a, b = boxes[i], boxes[j]
                x, y = np.meshgrid(
                    np.arange(max(a[0], b[0]), min(a[2], b[2]), 1.0),
                    np.arange(max(a[1], b[1]), min(a[3], b[3]), 1.0),
                )
                x, y = x.ravel(), y.ravel()
                if not len(x):
                    continue
                both = terrain._inside(ring, x, y) & terrain._inside(roads[j][0], x, y)
                x, y = x[both], y[both]
                own, other = (
                    grades.along(self.works["profiles"][n], x, y) for n in (name, roads[j][1])
                )
                worst = np.abs(own - other).max(initial=0.0)
                # grades.Even levels the rest (the next tests hold the ground it makes)
                self.assertLess(worst, 0.6, f"{name} and {roads[j][1]}")

    def roads_at(self, br, p):
        """Heights of the roads that pass below a bridge at a point (its own level left out)."""
        profiles = self.works["profiles"]
        deck = grades.along(profiles[br["profile"]], [p[0]], [p[1]])[0]
        low = [
            grades.along(profiles[name], [p[0]], [p[1]])[0]
            for ring, name in self.rings
            if name != br["profile"] and geom.inside(ring, *p)
        ]
        return deck, [z for z in low if z < deck - 3]

    def test_a_bridge_has_the_clearance_on_record(self):
        # `clear` is the National Bridge Inventory's least height over the roadway below
        for br in self.works["bridges"]:
            left, right = (
                np.array([p[:2] for p in geom.resample(br[k], 2.0)]) for k in ("left", "right")
            )
            n = min(len(left), len(right))
            gaps = []
            for a, b in zip(left[:n], right[:n], strict=True):
                for t in np.linspace(0, 1, 9):
                    deck, low = self.roads_at(br, a + (b - a) * t)
                    gaps += [deck - br["thick"] - z for z in low]
            self.assertTrue(gaps, br["name"])
            self.assertAlmostEqual(min(gaps), br["clear"], delta=0.15, msg=br["name"])

    def test_no_pier_stands_in_a_road(self):
        for br in self.works["bridges"]:
            for pier in br["piers"]:
                a, b = (np.array(p) for p in pier["line"])
                for t in np.linspace(0, 1, 9):
                    _deck, low = self.roads_at(br, a + (b - a) * t)
                    self.assertFalse(low, f"{br['name']} at {a + (b - a) * t}")

    def test_no_paving_is_steeper_than_a_road(self):
        # the ground the build makes, not the single profiles: where roads meet, their heights may
        # disagree (#633: a ramp and Valley Road 1.97 m apart in the plan gave a 48 % slope)
        paving = layout.road_paving(self.lay)
        made = grades.Grades(self.works, paving)
        rings = np.concatenate([np.asarray(s["ring"]) for s in paving])
        (x0, y0), (x1, y1) = np.floor(rings.min(0)), np.ceil(rings.max(0))
        gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        on = made._paved(gx.ravel(), gy.ravel())
        x, y = gx.ravel()[on], gy.ravel()[on]
        z = np.full(gx.size, np.nan)
        z[on] = made.apply(x, y, np.zeros(len(x)), np.full(len(x), 100.0))
        z = z.reshape(gx.shape)
        for axis in (0, 1):
            a = np.moveaxis(z, axis, 0)
            step = np.abs(a[1:] - a[:-1])
            k = np.unravel_index(np.nanargmax(step), step.shape)
            where = [x0, y0] + np.array(k[::-1] if axis == 0 else k)
            self.assertLess(step[k], 0.12, f"near {where.tolist()}")

    def test_no_road_ends_in_a_step(self):
        # the levelled paving too: at the footprint's edge the ground keeps the neighbour's height
        # (US 46's east end once stood 0.53 m over it)
        made = grades.Grades(self.works, layout.road_paving(self.lay))
        x, y = np.array(geom.resample(self.lay["footprint"], 1.0, True)).T[:2]
        on = made._paved(x, y)
        self.assertGreater(on.sum(), 100)
        x, y, z = x[on], y[on], np.full(on.sum(), 50.0)
        np.testing.assert_allclose(made.apply(x, y, z, np.zeros(len(x))), z, atol=1e-9)

    def test_a_crosswalk_is_paint_on_a_sheet_of_its_own(self):
        # AGENTS.md rule 7: painted into the asphalt, not modelled as strips
        self.assertFalse([m for m in self.works["lines"] if "ring" in m])
        sheets = [s for s in self.lay["surfaces"] if s.get("patch")]
        self.assertEqual(len(sheets), 5)
        for s in sheets:
            self.assertTrue(s["sheets"])
            self.assertIn(s, layout.road_paving(self.lay))  # evened with the road round it
            px = sum(sh["w"] * sh["h"] for sh in s["sheets"])
            self.assertLess(px, 512 * 512)
            for p in s["ring"]:
                self.assertTrue(
                    any(
                        geom.inside(r["ring"], *p[:2])
                        for r in layout.road_paving(self.lay)
                        if r is not s
                    ),
                    f"{s['name']} runs off the road at {p}",
                )


if __name__ == "__main__":
    unittest.main()
