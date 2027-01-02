"""The pure parts of tools/places/build_tracks.py, and the committed viewer/tracks.json."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_tracks as bt  # noqa: E402


def bends(line):
    """The turn at each point of a line, degrees."""
    at = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(line, line[1:], strict=False)]
    return [
        abs(math.degrees(math.remainder(b - a, math.tau))) for a, b in zip(at, at[1:], strict=False)
    ]


class Joining(unittest.TestCase):
    def test_ways_join_end_to_end_whatever_way_they_run(self):
        a, b, c = [(0, 0), (1, 0)], [(3, 0), (2, 0), (1, 0)], [(3, 0), (4, 0)]
        self.assertEqual(bt.join([a, b, c]), [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)])

    def test_the_first_way_turns_to_meet_the_second(self):
        self.assertEqual(bt.join([[(1, 0), (0, 0)], [(1, 0), (2, 0)]]), [(0, 0), (1, 0), (2, 0)])

    def test_a_gap_is_an_error(self):
        with self.assertRaises(ValueError):
            bt.join([[(0, 0), (1, 0)], [(5, 0), (6, 0)]])


class Shape(unittest.TestCase):
    def test_even_steps_keep_both_ends(self):
        p = bt.steps([(0, 0), (10, 0), (10, 9)], 4)
        self.assertEqual((p[0], p[-1]), ((0, 0), (10, 9)))
        self.assertLess(max(math.dist(a, b) for a, b in zip(p, p[1:], strict=False)), 4.01)

    def test_a_corner_is_rounded_but_a_straight_run_stays(self):
        p = bt.steps([(0, 0), (100, 0), (200, 10)], 5)
        r = bt.ease(p, 5, 15)
        self.assertEqual(r[0], p[0])
        self.assertAlmostEqual(r[5][1], 0, places=6)
        self.assertLess(max(math.dist(a, b) for a, b in zip(p, r, strict=True)), 0.6)

    def test_the_corners_of_a_curve_go_and_a_held_part_stays(self):
        # a circle of 500 m radius as the map draws it: a corner each 40 m
        ring = [(500 * math.sin(a), 500 * math.cos(a)) for a in (i * 40 / 500 for i in range(12))]
        p = bt.steps(ring, 4)
        held = [i > len(p) * 0.7 for i in range(len(p))]
        r = bt.curve(p, [bt.HOLD if h else 1 for h in held])
        self.assertLess(max(math.dist(a, b) for a, b in zip(p, r, strict=True)), 1)
        self.assertLess(max(math.dist(a, b) for a, b, h in zip(p, r, held, strict=True) if h), 0.02)
        free = r[2 : int(len(p) * 0.6)]
        self.assertGreater(max(bends(p)), 4)
        self.assertLess(max(bends(free)), 1)

    def test_thinning_stays_within_the_tolerance_in_height_too(self):
        pts = [(x, 0.0, 0.0 if x < 50 else (x - 50) * 0.02) for x in range(101)]
        self.assertEqual(bt.thin(pts, 0.01), [0, 50, 100])


class RailSpan(unittest.TestCase):
    def test_where_the_modelled_rails_begin_and_end(self):
        found, s = [None, None, 5.0, None, 5.1, None], [0, 10, 20, 30, 40, 60]
        self.assertEqual(bt.rail_span(found, s, False), [20, 40])
        self.assertEqual(bt.rail_span(found, s, True), [20, 40])
        self.assertEqual(bt.rail_span([1.0, 1.0, None], [0, 10, 50], True), [40, 50])


class Limits(unittest.TestCase):
    def test_limits_follow_the_direction_of_travel(self):
        spans = [(100, 26.8), (50, 26.8), (30, 15.6)]
        self.assertEqual(bt.speed_limits(spans, False), [[0, 26.8], [150, 15.6]])
        self.assertEqual(bt.speed_limits(spans, True), [[0, 15.6], [30, 26.8]])


class Heights(unittest.TestCase):
    def test_a_missing_height_is_filled_from_its_neighbours(self):
        self.assertEqual(bt.fill([1.0, None, None, 4.0]), [1.0, 2.0, 3.0, 4.0])
        self.assertEqual(bt.fill([None, 2.0, None]), [2.0, 2.0, 2.0])

    def test_modelled_rails_win_and_the_ground_meets_them(self):
        # ground 0.3 m under the rails, and 0.5 m under them where the modelled rails end
        rail = [None, None, 10.0, 10.0, None]
        ground = [9.6, 9.6, 9.5, 9.7, 9.7]
        got = bt.rail_top(rail, ground, [0, 100, 200, 300, 400], blend=50)
        self.assertEqual(got[2:4], [10.0, 10.0])
        self.assertAlmostEqual(got[0], 10.0)  # far from them: ground plus the usual difference
        self.assertAlmostEqual(got[4], 10.1)

    def test_rail_tops_are_read_between_the_meshs_sections(self):
        line = [(float(x), 0.0) for x in range(0, 41, 4)]
        rails = [
            (x, side, 10 + x * 0.01 - foot)
            for x in (1.0, 9.0, 17.0)
            for side in (0.75, -0.75)
            for foot in (0, 0.17)
        ] + [(5.0, 4.0, 99.0)]  # another track's rail
        got = bt.rail_heights(line, rails)
        self.assertIsNone(got[0])
        self.assertAlmostEqual(got[1], 10.04)
        self.assertAlmostEqual(got[4], 10.16)
        self.assertIsNone(got[6])


class Committed(unittest.TestCase):
    """viewer/tracks.json holds four routes a train can run."""

    def setUp(self):
        self.data = json.loads((ROOT / "viewer" / "tracks.json").read_text())

    def points(self, name):
        p = self.data["routes"][name]["points"]
        return [tuple(p[i : i + 3]) for i in range(0, len(p), 3)]

    def test_routes_are_long_smooth_and_level_enough(self):
        self.assertEqual(set(self.data["routes"]), {"outMain", "outYard", "inMain", "inYard"})
        for name in self.data["routes"]:
            p = self.points(name)
            self.assertGreater(sum(math.dist(a, b) for a, b in zip(p, p[1:], strict=False)), 3500)
            for a, b in zip(p, p[1:], strict=False):
                run = math.hypot(b[0] - a[0], b[2] - a[2])
                self.assertGreater(run, 0.5)
                self.assertLess(abs(b[1] - a[1]) / run, 0.035, f"{name} near {a}")
            for a, b, c in zip(p, p[1:], p[2:], strict=False):
                turn = math.atan2(b[0] - a[0], b[2] - a[2]) - math.atan2(c[0] - b[0], c[2] - b[2])
                turn = abs((turn + math.pi) % (2 * math.pi) - math.pi)
                self.assertLess(math.degrees(turn), 4, f"{name} near {b}")

    def test_the_line_bends_evenly_beyond_the_modelled_rails(self):
        for name, r in self.data["routes"].items():
            line = bt.steps([(p[0], p[2]) for p in self.points(name)], 12)
            at = bt.lengths(line)
            for p, d, turn in zip(line[1:], at[1:], bends(line), strict=False):
                if not r["rails"][0] - 12 < d < r["rails"][1] + 12:
                    tied = 1200 < -p[1] < bt.TIES_Y + 12 and p[0] > -60
                    self.assertLess(turn, 5.5 if tied else 3.6, f"{name} at {d:.0f} m")

    def test_trains_pass_under_the_road_bridge(self):
        for name in self.data["routes"]:
            y = min(self.points(name), key=lambda q: math.hypot(q[0] + 245, q[2] + 457))[1]
            self.assertAlmostEqual(y, 115.6, delta=0.5)

    def test_the_platform_faces(self):
        side = {n: r["stops"]["msu"]["side"] for n, r in self.data["routes"].items()}
        # one island platform: west of the main track, east of the yard track
        self.assertEqual(
            side, {"outMain": "left", "inMain": "right", "outYard": "right", "inYard": "left"}
        )
        for r in self.data["routes"].values():
            self.assertEqual(r["stops"]["heights"]["side"], "right")


if __name__ == "__main__":
    unittest.main()
