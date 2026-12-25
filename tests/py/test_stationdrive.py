"""The north end of the station's drive (blender/scripted/stationdrive): the large island tapers to
the south as the aerials show it, cars get round both islands, the walks have no gap, and the paint
of Clove Road lies on the road."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402

AREA = SCRIPTED / "stationdrive"


class Stationdrive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((AREA / "drive.json").read_text(encoding="utf-8"))
        cls.rings = {s["name"]: geom.expand(s["ring"], True) for s in cls.plan["surfaces"]}
        foot = json.loads((AREA / "footprint.json").read_text(encoding="utf-8"))
        cls.foot = [p[:2] for p in foot["footprint"]]

    def on(self, name, x, y):
        return geom.inside(self.rings[name], x, y)

    def island(self, y):
        """Width of the large island between the walk of Clove Road and the drive."""
        free = [
            x / 10
            for x in range(-520, -200)
            if not self.on("sd drive", x / 10, y) and not self.on("sd Clove Road", x / 10, y)
        ]
        left = next(x for x in free if self.on("sd walk along Clove Road", x, y))
        n = 0
        while round(left + n / 10, 1) in free:
            n += 1
        return n / 10

    def test_the_large_island_tapers_to_the_south(self):
        # aerial of 2020: 5 m wide at y 1182, 11 m at 1192, 16 m at 1212
        for y, wide in ((1182, 6), (1192, 10), (1202, 15.5), (1212, 17.5)):
            self.assertAlmostEqual(self.island(y), wide, delta=2.0, msg=y)

    def test_a_car_gets_round_both_islands(self):
        for x, y in ((-41, 1230), (-25, 1226), (-24, 1210), (-28, 1192), (-27, 1180), (-41, 1180)):
            self.assertTrue(self.on("sd drive", x, y), (x, y))
        for y in (1172, 1180, 1186):  # 4 m of asphalt east of the small island
            self.assertTrue(self.on("sd drive", -29.2, y) and self.on("sd drive", -25.3, y), y)

    def test_the_walks_are_whole(self):
        walk = "sd walk along Clove Road"
        for x, y in ((-61.8, 1151), (-55, 1166.4), (-49, 1181.6), (-45.2, 1199), (-41.6, 1221)):
            self.assertTrue(self.on(walk, x, y), (x, y))
        self.assertTrue(self.on("sd walk to the drive", -47, 1177.4))
        self.assertTrue(self.on("sd walk beside the drive", -46.2, 1172))
        # the link reaches both walks
        link = self.rings["sd walk to the drive"]
        for other in (walk, "sd walk beside the drive"):
            hit = any(geom.inside(self.rings[other], *p) for p in link) or any(
                geom.inside(link, *p) for p in self.rings[other]
            )
            self.assertTrue(hit, other)

    def test_the_walk_beside_the_tracks_starts_at_the_plaza(self):
        self.assertTrue(self.on("sd walk along the tracks", -25.4, 1155.2))

    def test_the_kerb_is_open_where_a_walk_meets_the_mouth(self):
        paths = [geom.expand(c["path"], c.get("closed", False)) for c in self.plan["curbs"]]
        for at in ((-41.3, 1223.0), (-41.2, 1235.0)):
            self.assertGreater(min(math.dist(p, at) for q in paths for p in q), 0.5, at)

    def test_the_stalls_lie_on_the_asphalt(self):
        lines = [m for m in self.plan["markings"] if m["name"].startswith("sd stall")]
        self.assertGreaterEqual(len(lines), 16)
        small = self.rings["sd small island"]
        for m in lines:
            for x, y in m["path"]:
                self.assertTrue(self.on("sd drive", x, y), m["name"])
                self.assertTrue(geom.inside(self.foot, x, y), m["name"])
                self.assertFalse(geom.inside(small, x, y), m["name"])

    def test_the_sign_is_not_invented(self):
        # the aerials show a white thing at the island's north end; no photograph says what it is
        self.assertFalse([p for p in self.plan["points"] if "sign" in p["kind"]])
        names = {b["name"] for b in self.plan["buildings"]}
        self.assertEqual(names, {"sd low wall beside the walk", "sd coping of the low wall"})

    def test_the_low_wall_goes_on_from_the_plaza(self):
        # one wall in the photographs: the same line, height and thickness where the two parts meet
        plaza = json.loads((SCRIPTED / "stationground/plaza.json").read_text(encoding="utf-8"))
        for mine, theirs in (
            ("sd low wall beside the walk", "low wall beside the walk"),
            ("sd coping of the low wall", "coping of the low wall"),
        ):
            here = next(b for b in self.plan["buildings"] if b["name"] == mine)
            there = next(b for b in plaza["buildings"] if b["name"] == theirs)
            for a, b in zip(here["rows"][0][:6], there["rows"][-1][:6], strict=True):
                self.assertAlmostEqual(a, b, delta=0.03)
            self.assertEqual(here["colour"], there["colour"])

    def test_the_low_wall_stands_beside_the_walk_and_not_on_the_drive(self):
        wall = next(b for b in self.plan["buildings"] if b["name"] == "sd low wall beside the walk")
        for row in wall["rows"]:
            for x, y in (row[:2], row[3:5]):
                self.assertFalse(self.on("sd drive", x, y), (x, y))
        lamps = [p for p in self.plan["points"] if p["kind"] == "lamp"]
        self.assertEqual(len(lamps), 3)
        for p in lamps:  # at the kerb, with the walk free behind them
            self.assertTrue(self.on("sd walk along the tracks", *p["at"]), p["name"])
            self.assertTrue(self.on("sd walk along the tracks", p["at"][0] + 0.75, p["at"][1]))
