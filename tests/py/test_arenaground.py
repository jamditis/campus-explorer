"""The ground round the Ice Arena (scripted/arenaground): level with the sills where one walks in,
none inside the hall, the kerbs open where people roll, and the porch's tables and benches."""

import json
import math
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
from arenaground import shapes  # noqa: E402

HERE = SCRIPTED / "arenaground"
ORIGIN, ALONG = (-132.878, 635.124), (0.915802, -0.401630)
# a step before each door: along the front and up from the south wall, the surface, the sill
DOORS = {
    "front, west pair": ((19.9, -10.8), "ia walk round the arena", 111.06),
    "front, east pair": ((23.4, -10.8), "ia walk round the arena", 111.06),
    "red pair at the east end": ((50.9, -8.4), "ia walk round the arena", 111.10),
    "big door in the north wall": ((25.4, 68.2), "ia walk round the arena", 111.03),
    "lean-to in the north wall": ((43.3, 70.4), "ia walk round the arena", 111.03),
}


def world(s, u):
    dx, dy = ALONG
    return ORIGIN[0] + s * dx - u * dy, ORIGIN[1] + s * dy + u * dx


class ArenaGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, field, x, y):
        return float(np.ravel(court_steps.Field(field)(x, y))[0])

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "lawn"}

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["webster", "northeast"])

    def test_the_ground_at_every_door_is_level_with_its_sill(self):
        for door, (at, name, sill) in DOORS.items():
            with self.subTest(door):
                x, y = world(*at)
                top = self.on_top(x, y)
                self.assertEqual(top["name"], name)
                self.assertAlmostEqual(self.level(top["field"], x, y), sill, delta=0.04)

    def test_no_ground_lies_inside_the_arena(self):
        for at in ((40, 30), (3, 60), (81, 5), (17, -5), (35, -8), (48, -4)):
            self.assertTrue(self.on_top(*world(*at)).get("opening"), at)

    def test_the_kerbs_are_open_where_people_and_doors_need_it(self):
        """Two dropped kerbs, the two doors of the yard, the gravel: no kerb stands there."""
        kerbs = [geom.expand(c["path"], False) for c in self.lay["curbs"]]
        for at in ((13.5, -17.95), (29.7, -17.95), (25.4, 72.55), (42.4, 72.55), (5.5, 72.55)):
            x, y = world(*at)
            near = min(geom.line_distance(k, x, y, False) for k in kerbs)
            self.assertGreater(near, 0.9, at)

    def test_gravel_lies_under_the_condenser(self):
        for at in ((1.3, 68.4), (10.4, 73.4), (6.0, 74.5)):
            self.assertEqual(self.on_top(*world(*at))["kind"], "gravel", at)

    def test_the_dropped_kerbs_can_be_rolled_up(self):
        for ramp in ("ramp 1", "ramp 2"):
            points = self.lay["fields"][ramp]
            low, high = min(points, key=lambda p: p[2]), max(points, key=lambda p: p[2])
            slope = (high[2] - low[2]) / math.dist(low[:2], high[:2])
            self.assertLess(slope, 1 / 10, ramp)

    def test_things_on_the_porch_leave_the_doors_free(self):
        """Between the kerb and the doors stands neither table nor bin."""
        things = [b for b in self.lay["buildings"] if "at" in b and b["style"] != "ball_pole"]
        self.assertEqual(sum(b["style"] == "picnic_table" for b in things), 3)
        for at in ((19.9, -11.6), (23.4, -11.6)):
            x, y = world(*at)
            for b in things:
                self.assertGreater(math.dist(b["at"], (x, y)), 1.2, b["name"])

    def test_the_tables_and_the_ring_bench_as_in_the_photograph(self):
        planks = shapes.picnic()
        self.assertEqual(max(p[2] for _, p, _, _, _ in planks), 0.735)
        self.assertEqual({k for k, *_ in planks}, {"red"})
        boards, beams = shapes.octagon()
        self.assertEqual(len(boards), 8 + 4)  # planks of the top, benches
        wide = max(math.hypot(*p) for ring, _, _ in boards for p in ring)
        self.assertAlmostEqual(wide, shapes.SEATS[1] / math.cos(shapes.CORNER))
        self.assertTrue(all(p[2] < 0.7 and q[2] <= 0.7 for p, q, _, _ in beams))
        slats = shapes.ring_slats()
        reach = max(r for strip in slats for _, r, _, _ in strip)
        self.assertAlmostEqual(reach, shapes.OUTER)
        row = shapes.blocks([(0, 0), (1.2, 0), (1.2, 0.8)])
        self.assertEqual(len(row), 5)
        self.assertTrue(all(0.25 < long < 0.42 for _, _, long in row))
        # the slats' upper ends stand clear of the column, 0.45 m in radius
        self.assertGreater(min(r for strip in slats for _, r, _, _ in strip), 0.45)


if __name__ == "__main__":
    unittest.main()
