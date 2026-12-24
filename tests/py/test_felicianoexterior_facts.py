"""What was measured on the Feliciano School of Business stands so in the built faces: heights from
the 2023 scan, the pattern of the sides from photographs, doors that one can walk up to."""

import sys
import unittest
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "blender" / "scripted")]

from facade.lines import Line  # noqa: E402
from facade.outline import Outline  # noqa: E402
from solids import Mass, bounds, faces_of, height, islands, openings  # noqa: E402
from test_felicianoexterior import PLANS, WHOLE, of  # noqa: E402

ALL = [f for parts in WHOLE.values() for _, pieces, _ in parts for f in faces_of(pieces)]
MASS = Mass(ALL)
MIDDLE = -0.155  # u: the axis of the east front


def panes(line, deep=0.3, parts=("walls",), wide=0.6):
    """The windows of a side, as (from, to, low, high), one for each pane between thick bars."""
    pieces = [p for n in parts for _, more, _ in WHOLE[n] for p in more]
    return [o[:4] for o in openings(pieces, line, deep) if o[1] - o[0] > wide]


class Heights(unittest.TestCase):
    def test_the_crests_of_the_roofs(self):
        """The cap tiles rise 0.11 m over the lines of the scan."""
        for label, z in {
            "_main": 164.0,
            "_east_front": 162.56,
            "_south_pavilion": 165.96,
            "_north_pavilion": 165.96,
            "_north_west_tower": 165.76,
            "_south_lean_to": 144.52,
            "_east_arcade_south": 144.76,
            "_low_building": 145.72,
        }.items():
            with self.subTest(label):
                high = bounds(of("roofs", label, "tile"))[2][1]
                self.assertAlmostEqual(high, z + 0.08, delta=0.09)

    def test_the_eaves_reach_as_far_as_the_photographs_show(self):
        """The lip of the gutter and the foot of the board under it, on the east side."""
        for label, axis, lip, foot in (
            ("_south_pavilion", 0, 30.88, 162.83),
            ("_east_front", 0, 30.02, 160.14),
            ("_stair_bay", 0, 28.99, 160.07),
        ):
            with self.subTest(label):
                red = [f for i in islands(of("roofs", label, "red")) for f in i if len(i) < 60]
                self.assertAlmostEqual(bounds(red)[axis][1], lip, delta=0.05)
                self.assertAlmostEqual(bounds(red)[2][0], foot, delta=0.05)

    def test_the_copings_of_the_portals(self):
        for label, z in (
            ("_east_copings", (148.71, 149.41, 150.28)),
            ("_south_copings", (144.97, 145.57, 146.13)),
        ):
            faces = of("portals", label)
            tops = {round(max(p[2] for p in f), 2) for f in faces}
            for want in z:
                near = min(tops, key=lambda t: abs(t - want))
                self.assertAlmostEqual(near, want, delta=0.05, msg=label)
            self.assertAlmostEqual(max(tops), z[-1], delta=0.05)

    def test_the_parapets_and_the_floors_behind_them(self):
        for (s, u), z in {
            (-29.2 + 0.1, -5.0): 153.77,  # the west terrace's coping
            (-24.0, -5.0): 152.655,
            (28.3, -25.0): 153.77,
            (22.0, -24.5): 152.655,
        }.items():
            self.assertAlmostEqual(height(ALL, s, u), z, delta=0.03, msg=(s, u))

    def test_the_light_court_is_open_to_its_floor(self):
        self.assertAlmostEqual(height(ALL, 10.0, 6.6), 148.59, delta=0.02)
        self.assertFalse(MASS.hold((10.0, 6.6, 155.0)))


class East(unittest.TestCase):
    def test_the_two_halves_mirror_each_other(self):
        """To the 0.15 m that the photographs leave."""
        for s in (29.04, 28.62):
            rows = panes(Line([s, 0.0], 90), 0.12)
            south = sorted(o for o in rows if o[1] < MIDDLE)
            north = sorted((2 * MIDDLE - o[1], 2 * MIDDLE - o[0], *o[2:]) for o in rows)
            north = [o for o in north if o[1] < MIDDLE]
            self.assertEqual(len(south), len(north))
            self.assertGreater(len(south), 8)
            for p, q in zip(south, north, strict=True):
                self.assertLess(max(abs(a - b) for a, b in zip(p, q, strict=True)), 0.2, (p, q))

    def test_three_arches_stand_on_each_side_of_the_portal(self):
        for label, mids in (("_south", [-19.05, -13.84, -8.59]), ("_north", [8.29, 13.54, 18.75])):
            for mid in mids:
                with self.subTest(mid):
                    for u, z, free in (
                        (mid, 142.8, True),
                        (mid, 142.92, False),
                        (mid - 1.85, 140.8, True),
                        (mid + 1.85, 140.8, True),
                        (mid - 1.93, 140.8, False),
                        (mid + 1.93, 140.8, False),
                    ):
                        self.assertEqual(MASS.hold((30.8, u, z)), not free, (u, z))
            self.assertTrue(of("eastfront", label))

    def test_one_can_walk_through_the_arcade(self):
        for u in [x / 2 for x in range(-44, -9)] + [x / 2 for x in range(9, 44)]:
            for z in (139.0, 140.0, 141.5):
                self.assertFalse(MASS.hold((29.9, u, z)), (u, z))

    def test_the_terrace_has_its_rail_at_the_height_of_a_hand(self):
        low, high = bounds(of("eastfront", "_terrace_rails"))[2]
        self.assertAlmostEqual(high - 138.88, 1.05, delta=0.08)
        self.assertGreater(low, 138.8)


class Doors(unittest.TestCase):
    """Before a door one stands free on the ground, and it is as high as it was measured."""

    DOORS = {  # a point on the threshold, the way out, the sill, the ground is level with it
        "east portal": ((31.6, -0.16), (1, 0), 138.98),
        "south portal": ((12.9, -29.3), (0, -1), 133.98),
        "north portal": ((3.65, 22.1), (0, 1), 134.0),
        "south annexe": ((-32.1, -12.76), (0, -1), 134.05),
        "stair bay, east": ((27.69, 23.0), (1, 0), 139.05),
        "stair bay, north": ((24.25, 24.43), (0, 1), 134.05),
        "south passage": ((29.5, -4.54), (0, -1), 138.9),
        "south stair column": ((-14.45, -21.0), (0, -1), 133.95),
    }

    def test_nothing_stands_before_them(self):
        for name, ((s, u), (x, y), sill) in self.DOORS.items():
            for d in (0.6, 0.9, 1.2):
                for z in (0.15, 1.0, 1.9):
                    at = s + d * x, u + d * y, sill + z
                    self.assertFalse(MASS.hold(at), (name, d, z))
            self.assertTrue(MASS.hold((s - 1.2 * x, u - 1.2 * y, sill + 1.0)), name)

    def test_each_door_begins_at_its_sill(self):
        for name, ((s, u), (x, y), sill) in self.DOORS.items():
            leaves = [
                f for parts in WHOLE.values() for _, pieces, _ in parts
                for f in faces_of(pieces, "door", "frame", "glass")
                if all(abs(p[0] - s) < 2.5 and abs(p[1] - u) < 2.5 for p in f)
                and all(-1.2 < (p[0] - s) * x + (p[1] - u) * y < 0.5 for p in f)
                and sill - 0.3 < min(p[2] for p in f) < sill + 1
            ]  # fmt: skip
            self.assertTrue(leaves, name)
            self.assertAlmostEqual(bounds(leaves)[2][0], sill, delta=0.12, msg=name)


class Windows(unittest.TestCase):
    def test_every_window_lies_in_its_wall_and_clear_of_the_next(self):
        for b in PLANS["walls"]["blocks"]:
            ring, spots = b["ring"], {}
            for w in b["windows"]:
                for places in w["groups"]:
                    for p in places:
                        spots.setdefault(w["side"], []).extend((*p, *z) for z in w["z"])
            for d in b.get("doors", ()):
                spots.setdefault(d["side"], []).append((*d["at"], *d["z"]))
            for a in b.get("arches", ()):
                at = a["mid"] - a["r"], a["mid"] + a["r"]
                spots.setdefault(a["side"], []).append((*at, a["foot"], a["crown"]))
            for side, found in spots.items():
                k = b["names"][side]
                p, q = ring[k], ring[(k + 1) % len(ring)]
                axis = 0 if abs(p[0] - q[0]) > abs(p[1] - q[1]) else 1
                low, high = sorted((p[axis], q[axis]))
                for i, o in enumerate(found):
                    with self.subTest(b["name"] + " " + side, window=o):
                        self.assertGreater(o[0], low + 0.09)
                        self.assertLess(o[1], high - 0.09)
                        self.assertGreater(o[2], b["z"][0])
                        self.assertLess(o[3], b["z"][1])
                        for r in found[i + 1 :]:
                            apart = max(o[0] - r[1], r[0] - o[1], o[2] - r[3], r[2] - o[3])
                            self.assertGreater(apart, 0.1, r)
                    joints = b.get("joints", {}).get(side, {"up": []})
                    if o[3] > joints.get("foot", 0):
                        for a in joints["up"]:
                            self.assertFalse(o[0] - 0.02 < a < o[1] + 0.02, (a, o))

    def test_the_south_side_has_its_pairs_in_three_rows(self):
        rows = panes(Line([0.0, -21.31], 0), 0.12, wide=0.8)
        rows = [o for o in rows if -12.95 < o[0] < 10.8]
        for z in (153.6, 149.45, 145.34):
            row = sorted(o for o in rows if abs(o[2] - z) < 0.2 and o[3] < z + 2)
            middles = [(o[0] + o[1]) / 2 for o in row]
            self.assertEqual(len(row), 8, z)
            for (a, b), want in zip(
                zip(middles[::2], middles[1::2], strict=True),
                (-9.03, -3.48, 2.07, 7.65),  # the arches below
                strict=True,
            ):
                self.assertAlmostEqual((a + b) / 2, want, delta=0.06)

    def test_windows_in_threes_share_one_band_and_pairs_do_not(self):
        """Seen in the photographs of the front: between the windows of three the band runs on, with
        a seam up its middle; each window of a pair has its own. The sill has two steps."""
        found = {True: 0, False: 0}
        for b in PLANS["walls"]["blocks"]:
            body = Outline(b["ring"], b["z"], b["names"])
            for w in (w for w in b["windows"] if w["kind"] == "sash"):
                line, (z, _) = body.line(w["side"]), w["z"][0]
                for group in w["groups"]:
                    ends = sorted(body.a(w["side"], *p) for p in group)

                    def there(a, out, h, line=line, z=z):
                        return MASS.hold((*line.at(a, -out), z + h))

                    for (_, a), (c, _) in pairwise(ends):
                        mid, three = (a + c) / 2, len(ends) == 3
                        if c - a > 0.5:
                            found[three] += 1
                            self.assertEqual(there(mid + 0.06, 0.035, 0.9), three, (b["name"], a))
                            self.assertFalse(there(mid, 0.035, 0.9), (b["name"], a))
                    under = ends[0][0] + 0.3
                    steps = [there(under, 0.1, h) for h in (-0.14, -0.22)]
                    self.assertEqual([*steps, there(under, 0.05, -0.22)], [True, False, True])
        self.assertEqual(found[True], 6)
        self.assertGreater(found[False], 10)

    def test_a_joint_runs_up_the_middle_of_the_southern_piers(self):
        """And one crosses it at the sill of the arched windows."""
        for s in (-28.36, -22.57, -16.79, -12.0, -6.26, -0.71, 4.86):
            for ds, z, solid in ((0, 137, False), (0.1, 137, True), (0.3, 138.87, False)):
                self.assertEqual(MASS.hold((s + ds, -22.054, z)), solid, (s, ds, z))


class Pergolas(unittest.TestCase):
    def test_the_slats_lie_at_one_distance(self):
        for name, label, count, pitch in (
            ("porch", "_slats", 10, 0.63),
            ("rooftop", "_south_terrace_pergola", 16, 0.61),
            ("rooftop", "_north_terrace_pergola", 16, 0.61),
        ):
            slats = [b for i in islands(of(name, label)) if long_and_thin(b := bounds(i))]
            u = sorted(sum(b[1]) / 2 for b in slats)
            self.assertEqual(len(u), count, label)
            for a, b in pairwise(u):
                self.assertAlmostEqual(b - a, pitch, delta=0.01)

    def test_the_posts_of_the_terrace_stand_on_its_floor(self):
        for label in ("_south_terrace_pergola", "_north_terrace_pergola"):
            low = bounds(of("rooftop", label) + of("rooftop", "_north_terrace_feet_UNVERIFIED"))
            self.assertLess(low[2][0], 152.655)
            self.assertGreater(low[2][0], 152.4)


def long_and_thin(b):
    (s0, s1), (u0, u1), _ = b
    return s1 - s0 > 10 and u1 - u0 < 0.2


if __name__ == "__main__":
    unittest.main()
