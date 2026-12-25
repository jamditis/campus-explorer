"""A stand measured row by row (blender/scripted/seating.py, the pure part)."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import layout  # noqa: E402
import seating  # noqa: E402

LENGTH, DEPTH, FLOOR = 24.0, 7.0, 100.0
SPEC = {
    "name": "stand",
    "style": "planks",
    "rows": 10,
    "rise": 0.2,
    "tread": 0.6,
    "first": [0.2, 100.43],
    "floor": FLOOR,
    "aisles": [6.0, 18.0],
    "bays": [[8.0, 9.5]],
    "rail": 103.5,
}


def parts(name=None, **more):
    got = seating.parts({**SPEC, **more}, LENGTH, DEPTH, lambda u, v: FLOOR)
    return got if name is None else [p for p in got if p["part"] == name]


class Seats(unittest.TestCase):
    def test_every_row_stands_where_the_scan_has_it(self):
        seats = parts("seat")
        for i in range(10):
            row = [p for p in seats if p["row"] == i]
            self.assertTrue(row)
            for p in row:
                (_, _), (v0, v1), (_, top) = p["box"]
                self.assertAlmostEqual((v0 + v1) / 2, 0.2 + 0.6 * i)
                self.assertAlmostEqual(top, 100.43 + 0.2 * i)

    def test_the_aisles_have_no_seats_and_a_step_at_each_row(self):
        for p in parts("seat"):
            u0, u1 = p["box"][0]
            for a in SPEC["aisles"]:
                self.assertFalse(u0 < a + 0.59 and u1 > a - 0.59)
        for a in SPEC["aisles"]:
            steps = sorted(
                p["box"][2][1] for p in parts("foot") if p["box"][0][0] < a < p["box"][0][1]
            )
            self.assertEqual(len(steps), 9)  # the first row's feet stand on the walk
            for low, high in zip([FLOOR, *steps], steps, strict=False):
                self.assertAlmostEqual(high - low, 0.2)

    def test_a_seat_is_one_knee_over_its_foot_plank(self):
        foot = {p["row"]: p["box"][2][1] for p in parts("foot")}
        for i in range(1, 10):
            self.assertAlmostEqual(100.43 + 0.2 * i - foot[i], seating.KNEE)

    def test_a_wheelchair_finds_the_level_of_the_walk(self):
        for p in parts():
            if (
                "box" in p
                and p["part"] in ("seat", "foot")
                and p["box"][0][0] < 8.7 < p["box"][0][1]
            ):
                self.assertGreater(p["box"][1][0], 0.2 + 0.6 - 0.01, p)
        self.assertLess(min(p["box"][1][0] for p in parts("seat")), 0.1)

    def test_no_gap_shows_under_a_foot_plank(self):
        # from the front only planks and risers show, never the dark under the stand
        faces = [p["box"] for p in parts("foot") + parts("riser")]
        for u in (3.0, 8.7, 12.0):
            shut = sorted((w0, w1) for (u0, u1), _, (w0, w1) in faces if u0 < u < u1)
            level = FLOOR
            for w0, w1 in shut:
                self.assertLess(w0, level + 1e-6)
                level = max(level, w1)
            self.assertAlmostEqual(level, 100.43 + 0.2 * 9 - seating.KNEE)


class Rails(unittest.TestCase):
    def test_the_aisle_rails_are_hoops_with_room_to_change_sides(self):
        hoops = parts("hoop")
        self.assertEqual(len(hoops), 2 * 3)
        for a in SPEC["aisles"]:
            line = sorted(
                (min(q[1] for q in p["pipe"]), max(q[1] for q in p["pipe"]))
                for p in hoops
                if abs(p["pipe"][0][0] - a) < 1e-9
            )
            for (_, end), (start, _) in zip(line, line[1:], strict=False):
                self.assertGreater(start - end, 0.5)
                self.assertLess(start - end, 0.92)

    def test_a_hoop_stands_on_the_steps(self):
        for p in parts("hoop"):
            for q in (p["pipe"][0], p["pipe"][-1]):
                self.assertAlmostEqual(q[2], seating.step_under(SPEC, q[1]), places=6)

    def test_the_guards_are_high_enough_at_the_back_and_at_the_ends(self):
        top = 100.43 + 0.2 * 9 - seating.KNEE
        back = [p for p in parts("guard") if p["side"] == "back"]
        self.assertTrue(back)
        self.assertGreater(max(max(a[2], b[2]) for a, b in (p["beam"] for p in back)), top + 1.06)
        for side in ("left", "right"):
            rail = next(p for p in parts("guard") if p["side"] == side and p.get("top"))
            for u, v, w in rail["beam"]:
                self.assertGreater(w - seating.step_under(SPEC, v), 1.06, (side, u, v))


class Frame(unittest.TestCase):
    def test_the_posts_stand_on_the_ground_and_stay_under_the_planks(self):
        def ground(u, v):
            return FLOOR - 0.2 * v

        got = seating.parts(SPEC, LENGTH, DEPTH, ground)
        posts = [p for p in got if p["part"] == "post"]
        self.assertGreater(len(posts), 12)
        for p in posts:
            (u, v, w0), (_, _, w1) = p["beam"]
            self.assertLessEqual(w0, ground(u, v))
            self.assertGreater(w0, ground(u, v) - 0.2)
            self.assertLess(w1, seating.step_under(SPEC, v) + 1e-6)

    def test_everything_stays_on_the_outline(self):
        for p in parts():
            if "box" in p:
                (u0, u1), (v0, v1), _ = p["box"]
                self.assertGreater(min(u0, v0), -0.12, p)
                self.assertLess(u1, LENGTH + 0.12, p)
                self.assertLess(v1, DEPTH + 0.12, p)


class BetweenWalls(unittest.TestCase):
    """A stand whose sides and back are walls of the building it belongs to."""

    def test_no_guard_and_no_frame_stand_in_the_walls(self):
        more = {"back": "wall", "ends": ["wall", "wall"], "closed": True, "rail": 0}
        kinds = {p["part"] for p in parts(**more)}
        self.assertFalse(kinds - {"seat", "foot", "riser", "hoop"}, kinds)

    def test_one_side_can_be_a_wall_and_the_other_open(self):
        sides = {p.get("side") for p in parts("guard", ends=["wall", "mesh"])}
        self.assertIn("right", sides)
        self.assertNotIn("left", sides)

    def test_backs_stand_on_the_rear_of_their_seats(self):
        self.assertFalse(parts("back"))
        seats, backs = parts("seat", backs=0.34), parts("back", backs=0.34)
        self.assertEqual(len(seats), len(backs))
        for s, b in zip(seats, backs, strict=True):
            self.assertEqual(s["box"][0], b["box"][0])
            self.assertAlmostEqual(b["box"][2][0], s["box"][2][1])
            self.assertAlmostEqual(b["box"][2][1] - b["box"][2][0], 0.34)
            self.assertLess(abs(b["box"][1][1] - s["box"][1][1]), 0.03)


class Cabin(unittest.TestCase):
    CABIN = {
        "u": [10.0, 15.0],
        "v": [4.0, 6.2],
        "floor": 102.0,
        "roof": 104.4,
        "rail": 105.5,
        "landings": [[8.4, 10.0], [15.0, 16.6]],
        "landing_v": [4.5, 5.9],
    }

    def test_no_seat_stands_in_the_cabin_or_on_its_landings(self):
        for p in parts(cabin=self.CABIN):
            if p["part"] not in ("seat", "foot", "riser"):
                continue
            (u0, u1), (v0, v1), _ = p["box"]
            for (a, b), (c, d) in (((10, 15), (4.0, 6.2)), ((8.4, 16.6), (4.5, 5.9))):
                self.assertFalse(
                    u0 < b - 1e-6 and u1 > a + 1e-6 and v0 < d - 1e-6 and v1 > c + 1e-6, p
                )

    def test_the_planks_go_on_to_the_cabins_wall(self):
        # one row runs under the wall: its plank stops there and leaves no hole in front of it
        ends = [
            p["box"][1][1] for p in parts("foot", cabin=self.CABIN) if p["box"][0] == (10.0, 15.0)
        ]
        self.assertEqual(ends, [4.0])

    def test_a_person_can_step_from_the_aisle_onto_a_landing(self):
        land = [p for p in parts("landing", cabin=self.CABIN)]
        self.assertEqual(len(land), 2)
        for p in land:
            top = p["box"][2][1]
            self.assertAlmostEqual(top, 102.0)
            near = [seating.step_under(SPEC, v) for v in (4.6, 5.2, 5.8)]
            self.assertLess(min(abs(top - w) for w in near), 0.25)


class Refusals(unittest.TestCase):
    def test_a_stand_that_cannot_be_built_stops_the_build(self):
        for more, words in (
            ({"first": [0.2, 100.9]}, "first seat"),
            ({"rows": 13}, "depth"),
            ({"aisles": [23.8]}, "aisle"),
            ({"rail": 102.5}, "rail"),
            ({"back": "glass"}, "back"),
            ({"rise": math.nan}, "rise"),
        ):
            with self.assertRaisesRegex(ValueError, words):
                parts(**more)

    def test_a_style_no_builder_knows_stops_the_build(self):
        with tempfile.TemporaryDirectory() as d:
            for style, ok in (("planks", True), ("plank", False)):
                plan = {
                    "zone": "z",
                    "stands": [{"name": "s", "style": style, "ring": [], "front": []}],
                }
                Path(d, "a.json").write_text(json.dumps(plan))
                if ok:
                    layout.load(Path(d))
                else:
                    with self.assertRaisesRegex(ValueError, "no builder for style 'plank'"):
                        layout.load(Path(d))


if __name__ == "__main__":
    unittest.main()
