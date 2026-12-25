"""The service road west of the ball park and the practice cage (scripted/ballparkroad)."""

import json
import math
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402
from ballparkroad.cage import cage  # noqa: E402

HERE = SCRIPTED / "ballparkroad"
# middle of the road from the junction to the corner of the outfield wall, as the aerial shows it
WAY = [(99.0, 940.0), (98.0, 950.0), (90.0, 973.0), (85.2, 990.0), (85.2, 1004.0), (92.0, 1022.0)]


class ServiceRoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        cls.things = {b["part"]: b for b in cls.lay["buildings"]}

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"])["kind"] if found else "lawn"

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["stadium"])
        for rule in self.area["supersede"]["volumes"]:
            self.assertEqual((rule["scripted"], rule["keep"]), ("shared", ["^(?!Tree_)"]))

    def test_the_road_runs_through_to_the_outfield_wall(self):
        """It ended in the grass at (87, 990)."""
        for a, b in zip(WAY, WAY[1:], strict=False):
            n = math.ceil(math.dist(a, b))
            for i in range(n + 1):
                x, y = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
                self.assertEqual(self.on_top(x, y), "asphalt", (round(x, 1), round(y, 1)))
        self.assertEqual(self.on_top(96.5, 1034.0), "gravel")

    def test_the_ball_parks_own_ground_stays_with_the_stadium(self):
        ring = geom.expand(self.area["footprint"], True)
        plan = json.loads((SCRIPTED / "stadium/st_stadium.json").read_text())
        names = ("ST_yogi_picnic_deck", "ST_yogi_corridor_3B", "ST_yogi_field_turf")
        for s in plan["surfaces"]:
            if s["name"] in names:
                for p in geom.expand(s["ring"], True):
                    self.assertFalse(geom.inside(ring, p[0], p[1]), (s["name"], p))

    def test_the_cage_closes_over_its_carpet(self):
        p = self.things["cage"]
        x, y = p["frame"]["origin"]
        for s, u in ((0.2, 0.2), (9.4, 0.2), (9.4, 22.7), (0.2, 22.7), (4.7, 11.0)):
            self.assertEqual(self.on_top(x + s, y + u), "turf")
        ((_, pieces, _),) = cage(p)
        faces = dict(pieces)
        self.assertEqual({k for k, f in faces.items() if f}, {"black", "pole", "net"})
        top = max(q[2] for ring in faces["net"] for q in ring)
        self.assertTrue(p["floor"] + 4 < top < p["top"], top)
        self.assertLess(sum(len(f) for f in faces.values()), 200)

    def test_the_lamps_look_at_the_lot(self):
        dx, dy = self.things["mast"]["frame"]["toward"]
        self.assertGreater(dy, abs(dx))  # u runs west, away from what they light


if __name__ == "__main__":
    unittest.main()
