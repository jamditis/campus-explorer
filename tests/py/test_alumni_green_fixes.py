"""The Alumni Green plaza in front of Cole Hall (blender/alumni_green_fixes.py): pure geometry."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))

import alumni_green_fixes as g  # noqa: E402


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def area(ring):
    return 0.5 * abs(
        sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1], strict=True))
    )


CUV = (0.0, g.D)  # the ring centre in the plaza frame


class Outline(unittest.TestCase):
    def test_centre_is_on_the_door_axis(self):
        u, v = g.to_uv(*g.C)
        self.assertAlmostEqual(u, 0.0, places=9)
        self.assertAlmostEqual(v, g.D, places=9)

    def test_paving_meets_the_wall_square_over_the_full_gable_width(self):
        o = g.outline_uv()
        self.assertEqual(o[0], (g.HALF_W, -g.UNDER))
        self.assertEqual(o[-1], (-g.HALF_W, -g.UNDER))

    def test_arc_is_a_true_circle_and_the_sides_touch_it_without_a_corner(self):
        o = g.outline_uv()
        arc = o[1:-1]
        for p in arc:
            self.assertAlmostEqual(dist(p, CUV), g.R, places=9)
        # the straight side runs along the tangent at the arc's first point
        t = (arc[0][0] - CUV[0], arc[0][1] - CUV[1])
        side = (arc[0][0] - o[0][0], arc[0][1] - o[0][1])
        self.assertAlmostEqual(t[0] * side[0] + t[1] * side[1], 0.0, places=6)
        steps = [dist(a, b) for a, b in zip(arc, arc[1:], strict=False)]
        self.assertLess(max(steps), g.R * math.radians(g.ARC_STEP) * 1.01)
        self.assertAlmostEqual(max(p[1] for p in o), g.D + g.R, places=9)

    def test_edge_course_is_even_and_stays_inside(self):
        o, i = g.outline_uv(), g.outline_uv(g.RING)
        for p in i[1:-1]:
            self.assertAlmostEqual(dist(p, CUV), g.R - g.RING, places=9)
        self.assertAlmostEqual(
            o[0][0] - i[0][0],
            g.RING / math.cos(math.atan2(o[1][1] - o[0][1], o[1][0] - o[0][0]) - math.pi / 2),
            places=6,
        )
        for p in i:
            self.assertTrue(g.inside_uv(o, (p[0] * 0.999, p[1] * 0.999 + 0.0001)) or p[1] < 0)


class Band(unittest.TestCase):
    def setUp(self):
        self.outer, self.inner = g.band_uv()

    def test_nine_metres_across_on_both_axes(self):
        for k, c in ((0, 0.0), (1, g.BAND_D)):
            self.assertAlmostEqual(max(p[k] for p in self.outer), c + g.BAND_HALF, places=2)
            self.assertAlmostEqual(min(p[k] for p in self.outer), c - g.BAND_HALF, places=2)

    def test_four_crisp_square_corners_on_the_diagonals(self):
        for ring, side in ((self.outer, g.SQUARE), (self.inner, g.SQUARE - g.BAND_W)):
            for su in (-1, 1):
                for sv in (-1, 1):
                    c = (su * side, g.BAND_D + sv * side)
                    i = min(range(len(ring)), key=lambda i: dist(ring[i], c))
                    self.assertAlmostEqual(dist(ring[i], c), 0.0, places=9)
                    # both neighbours lie on the square's sides
                    a, b = ring[i - 1], ring[(i + 1) % len(ring)]
                    dot = (a[0] - c[0]) * (b[0] - c[0]) + (a[1] - c[1]) * (b[1] - c[1])
                    self.assertAlmostEqual(dot, 0.0, places=9)
                    self.assertGreater(min(dist(a, c), dist(b, c)), 0.3)

    def test_lobes_are_smooth_arcs(self):
        n = len(self.outer) // 4
        arc = self.outer[: n - 1]
        self.assertAlmostEqual(arc[0][1] - g.BAND_D, -g.LOBE_FROM, places=9)
        steps = [dist(p, q) for p, q in zip(arc, arc[1:], strict=False)]
        self.assertLess(max(steps), 0.2)

    def test_band_lies_inside_the_paving_and_holds_its_width(self):
        field = g.outline_uv(g.RING)
        for p in self.outer:
            self.assertTrue(g.inside_uv(field, p))
        self.assertGreater(area(self.outer) - area(self.inner), 0)
        for q in self.inner:  # the stone is BAND_W wide all the way round
            self.assertTrue(g.inside_uv(self.outer, q))
            self.assertGreater(min(dist(p, q) for p in self.outer), g.BAND_W * 0.99)


class Walks(unittest.TestCase):
    def test_each_cut_lies_on_the_cut_circle_on_its_own_line(self):
        for name, (a, b) in g.WALKS.items():
            p, d = g.walk_cut(name)
            self.assertAlmostEqual(dist(p, g.OLD_C), g.CUT_R, places=6)
            cross = (p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])
            self.assertAlmostEqual(cross, 0.0, places=6)
            self.assertGreater(d[0] * (b[0] - a[0]) + d[1] * (b[1] - a[1]), 0)

    def test_every_walk_reaches_just_under_the_new_edge(self):
        o = g.outline_uv()
        for name in g.WALKS:
            p, d = g.walk_cut(name)
            t = g.reach(p, d)
            self.assertIsNotNone(t, name)
            end = g.to_uv(p[0] + t * d[0], p[1] + t * d[1])
            self.assertTrue(g.inside_uv(o, end), name)
            if t > 0:
                k = t - g.REACH - 0.01
                back = g.to_uv(p[0] + k * d[0], p[1] + k * d[1])
                self.assertFalse(g.inside_uv(o, back), name)

    def test_ray_exit_finds_the_nearest_crossing(self):
        sq = [(0, 0), (2, 0), (2, 2), (0, 2)]
        self.assertAlmostEqual(g.ray_exit(sq, (-1, 1), (1, 0)), 1.0)
        self.assertIsNone(g.ray_exit(sq, (-1, 5), (1, 0)))


class Places(unittest.TestCase):
    def test_hatch_in_the_field_lamp_on_the_lawn_inlay_in_the_edge_course(self):
        p = g.places()
        field, outer = g.outline_uv(g.RING), g.outline_uv()
        hx, hy, _ = p["hatch"]
        half = math.hypot(*g.HATCH) / 2
        self.assertLess(dist((hx, hy), g.C) + half, g.R - g.RING)
        self.assertTrue(g.inside_uv(field, g.to_uv(hx, hy)))
        self.assertFalse(g.inside_uv(g.band_uv()[0], g.to_uv(hx, hy)))
        lx, ly, _ = p["lamp"]
        self.assertFalse(g.inside_uv(outer, g.to_uv(lx, ly)))
        ix, iy, _ = p["inlay"]
        self.assertAlmostEqual(dist((ix, iy), g.C), g.R - g.RING / 2)
        self.assertAlmostEqual(g.to_uv(ix, iy)[0], 0.0, places=9)
        # the lamp stands west of the inlay, the hatch between them (photos ...881 and ...882)
        self.assertLess(lx, ix)
        self.assertTrue(lx < hx < ix)

    def test_carried_walk_meets_the_plaza_and_keeps_its_slab(self):
        # an old walk 55 cm under the plaza (PR #573 review): its top rises to the plaza's
        top, base, plaza = 133.655, 133.475, 134.208
        self.assertAlmostEqual(g.far_z(top, top, plaza), plaza - g.WALK_UNDER)
        self.assertAlmostEqual(g.far_z(top, top, plaza) - g.far_z(top, base, plaza), top - base)
        # and one over the plaza comes down to it
        self.assertAlmostEqual(g.far_z(135.0, 135.0, plaza), plaza - g.WALK_UNDER)

    def test_panel_lies_in_the_brick_edge_course(self):
        self.assertGreaterEqual(g.INLAY_R - g.INLAY_DEPTH / 2, g.R - g.RING - 1e-9)
        self.assertLessEqual(g.INLAY_R + g.INLAY_DEPTH / 2, g.R + 1e-9)

    def test_panel_strip_has_two_rows_of_points_on_the_arc(self):
        pts = g.arc_strip(g.INLAY_R, g.INLAY_DEPTH, math.radians(g.ANG + 90), g.INLAY_LEN, 0.1)
        n = len(pts) // 2
        self.assertGreaterEqual(n, int(g.INLAY_LEN / 0.1))
        for p in pts[:n]:
            self.assertAlmostEqual(dist(p, g.C), g.INLAY_R - g.INLAY_DEPTH / 2, places=6)
        for p in pts[n:]:
            self.assertAlmostEqual(dist(p, g.C), g.INLAY_R + g.INLAY_DEPTH / 2, places=6)
        inner = g.INLAY_R - g.INLAY_DEPTH / 2
        chord = 2 * inner * math.sin(g.INLAY_LEN / (2 * g.INLAY_R))
        self.assertAlmostEqual(dist(pts[0], pts[n - 1]), chord, places=6)

    def test_bent_text_follows_the_arc_and_reads_from_the_plaza(self):
        th = math.radians(g.ANG + 90)
        p0, p1 = g.bend(0, 0, g.INLAY_R, th), g.bend(1.0, 0, g.INLAY_R, th)
        self.assertAlmostEqual(dist(p0, g.C), g.INLAY_R, places=6)
        a0 = math.atan2(p0[1] - g.C[1], p0[0] - g.C[0])
        a1 = math.atan2(p1[1] - g.C[1], p1[0] - g.C[0])
        self.assertLess(a1, a0)  # clockwise for a reader on the plaza facing the lawn
        self.assertAlmostEqual(dist(g.bend(0, 0.2, g.INLAY_R, th), g.C), g.INLAY_R + 0.2)


class Plane(unittest.TestCase):
    def test_fit_recovers_a_plane(self):
        pts = [(x, y, 134 + 0.01 * x - 0.02 * y) for x in range(-3, 4) for y in range(-2, 3)]
        a, b, c = g.fit_plane(pts)
        self.assertAlmostEqual(b, 0.01)
        self.assertAlmostEqual(c, -0.02)
        self.assertAlmostEqual(a, 134)


if __name__ == "__main__":
    unittest.main()
