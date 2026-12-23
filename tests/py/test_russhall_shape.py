"""Russ Hall's shapes: every solid closes and looks out, the windows sit where the photographs have
them, roofs and towers reach the heights of the scan, and the whole stays light."""

import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade.carved import Side  # noqa: E402
from russhall.materials import MATERIALS  # noqa: E402
from russhall.roof import Hall, downspouts  # noqa: E402
from solids import (  # noqa: E402
    Mass,
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)
from test_russhall_plan import MODULES, PLAN  # noqa: E402

PARTS = {
    name + label: (pieces, rods)
    for name, module in MODULES.items()
    for label, pieces, rods in module.parts(PLAN[name])
}


def faces(start, *keys):
    """The faces of all parts whose name starts so."""
    return [r for n, (p, _) in PARTS.items() if n.startswith(start) for r in faces_of(p, *keys)]


def panes(name, side, places, deep=0.3):
    """The panes behind a wall, by the frame's own numbers: [(low, high, foot, head)]."""
    pieces = [p for n, (made, _) in PARTS.items() if n.startswith(name) for p in made]
    out = []
    for a0, a1, z0, z1, _ in openings(pieces, side.line, deep):
        low, high = sorted((a0 * side.sign, a1 * side.sign))
        if places[0] < low and high < places[1]:
            out.append((low, high, z0, z1))
    return sorted(out)


class Solids(unittest.TestCase):
    def test_every_solid_closes_and_looks_out(self):
        for label, (pieces, _) in PARTS.items():
            for rings in islands(faces_of(pieces)):
                with self.subTest(label, at=bounds(rings)):
                    self.assertEqual(loose(rings)[:3], [])
                    self.assertGreater(volume(rings, middle(rings)), 0)

    def test_no_face_touches_itself(self):
        """A ring that comes back to one of its points is cut into triangles wrongly: a hole."""
        for label, (pieces, _) in PARTS.items():
            for ring in faces_of(pieces):
                self.assertEqual(
                    len({tuple(round(c, 4) for c in p) for p in ring}), len(ring), label
                )

    def test_every_material_is_used_and_known(self):
        used = {k.split()[-1] for p, _ in PARTS.values() for k, f in p if f}
        used |= {rod[0] for _, rods in PARTS.values() for rod in rods}
        self.assertEqual(used, set(MATERIALS))

    def test_no_two_faces_in_view_share_a_plane(self):
        rings = [r for p, _ in PARTS.values() for r in faces_of(p)]
        # the backs of the carved leaves turn to the wall, the foot of the portal is in the ground
        seen = [r for r in rings if not (self.back(r) or max(z for *_, z in r) <= 126.0)]
        found = [p for p in shared_planes(seen, rings) if not self.mitre(p)]
        self.assertEqual(found[:12], [])

    @staticmethod
    def back(ring):
        """Whether a ring stands upright and looks south."""
        turn = sum(
            a[0] * b[2] - b[0] * a[2] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True)
        )
        return max(u for _, u, _ in ring) - min(u for _, u, _ in ring) < 1e-6 and turn > 0

    @staticmethod
    def mitre(p):
        """Whether a point is where the string courses of two walls meet at a corner of a wing: the
        test's points lie on their mitre, and it counts them for both."""
        f = PLAN["fronts"]
        s = [v for w in ("west_wing", "east_wing") for v in f[w]["s"]]
        near = [
            min(abs(x - v) for v in row)
            for x, row in zip(p, (s, f["west_wing"]["u"]), strict=False)
        ]
        return max(near) < 0.1 and any(
            z[0] - 0.05 < p[2] < z[1] + 0.05 for z in (f["strings"][k] for k in ("second", "third"))
        )

    def test_the_hall_stays_light(self):
        rods = sum(len(r) for _, r in PARTS.values()) * 20  # six sides and both ends
        shapes = sum(len(r) - 2 for p, _ in PARTS.values() for r in faces_of(p))
        self.assertLess(shapes + rods, 90000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual(
            {n.removesuffix("_UNVERIFIED") for n in PARTS if n.endswith("_UNVERIFIED")},
            {
                "fronts_east_end",
                "fronts_west_wing_corner",
                "roof_south_and_east_brackets",
                "roof_things",
                "south_east_bay",
                "south_west_bay",
                "towers_east_belfry_east_wall",
                "towers_west_shaft",
            },
        )

    def test_the_two_bodies_of_a_wing_leave_no_gap(self):
        """They meet in the plane where the wing is cut, both as high as its walls."""
        for seen, unseen in (
            ("fronts_west_wing", "fronts_west_wing_corner_UNVERIFIED"),
            ("fronts_east_wing", "fronts_east_end_UNVERIFIED"),
        ):
            name = seen.split("_")[1]
            s, u = PLAN["fronts"]["unseen"][name]
            f = PLAN["fronts"]
            for part in (seen, unseen):
                cut = [
                    r
                    for r in faces_of(PARTS[part][0])
                    if all(abs(p[0] - s) < 1e-6 and p[1] < u + 0.05 for p in r)
                ]
                (_, _), (u0, u1), (z0, z1) = bounds(cut)
                self.assertLess(u0, f[name + "_wing"]["u"][0] + 1e-6)
                self.assertGreater(u1, u - 1e-6)
                self.assertEqual((z0, z1), (f["depth"][name], f["soffit"]))


class Walls(unittest.TestCase):
    F = PLAN["fronts"]

    def check(self, side, places, windows):
        """Each window (middle, width, foot, head) holds panes that keep just inside it."""
        made = panes("fronts", side, places)
        for c, wide, z0, z1 in windows:
            mine = [
                p for p in made if c - wide / 2 < p[0] and p[1] < c + wide / 2
                and z0 < p[2] and p[3] < z1
            ]  # fmt: skip
            with self.subTest(at=(c, z0)):
                self.assertTrue(mine)
                self.assertLess(min(p[0] for p in mine) - (c - wide / 2), 0.17)
                self.assertLess(c + wide / 2 - max(p[1] for p in mine), 0.17)
                self.assertLess(min(p[2] for p in mine) - z0, 0.15)
                self.assertLess(z1 - max(p[3] for p in mine), 0.17)

    def test_the_north_front(self):
        north, rows = self.F["north"], self.F["rows"]
        c = north["centre"]
        side = Side(self.F["centre"]["u"][1], 180)
        self.check(side, (12, 36.4), [(s, c["wide"], *rows[r]) for s in c["at"] for r in c["rows"]])
        w, side = north["wings"], Side(self.F["west_wing"]["u"][1], 180)
        for kind in ("pairs", "singles"):
            group = [(s, w[kind]["wide"], *rows[r]) for s in w[kind]["at"] for r in w["rows"]]
            self.check(side, (0, 48), group)

    def test_the_west_and_the_south_front(self):
        rows, west = self.F["rows"], self.F["west"]["pairs"]
        group = [(u, west["wide"], *rows["third"]) for u in west["u"]]
        self.check(Side(self.F["west_wing"]["s"][0], 270), (3, 25), group)
        up = self.F["south"]["centre"]["upper"]
        group = [(s, up["wide"], *rows[r]) for s in up["at"] for r in up["rows"]]
        self.check(Side(self.F["centre"]["u"][0], 0), (15, 33.3), group)

    def test_the_walls_reach_under_the_ground_and_up_to_the_eaves(self):
        foot = min(z for k, z in self.F["foot"].items() if k in ("west", "north_west_wing"))
        z = bounds(faces("fronts_west", "wall"))[2]
        self.assertLessEqual(z[0], foot - 0.4)
        self.assertGreaterEqual(z[1], self.F["soffit"])


class Roof(unittest.TestCase):
    R = PLAN["roof"]

    def test_the_tiles_lie_on_the_planes_of_the_scan(self):
        w, c, tiles = self.R["wings"], self.R["centre"], faces("roof", "tile")
        at = w["west"]["s"][0] + 3.0
        self.assertAlmostEqual(height(tiles, at, 15.3), w["at"] + 3 * w["slope"], delta=0.03)
        north = c["u"][1] - 2.0
        self.assertAlmostEqual(height(tiles, 29.3, north), c["at"] + 2 * c["slope"], delta=0.03)

    def test_the_ridge_caps_stand_a_little_over_the_ridges(self):
        top = height(faces("roof", "tile"), 6.28, 14.3)
        self.assertTrue(0.03 < top - self.R["wings"]["ridge"] < 0.2, top)

    def test_the_gutters_hang_where_the_scan_has_the_edges(self):
        s, u, z = bounds(faces("roof", "gutter"))
        for made, edge in zip((*s, *u), (-0.547, 48.88, 2.345, 25.89), strict=True):
            self.assertAlmostEqual(made, edge, delta=0.06)
        self.assertLess(min(p[2] for r in faces("roof", "gutter") for p in r), 135.24)

    def test_the_downspouts_begin_under_the_gutters(self):
        r = PLAN["roof"]
        paths = [
            [*points, points[0]] if closed else points
            for points, _, closed in Hall(r).eaves().values()
        ]
        eaves = [pair for path in paths for pair in zip(path, path[1:], strict=False)]

        def under(p):
            for a, b in eaves:
                long = math.dist(a[:2], b[:2])
                x, y = (b[0] - a[0]) / long, (b[1] - a[1]) / long
                s, u = p[0] - a[0], p[1] - a[1]
                if 0 < s * x + u * y < long and -0.03 <= s * y - u * x <= r["gutter"]["out"]:
                    return True
            return False

        foot = r["gutter"]["z"][0]
        tops = [
            p
            for key, faces_ in downspouts(r)
            for ring in faces_
            for p in ring
            if key.startswith("round") and p[2] > foot
        ]
        self.assertGreaterEqual(len({p for p in tops}), 9 * 8)
        self.assertEqual([p for p in tops if not under(p)], [])

    def test_fifteen_dormers_with_a_knob_each(self):
        lumps = islands(faces("roof_dormers", "tile"))
        knobs = [bounds(k) for k in lumps if len(k) == 22]  # turned, unlike the caps of the ridges
        self.assertEqual(len(knobs), 15)
        for (s0, s1), (u0, u1), (_, top) in knobs:
            s, u = (s0 + s1) / 2, (u0 + u1) / 2
            under = height([r for k in lumps if len(k) != 22 for r in k], s, u)
            self.assertAlmostEqual(top - under, 0.12, delta=0.08)


class Towers(unittest.TestCase):
    T = PLAN["towers"]

    def test_the_pyramids_reach_the_scan_s_height(self):
        for s, u in self.T["centres"]:
            top = height(faces("towers", "tile"), s + 0.01, u + 0.01)
            self.assertAlmostEqual(top, self.T["roof"]["knob"], delta=0.06)

    def test_one_looks_through_the_belfries(self):
        o = self.T["opening"]
        mass = Mass(faces("towers"))
        for s, u in self.T["centres"]:
            for k in range(9):
                off = -2.0 + 0.5 * k
                self.assertFalse(mass.hold((s + off, u, o["spring"])))
                self.assertFalse(mass.hold((s, u + off, o["spring"])))


class Bay(unittest.TestCase):
    B = PLAN["bay"]

    def test_the_parapet_and_the_arch_reach_the_scan_s_heights(self):
        made = faces("bay", "wall", "carving", "flashing")
        p, a = self.B["parapet"], self.B["aedicule"]
        self.assertAlmostEqual(bounds(made)[2][1], a["arch"]["top"], delta=0.03)
        c = self.B["axis"]
        self.assertAlmostEqual(height(made, c - 1.9, 20.3), p["top"], delta=0.03)

    def test_the_name_stands_over_the_door(self):
        s, u, z = bounds(faces("bay", "letter"))
        name, c = self.B["portal"]["letters"], self.B["axis"]
        self.assertAlmostEqual(z[1], name["z"][1], delta=0.02)
        self.assertAlmostEqual((s[0] + s[1]) / 2, c, delta=0.05)
        self.assertGreater(u[1], self.B["wall"])

    def test_the_balcony_has_its_bars(self):
        bars = [r for n, (_, rods) in PARTS.items() if n.startswith("bay") for r in rods]
        upright = [r for r in bars if math.dist(r[2][:2], r[3][:2]) < 1e-6 and r[0] == "iron"]
        self.assertGreaterEqual(len(upright), self.B["portal"]["balcony"]["bars"])


class Annex(unittest.TestCase):
    A = PLAN["annex"]

    def test_the_bow_stands_out_as_far_as_the_scan_has_it(self):
        s, _, z = bounds(faces("annex", "cast"))
        self.assertAlmostEqual(s[0], self.A["bow"]["front"] - self.A["cornice"]["out"], delta=0.04)
        self.assertLessEqual(z[0], 121.5)

    def test_its_west_windows(self):
        w = self.A["windows"]["west"]
        made = panes("annex", Side(self.A["outline"]["s"][0], 270), (7.6, 20.7), 0.3)
        for u0, u1 in w["u"]:
            mine = [p for p in made if u0 < p[0] and p[1] < u1]
            self.assertEqual(len(mine), 2)  # a wide post stands in the middle
            self.assertAlmostEqual(mine[1][1] - mine[0][0], u1 - u0, delta=0.1)


class South(unittest.TestCase):
    S = PLAN["south"]

    def test_the_low_bays_have_their_rims(self):
        for name in ("west_bay", "east_bay"):
            b = self.S[name]
            made = faces("south", "wall", "roofing", "flashing")
            u, (s0, s1) = sum(b["u"]) / 2, b["s"]
            self.assertAlmostEqual(height(made, (s0 + s1) / 2, u), b["roof"], delta=0.02)
            self.assertAlmostEqual(height(made, s0 + 0.15, u), b["rim"], delta=0.08)


if __name__ == "__main__":
    unittest.main()
