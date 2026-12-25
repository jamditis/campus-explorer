"""Lot 3 between the east bleachers of Sprague Field and the Panzer Athletic Center
(blender/scripted/lot3): what the brightness and the heights of the 2023 scan, the 2020 ortho and
the aerial of 2025 say about it."""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
from facade.lines import frame  # noqa: E402
from lot3 import stair  # noqa: E402
from solids import bounds, faces_of, islands, loose, volume  # noqa: E402

HERE = SCRIPTED / "lot3"
STAIR = json.loads((HERE / "stair.json").read_text())["buildings"][0]
WALL = ((-285.8, -206.7), (-293.21, -236.86))  # the hall's west wall beside the stalls


class Lot3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.plan = json.loads((HERE / "lot.json").read_text())

    def top(self, x, y):
        found = [
            s
            for s in self.lay["surfaces"]
            if geom.inside(s["ring"], x, y) and not any(geom.inside(h, x, y) for h in s["holes"])
        ]
        return found[-1] if found else {"kind": None, "name": None}

    def level(self, x, y):
        return float(np.ravel(court_steps.Field(self.top(x, y)["field"])(x, y))[0])

    def test_grass_and_no_concrete_walk_beside_the_lane(self):
        """The pale band of the first model was the lawn: 6.6 m wide from the bleachers' end to the
        street."""
        for x, y in ((-306.5, -205.0), (-309.0, -215.0), (-311.5, -225.0), (-314.5, -236.0)):
            self.assertEqual(self.top(x, y)["kind"], "lawn", (x, y))
        for x, y in ((-300.0, -210.0), (-303.0, -222.0), (-306.0, -234.0)):
            self.assertEqual(self.top(x, y)["kind"], "asphalt", (x, y))

    def marks(self, start):
        return [m for m in self.plan["markings"] if m["name"].startswith(start)]

    def test_nine_stalls_square_to_the_wall(self):
        """The first line is the yellow one of the hatched border at the stair."""
        stalls = [m for m in self.plan["markings"] if m["type"] == "stalls"]
        self.assertEqual([m["count"] for m in stalls], [8])
        (a, b), (p, q) = stalls[0]["line"], WALL
        self.assertAlmostEqual(math.dist(a, b) / 8, 2.75, delta=0.03)
        self.assertEqual(stalls[0]["angle"], 90)
        turn = math.atan2(b[1] - a[1], b[0] - a[0]) - math.atan2(q[1] - p[1], q[0] - p[0])
        self.assertLess(abs(math.degrees(turn)), 1.0)
        first = self.marks("l3 stair border south")[0]["path"][-1]
        way = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
        off = (a[0] - first[0]) * way[0] + (a[1] - first[1]) * way[1]
        self.assertAlmostEqual(off, 2.75, delta=0.1)

    def test_a_row_of_parallel_stalls_along_the_lawn(self):
        """White, 5.5 m apart, each line with a short bar at its end toward the lane."""
        lines = [m for m in self.marks("l3 parallel stall") if " end " not in m["name"]]
        ends = self.marks("l3 parallel stall end")
        self.assertEqual((len(lines), len(ends)), (10, 10))
        at = [m["path"][1] for m in lines]
        for p, q in zip(at, at[1:], strict=False):
            self.assertAlmostEqual(math.dist(p, q), 5.5, delta=0.06)
        for line, end in zip(lines, ends, strict=True):
            (x0, y0), (x1, y1) = end["path"]
            middle = ((x0 + x1) / 2, (y0 + y1) / 2)
            self.assertLess(math.dist(middle, line["path"][1]), 0.02)
        for m in lines + ends:
            self.assertEqual(m["colour"], "white")

    def test_the_hatched_ground_is_yellow_and_lies_on_asphalt(self):
        for start in ("l3 hatching", "l3 stair border", "l3 bar"):
            found = self.marks(start)
            self.assertGreater(len(found), 5, start)
            self.assertEqual({m["colour"] for m in found}, {"#d0a63c"}, start)
        for m in self.marks("l3 hatching"):
            (x0, y0), (x1, y1) = m["path"]
            self.assertEqual(self.top((x0 + x1) / 2, (y0 + y1) / 2)["kind"], "asphalt", m["name"])

    def test_the_lane_and_its_bars_go_on_to_the_avenue(self):
        """No jog in the lane's edge, the walk or the row of bars where avenueground begins."""
        other = json.loads((SCRIPTED / "avenueground/panzer_south.json").read_text())
        mouth = next(s for s in other["surfaces"] if s["name"] == "av mouth of the east lot")
        lawn = next(s for s in self.plan["surfaces"] if s["name"] == "l3 lawn beside the walk")
        (x0, y0), (x1, y1) = lawn["ring"][3], lawn["ring"][2]
        x, y = mouth["ring"][0]
        self.assertAlmostEqual(x, x0 + (y - y0) * (x1 - x0) / (y1 - y0), delta=0.12)
        walk = next(s for s in self.plan["surfaces"] if s["name"] == "l3 walk to the street")
        on = next(s for s in other["strips"] if s["name"] == "av walk from the lot to the avenue")
        self.assertTrue(geom.inside(walk["ring"], *on["centre"][0]))
        wide = math.dist(walk["ring"][0], walk["ring"][1])
        self.assertAlmostEqual(on["width"], wide, delta=0.02)
        bars = [m["path"] for m in self.marks("l3 bar beside the lane")]
        rest = [m["path"] for m in other["markings"] if m["name"].startswith("av bar beside")]
        (dx, dy), (ox, oy) = STAIR["frame"]["toward"], STAIR["frame"]["origin"]
        place = {}
        for path in bars + rest:  # where along the lane each crosses the middle of the row
            (s0, u0), (s1, u1) = (
                ((x - ox) * dx + (y - oy) * dy, (y - oy) * dx - (x - ox) * dy) for x, y in path
            )
            s = s0 + (s1 - s0) * (-44.6 - u0) / (u1 - u0)
            place[round(s, 1)] = s
        place = sorted(place.values())
        self.assertEqual(len(place), 12)
        for p, q in zip(place, place[1:], strict=False):
            self.assertAlmostEqual(q - p, 1.55, delta=0.06)

    def test_the_lane_and_the_floor_behind_the_bleachers_lie_as_scanned(self):
        """117.1 m at the street, 117.9 to 118.4 m along the bleachers, no step on the way."""
        for x, y, z in (
            (-307.0, -238.0, 117.15),
            (-300.8, -210.0, 117.8),
            (-295.0, -185.0, 118.05),
            (-291.5, -165.0, 118.02),
            (-287.4, -145.0, 118.2),
        ):
            self.assertAlmostEqual(self.level(x, y), z, delta=0.15, msg=(x, y))
        way = [(-306.8, -237.5), (-300.0, -208.0), (-293.6, -178.0), (-292.4, -172.0)]
        z = [self.level(p[0], p[1]) for p in geom.resample(way, 0.5, False)]
        self.assertLess(max(abs(a - b) for a, b in zip(z, z[1:], strict=False)), 0.05)

    def test_the_pad_under_the_stair_lies_flush_in_the_lane(self):
        at = frame(STAIR)
        for s, u in ((-30.0, -51.6), (-35.9, -55.0)):
            x, y, _ = at(s, u, 0)
            self.assertEqual(self.top(x, y)["name"], "l3 pad under the stair")
            self.assertAlmostEqual(self.level(x, y), STAIR["ground"], delta=0.2)

    def test_the_trees_that_were_felled_do_not_stand(self):
        """The large crowns on the strip are gone in the scan of 2023 and the aerial of 2025."""
        trees = [p for p in self.plan["points"] if p["kind"] == "tree"]
        self.assertEqual([p["name"] for p in trees], ["l3 evergreen at the hall"])
        self.assertAlmostEqual(trees[0]["height"], 12.8, delta=0.3)
        self.assertEqual(self.top(*trees[0]["at"])["kind"], "mulch")

    def test_one_light_pole_and_no_empty_neighbour(self):
        rules = self.area["supersede"]
        self.assertEqual(rules["claim"], ["southwest"])
        self.assertEqual(rules["closes_gap_to"], ["avenueground", "quads", "serviceground"])
        for v in rules["volumes"]:
            self.assertTrue(v["why"] and v["drop"] == "all" and v["keep"], v["name"])
        pole = next(v for v in rules["volumes"] if v["name"] == "l3_old_light_pole_SE")
        self.assertTrue(pole["scripted"])
        self.assertEqual(pole["keep"], ["^(?!SW_Field_Light_pole)"])  # the bleachers stay
        self.assertFalse(geom.inside(pole["ring"], -305.8, -204.9))  # the real pole's place

    def test_the_passage_behind_the_bleachers_is_one_floor(self):
        """Quads' paving bent down to the old ground along its edge: the site build lays the strip
        between it and this floor (tools/web-export/walk_strips.json), flush on both sides."""
        strips = json.loads((ROOT / "tools/web-export/walk_strips.json").read_text())["strips"]
        strip = next(s for s in strips if s["name"].startswith("Passage behind the east bleachers"))
        floor = court_steps.Field(self.plan["fields"]["lane"])
        for x, y, z in strip["right"]:
            self.assertAlmostEqual(float(floor(x, y)[0]), z, delta=0.03, msg=(x, y))
        for a, b in zip(strip["right"], strip["left"], strict=True):
            self.assertLess(abs(a[2] - b[2]) / math.dist(a[:2], b[:2]), 0.05)

    def test_a_name_is_used_once_and_fits_the_exporter(self):
        names = [o["name"] for k in ("surfaces", "fences", "points") for o in self.lay[k]]
        self.assertEqual(len(names), len(set(names)))
        things = [o["name"] for k in ("fences", "points") for o in self.lay[k]]
        self.assertLessEqual(max(map(len, things)), 63 - len("SW_" + "_UNVERIFIED"))


class HallStair(unittest.TestCase):
    """The open stair at the hall's wall, as the scan and the photograph of 2016 have it."""

    @classmethod
    def setUpClass(cls):
        cls.parts = {label: faces for label, faces, _ in stair.parts(STAIR)}

    def test_every_solid_is_closed_and_looks_out(self):
        for label, made in self.parts.items():
            faces = faces_of(made)
            self.assertEqual(loose(faces)[:3], [], label)
            for piece in islands(faces):
                self.assertGreater(volume(piece, tuple(b[0] for b in bounds(piece))), 0, label)

    def test_it_reaches_from_the_ground_to_the_upper_landing(self):
        low, high = STAIR["landing"], STAIR["platform"]
        for foot, head, risers, long in (
            (low["z"], high["z"], STAIR["up"], low["s"][0] - high["s"][1]),
            (STAIR["ground"], low["z"], STAIR["down"], low["s"][0] - STAIR["down_foot"]),
        ):
            self.assertLess((head - foot) / risers, 0.18)
            self.assertGreater(long / (risers - 1), 0.27)

    def test_one_walks_upright_under_the_upper_landing(self):
        """The lower flight begins under it; its clear height there is more than 2.1 m."""
        rise = (STAIR["landing"]["z"] - STAIR["ground"]) / STAIR["down"]
        tread = (STAIR["landing"]["s"][0] - STAIR["down_foot"]) / (STAIR["down"] - 1)
        edge = STAIR["platform"]["s"][1]
        under = STAIR["ground"] + rise * (1 + (edge - STAIR["down_foot"]) / tread)
        self.assertGreater(STAIR["platform"]["z"] - STAIR["parapet"][0] - under, 2.1)
        self.assertGreater(STAIR["wall_between"][0] - STAIR["u"][0], 1.5)

    def test_what_nothing_shows_says_so_in_its_name(self):
        self.assertEqual(list(self.parts), ["", "_lower_flight_UNVERIFIED", "_door_UNVERIFIED"])

    def test_it_stays_light(self):
        faces = [f for made in self.parts.values() for f in faces_of(made)]
        self.assertLess(sum(len(f) - 2 for f in faces), 400)


if __name__ == "__main__":
    unittest.main()
