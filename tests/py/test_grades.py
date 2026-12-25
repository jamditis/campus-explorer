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

    def test_many_points_have_the_same_distances_and_heights_as_few(self):
        # near_edges sorts many points into squares; a few points are tried against every edge
        a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
        ring = np.c_[900 * np.cos(a), 200 * np.sin(a) + 80 * np.cos(3 * a)]
        line = [[*p, k % 7] for k, p in enumerate(ring.tolist())]
        x, y = np.random.default_rng(1).uniform(-1000, 1000, (2, 2000))
        few = [slice(k, k + 100) for k in range(0, 2000, 100)]
        for f in (
            lambda x, y: terrain._edge_distance(ring, x, y),
            lambda x, y: grades._line_distance(ring.tolist(), x, y),
            lambda x, y: grades.along(line, x, y),
        ):
            want = np.concatenate([f(x[k], y[k]) for k in few])
            np.testing.assert_allclose(f(x, y), want, rtol=1e-12)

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

    def test_a_cut_beside_a_road_is_as_steep_as_the_plan_says(self):
        # a hill 20 m over a road at 0: a 1 in 2 bank by itself, rock at 0.5 m out per metre up
        road = {"profiles": {"low": [[0, 0, 0], [100, 0, 0]]}, "unders": []}
        road["roads"] = [{"ring": self.ROAD, "profile": "low"}]
        cut = {"name": "rock", "path": [[0, 5], [100, 5]], "slope": 0.5}
        x, y, far = np.array([50.0, 50.0]), np.array([9.0, -9.0]), np.full(2, 100.0)
        hill = np.full(2, 20.0)
        z = grades.Grades(road).apply(x, y, hill, far)
        np.testing.assert_allclose(z, [2, 2], atol=1e-9)
        z = grades.Grades({**road, "cuts": [cut]}).apply(x, y, hill, far)
        np.testing.assert_allclose(z, [8, 2], atol=1e-9)

    def test_a_road_leans_into_tilted_ground_at_its_end(self):
        end = {"name": "east", "path": [[100, -5, -1], [100, 5, 1]], "over": 40}
        road = {"profiles": {"low": [[0, 0, 0], [100, 0, 0]]}, "unders": [], "ends": [end]}
        road["roads"] = [{"ring": self.ROAD, "profile": "low"}]
        x, y = np.array([100, 100, 100, 80, 60.0]), np.array([-5, 0, 5, 5, 5.0])
        z = grades.Grades(road).apply(x, y, np.zeros(5), np.full(5, 100.0))
        np.testing.assert_allclose(z, [-1, 0, 1, 0.5, 0], atol=1e-9)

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

    # the roundabout north of Notch Road's bridge lies on a hillside: the 2017 LiDAR has 13 % on
    # Lackawanna Avenue north of it and as much across the corner to Rifle Camp Road
    HILL, HILLY = (-335, 1835), 55.0

    def test_a_road_is_driveable(self):
        for name, line in self.works["profiles"].items():
            for a, b in zip(line, line[1:], strict=False):
                grade = abs(b[2] - a[2]) / math.dist(a[:2], b[:2])
                most = 0.13 if math.dist(a[:2], self.HILL) < self.HILLY else 0.10
                self.assertLess(grade, most, f"{name} at {a}")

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
                self.assertLess(worst, 0.7, f"{name} and {roads[j][1]}")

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
        # `clear` is the least height over the roadway below: the National Bridge Inventory's, or
        # what the heights leave where a bridge's `unverified` says that no record was read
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
        medians = [b["path"] for b in self.works["barriers"] if b["name"].startswith("median")]
        for br in self.works["bridges"]:
            for pier in br["piers"]:
                a, b = (np.array(p) for p in pier["line"])
                for t in np.linspace(0, 1, 9):
                    p = a + (b - a) * t
                    _deck, low = self.roads_at(br, p)
                    # a highway's two carriageways are one road here: a pier may stand in line
                    # with the barrier between them
                    if not any(geom.line_distance(m, *p) < 0.3 for m in medians):
                        self.assertFalse(low, f"{br['name']} at {p}")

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
        hill = np.hypot(gx - self.HILL[0], gy - self.HILL[1]) < self.HILLY
        # a drive's mouth climbs to a neighbour drawn higher in a few metres, as a drive may
        drive = np.zeros(hill.shape, bool)
        for e in self.works["ends"]:
            if e["over"] < 20:
                drive |= (
                    grades._line_distance([p[:2] for p in e["path"]], gx.ravel(), gy.ravel())
                    < e["over"]
                ).reshape(gx.shape)
        for name, part, most in (
            ("road", np.where(hill | drive, np.nan, z), 0.12),
            ("drive", np.where(drive, z, np.nan), 0.2),
            ("hill", np.where(hill, z, np.nan), 0.27),
        ):
            for axis in (0, 1):
                a = np.moveaxis(part, axis, 0)
                step = np.abs(a[1:] - a[:-1])
                k = np.unravel_index(np.nanargmax(step), step.shape)
                where = [x0, y0] + np.array(k[::-1] if axis == 0 else k)
                self.assertLess(step[k], most, f"{name} near {where.tolist()}")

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
        self.assertEqual(len(sheets), 10)  # the crossings, and round the small roundabout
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
