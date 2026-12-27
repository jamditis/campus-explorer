"""The road networks (blender/scripted/network.py): frames, paths and the plan it wrote.

The union needs shapely, which CI does not install: these tests check the pure parts and the
committed output (each area's footprint.json and <prefix>_roads.json), and that it is not stale.
"""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import geom  # noqa: E402
import layout  # noqa: E402
import network  # noqa: E402

SCRIPTED = ROOT / "blender" / "scripted"


class FrameTest(unittest.TestCase):
    L = [[0.0, 0.0], [100.0, 0.0, 50.0], [100.0, 100.0]]  # a run east, a left turn of radius 50

    def test_a_straight_frame_measures_along_and_to_the_right(self):
        f = network.Frame([[0, 0], [10, 0]])
        self.assertEqual(f.xy(4, 2), (4.0, -2.0))  # right of east is south
        self.assertEqual(f.xy(-3, 0), (-3.0, 0.0))  # before the start: on along the first run
        self.assertAlmostEqual(f.heading(5), 0.0)

    def test_a_corner_drawn_without_a_radius_starts_the_next_run_there(self):
        # normal_e in streets/network.json is three plain points: a run starts where the last ended
        f = network.Frame([[0, 0], [10, 0], [20, 0]])
        self.assertAlmostEqual(f.length, 20.0)
        self.assertEqual(f.xy(15, 0), (15.0, 0.0))
        f = network.Frame([[0, 0], [10, 0], [10, 10]])
        self.assertAlmostEqual(f.length, 20.0)
        x, y = f.xy(15, 0)
        self.assertAlmostEqual(x, 10.0)
        self.assertAlmostEqual(y, 5.0)
        self.assertAlmostEqual(f.st(10, 5)[0], 15.0, places=5)

    def test_an_arc_keeps_its_radius_and_its_offsets_are_concentric(self):
        f = network.Frame(self.L)
        self.assertAlmostEqual(f.length, 50 + math.pi * 25 + 50, places=9)
        for s in (55.0, 70.0, 80.0, 89.0):
            for t in (-3.0, 0.0, 4.0):
                x, y = f.xy(s, t)
                # the arc's centre is (50, 50): a left turn, offsets right of it lie further out
                self.assertAlmostEqual(math.hypot(x - 50, y - 50), 50 + t, places=9)

    def test_a_point_comes_back_to_its_s_and_t(self):
        f = network.Frame(self.L)
        for s, t in ((10, 2), (70, -4), (120, 3), (-5, 1)):
            got = f.st(*f.xy(s, t))
            self.assertAlmostEqual(got[0], s, places=5)
            self.assertAlmostEqual(got[1], t, places=5)

    def test_a_run_is_straight_runs_and_one_true_arc_per_turn(self):
        f = network.Frame(self.L)
        for t in (-3.0, 4.0):
            path = f.run(10, 120, t)
            self.assertEqual(len(path), 3)
            self.assertAlmostEqual(path[1][2], (50 + t) * (1 - 1e-4), places=2)
            for x, y in geom.expand(path)[1:-1]:  # every arc point lies on the offset circle
                self.assertAlmostEqual(math.hypot(x - 50, y - 50), 50 + t, delta=0.01)

    def test_a_right_turn_offsets_the_other_way(self):
        f = network.Frame([[0, 0], [100, 0, 50], [100, -100]])
        path = f.run(10, 120, 4.0)
        self.assertAlmostEqual(path[1][2], 46.0 * (1 - 1e-4), places=2)


class Paths(unittest.TestCase):
    def test_items_resolve_in_their_frame(self):
        f = network.Frame([[0, 0], [10, 0]])
        got = network.resolve([["st", 2, 1], [5, -1, 0.5], ["run", 6, 8, 1]], f)
        self.assertEqual(got, [[2.0, -1.0], [5, -1, 0.5], [6.0, -1.0], [8.0, -1.0]])
        with self.assertRaises(ValueError):
            network.resolve([["st", 1, 1]])

    def test_returns_shrink_to_fit_and_drawn_corners_do_not(self):
        sq = [[0, 0, 0], [4, 0, 5.0], [4, 4, 0], [0, 4, 0]]
        fitted = network.fit(sq, True, {1})
        self.assertLessEqual(fitted[1][2], 4.0 - network.SLACK)
        geom.expand(fitted, True)
        with self.assertRaises(ValueError):
            network.fit(sq, True, set())


class Dropped(unittest.TestCase):
    """The curb is open where people cross (`dropped`)."""

    @staticmethod
    def long(path):
        return sum(math.dist(a, b) for a, b in zip(path, path[1:], strict=False))

    def test_an_open_curb_is_cut_in_two(self):
        pieces = network.opened([[0, 0], [10, 0], [10, 10]], False, [(4, 0.5, 2.0)])
        self.assertEqual(pieces[0], [[0, 0], [3, 0]])
        self.assertEqual(pieces[1], [[5, 0], [10, 0], [10, 10]])

    def test_a_closed_curb_goes_on_round_from_the_opening(self):
        square = [[0, 0], [10, 0], [10, 10], [0, 10]]
        (piece,) = network.opened(square, True, [(5, 0, 2.0)])
        self.assertEqual((piece[0], piece[-1]), ([6, 0], [4, 0]))
        self.assertAlmostEqual(self.long(piece), 38.0)
        pieces = network.opened(square, True, [(5, 0, 2.0), (5, 10, 2.0)])
        self.assertEqual(len(pieces), 2)
        self.assertAlmostEqual(sum(map(self.long, pieces)), 36.0)

    def test_a_place_farther_off_opens_nothing(self):
        self.assertIsNone(network.opened([[0, 0], [10, 0]], False, [(4, 1.5, 2.0)]))


class ClearOf(unittest.TestCase):
    def test_an_area_keeps_its_ground_under_one_that_claims_it(self):
        # the claim cuts it out of the tiles; cut here too, each new claimant would change the plan
        names = {d.name for d in network.clear_of("interchange", [])}
        self.assertNotIn("route46", names)
        self.assertIn("overlook", names)
        claimed = {d.name for d in network.clear_of("interchange", ["overlook"])}
        self.assertNotIn("overlook", claimed)


class StreetsOutput(unittest.TestCase):
    """What network.py wrote, as the build reads it."""

    area = "streets"

    @classmethod
    def setUpClass(cls):
        folder = SCRIPTED / cls.area
        cls.net = folder / "network.json"
        prefix = json.loads(cls.net.read_text())["prefix"]
        cls.roads = json.loads((folder / f"{prefix}_roads.json").read_text())
        cls.foot = json.loads((folder / "footprint.json").read_text())
        cls.lay = layout.load(folder)
        # every piece of every group of streets (the carriageway, and a highway in its own pieces)
        cls.pieces = [
            (geom.expand(s["ring"], True), [geom.expand(h, True) for h in s["holes"]])
            for s in cls.roads["surfaces"]
            if s["kind"] == "asphalt" and s.get("road")
        ]
        cls.holes = [h for _, holes in cls.pieces for h in holes]

    def on_road(self, x, y):
        return any(
            geom.inside(outer, x, y) and not any(geom.inside(h, x, y) for h in holes)
            for outer, holes in self.pieces
        )

    def test_the_plan_is_what_network_py_makes_of_network_json(self):
        now = network.digest(self.net, SCRIPTED / "network.py")
        for f in (self.roads, self.foot):
            self.assertEqual(f["made_from"], now, "stale: run python3 blender/scripted/network.py")

    def test_every_path_is_straight_runs_and_true_arcs_that_fit(self):
        for s in self.roads["surfaces"]:
            for ring in [s["ring"], *s.get("holes", [])]:
                geom.expand(ring, True)
        for c in self.roads["curbs"]:
            geom.expand(c["path"], c.get("closed", False))

    def test_each_curb_body_lands_off_the_carriageway(self):
        # the build's rule (ground.py curbs): at the middle sample, 0.4 m each way, asphalt rings
        # with their holes ignored; the body goes right only when the left is asphalt and the
        # right is not
        surf = self.roads["surfaces"]
        asphalt = [geom.expand(s["ring"], True) for s in surf if s["kind"] == "asphalt"]
        for c in self.roads["curbs"]:
            path = geom.expand(c["path"], c.get("closed", False))
            line = [p[:2] for p in geom.resample(path, 1.5)]
            i = len(line) // 2
            (ux, uy), _ = network._unit(line[i - 1], line[i + 1])
            x, y = line[i]
            lx, ly, rx, ry = x - uy * 0.4, y + ux * 0.4, x + uy * 0.4, y - ux * 0.4
            left = any(geom.inside(r, lx, ly) for r in asphalt)
            right = any(geom.inside(r, rx, ry) for r in asphalt)
            body = (rx, ry) if left and not right else (lx, ly)
            self.assertFalse(self.on_road(*body), f"{c['name']}: body on the carriageway")
            self.assertTrue(self.on_road(*((lx, ly) if body == (rx, ry) else (rx, ry))), c["name"])

    def test_the_streets_own_lines_lie_on_the_carriageway(self):
        for m in self.roads["markings"]:
            if m["type"] != "line" or m["name"].startswith("nr_"):  # nr_: the normal area's own
                continue
            pts = geom.resample(geom.expand(m["path"], m.get("closed", False)), 0.5)
            off = [p for p in pts if not self.on_road(p[0], p[1])]
            self.assertLess(len(off), 0.05 * len(pts) + 1, f"{m['name']}: {len(off)} points off")

    def test_paint_keeps_its_resolution(self):
        for s in self.lay["surfaces"]:
            for q in s["sheets"] or []:
                # a sheet is a whole number of pixels wide, up to half a pixel under
                self.assertGreaterEqual(q["w"], layout.PPM[s["kind"]] * (q["u1"] - q["u0"]) - 0.51)

    def test_the_footprint_holds_the_carriageway_and_the_curbs(self):
        foot = self.lay["footprint"]
        for c in self.roads["curbs"]:
            for x, y, _ in geom.resample(geom.expand(c["path"], c.get("closed", False)), 1.0):
                if not geom.inside(foot, x, y):
                    self.assertLess(geom.line_distance(foot, x, y, closed=True), 0.2, c["name"])

    INFIELDS = ()  # square metres of the grass between roads (holes that are not islands)

    def test_every_hole_is_an_island_or_an_infield(self):
        # a hole that neither explains is a gap between the streets' ribbons
        isl = [
            abs(geom.area(geom.expand(s["ring"], True)))
            for s in self.roads["surfaces"]
            if s["kind"] == "concrete" and s.get("layer") == 5
        ]
        holes = sorted(abs(geom.area(h)) for h in self.holes)
        want = sorted([*isl, *self.INFIELDS])
        self.assertEqual(len(holes), len(want), holes)
        for h, w in zip(holes, want, strict=True):
            self.assertAlmostEqual(h, w, delta=0.05 if w in isl else 0.01 * w)


class InterchangeOutput(StreetsOutput):
    area = "interchange"
    # between the westbound exit and the service road, either side of Valley Road's ramps, between
    # US 46 and Great Notch Road, inside the eastbound ramp to Clove Road, and north-east of Notch
    # Road's bridge
    INFIELDS = (654, 13701, 8871, 19510, 1362, 2472)


if __name__ == "__main__":
    unittest.main()
