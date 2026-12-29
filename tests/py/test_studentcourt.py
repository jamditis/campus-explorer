"""The ground round the Student Center and its Annex (blender/scripted/studentcourt): the levels
that the laser scan of 2017 gives, the ways a wheelchair can take, and the shapes of its
parapets, tables and low roof."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path[:0] = [str(SCRIPTED), str(Path(__file__).resolve().parent)]

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import solids  # noqa: E402
from studentcourt import model  # noqa: E402


def xy(s, u):
    """A place in the Student Center's own frame: s runs east along its front, u north."""
    return -43.57 + 0.917755 * s + 0.397148 * u, 307.02 - 0.397148 * s + 0.917755 * u


def footprint(area):
    return json.loads((SCRIPTED / area / "footprint.json").read_text())["footprint"]


class Levels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "studentcourt")
        cls.level = staticmethod(court_steps.own_level(cls.lay["surfaces"]))

    def test_the_levels_of_the_scan(self):
        for (s, u), z in {
            (37, 1.2): 140.79,  # at the lobby's doors
            (37, -9.0): 140.77,  # the edge of the upper court
            (24, -17.5): None,  # under the side stair no ground is made
            (22, -20.0): 136.83,  # the well before the bookstore
            (60, -20.0): 136.85,  # the walk along the east wing
            (29.5, -20.0): 139.28,  # beside the foot of the ten steps
            (12, -23.5): 137.64,  # the lawn before the canopy
            (52, 37.0): 136.71,  # the floor at the basement door
        }.items():
            with self.subTest(s=s, u=u):
                if z is None:
                    self.assertIsNone(self.level(*xy(s, u)))
                else:
                    self.assertAlmostEqual(self.level(*xy(s, u)), z, delta=0.05)

    def test_the_trees_at_the_tower_keep_clear_of_it(self):
        """Three in the 2023 scan, over the flower beds; the tower's wall runs at x -118.3."""
        trees = [p for p in self.lay["points"] if p["name"].startswith("sc tree at University")]
        self.assertEqual(len(trees), 3)
        for p in trees:
            with self.subTest(p["name"]):
                self.assertGreater(p["at"][0] + 118.3, 0.42 * p["crown"])
                self.assertLess(p["at"][0], -112.5)  # off the road

    def test_the_ramp_is_one_even_run(self):
        """As the scan has it, 1 in 13.4 up to the east walk and no steeper anywhere."""
        for u in (-25.4, -24.6):
            z = [self.level(*xy(s, u)) for s in range(54, 78)]
            self.assertAlmostEqual(z[0], 136.92, delta=0.03)
            self.assertAlmostEqual(z[-1], 138.50, delta=0.02)
            rise = [b - a for a, b in zip(z, z[1:], strict=False)]
            self.assertLess(max(rise), 1 / 12)
            self.assertAlmostEqual(sum(rise[2:20]) / 18, 0.0745, delta=0.002)

    def test_the_court_has_the_stones_of_the_photograph(self):
        court = [s for s in self.lay["surfaces"] if s["kind"] == "pavers"]
        self.assertGreaterEqual(len(court), 3)
        self.assertEqual({s.get("bond") for s in court}, {"octagon"})

    def test_a_handrail_follows_its_stair_and_not_the_ground(self):
        # details.rail reads the heights at its foot; a "top" would be passed over in silence
        rails = [f for f in self.lay["fences"] if f["kind"] == "rail_tubes"]
        self.assertGreaterEqual(len(rails), 5)
        self.assertEqual([f["name"] for f in rails if "top" in f], [])

    def test_every_flight_has_an_opening_under_it(self):
        flights = [b for b in self.lay["buildings"] if b["style"] == "court_steps"]
        openings = [s["ring"] for s in self.lay["surfaces"] if s.get("opening")]
        self.assertEqual(len(flights), 4)
        for b in flights:
            x, y = (sum(v) / 2 for v in zip(b["line"][0][:2], b["line"][-1][:2], strict=True))
            self.assertTrue(any(geom.inside(r, x, y) for r in openings), b["name"])

    def test_nothing_closes_a_way(self):
        kinds = {p["kind"] for p in self.lay["points"]}
        self.assertFalse(kinds & {"gate", "boulder"}, "the painted rocks are in viewer/finds.json")

    def test_the_three_flagpoles_stand_as_the_aerial_and_the_scan_have_them(self):
        """The middle pole on its slab, before the two others and as far from the one as from the
        other; the painted rock (viewer/finds.json) free beside them."""
        poles = {p["name"]: p["at"] for p in self.lay["points"] if p["kind"] == "flagpole"}
        self.assertEqual(len(poles), 3)
        west, middle, east = sorted(poles.values())
        self.assertAlmostEqual(math.dist(west, middle), math.dist(middle, east), delta=0.4)
        slab = next(s for s in self.lay["surfaces"] if s["name"] == "sc slab of the flagpole")
        self.assertTrue(geom.inside(slab["ring"], *middle))
        rocks = json.loads((ROOT / "viewer/finds.json").read_text())["art"]["rocks"]
        for r in rocks:
            for at in poles.values():
                self.assertGreater(math.dist((r["x"], -r["z"]), at), 1.6, r["id"])

    def test_the_sign_to_the_level_entrance_stands_beside_the_planter(self):
        sign = next(p for p in self.lay["points"] if p["kind"] == "post_sign")
        name = "sc end planter wall foot opening"
        ring = next(s["ring"] for s in self.lay["surfaces"] if s["name"] == name)
        self.assertFalse(geom.inside(ring, *sign["at"]))
        self.assertLess(min(math.dist(sign["at"], p) for p in ring), 0.4)

    def test_it_keeps_clear_of_its_neighbours_with_tiles_of_their_own(self):
        own = footprint("studentcourt")
        for area in ("quads", "quadplaza", "scterrace"):
            other = footprint(area)
            with self.subTest(area):
                inside = [p for p in own if geom.inside(other, *p[:2])]
                self.assertEqual(inside, [])
                near = min(math.dist(p, q[:2]) for p in own for q in other)
                self.assertGreater(near, 0.09)


class Shapes(unittest.TestCase):
    PARAPET = {
        "name": "p",
        "crest": [[0, 0, 5.0], [6, 0, 4.6], [9, 3, 4.5]],
        "foot": [3.0, 2.8, 2.8],
        "every": 2.4,
        "wall": 0.3,
        "thick": 0.24,
    }

    def closed(self, verts, faces):
        rings = [[verts[i] for i in f] for f in faces]
        self.assertEqual(solids.loose(rings), [])
        self.assertGreater(solids.volume(rings, solids.middle(rings)), 0)

    def test_a_parapet_is_a_beam_on_posts_over_a_wall(self):
        wall, beam, posts = model.parapet(self.PARAPET)
        self.closed(*wall)
        self.closed(*beam)
        self.assertAlmostEqual(max(v[2] for v in beam[0]), 5.0)
        self.assertAlmostEqual(max(v[2] for v in wall[0]), 5.0 - model.BEAM - model.GAP)
        for _x, _y, low, high, _turn in posts:
            self.assertAlmostEqual(high - low, model.GAP + 0.1, places=6)

    def test_a_parapet_s_foot_may_not_lie_over_its_top(self):
        with self.assertRaises(ValueError):
            model.parapet({**self.PARAPET, "foot": 4.6})

    def test_the_low_roof_slopes(self):
        corners = [[0, 0, 2.0], [4, 0, 2.0], [4, 2, 1.5], [0, 2, 1.5]]
        verts, faces = model.roof({"name": "r", "corners": corners, "foot": 0.0})
        self.closed(verts, [*faces, (3, 2, 1, 0)])  # it is open below, where nobody looks
        with self.assertRaises(ValueError):
            model.roof({"name": "r", "corners": corners[::-1], "foot": 0.0})

    def test_a_table_top_lies_as_high_as_the_scan_has_it(self):
        tops = [box[5] for box in model.table()["wood"]]
        self.assertAlmostEqual(max(tops), 0.75)
        self.assertAlmostEqual(min(tops), 0.46)


if __name__ == "__main__":
    unittest.main()
