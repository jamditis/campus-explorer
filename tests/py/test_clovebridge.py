"""The railway bridge over Clove Road (blender/scripted/clovebridge): it stands where the laser scan
of 2017 has it, carries the line the trains take, leaves the street free, and its walls hold the
banks as high as they were measured."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path[:0] = [str(SCRIPTED), str(Path(__file__).resolve().parent)]

import geom  # noqa: E402
from clovebridge import span  # noqa: E402
from test_trackbed import route  # noqa: E402

AREA = SCRIPTED / "clovebridge"
ROAD = 96.6  # the street under the bridge in the scan, its highest point there


def load(name, area=AREA):
    return json.loads((area / f"{name}.json").read_text(encoding="utf-8"))


class Clovebridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = load("bridge")["buildings"]
        cls.bridge = next(b for b in cls.parts if b["style"] == "track_bridge")
        cls.boxes = span.boxes(cls.bridge)
        a = math.radians(cls.bridge["angle"])
        cls.c, cls.s = math.cos(a), math.sin(a)

    def own(self, x, y):
        """(across, along) of a place in the bridge's own frame."""
        x, y = x - self.bridge["at"][0], y - self.bridge["at"][1]
        return x * self.c + y * self.s, -x * self.s + y * self.c

    def test_its_west_edge_stands_where_the_scan_has_it(self):
        for x, y in ((-5.94, 1374.86), (-3.72, 1362.17)):  # the deck's two west corners
            u, v = self.own(x, y)
            self.assertAlmostEqual(u, self.bridge["deck_u"][0], delta=0.3)
            self.assertLess(min(abs(v - e) for e in self.bridge["deck_v"]), 0.6)
        self.assertTrue(103.4 < self.bridge["top"] < 104.0)

    def test_both_tracks_run_over_it(self):
        west, east = self.bridge["deck_u"]
        v0, v1 = self.bridge["deck_v"]
        for name in ("outMain", "inYard"):
            line = route(name)
            seen = 0
            for k in range(13):
                v = v0 + (v1 - v0) * k / 12
                # where the line crosses the deck's cross-section at v
                for p, q in zip(line, line[1:], strict=False):
                    (up, vp), (uq, vq) = self.own(*p[:2]), self.own(*q[:2])
                    if min(vp, vq) <= v <= max(vp, vq) and abs(up) < 30 and vp != vq:
                        t = (v - vp) / (vq - vp)
                        u, z = up + (uq - up) * t, p[2] + (q[2] - p[2]) * t
                        # a car is 3.2 m wide: it stays inside the parapets
                        self.assertGreater(u - 1.55, west, (name, v))
                        self.assertLess(u + 1.55, east + 0.35, (name, v))
                        self.assertGreater(z, self.bridge["top"] + 0.3, (name, v))
                        seen += 1
            self.assertGreater(seen, 10, name)

    def test_the_street_goes_through(self):
        low = min(z0 for part, *_, z0, _ in self.boxes if part == "steel")
        self.assertGreater(low - ROAD, 4.9)
        faces = [a[0] for a in self.bridge["abutments"]]
        self.assertGreater(max(faces) - min(faces), 9.5)
        for part, _, _, v0, v1, z0, _ in self.boxes:
            if part == "concrete" and z0 < ROAD:
                self.assertTrue(v1 <= min(faces) + 1e-6 or v0 >= max(faces) - 1e-6)

    def test_it_is_light(self):
        self.assertLess(len(self.boxes), 45)

    def test_the_wing_wall_steps_down_as_measured(self):
        walls = [b for b in load("line", SCRIPTED / "trackbed")["buildings"]]
        wall = next(b for b in walls if b["name"] == "tb wing wall at Clove Road west")
        tops = {(round(x, 1), round(y, 1)): top for x, y, _, top in wall["line"]}
        self.assertAlmostEqual(max(tops.values()), 102.15, delta=0.15)
        self.assertAlmostEqual(min(tops.values()), 98.7, delta=0.2)
        for _, _, foot, top in wall["line"]:
            self.assertGreater(top, foot + 0.5)

    def test_nothing_stands_on_the_street(self):
        ring = load("footprint")["footprint"]
        works = json.loads((SCRIPTED / "interchange/vn_roads.json").read_text(encoding="utf-8"))
        roads = [geom.expand(s["ring"], True) for s in works["surfaces"] if s.get("road")]
        for t in load("planting")["points"]:
            x, y = t["at"][:2]
            self.assertTrue(geom.inside(ring, x, y), t["name"])
            self.assertFalse(any(geom.inside(r, x, y) for r in roads), t["name"])

    def test_a_visitor_reads_no_working_words(self):
        for f in AREA.glob("*.json"):
            for name in re.findall(r'"name": "([^"]*)"', f.read_text(encoding="utf-8")):
                self.assertNotRegex(name, r"(?i)todo|fixme|unverified|test|tmp")


if __name__ == "__main__":
    unittest.main()
