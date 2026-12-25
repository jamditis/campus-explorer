"""The softball stadium with its forecourt and the roads round it (scripted/softballground): the
field in northeast's frame, the seats as the scan has them, the ramps to the arched ways, and the
place in the outfield where the university's bird is and nothing is drawn."""

import json
import math
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402
import seating  # noqa: E402
from softballground import field, house, side  # noqa: E402

HERE = SCRIPTED / "softballground"
HARD = ("asphalt", "concrete", "concrete_worn", "pavers", "gravel", "turf")
CIRCLE = (-34.45, 806.3)  # the middle of the pitcher's circle


def flat(polygon):
    """Area of a face in space."""
    p = np.array(polygon, float) - np.array(polygon[0], float)
    return np.linalg.norm(np.cross(p[1:-1], p[2:]).sum(0)) / 2


class Softball(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        cls.parts = {b["name"]: b for b in cls.lay["buildings"]}

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "lawn"}

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["northeast", "stadium"])
        for rule in self.area["supersede"]["volumes"]:
            self.assertEqual(rule["scripted"], "shared", rule["name"])
            self.assertTrue(rule["keep"], rule["name"])

    def test_one_field_of_clay_and_turf_without_a_cut(self):
        """The clay went on in another area north of y 826 and ended there in a straight line."""
        for x, y, kind in (
            (-41.0, 819.0, "gravel"),
            (-34.4, 806.3, "gravel"),
            (-47.0, 812.0, "gravel"),
            (-28.0, 780.0, "turf"),
            (-60.0, 780.0, "turf"),
            (0.0, 785.0, "turf"),
            (6.0, 815.0, "turf"),
            (-74.0, 776.0, "turf"),
        ):
            self.assertEqual(self.on_top(x, y)["kind"], kind, (x, y))

    def test_the_front_of_the_seats_leaves_no_strip_of_grass(self):
        walk = self.parts["soft walk before the seats"]
        to = np.array(walk["frame"]["toward"], float)
        for s, u in walk["front"]["ring"][1:3]:
            x, y = np.array(walk["frame"]["origin"]) + s * to + u * np.array([-to[1], to[0]])
            self.assertNotEqual(self.on_top(x, y)["kind"], "lawn", (round(x, 1), round(y, 1)))

    def test_no_bird_is_painted_in_the_outfield(self):
        """The mark is the university's artwork: only lines, lanes and the tone of the track."""
        for m in self.lay["markings"]:
            for x, y in m.get("ring") or m.get("line") or ():
                self.assertFalse(-45 < x < -22 and 770 < y < 786, m)

    def test_the_seats_stand_where_the_scan_has_them(self):
        rows = {s["name"]: (s["rows"], s["first"][1]) for s in self.lay["stands"]}
        self.assertEqual(rows["soft seats behind home"], (5, 111.1))
        self.assertEqual(rows["soft seats at first base"], (6, 111.43))
        self.assertEqual(rows["soft seats at third base"], (6, 111.43))
        self.assertEqual(rows["soft seats beside left field"], (8, 110.15))
        for s in self.lay["stands"]:
            (x0, y0), (x1, y1) = s["front"]
            length = math.dist(s["front"][0], s["front"][1])
            depth = math.dist(s["ring"][1], s["ring"][2])
            seating.check(s, length, depth)
            # the field lies before the front edge, the rows rise away from it
            across = [
                (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) for x, y in (CIRCLE, s["ring"][2])
            ]
            self.assertLess(across[0] * across[1], 0, s["name"])

    def test_a_wheelchair_gets_up_to_the_arched_ways(self):
        for name in ("soft side at first base", "soft side at third base"):
            b = self.parts[name]
            r = b["ramp"]
            top, turn, low = r["z"]
            door = b["wall"]["way"]["a"][1]
            self.assertLess((top - turn) / (r["turn"] - door), 0.09, name)
            self.assertLess((turn - low) / (r["turn"] - r["toe"]), 0.09, name)
            self.assertGreater(min(np.diff(r["upper_u"])[0], np.diff(r["lower_u"])[0]), 1.4)
            self.assertGreater(b["wall"]["way"]["a"][1] - b["wall"]["way"]["a"][0], 1.2)
            self.assertLess(abs(low - b["ground"]), 0.06, name)

    def test_the_press_box_looks_over_the_lower_roof_under_its_own(self):
        b = self.parts["soft house"]
        press, roof = b["press"], b["press"]["roof"]
        self.assertLess(press["windows"]["z"][1], roof["eave"] - roof["thick"])
        self.assertLess(roof["u"][0], press["u"][0])
        self.assertGreater(roof["u"][1], press["middle"]["u"])
        lower = b["roof"]["level"] - b["roof"]["fall"] * press["u"][1]
        self.assertGreater(press["middle"]["door"]["z"][0], lower - 0.1)

    def test_every_face_has_an_area(self):
        made = {"house": house.parts, "side": side.parts}
        made |= {k: getattr(field, k) for k in ("walk", "net", "board", "tables", "foul_poles")}
        for b in self.lay["buildings"]:
            if b.get("part") not in made:
                continue
            for _label, pieces, _rods in made[b["part"]](b):
                for key, faces in pieces:
                    for f in faces:
                        self.assertGreater(flat(f), 1e-5, (b["name"], key, f))

    def test_the_lamps_of_the_masts_look_at_the_field(self):
        masts = [b for b in self.lay["buildings"] if b.get("part") == "mast"]
        self.assertEqual(len(masts), 4)
        for b in masts:
            (x, y), (dx, dy) = b["frame"]["origin"], b["frame"]["toward"]
            behind = (CIRCLE[1] - y) * dx - (CIRCLE[0] - x) * dy  # u runs away from the field
            self.assertLess(behind, -10, b["name"])

    def test_trees_stand_beside_the_paving(self):
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        self.assertGreaterEqual(len(trees), 6)
        outline = geom.expand(self.area["footprint"], True)
        for p in trees:
            self.assertTrue(geom.inside(outline, *p["at"]), p["name"])  # else it is not planted
            self.assertNotIn(self.on_top(*p["at"])["kind"], HARD, p["name"])


if __name__ == "__main__":
    unittest.main()
