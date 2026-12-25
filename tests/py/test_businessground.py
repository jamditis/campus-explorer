"""The ground round the School of Business and University Hall (blender/scripted/businessground):
the levels the laser scans give at the doors, stairs and walls, the ways a wheelchair can take, and
the outline it shares with its neighbours."""

import json
import math
import re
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
        cls.marks = json.loads((AREA / "yard.json").read_text())["markings"]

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

    def test_the_ground_reaches_the_walls_that_moved(self):
        """The new halls stand up to 0.8 m inside the old ones: the outline takes in the north west
        corner of University Hall, and no opening is left at the foot of its tower."""
        own = corners("businessground")
        openings = [s["ring"] for s in self.lay["surfaces"] if s.get("opening")]
        for x, y in ((-195.5, 302.6), (-195.3, 302.0), (-118.1, 294.0), (-118.05, 290.6)):
            with self.subTest(x=x, y=y):
                self.assertTrue(geom.inside(own, x, y))
                self.assertFalse(any(geom.inside(r, x, y) for r in openings))

    def test_the_lot_does_not_climb_the_stair_bay(self):
        """The lot at 134.1 and the floor under the arcade at 138.9 meet inside the School of
        Business; with ground between them the lot rose 2 m against the bay's north wall."""
        rings = {s["name"]: s["ring"] for s in self.lay["surfaces"]}
        bay = rings["bg inside the stair bay"]
        for x, y in ((-198.0, 217.5), (-196.5, 216.0), (-195.4, 215.0), (-196.0, 218.4)):
            self.assertTrue(geom.inside(bay, x, y), (x, y))
        self.assertAlmostEqual(self.level(-196.0, 218.9), 134.1, delta=0.06)

    def test_the_narrow_yard_is_open_to_the_sky(self):
        """University Hall brings the floor of its yard at 134.9; only quadjunction's lawn over it
        goes, 4.5 m above that floor."""
        lid = next(
            v
            for v in self.rules["supersede"]["volumes"]
            if v["name"] == "bg_lid_over_the_narrow_yard"
        )
        self.assertTrue(lid["scripted"])
        for x, y in ((-186.6, 305.1), (-183.7, 303.6), (-181.0, 303.0)):
            self.assertTrue(geom.inside(lid["ring"], x, y), (x, y))
        keep = re.compile(lid["keep"][0])
        self.assertIsNone(keep.search("SW_ground_quadjunction_lawn_-2_1 SW_lawn_base"))
        for other in ("SW_University_Hall_west_projection", "SW_ground_businessground_lawn_-2_1"):
            self.assertIsNotNone(keep.search(other))

    def test_the_road_at_the_main_entrance_has_no_swell(self):
        """quads' samples at its corner with studentcourt carry that area's ground (139.89 to
        139.94), not the kerb that stood there before it (140.04)."""
        samples = json.loads((SCRIPTED / "quads/edge_heights.json").read_text())["samples"]
        near = [p for p in samples if math.dist(p[:2], (-111.9, 283.65)) < 1.0]
        self.assertGreaterEqual(len(near), 3)
        for p in near:
            self.assertLess(p[2], 139.96, p)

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

    def test_the_rise_to_the_stair_bay_has_its_own_paving(self):
        """The floor under the arcade is one level; where it shares a vertex with the rise to the
        stair bay's door the rise was flat, and the door stood 0.17 m over its paving."""
        rings = {s["name"]: s["ring"] for s in self.lay["surfaces"]}
        floor, rise = rings["bg floor under the arcade"], rings["bg paving at the stair bay door"]
        self.assertFalse(geom.inside(floor, -194.4, 216.6))
        self.assertTrue(geom.inside(rise, -194.4, 216.6))
        for x, y in floor:
            if geom.inside(rise, x, y) or min(math.dist((x, y), p) for p in rise) < 0.05:
                self.assertAlmostEqual(self.level(x, y + 0.02) or 138.88, 138.88, delta=0.02)
        self.assertGreater(self.level(-194.8, 217.0), 139.03)

    def test_the_marks_of_the_yard(self):
        """Counted in the 2020 ortho: four lines and the islands' kerbs on both sides of the strip,
        six stalls at the north kerb, three beside the portal's bed, 2.7 m each."""
        stalls = [m for m in self.marks if m["type"] == "stalls"]
        self.assertEqual(sorted(m["count"] for m in stalls), [3, 4, 4, 6])
        for m in stalls:
            self.assertAlmostEqual(math.dist(*m["line"]) / m["count"], 2.7, delta=0.05)

    def test_a_wheelchair_rolls_from_the_lot_to_the_north_portal(self):
        """The scan has the walk level with the lot beside the blue aisle, and the crossing meets
        no kerb at either end."""
        kerbs = [c["path"] for c in self.lay["curbs"]]
        crossing = next(m for m in self.marks if m["name"] == "bg crosswalk to the north portal")
        for way in ([(-223.5, 221.6), (-219.8, 221.6)], crossing["line"]):
            for i in range(-4, 25):
                x, y = (a + (b - a) * i / 20 for a, b in zip(*way, strict=True))
                near = min(geom.line_distance([q[:2] for q in p], x, y) for p in kerbs)
                with self.subTest(x=round(x, 2), y=round(y, 2)):
                    self.assertGreater(near, 0.8)
        z = [self.level(-223.0 + 0.2 * i, 221.6) for i in range(17)]
        self.assertLess(max(abs(q - p) for p, q in zip(z, z[1:], strict=False)), 0.03)

    def test_the_evergreens_of_the_yard(self):
        """The drone photographs of June and October show them round the plant and the loop."""
        kinds = {p["name"]: p["species"] for p in self.lay["points"] if p["kind"] == "tree"}
        for name in ("bg tree, plant bed 1", "bg tree, north side of the loop 3"):
            self.assertEqual(kinds[name], "white_pine")
        self.assertEqual(kinds["bg tree, west island 1"], "red_maple")

    def test_the_main_entrance_has_no_rim(self):
        """Before University Hall's doors three areas meet; each edge carries the ground of the
        2023 scan, not the old slab, whose rim stood 0.2 m high across the way in."""
        both = [
            [p for p in json.loads((SCRIPTED / a / "edge_heights.json").read_text())["samples"]]
            for a in ("businessground", "studentcourt")
        ]
        for own, other in (both, both[::-1]):
            near = [p for p in own if -117.8 < p[0] < -112.05 and 281.8 < p[1] < 283.1]
            self.assertGreaterEqual(len(near), 6)
            for p in near:
                q = min(other, key=lambda q, p=p: math.dist(q[:2], p[:2]))
                with self.subTest(at=p[:2]):
                    self.assertLess(math.dist(p[:2], q[:2]), 0.6)
                    self.assertAlmostEqual(p[2], q[2], delta=0.03)
                    self.assertLess(p[2], 140.15)
        slab = next(
            v
            for v in self.rules["supersede"]["volumes"]
            if v["name"] == "bg_old_slab_at_the_main_entrance"
        )
        keep = re.compile(slab["keep"][0])
        self.assertIsNone(keep.search("UH_front_court_ortho_UNVERIFIED"))
        self.assertIsNotNone(keep.search("SW_ground_studentcourt_brick_pavers_-1_1"))

    def test_the_forecourt_steps_end_on_the_walk(self):
        """The walk at the foot lies under the lowest riser from cheek to cheek: with the ground of
        the beds in it, it stood 0.2 m high there and buried that riser at the north end."""
        steps = next(b for b in self.lay["buildings"] if b["name"] == "bg forecourt steps")
        foot = court_steps.Field(steps["lower"])
        riser = (court_steps.Field(steps["upper"])(-117.6, 228.0)[0] - foot(-117.6, 228.0)[0]) / 4
        for y in (226.2, 227.4, 228.6, 229.8, 230.7):
            with self.subTest(y=y):
                gap = foot(-117.6, y)[0] - self.level(-117.6, y)
                self.assertLess(abs(gap), riser / 3)
        cheek = [
            p
            for p in json.loads((AREA / "edge_heights.json").read_text())["samples"]
            if -117.8 < p[0] < -116.0 and 224.7 < p[1] < 224.9
        ]
        for a, b in zip(cheek, cheek[1:], strict=False):  # no crease along the south cheek
            self.assertLess(abs(a[2] - b[2]), 0.1 * math.dist(a[:2], b[:2]))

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
