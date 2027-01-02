"""The props in the committed squares of Bloomfield, compared with its streets as they are drawn."""

import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOWN = ROOT / "tools" / "town" / "bloomfield"
HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy", "matplotlib"))
if HAS_LIBS:
    sys.path[:0] = [str(TOWN.parent), str(TOWN)]
    import build
    import own
    import paving
    import props
    from shapely import set_precision
    from shapely.geometry import LineString, Point


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Bloomfield(unittest.TestCase):
    """The committed squares: what the rules put into the town."""

    @classmethod
    def setUpClass(cls):
        plan = build.Plan(json.loads((TOWN / "plan.json").read_text()), own)
        ground = ("white", "yellow", "road", "lawn", "pave", "stall", "lot", "yard")
        d = own.redraw(plan, {k: plan.shape(k) for k in ground})  # the curbs as they are drawn
        ox, oy = json.loads((TOWN / "place.json").read_text())["origin"]
        # its corners are arcs, as paving.mend draws them: first off the survey's millimetre net
        d = {k: paving.whole(set_precision(d[k], 0)) for k in ("road", "white", "yellow")}
        cls.road, _ = paving.smooth(d["road"] | d["white"] | d["yellow"])
        props.prepare(cls.road)
        cls.rows = []
        for f in sorted((ROOT / "models" / "bloomfield").glob("*.glb")):
            b = f.read_bytes()
            scene = json.loads(b[20 : 20 + int.from_bytes(b[12:16], "little")])["scenes"][0]
            e = scene.get("extras", {}).get("propList", {"kinds": [], "rows": []})
            for i in range(0, len(e["rows"]), props.ROW):
                k, x, _, z, turn, big = e["rows"][i : i + 6]
                cls.rows.append((e["kinds"][k], x - ox, -z - oy, turn, big))

    def setUp(self):
        if not self.rows:
            self.skipTest("the squares are built without the kit")

    def test_nothing_but_cars_covers_and_paddles_stands_in_the_roadway(self):
        road = self.road.buffer(-0.1)
        props.prepare(road)
        bad = [r for r in self.rows if not r[0].startswith(props.ON_ROAD)
               and road.contains(Point(r[1], r[2]))]  # fmt: skip
        self.assertEqual(bad, [])

    def test_stop_signs_stand_only_where_they_were_seen_and_face_the_driver(self):
        seen = json.loads((TOWN / "signs.json").read_text())["corners"]
        stops = [r for r in self.rows if r[0] == "sign_stop"]
        used = set()
        for kind, x, y, heading, *_ in seen:
            if kind in ("yield", "names"):
                continue
            look = math.radians(90 - heading)  # the way the driver looks
            mine = [
                k
                for k, (_, a, b, turn, _) in enumerate(stops)
                if math.dist((a, b), (x, y)) < 45 and math.cos(turn - look) < -0.75
            ]
            used.update(mine)
            near = sorted(mine, key=lambda k: math.dist(stops[k][1:3], (x, y)))  # noqa: B023
            if kind == "at":
                self.assertLess(math.dist(stops[near[0]][1:3], (x, y)), 0.1)
            for k in near[:1] if kind == "right" else ():
                _, a, b, *_ = stops[k]
                self.assertGreater((a - x) * math.sin(look) - (b - y) * math.cos(look), 1, (x, y))
        self.assertGreater(len(stops), 45)
        self.assertEqual([s for k, s in enumerate(stops) if k not in used], [])

    def test_a_goosenecks_arm_is_over_the_street(self):
        # the small ones stand round a fountain
        lamps = [r for r in self.rows if r[0].startswith("lamp_goose") and r[4] >= 1]
        self.assertGreater(len(lamps), 50)
        for _, x, y, t, _ in lamps:
            ray = LineString([(x, y), (x + 3 * math.cos(t), y + 3 * math.sin(t))])
            self.assertTrue(ray.intersects(self.road), (x, y))


if __name__ == "__main__":
    unittest.main()
