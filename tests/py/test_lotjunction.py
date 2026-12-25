"""The junction of Lots 45, 46 and 61 (blender/scripted/lotjunction): the ways into the three lots
stay open, the walks join the ones beside them, and no lawn lies in the middle of the road."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402

AREA = SCRIPTED / "lotjunction"


def load(name):
    return json.loads((AREA / f"{name}.json").read_text(encoding="utf-8"))


class Lotjunction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = load("junction")
        cls.rings = {s["name"]: geom.expand(s["ring"], True) for s in cls.plan["surfaces"]}

    def on(self, name, x, y):
        return geom.inside(self.rings[name], x, y)

    def test_a_car_gets_from_each_lot_to_the_others(self):
        # the lots' mouths and the middle of the junction, as the aerials show the asphalt
        for x, y in (
            (-163, 1287),
            (-155, 1287),
            (-153, 1286),
            (-142, 1285),
            (-136, 1290),
            (-145, 1272),
        ):
            self.assertTrue(self.on("lj junction", x, y), (x, y))

    def test_the_corners_are_lawn(self):
        for x, y in ((-155, 1275), (-134, 1273), (-150, 1295)):
            self.assertFalse(any(self.on(n, x, y) for n in self.rings if n != "lj grass"), (x, y))

    def test_the_walks_are_wide_enough_and_whole(self):
        for name, ends in {
            "lj walk at the junction": [(-162.5, 1282), (-155, 1282.5), (-147, 1279.5)],
            "lj walk on the island": [(-136.4, 1279.0), (-131.5, 1271.7)],
            "lj walk between the lots": [(-159.0, 1349.8), (-154, 1334), (-150, 1321.4)],
        }.items():
            for x, y in ends:
                self.assertTrue(self.on(name, x, y), (name, x, y))

    def test_the_two_arrows_point_into_lot_45(self):
        # an aerial photograph over the lots shows what the two white marks are
        arrows = self.plan["markings"]
        self.assertEqual([m["type"] for m in arrows], ["arrow", "arrow"])
        for m in arrows:
            self.assertAlmostEqual(m["angle"], 180, delta=5)
            self.assertTrue(self.on("lj junction", *m["at"]), m["name"])

    def test_the_guard_rail_stands_behind_the_kerb(self):
        (rail,) = self.plan["fences"]
        kerb = next(c["path"] for c in self.plan["curbs"] if c["name"] == "lj kerb north")
        kerb = geom.expand(kerb, False)
        line = geom.expand(rail["path"], False)
        self.assertGreater(line[0][0], line[-1][0])  # its beam, on the left, faces the road
        for x, y in (p[:2] for p in geom.resample(line, 1.0)):
            self.assertFalse(self.on("lj junction", x, y), (x, y))
            self.assertGreater(min(math.dist((x, y), p[:2]) for p in kerb), 0.25, (x, y))


if __name__ == "__main__":
    unittest.main()
