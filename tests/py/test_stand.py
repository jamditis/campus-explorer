"""The solid seating bowl: its row profile and its hand-wound block (stand.py, pure parts)."""

import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import stand  # noqa: E402

WALK = [0.6, 110.8]
TIERS = [{"rows": 5, "first": 111.0, "rise": 0.2}, {"rows": 10, "first": 113.1, "rise": 0.2}]
AISLES = [{"width": 2.5, "level": 112.2}]


class BowlProfile(unittest.TestCase):
    def test_walk_rows_aisle_rows_back(self):
        flats = stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=17.0, tread=0.85)
        kinds = [f["kind"] for f in flats]
        self.assertEqual(kinds, ["walk"] + ["row"] * 5 + ["aisle"] + ["row"] * 10 + ["back"])
        self.assertEqual(flats[0]["v"], (0.0, 0.6))
        self.assertAlmostEqual(flats[5]["level"], 111.8)
        aisle = flats[6]
        self.assertAlmostEqual(aisle["v"][0], 0.6 + 5 * 0.85)
        self.assertAlmostEqual(aisle["v"][1] - aisle["v"][0], 2.5)
        self.assertAlmostEqual(aisle["level"], 112.2)
        self.assertAlmostEqual(flats[7]["level"], 113.1)
        self.assertAlmostEqual(flats[-2]["level"], 114.9)
        self.assertEqual(flats[-1]["level"], 115.5)
        self.assertAlmostEqual(flats[-1]["v"][1], 17.0)
        # rows are numbered through both tiers, the aisle and walkways carry no row number
        self.assertEqual([f["row"] for f in flats if f["kind"] == "row"], list(range(15)))
        self.assertEqual([f["tier"] for f in flats if f["kind"] == "row"], [0] * 5 + [1] * 10)
        for a, b in zip(flats, flats[1:], strict=False):  # contiguous from the front to the back
            self.assertAlmostEqual(a["v"][1], b["v"][0])

    def test_no_back_flat_when_the_rows_fill_the_depth(self):
        depth = 0.6 + 15 * 0.85 + 2.5
        flats = stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=depth, tread=0.85)
        self.assertEqual(flats[-1]["kind"], "row")

    def test_a_tier_may_have_treads_of_its_own(self):
        """An aisle's five steps, right behind them the rows' own depth (Yogi Berra Stadium)."""
        steps = {"rows": 5, "first": 1.0, "rise": 0.2, "tread": 0.27}
        rows = {"rows": 2, "first": 2.0, "rise": 0.2}
        flats = stand.bowl_profile([1.0, 0.8], [steps, rows], [{"width": 0, "level": 0}], 3.0, 5.0)
        self.assertEqual([f["kind"] for f in flats], ["walk"] + ["row"] * 7 + ["back"])
        self.assertAlmostEqual(flats[5]["v"][1], 1.0 + 5 * 0.27)
        self.assertAlmostEqual(flats[7]["v"][1] - flats[7]["v"][0], stand.BOWL_TREAD)

    def test_refuses_rows_past_the_depth_and_a_missing_aisle(self):
        with self.assertRaises(ValueError):
            stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=14.0, tread=0.85)
        with self.assertRaises(ValueError):
            stand.bowl_profile(WALK, TIERS, [], back=115.5, depth=17.0, tread=0.85)


def closed_and_outward(verts, faces):
    """Every edge used once each way (a closed, consistently wound shell) and the signed volume."""
    edges = Counter()
    for f in faces:
        for i in range(len(f)):
            edges[(f[i], f[(i + 1) % len(f)])] += 1
    closed = all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items())
    vol = 0.0
    for f in faces:
        a = verts[f[0]]
        for i in range(1, len(f) - 1):
            b, c = verts[f[i]], verts[f[i + 1]]
            vol += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            ) / 6
    return closed, vol


class BowlBlock(unittest.TestCase):
    def profile_area(self, flats, base):
        return sum((f["v"][1] - f["v"][0]) * (f["level"] - base) for f in flats)

    def test_block_is_closed_and_wound_outward(self):
        flats = stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=17.0, tread=0.85)
        verts, faces = stand.bowl_block(12.0, flats, base=109.3)
        closed, vol = closed_and_outward(verts, faces)
        self.assertTrue(closed)
        self.assertAlmostEqual(vol, 12.0 * self.profile_area(flats, 109.3), places=6)

    def test_a_step_down_is_closed_too(self):
        flats = stand.bowl_profile(
            [1.0, 111.5],
            [{"rows": 1, "first": 111.7, "rise": 0.2}, TIERS[1]],
            [{"width": 2.0, "level": 111.6}],
            back=115.0,
            depth=14.0,
            tread=0.85,
        )
        verts, faces = stand.bowl_block(5.0, flats, base=109.3)
        closed, vol = closed_and_outward(verts, faces)
        self.assertTrue(closed)
        self.assertAlmostEqual(vol, 5.0 * self.profile_area(flats, 109.3), places=6)

    def test_slanted_ends_follow_the_section_sides(self):
        flats = stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=17.0, tread=0.85)
        sl, sr = -0.4, 0.3  # a section that widens toward the back, as round home plate
        verts, faces = stand.bowl_block(12.0, flats, base=109.3, slopes=(sl, sr))
        closed, vol = closed_and_outward(verts, faces)
        self.assertTrue(closed)
        want = sum(
            (f["level"] - 109.3)
            * (12.0 * (f["v"][1] - f["v"][0]) + (sr - sl) * (f["v"][1] ** 2 - f["v"][0] ** 2) / 2)
            for f in flats
        )
        self.assertAlmostEqual(vol, want, places=6)
        self.assertIn((sl * 17.0, 17.0, 115.5), verts)  # back-left corner on the slanted side

    def test_inset_starts_the_block_behind_a_front_wall(self):
        # the profile is laid out in the depth left behind the inset; the ends stay on the sides
        flats = stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=17.0 - 0.13, tread=0.85)
        verts, faces = stand.bowl_block(12.0, flats, base=109.3, slopes=(-0.4, 0.3), inset=0.13)
        self.assertTrue(closed_and_outward(verts, faces)[0])
        self.assertAlmostEqual(min(v for _, v, _ in verts), 0.13)
        self.assertAlmostEqual(max(v for _, v, _ in verts), 17.0)
        front_left = min((p for p in verts if abs(p[1] - 0.13) < 1e-9), key=lambda p: p[0])
        self.assertAlmostEqual(front_left[0], -0.4 * 0.13)

    def test_few_faces(self):
        flats = stand.bowl_profile(WALK, TIERS, AISLES, back=115.5, depth=17.0, tread=0.85)
        _, faces = stand.bowl_block(12.0, flats, base=109.3)
        # a tread and a riser per flat, one end strip each side per flat, front, back and bottom
        self.assertLessEqual(len(faces), 4 * len(flats) + 3)


class SideSlopes(unittest.TestCase):
    def test_slopes_of_a_fanned_section(self):
        # front edge along +y from (10, 0) to (10, 8); the body lies to its left (-x)
        ring = [[10, 0], [10, 8], [0, 10], [0, -3]]
        sl, sr = stand.side_slopes(ring, (10, 0), 90.0, 8.0)
        self.assertAlmostEqual(sl, -0.3)
        self.assertAlmostEqual(sr, 0.2)

    def test_slopes_of_a_narrow_wedge_whose_back_lies_past_its_front(self):
        """An aisle beside a corner: both back corners lie to the left of the front edge."""
        sl, sr = stand.side_slopes([(0, 0), (1, 0), (-1, 10), (-4, 10)], (0, 0), 0.0, 1.0)
        self.assertAlmostEqual(sl, -0.4)
        self.assertAlmostEqual(sr, -0.2)


class SeatRows(unittest.TestCase):
    def test_seat_spec_by_row_range_and_section(self):
        seats = [
            {"rows": [0, 4], "type": "chairs", "colour": "#a3322c"},
            {"rows": [5, 14], "type": "bench", "sections": [1]},
        ]
        self.assertEqual(stand.seat_for(seats, 3, 0)["type"], "chairs")
        self.assertEqual(stand.seat_for(seats, 7, 1)["type"], "bench")
        self.assertIsNone(stand.seat_for(seats, 7, 0))
        self.assertIsNone(stand.seat_for([], 0, 0))


class BowlTop(unittest.TestCase):
    def test_level_of_the_flat_over_a_point(self):
        spec = dict(walk=WALK, tiers=TIERS, aisles=AISLES, back=115.5, base=109.0, tread=0.85)
        # front edge along +x from (0, 0); the body lies to its left (+y)
        top = stand.bowl_top(spec, (0.0, 0.0), 0.0, 20.0, 17.0)
        ys = [0.3, 0.6 + 0.4, 0.6 + 4 * 0.85 + 0.4, 0.6 + 5 * 0.85 + 1.0, 16.9, -0.5, 18.0]
        got = top([5.0] * len(ys), ys)
        want = [110.8, 111.0, 111.8, 112.2, 115.5, 110.8, 115.5]
        for g, w in zip(got, want, strict=True):
            self.assertAlmostEqual(g, w)

    def test_an_inset_moves_the_flats_back(self):
        spec = dict(walk=WALK, tiers=TIERS, aisles=AISLES, back=115.5, base=109.0, inset=0.13)
        top = stand.bowl_top(spec, (0.0, 0.0), 90.0, 20.0, 17.0)  # front along +y: body at -x
        self.assertAlmostEqual(top([-0.65], [3.0])[0], 110.8)  # 0.52 m behind the block's front
        self.assertAlmostEqual(top([-0.8], [3.0])[0], 111.0)

    def test_a_point_on_a_riser_takes_the_lower_step(self):
        spec = dict(walk=WALK, tiers=TIERS, aisles=AISLES, back=115.5, base=109.0)
        top = stand.bowl_top(spec, (0.0, 0.0), 0.0, 20.0, 17.0)
        self.assertAlmostEqual(top([5.0], [0.6 + 0.85])[0], 111.0)  # between rows 0 and 1
        self.assertAlmostEqual(top([5.0], [0.6 + 0.85 - 0.04])[0], 111.0)
        self.assertAlmostEqual(top([5.0], [0.6 + 0.85 + 0.04])[0], 111.0)
        self.assertAlmostEqual(top([5.0], [0.6 + 0.85 + 0.1])[0], 111.2)
        # one riser after each flat but the last
        self.assertEqual(len(top.steps), 1 + 5 + 1 + 10)
        self.assertAlmostEqual(top.steps[0], 0.6)

    def test_block_outline_follows_the_slanted_ends_and_the_inset(self):
        # front edge along +x from (0, 0), 10 m; sides slanting out 0.25 m a metre on each end
        ring = [(0, 0), (10, 0), (12, 8), (-2, 8)]
        spec = dict(
            walk=WALK, tiers=TIERS, aisles=AISLES, back=115.5, base=109.0, ring=ring, inset=0.2
        )
        out = stand.bowl_outline(spec, (0.0, 0.0), 0.0, 10.0, 8.0)
        want = [(-0.05, 0.2), (10.05, 0.2), (12.0, 8.0), (-2.0, 8.0)]
        for (x, y), (wx, wy) in zip(out, want, strict=True):
            self.assertAlmostEqual(x, wx)
            self.assertAlmostEqual(y, wy)

    def test_riser_lines_run_across_the_outline(self):
        # a section fanned out: front from (0, 0) to (10, 0), back corners at (-2, 8) and (12, 8)
        ring = [(0, 0), (10, 0), (12, 8), (-2, 8)]
        lines = stand.step_lines(ring, (0.0, 0.0), 0.0, [4.0, 9.0])
        self.assertEqual(len(lines), 1)  # v = 9 is past the back
        (x0, y0), (x1, y1) = lines[0]
        self.assertAlmostEqual(y0, 4.0)
        self.assertAlmostEqual(y1, 4.0)
        self.assertAlmostEqual(x0, -1.0)
        self.assertAlmostEqual(x1, 11.0)


if __name__ == "__main__":
    unittest.main()
