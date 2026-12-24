"""The ground round the School of Business and University Hall (blender/scripted/businessground):
the levels the laser scans give at the doors, stairs and walls, the ways a wheelchair can take, and
the outline it shares with its neighbours."""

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

AREA = SCRIPTED / "businessground"


def corners(area):
    return json.loads((SCRIPTED / area / "footprint.json").read_text())["footprint"]


class Business(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = json.loads((AREA / "footprint.json").read_text())
        cls.lay = layout.load(AREA)
        cls.level = staticmethod(court_steps.own_level(cls.lay["surfaces"]))
        cls.by_name = {f["name"]: f for f in cls.lay["fences"]}

    def test_the_levels_of_the_scans(self):
        for (x, y), z in {
            (-191.0, 193.7): 138.93,  # before the school's east doors
            (-195.0, 189.5): 138.88,  # at the side door in the passage under the arcade
            (-194.4, 216.6): 139.02,  # at the door of the stair bay
            (-190.4, 180.0): 137.76,  # the landing between the two upper flights
            (-190.6, 174.0): 136.65,  # the bench terrace
            (-191.0, 168.0): 135.25,  # the landing between the two lower flights
            (-190.5, 220.0): 134.2,  # the low yard under the wall
            (-189.5, 229.0): 134.86,  # the walk along University Hall's west wall
            (-181.0, 223.4): 134.9,  # the strip sunk before the south west pavilion
            (-130.0, 220.5): 140.07,  # University Hall's brick court
            (-117.0, 281.0): 140.07,  # before its main entrance
            (-150.0, 252.0): 140.05,  # the light court
        }.items():
            with self.subTest(x=x, y=y):
                self.assertAlmostEqual(self.level(x, y), z, delta=0.06)

    def test_the_upper_side_of_a_wall_keeps_its_level(self):
        """The ground on the two sides of the retaining wall and of the sunk strip's parapet lies
        4 to 5 m apart; a slope between them would show as a dip beside the plaza."""
        for low, high in (((-188.6, 218.3), (-188.4, 216.6)), ((-181.0, 222.7), (-181.0, 221.2))):
            with self.subTest(low=low):
                self.assertLess(self.level(*low), 135.0)
                self.assertGreater(self.level(*high), 138.6)
        openings = [s["ring"] for s in self.lay["surfaces"] if s.get("opening")]
        for x, y in ((-190.84, 217.95), (-181.0, 222.07), (-192.6, 169.5)):
            self.assertTrue(any(geom.inside(r, x, y) for r in openings), (x, y))

    def test_the_ways_without_a_step(self):
        """A wheelchair rolls from the round lawn's walk to the east doors, on under the arcade to
        its doors and the head of the stair, and from the lot up the ramp, 1 in 4 as the scan has
        it."""
        ways = [
            [(-186.0, 193.7), (-190.0, 193.7), (-191.9, 193.7)],
            [(-191.0, 193.0), (-193.0, 205.0), (-193.2, 216.4), (-194.5, 216.6)],
            [(-192.5, 189.4), (-194.9, 189.5)],
        ]
        for way in ways:
            z = [
                self.level(a[0] + (b[0] - a[0]) * t / 20, a[1] + (b[1] - a[1]) * t / 20)
                for a, b in zip(way, way[1:], strict=False)
                for t in range(21)
            ]
            steps = [abs(q - p) for p, q in zip(z, z[1:], strict=False)]
            with self.subTest(way=way[0]):
                self.assertLess(max(steps), 0.03)
        ramp = [self.level(-189.5, 223.95 + 0.29 * i) for i in range(11)]
        self.assertAlmostEqual(ramp[-1] - ramp[0], 0.65, delta=0.05)
        self.assertLess(max(b - a for a, b in zip(ramp, ramp[1:], strict=False)) / 0.29, 0.36)

    def test_the_stair_has_the_risers_of_the_photographs(self):
        flights = [b for b in self.lay["buildings"] if b["style"] == "court_steps"]
        self.assertEqual(sorted(b["risers"] for b in flights), [4, 7, 7, 9, 9])
        openings = [s["ring"] for s in self.lay["surfaces"] if s.get("opening")]
        for b in flights:
            x, y = (sum(v) / 2 for v in zip(b["line"][0][:2], b["line"][-1][:2], strict=True))
            self.assertTrue(any(geom.inside(r, x, y) for r in openings), b["name"])

    def test_the_rails_are_the_red_ones(self):
        for name in ("bg rail on the retaining wall", "bg rail of the bench terrace"):
            self.assertEqual(self.by_name[name]["kind"], "rail_panels")
        self.assertAlmostEqual(self.by_name["bg retaining wall over the low yard"]["top"], 139.13)

    def test_nothing_closes_a_way(self):
        kinds = {p["kind"] for p in self.lay["points"]}
        self.assertFalse(kinds & {"gate", "boulder", "post_sign"})

    def test_no_plant_and_no_bench_stands_inside_a_hall(self):
        halls = [s["ring"] for s in self.lay["surfaces"] if s["name"].startswith("bg inside")]
        self.assertGreaterEqual(len(halls), 3)
        for p in self.lay["points"]:
            self.assertFalse(any(geom.inside(r, *p["at"][:2]) for r in halls), p["name"])

    def test_it_keeps_clear_of_its_neighbours_with_tiles_of_their_own(self):
        own = corners("businessground")
        for area in ("quads", "quadjunction", "studentcourt"):
            other = [p[:2] for p in corners(area)]
            with self.subTest(area):
                self.assertEqual([p for p in own if geom.inside(other, *p[:2])], [])
                near = min(math.dist(p[:2], q) for p in own for q in other)
                self.assertGreater(near, 0.09)
                self.assertLess(near, 1.0)
        self.assertEqual(self.rules["supersede"]["claim"], ["core", "west"])

    def test_quads_has_given_the_ground_back(self):
        names = {
            e.get("name")
            for f in ("university_hall", "pittser_field", "structures")
            for v in json.loads((SCRIPTED / "quads" / f"{f}.json").read_text()).values()
            if isinstance(v, list)
            for e in v
        }
        gone = {
            "uh plaza at the feliciano door",
            "uh brick court",
            "sp terrace floor",
            "School of Business trellis",
            "porch of the School of Business",
        }
        self.assertFalse(names & gone)


if __name__ == "__main__":
    unittest.main()
