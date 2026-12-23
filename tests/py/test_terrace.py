"""The Kasser Theater's terrace, stair and ramp (blender/scripted/kasseraccess/terrace.py), from the
area's own plan: a visitor in a wheelchair comes from the plaza to the doors (#314), the floor meets
the building everywhere, and the stair is the measured one (#523)."""

import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path.insert(0, str(SRC))

import geom  # noqa: E402
from kasseraccess import terrace  # noqa: E402

PLAN = json.loads((SRC / "kasseraccess/footprint.json").read_text())
T = next(b for b in PLAN["buildings"] if b["style"] == "kasser_access")
NOSINGS, WALLS = terrace.nosings(T), terrace.walls(T)

# the ways a person goes: (s, u) in the terrace's frame, along the plaza side of the theatre
RAMP = [
    (77.5, 2.9), (76.0, 2.9), (71.3, 2.9), (65.0, 2.9), (63.9, 2.95), (63.9, 4.15), (65.0, 4.22),
    (71.0, 4.22), (72.0, 4.3), (72.0, 5.5), (71.0, 5.58), (64.6, 5.58), (63.7, 5.8), (63.7, 8.0),
]  # fmt: skip
TO_LOGGIA = [(63.7, 8.0), (60.0, 7.0), (56.0, 3.5), (53.6, 2.7)]
WHEELCHAIR = 0.35  # half the width of a wide wheelchair, metres


def along(path, step=0.05):
    for (s0, u0), (s1, u1) in zip(path, path[1:], strict=False):
        n = max(1, round(math.dist((s0, u0), (s1, u1)) / step))
        for i in range(n):
            yield s0 + (s1 - s0) * i / n, u0 + (u1 - u0) * i / n
    yield path[-1]


def edges(faces):
    """How often each edge between two places is used, by its two ends in either order."""
    count = Counter()
    for ring in faces:
        at = [tuple(round(c, 4) for c in p) for p in ring]
        for a, b in zip(at, at[1:] + at[:1], strict=True):
            if a != b:
                count[frozenset((a, b))] += 1
    return count


def normal(ring):
    """Twice the area of a ring of points, as a vector out of the side it runs anticlockwise on."""
    out = [0.0, 0.0, 0.0]
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        out[0] += a[1] * b[2] - a[2] * b[1]
        out[1] += a[2] * b[0] - a[0] * b[2]
        out[2] += a[0] * b[1] - a[1] * b[0]
    return out


class Ramp(unittest.TestCase):
    """Three runs with a landing between them, and nothing across the way (Joe, December 2026)."""

    def test_the_way_up_is_free(self):
        for s, u in [*along(RAMP), *along(TO_LOGGIA)]:
            for w in WALLS:
                away = (max(w[k][0] - v, 0, v - w[k][1]) for k, v in (("s", s), ("u", u)))
                gap = math.hypot(*away)
                self.assertGreater(gap, WHEELCHAIR, f"{w['name']} at s {s:.2f}, u {u:.2f}")

    def test_no_rail_or_pipe_crosses_it(self):
        bars = [(b[0], b[1]) for r in terrace.rails(T) for b in r["bars"]]
        bars += [q for g in terrace.grips(T) for q in zip(g, g[1:], strict=False)]
        way = list(along(RAMP, 0.1)) + list(along(TO_LOGGIA, 0.1))
        for a, b in bars:
            n = max(1, round(math.dist(a[:2], b[:2]) / 0.2))
            for i in range(n + 1):
                p = [a[k] + (b[k] - a[k]) * i / n for k in (0, 1)]
                near = min(math.dist(p, q) for q in way)
                self.assertGreater(near, WHEELCHAIR, f"{a} to {b}")

    def test_it_has_a_floor_all_the_way_with_no_step_and_no_steep_run(self):
        last = None
        for s, u in along(RAMP[1:]):
            z = terrace.level(T, s, u)
            self.assertIsNotNone(z, f"no floor at s {s:.2f}, u {u:.2f}")
            if last is not None:
                run = math.dist(last[:2], (s, u))
                if run > 1e-6:
                    slope = abs(z - last[2]) / run
                    self.assertLess(slope, 0.09, f"at s {s:.2f}, u {u:.2f}")
            last = (s, u, z)

    def test_the_levels_are_the_measured_ones(self):
        for s, u, z in (
            (76.4, 2.9, 130.02), (71.2, 2.9, 130.15), (64.2, 2.9, 130.69), (64.2, 4.2, 130.70),
            (68.0, 4.2, 130.95), (72.5, 4.8, 131.23), (68.0, 5.6, 131.46), (63.7, 7.0, 131.75),
        ):  # fmt: skip
            self.assertAlmostEqual(terrace.level(T, s, u), z, delta=0.03, msg=f"s {s}, u {u}")


class Floor(unittest.TestCase):
    """The terrace's floor reaches the building everywhere: no lawn, no gap (Joe, December 2026)."""

    # the theatre's walls on the terrace as the model has them, (s, u)
    WALLS = [
        [(53.02, 2.45), (52.95, 6.04), (57.06, 5.39), (58.0, 10.2), (65.4, 13.5), (64.2, 17.8)],
        [(61.0, 17.2), (56.1, 34.7), (56.1, 42.7)],
    ]

    def test_floor_at_every_wall(self):
        for line in self.WALLS:
            for (s0, u0), (s1, u1) in zip(line, line[1:], strict=False):
                n = math.hypot(s1 - s0, u1 - u0)
                for s, u in along([(s0, u0), (s1, u1)], 0.1):
                    for off in (0.0, 0.25):  # on the wall's line and in front of it
                        p = s - (u1 - u0) / n * -off, u + (s1 - s0) / n * -off
                        self.assertIsNotNone(terrace.level(T, *p), f"no floor at {p}")

    def test_it_falls_to_the_stair_as_the_scan_shows(self):
        for s, z in ((54, 131.83), (58, 131.79), (62, 131.76), (66, 131.73), (70, 131.69)):
            self.assertAlmostEqual(terrace.level(T, s, 8.0 if s > 57.6 else 3.0), z, delta=0.012)

    def test_the_outline_is_simple_and_runs_anticlockwise(self):
        ring = terrace.floor(T)
        self.assertGreater(geom.area(ring), 250)
        n = len(ring)
        for i in range(n):
            for j in range(i + 2, n - (i == 0)):
                a, b, c, d = ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n]
                side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])  # noqa: E731
                cross = side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0
                self.assertFalse(cross, f"edges {i} and {j} cross")

    def test_the_slabs_are_squares_at_45_degrees(self):
        across, along_ = terrace.joints(T)
        for lines in (across, along_):
            self.assertGreater(len(lines), 8)
            for (a, b), (c, d) in zip(lines, lines[1:], strict=False):
                self.assertAlmostEqual(math.dist(a, c), 1.83, places=6)
                self.assertAlmostEqual(abs(a[0] - b[0]), abs(a[1] - b[1]), places=6)
                self.assertAlmostEqual(math.dist(b, d), 1.83, places=6)


class Stair(unittest.TestCase):
    """Eleven risers, straight and then in an arc; the lowest steps end one after the other where
    the paving has climbed to them."""

    def test_eleven_even_risers(self):
        self.assertEqual(len(NOSINGS), 11)
        z = [n["top"] for n in NOSINGS]
        for a, b in zip(z, z[1:-1], strict=False):
            self.assertAlmostEqual(b - a, 0.1507, delta=0.001)
        # the scan's medians on the straight part, from the lowest tread to the terrace
        for a, b in zip(
            z,
            (
                130.18,
                130.33,
                130.48,
                130.62,
                130.77,
                130.93,
                131.09,
                131.23,
                131.38,
                131.54,
                131.66,
            ),
            strict=True,
        ):
            self.assertAlmostEqual(a, b, delta=0.015)

    def test_each_step_ends_five_degrees_after_the_one_below(self):
        cs, cu = T["stair"]["centre"]
        ends = [
            math.degrees(math.atan2(cu - n["line"][-1][1], cs - n["line"][-1][0])) for n in NOSINGS
        ]
        for i in range(1, 7):
            self.assertAlmostEqual(ends[i] - ends[i + 1], 5.0, places=3)
        for n in NOSINGS[8:]:  # the top three run on to the end of the terrace
            self.assertAlmostEqual(n["line"][-1][1], 43.65, places=6)

    def test_the_ends_are_where_the_photograph_shows_them(self):
        for k, u in (
            (0, 15.3),
            (1, 18.3),
            (2, 21.3),
            (3, 24.6),
            (4, 27.9),
            (5, 31.7),
            (6, 35.6),
            (7, 39.7),
        ):
            self.assertAlmostEqual(NOSINGS[k]["line"][-1][1], u, delta=0.35)

    def test_treads_are_a_foot_deep_everywhere(self):
        cs, cu = T["stair"]["centre"]
        for a, b in zip(NOSINGS, NOSINGS[1:], strict=False):
            self.assertAlmostEqual(a["line"][0][0] - b["line"][0][0], 0.305, places=6)
            ra, rb = (math.dist(n["line"][-1], (cs, cu)) for n in (a, b))
            self.assertAlmostEqual(rb - ra, 0.305, places=6)

    def test_its_faces_look_up_or_out_and_close(self):
        faces = terrace.stair(T)
        used = edges(faces)
        self.assertLessEqual(max(used.values()), 2, "an edge that three faces share")
        for ring in faces:
            n = normal(ring)
            size = math.hypot(*n)
            self.assertGreater(size, 1e-5, "a face with no area")
            self.assertGreaterEqual(n[2] / size, -1e-6, "a face that looks down")
        # each riser and each tread shares its long edges with the next one: only the outline of the
        # whole flight is open
        low = T["stair"]["under"]
        for edge, n in used.items():
            if n == 1 and all(abs(p[2] - low) > 1e-3 for p in edge):
                a, b = sorted(edge)
                at_end = terrace.on_outline(T, a) and terrace.on_outline(T, b)
                self.assertTrue(at_end, f"open edge {a} to {b}")

    def test_the_landing_of_the_ramp_is_a_tread(self):
        self.assertAlmostEqual(terrace.level(T, 72.5, 5.0), NOSINGS[7]["top"], delta=0.003)


class WallsAndRails(unittest.TestCase):
    def test_walls_stand_in_the_ground_and_keep_one_level(self):
        for w in WALLS:
            self.assertLess(w["foot"], terrace.level(T, 76.4, 2.9) - 0.3, w["name"])
            self.assertIn(w["top"], (132.02, 131.77), w["name"])

    def test_every_rail_post_stands_on_a_wall(self):
        for r in terrace.rails(T):
            for s, u, z in r["posts"]:
                on = [
                    w
                    for w in WALLS
                    if w["s"][0] - 0.05 <= s <= w["s"][1] + 0.05 and w["u"][0] <= u <= w["u"][1]
                ]
                self.assertTrue(on, f"{r['name']}: no wall under the post at s {s:.2f}, u {u:.2f}")
                self.assertLessEqual(z, max(w["top"] for w in on) + 1e-6)

    def test_rails_are_as_high_as_measured(self):
        top = {r["name"]: max(b[k][2] for b in r["bars"] for k in (0, 1)) for r in terrace.rails(T)}
        for name, z in top.items():
            self.assertAlmostEqual(
                z, 132.49 if name == "low rail" else 133.09, delta=0.03, msg=name
            )

    def test_the_bars_of_a_bay_meet_in_a_chevron(self):
        r = next(r for r in terrace.rails(T) if r["name"] == "terrace side")
        slant = [
            b
            for b in r["bars"]
            if b[2] < 0.03 and abs(b[0][0] - b[1][0]) > 0.05 and abs(b[0][2] - b[1][2]) > 0.05
        ]
        rising = [b for b in slant if (b[1][0] - b[0][0]) * (b[1][2] - b[0][2]) > 0]
        self.assertGreater(len(slant), 60)
        self.assertAlmostEqual(len(rising) / len(slant), 0.5, delta=0.06)

    def test_grips_are_at_hand_height(self):
        for g in terrace.grips(T):
            top = max(p[2] for p in g)
            self.assertGreater(top, 130.8)
            self.assertLess(top, 132.7)


class Ground(unittest.TestCase):
    """The hole in the plaza's ground: nothing of the ground stands in the terrace, and the paving
    reaches in under every step (no gap at the stair's foot)."""

    def test_no_ground_in_the_terrace(self):
        ring = terrace.opening(T)
        self.assertGreater(geom.area(ring), 300)
        for s, u in [*along(RAMP[1:]), *along(TO_LOGGIA)]:
            self.assertTrue(geom.inside(ring, s, u), f"s {s:.2f}, u {u:.2f}")
        for a, b in zip(NOSINGS, NOSINGS[1:], strict=False):  # the back of every tread
            for s, u in b["line"][1:]:
                if u > a["line"][-1][1] - 0.25:
                    break  # from here on this step comes out of the paving
                self.assertTrue(geom.inside(ring, s, u), f"above {a['top']}: s {s:.2f}, u {u:.2f}")

    def test_the_paving_runs_in_under_the_stair(self):
        ring = terrace.opening(T)
        for s, u in along(terrace.foot(T), 0.1):
            self.assertFalse(geom.inside(ring, s, u), f"a gap at s {s:.2f}, u {u:.2f}")
            self.assertLess(geom.line_distance(ring, s, u, closed=True), 0.36)

    def test_volumes_cut_no_sharp_corner(self):
        for v in PLAN["supersede"]["volumes"]:
            ring = v["ring"]
            n = len(ring)
            for i in range(n):
                a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]
                u, w = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
                cos = (u[0] * w[0] + u[1] * w[1]) / (math.hypot(*u) * math.hypot(*w))
                self.assertGreater(math.degrees(math.acos(max(-1, min(1, cos)))), 10, v["name"])


if __name__ == "__main__":
    unittest.main()
