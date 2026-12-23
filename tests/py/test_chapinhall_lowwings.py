"""The two low wings at Chapin Hall's inner yard: closed, on the measured roofs, and in the walls of
their neighbours at both ends."""

import json
import math
import unittest

from chapinhall_parts import ROOT, checked, made
from solids import bounds, faces_of, height, islands

PLAN, PARTS = made("lowwings")
BY = {label: (pieces, rods) for label, pieces, rods in PARTS}
PASSAGE, TERRACE = "_passage_UNVERIFIED", "_terrace"


def height_of(faces):
    return max(p[2] for ring in faces for p in ring)


def plan(name):
    text = (ROOT / f"blender/scripted/chapinhall/{name}.json").read_text()
    return json.loads(text)["buildings"][0]


class LowWings(unittest.TestCase):
    def test_every_part_is_closed_and_light(self):
        checked(self, PARTS, 4800)

    def test_the_passage_has_the_scanned_roof(self):
        tiles = [ring for key, rings in BY[PASSAGE][0][:1] for ring in rings]
        for u, z in (
            (24.6, 127.93),
            (25.6, 128.43),
            (26.62, 128.95),
            (28.0, 128.27),
            (29.0, 127.77),
        ):
            self.assertAlmostEqual(height(tiles, 20.0, u), z, delta=0.04)

    def test_the_terrace_lies_over_the_yard_with_its_lower_edge(self):
        faces = faces_of(BY[TERRACE][0])
        for u, z in ((15.0, 128.3), (17.45, 128.16)):
            self.assertAlmostEqual(height(faces, 25.0, u), z, delta=0.02)

    def test_the_chairs_turn_their_backs_away_from_the_tables(self):
        floor = PLAN["east"]["deck"]["top"]
        chairs = islands(faces_of(BY["_terrace_seats_UNVERIFIED"][0], "rail"))
        tables = [g["table"] for g in PLAN["seats"]["groups"]]
        seats = [bounds(c) for c in chairs if height_of(c) < floor + 0.46]
        backs = [bounds(c) for c in chairs if height_of(c) > floor + 0.46]
        self.assertEqual((len(seats), len(backs)), (8, 8))

        def away(b):
            middle = [(b[k][0] + b[k][1]) / 2 for k in (0, 1)]
            return min(math.dist(middle, t) for t in tables)

        for seat in seats:
            near = min(backs, key=lambda b: math.dist(*([q[0][0], q[1][0]] for q in (b, seat))))
            self.assertGreater(away(near), away(seat) + 0.15)

    def test_both_wings_end_in_their_neighbours_walls(self):
        south, north = plan("middle")["walls"]["north"], plan("halfround")["south_wall"]["wall"]
        for label in (PASSAGE, TERRACE):
            pieces = BY[label][0]
            (s0, s1), _, (low, _) = bounds(faces_of(pieces))
            self.assertAlmostEqual(s0, south - 0.1, delta=0.03)
            self.assertAlmostEqual(s1, north + 0.1, delta=0.03)
            self.assertAlmostEqual(low, 124.2, delta=0.03)

    def test_the_yards_north_wall_stands_on_stone(self):
        (s0, _), (u0, u1), (_, top) = bounds(faces_of(BY["_yard_foot"][0]))
        self.assertLess(s0, plan("halfround")["south_wall"]["wall"] - 0.02)
        self.assertTrue(u0 < 17.3 and u1 > 24.55 and 125.8 < top < 125.95)

    def test_the_terrace_starts_in_the_halls_wall_and_under_its_door(self):
        walls = plan("hall")["walls"]
        self.assertLess(bounds(faces_of(BY[TERRACE][0]))[1][0], walls["u"][1])
        sill = plan("hall")["terrace_door"]["z"][0]
        self.assertLess(PLAN["east"]["upstand"]["hall"]["top"], sill - 0.015)

    def test_two_arched_windows_look_into_the_yard(self):
        panes = faces_of(BY[TERRACE][0], "glass")
        self.assertEqual(len(panes), 4)
        (s0, s1), _, (_, top) = bounds(panes)
        self.assertTrue(26.3 < s0 < 26.5 and 31.55 < s1 < 31.75 and 127.55 < top < 127.72)

    def test_the_rail_stands_on_the_deck(self):
        pickets = BY[TERRACE][1]
        self.assertGreater(len(pickets), 140)
        for _, _, foot, head in pickets:
            self.assertAlmostEqual(foot[1], PLAN["east"]["rail"]["u"], delta=0.001)
            self.assertTrue(128.38 < foot[2] < head[2] < 129.4)


if __name__ == "__main__":
    unittest.main()
