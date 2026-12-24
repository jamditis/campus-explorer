"""The ground round the parking deck CarParc Diem (scripted/deckground): level with both doors and
both ways in, the lawn under the sills of the low slots, the drives on their block walls, and the
kerbs open at the crossings."""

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

HERE = SCRIPTED / "deckground"
# a step before each: the place, the level it must have
SILLS = {
    "south-east door": ((13.0, 530.2), 125.65),
    "north-east door": ((48.4, 624.95), 122.30),
    "south way in": ((-16.5, 539.6), 125.55),
    "north way in": ((23.0, 639.5), 122.18),
    "north-west yard": ((3.2, 647.4), 115.72),
}


def deck(s, u):
    """The deck's frame: s north along the east front, u west."""
    return 9.434 + 0.3691 * s - 0.9294 * u, 529.511 + 0.9294 * s + 0.3691 * u


class DeckGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.fields = {}
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, x, y):
        field = self.on_top(x, y)["field"]
        if id(field) not in self.fields:  # solved once: the hollow's has some hundred points
            self.fields[id(field)] = court_steps.Field(field)
        return float(np.ravel(self.fields[id(field)](x, y))[0])

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": ""}

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["northeast"])

    def test_the_ground_is_level_with_every_way_in(self):
        for name, (at, sill) in SILLS.items():
            with self.subTest(name):
                self.assertIn(self.on_top(*at)["kind"], ("concrete", "asphalt"))
                self.assertAlmostEqual(self.level(*at), sill, delta=0.06)

    def test_the_landings_can_be_rolled(self):
        for a, b in (((13.0, 530.2), (20.0, 527.4)), ((48.4, 624.95), (54.4, 622.6))):
            z = [self.level(*(a[k] + (b[k] - a[k]) * t / 6 for k in (0, 1))) for t in range(7)]
            step = math.dist(a, b) / 6
            for p, q in zip(z, z[1:], strict=False):
                self.assertLess(abs(q - p) / step, 1 / 12, (a, z))

    def test_the_lawn_stays_under_the_openings(self):
        """The low slots of the east front (sills 119.95 and 123.30) and the west front's foot."""
        for s in range(36, 62, 4):
            self.assertLess(self.level(*deck(s, -0.4)), 119.9, s)
        for s in range(76, 92, 4):
            self.assertLess(self.level(*deck(s, -0.4)), 123.25, s)
        for s in range(4, 104, 6):
            self.assertLess(self.level(*deck(s, 56.4)), 118.95 - 0.029 * s, s)

    def test_no_ground_lies_inside_the_deck(self):
        for at in (deck(40, 20), deck(90, 45), deck(8, 5), deck(-1, 1), deck(100, 2)):
            self.assertTrue(self.on_top(*at).get("opening"), at)

    def test_the_drives_stand_on_their_walls(self):
        """The ground falls 3 m and more behind the block walls, and a guard rail stands inside."""
        for inner, outer in (((-21.9, 530.0), (-25.2, 530.0)), ((27.4, 651.8), (26.4, 654.6))):
            self.assertGreater(self.level(*inner) - self.level(*outer), 2.5)
        rails = [f for f in self.lay["fences"] if f["kind"] == "rail_beam"]
        self.assertEqual(len(rails), 3)
        self.assertEqual(sum(f["kind"] == "wall_stone" for f in self.lay["fences"]), 2)

    def test_the_kerbs_are_open_at_the_crossings(self):
        kerbs = [geom.expand(c["path"], False) for c in self.lay["curbs"]]
        for at in ((15.1, 517.6), (21.0, 527.4), (54.2, 636.6), (55.0, 622.4), (57.0, 643.6)):
            near = min(geom.line_distance(k, *at, False) for k in kerbs)
            self.assertGreater(near, 0.8, at)


if __name__ == "__main__":
    unittest.main()
